"""Offline synthetic tests. SDK optional; no actual model calls or PLE data."""
import asyncio
import base64
import importlib.util
import json
import os
import shlex
import sys
import types
import unittest
from decimal import Decimal
from unittest.mock import AsyncMock, patch

os.environ['MODEL_NAME'] = 'synthetic-test'
os.environ['OPENAI_API_KEY'] = 'synthetic-offline-test'
if importlib.util.find_spec('openai') is None:
    fake = types.ModuleType('openai')
    fake.__spec__ = importlib.util.spec_from_loader('openai', loader=None)
    fake.AsyncOpenAI = lambda **kwargs: types.SimpleNamespace(chat=None)
    fake.APIError = type('APIError', (Exception,), {})
    sys.modules['openai'] = fake
    print('NOTE: OpenAI SDK unavailable. Stub import used for offline tests; no live SDK validation.')
import serve
import taskbridge
from engineering_checks import convert
import test_local
from websockets.asyncio.server import serve as ws_serve
from websockets.asyncio.client import connect

# Keep the original four simulated dispatch tests as well.
DispatchTests = test_local.DispatchTests

class FakeSession(test_local.FakeSession):
    workdir='/app'
    instruction='synthetic unit fixture'
    final_message=''
    mcp_servers=[]
    def __init__(self): self.calls=[]
    def time_left(self): return None
    async def log(self, message): self.calls.append(('log',message))
    async def exec(self, command): self.calls.append(('exec',command)); return {'exit_code':0,'output':'safe'}
    async def write_file(self, path, content): self.calls.append(('write',path)); return len(content)

class UnitTests(unittest.TestCase):
    def test_cm_rectangle(self): self.assertEqual(Decimal(convert('240','cm','m'))*Decimal(convert('150','cm','m')),Decimal('3.6'))
    def test_mixed_rectangle(self): self.assertEqual(Decimal(convert('1800','mm','m'))*Decimal('0.75'),Decimal('1.35'))
    def test_area_power(self): self.assertEqual(Decimal(convert('36000','cm²','m2')),Decimal('3.6'))
    def test_volume(self): self.assertEqual(Decimal(convert('1000000000','mm3','m³')),Decimal('1'))
    def test_pressure(self): self.assertEqual(Decimal(convert('2.5','MPa','Pa')),Decimal('2500000'))
    def test_inches(self): self.assertEqual(Decimal(convert('12','in','ft')),Decimal('1'))
    def test_incompatible(self):
        with self.assertRaises(ValueError): convert('1','m','kN')
    def test_nonfinite(self):
        for v in ['NaN','Infinity','1e999999','oops']:
            with self.subTest(v=v), self.assertRaises(ValueError): convert(v,'m','mm')

class RoleTests(unittest.IsolatedAsyncioTestCase):
    async def test_unadvertised_write_blocked(self):
        s=FakeSession(); self.assertIn('not allowed',await serve.run_tool(s,{'name':'write_file','arguments':'{}'}, {'read_file'})); self.assertEqual(s.calls,[])
    async def test_shell_blocked(self):
        s=FakeSession(); self.assertIn('not allowed',await serve.run_tool(s,{'name':'bash','arguments':'{"command":"rm x"}'},{'read_file'})); self.assertEqual(s.calls,[])
    async def test_list_quotes_single_arg(self):
        s=FakeSession(); path="-r; echo nope $(touch x) '"; await serve.run_tool(s,{'name':'list_files','arguments':json.dumps({'path':path})},{'list_files'}); self.assertEqual(shlex.split(s.calls[0][1]),['ls','-la','--',path])
    async def test_mcp_unknown(self):
        s=FakeSession(); self.assertIn('unknown',await serve.run_tool(s,{'name':'mcp_list','arguments':'{"server":"bad"}'},{'mcp_list'}))
    async def test_mcp_named_task_only(self):
        s=FakeSession(); s.mcp_servers=[{'name':'apps','url':'http://127.0.0.1:8000/mcp/'}]; mock=types.SimpleNamespace(initialize=AsyncMock(),list_tools=AsyncMock(return_value=[{'name':'sample'}]),call_tool=AsyncMock(return_value={'ok':True}));
        with patch.object(taskbridge,'MCPClient',return_value=mock) as factory:
            out=await serve.run_tool(s,{'name':'mcp_list','arguments':'{"server":"apps"}'},{'mcp_list'}); self.assertIn('sample',out)
            out=await serve.run_tool(s,{'name':'mcp_call','arguments':json.dumps({'server':'apps','name':'sample','arguments':'{}'})},{'mcp_call'}); self.assertIn('true',out); factory.assert_called_once(); mock.initialize.assert_awaited_once()
    async def test_deadline_retries_stop(self):
        s=FakeSession(); s.time_left=lambda: 5; self.assertFalse(await serve.recover(s,[],Exception('private task content'),iter([5]),10)); self.assertEqual(s.calls,[])
    async def test_empty_review_is_not_pass(self):
        s=FakeSession()
        with patch.object(serve,'agent',new=AsyncMock(side_effect=['plan','summary','','revised','','final'])):
            text=await serve.solve(s); self.assertIn('verification is incomplete',text); self.assertEqual(s.calls,[('log','planner finished'),('log','verifier finished'),('log','verifier finished')])
    async def test_explicit_pass(self):
        s=FakeSession()
        with patch.object(serve,'agent',new=AsyncMock(side_effect=['plan','summary','PASS'])):
            self.assertEqual(await serve.solve(s),'summary')

class WireFixture(unittest.IsolatedAsyncioTestCase):
    async def test_synthetic_write_and_independent_format_grade(self):
        # Scripted handler tests actual WebSocket bytes and tool dispatch, not AI reasoning.
        async def handler(session):
            area=Decimal(convert('240','cm','m'))*Decimal(convert('150','cm','m'))
            await serve.run_tool(session,{'name':'write_file','arguments':json.dumps({'path':'/app/area.txt','content':f'{area:.4f} m2\n'})}, {'write_file'})
            return 'Wrote /app/area.txt'
        async def on_connect(ws): await taskbridge._session(ws,handler)
        async with ws_serve(on_connect,'127.0.0.1',0, ping_interval=None) as server:
            port=server.sockets[0].getsockname()[1]
            async with connect(f'ws://127.0.0.1:{port}') as ws:
                await ws.send(json.dumps({'type':'task','protocol':1,'session':'fixture','instruction':'original synthetic rectangle','workdir':'/app','limits':{'agent_timeout_sec':30},'mcp_servers':[]}))
                req=json.loads(await asyncio.wait_for(ws.recv(),5)); self.assertEqual(req['type'],'write_file'); self.assertEqual(req['path'],'/app/area.txt')
                data=base64.b64decode(req['content_b64']); self.assertEqual(data,b'3.6000 m2\n'); self.assertEqual(Decimal(data.decode('ascii').split()[0]),Decimal('3.6'))
                await ws.send(json.dumps({'type':'result','id':req['id'],'ok':True,'size':len(data)}))
                done=json.loads(await asyncio.wait_for(ws.recv(),5)); self.assertEqual(done['type'],'done'); self.assertIn('/app/area.txt',done['final_message'])

if __name__=='__main__': unittest.main(verbosity=2)
