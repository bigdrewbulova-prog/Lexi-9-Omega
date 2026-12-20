"""SDK acceptance with an in-memory transport, never a real Sentry project."""
import unittest
from unittest.mock import patch
from competition.trace_demo import run_case, FIXTURE

try:
    import sentry_sdk as sdk
    from sentry_sdk.transport import Transport
except ImportError:
    sdk = None

@unittest.skipIf(sdk is None,"Install requirements-competition.txt for SDK checks")
class SentryTransportTest(unittest.TestCase):
    def test_hierarchy_tokens_and_failure(self):
        class Capture(Transport):
            def __init__(self, options):
                super().__init__(options)
                self.envelopes = []
            def capture_envelope(self, envelope):
                self.envelopes.append(envelope)
        sdk.init(dsn="https://public@example.invalid/1",traces_sample_rate=1.0,
            default_integrations=False,auto_enabling_integrations=False,
            data_collection={"gen_ai":{"inputs":False,"outputs":False}},
            transport=Capture)
        cap = sdk.get_client().transport
        fixture = [FIXTURE[0], FIXTURE[1].replace(b'"done":true', b'"prompt_eval_count":21,"eval_count":7,"done":true')]
        with patch("competition.trace_demo.fetch_wire",return_value=fixture), \
             patch("socket.socket.connect",side_effect=AssertionError("network forbidden")):
            baseline = run_case("baseline","fixture-model",True,sdk)
            fixed = run_case("fixed","fixture-model",True,sdk)
            sdk.flush(2)
        spans = [s for e in cap.envelopes for i in e.items if i.headers["type"]=="span"
                  for s in i.payload.json["items"]]
        self.assertEqual(len(spans),6)
        def attr(span,key):
            return span["attributes"].get(key,{}).get("value")
        for r in (baseline,fixed):
            group = [s for s in spans if s["trace_id"]==r["trace_id"]]
            self.assertEqual(len(group),3)
            indexed = {attr(s,"sentry.op"):s for s in group}
            agent = indexed["gen_ai.invoke_agent"]
            model = indexed["gen_ai.chat"]
            tool = indexed["gen_ai.execute_tool"]
            self.assertEqual(model["parent_span_id"],agent["span_id"])
            self.assertEqual(tool["parent_span_id"],agent["span_id"])
            self.assertEqual(attr(model,"gen_ai.usage.input_tokens"),21)
            self.assertEqual(attr(model,"gen_ai.usage.output_tokens"),7)
            self.assertEqual(tool["status"],"ok" if r["case"]=="fixed" else "error")
            for s in group:
                self.assertNotIn("gen_ai.input.messages",s["attributes"])
                self.assertNotIn("gen_ai.output.messages",s["attributes"])
        self.assertEqual(baseline["error"],"ValueError")
        self.assertTrue(fixed["valid"])

if __name__=="__main__":
    unittest.main()
