"""Local protocol dispatch checks with a simulated task session, not PLE scores."""
import os
import unittest

os.environ.setdefault('MODEL_NAME', 'local-test')
os.environ.setdefault('OPENAI_API_KEY', 'test-only')
import serve

class FakeSession:
    async def exec(self, command):
        return {'exit_code': 0, 'output': 'simulated:' + command}
    async def read_file(self, path):
        return b'simulated file'
    async def write_file(self, path, content):
        return len(content.encode())

class DispatchTests(unittest.IsolatedAsyncioTestCase):
    async def test_shell_dispatch(self):
        result = await serve.run_tool(FakeSession(), {'name':'bash','arguments':'{"command":"pwd"}'})
        self.assertIn('simulated:pwd', result)
    async def test_read_dispatch(self):
        result = await serve.run_tool(FakeSession(), {'name':'read_file','arguments':'{"path":"sample"}'})
        self.assertEqual(result, 'simulated file')
    async def test_invalid_json(self):
        result = await serve.run_tool(FakeSession(), {'name':'bash','arguments':'bad'})
        self.assertIn('error:', result)
    async def test_unknown_tool(self):
        result = await serve.run_tool(FakeSession(), {'name':'missing','arguments':'{}'})
        self.assertIn('error:', result)

if __name__ == '__main__':
    unittest.main()
