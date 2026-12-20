import io
import json
import unittest
from unittest.mock import patch
from app.services import ollama
from competition.trace_demo import FIXTURE, run_case

def frame(text="", done=True, **extra):
    return (json.dumps({"message":{"content":text},"done":done,**extra})+"\n").encode()

class StreamIntegrity(unittest.TestCase):
    def test_multiple_frames(self):
        result = ollama.parse_frames(FIXTURE)
        self.assertEqual(result.text, "The area is 12 mm2.")
        self.assertEqual(result.frames, 2)
        self.assertIsNone(result.input_tokens)
    def test_actual_counts(self):
        r = ollama.parse_frames([frame("ok", prompt_eval_count=15, eval_count=2)])
        self.assertEqual((r.input_tokens,r.output_tokens),(15,2))
    def test_whitespace_preserved(self):
        self.assertEqual(ollama.parse_frames([frame("a ",False),frame("b")]).text,"a b")
    def test_utf8(self):
        self.assertEqual(ollama.parse_frames([frame("Ω")]).text,"Ω")
    def test_malformed(self):
        with self.assertRaises(ollama.OllamaError):
            ollama.parse_frames([b"{bad"])
    def test_error_frame(self):
        with self.assertRaises(ollama.OllamaError):
            ollama.parse_frames([b'{"error":"test"}'])
    def test_truncated(self):
        with self.assertRaises(ollama.OllamaError):
            ollama.parse_frames([frame("partial",False)])
    def test_post_completion(self):
        with self.assertRaises(ollama.OllamaError):
            ollama.parse_frames([frame("ok"),frame("extra")])
    def test_bad_count(self):
        with self.assertRaises(ollama.OllamaError):
            ollama.parse_frames([frame("ok",eval_count=-1)])
    def test_empty(self):
        with self.assertRaises(ollama.OllamaError):
            ollama.parse_frames([frame("")])
    def test_byte_limit(self):
        with self.assertRaises(ollama.OllamaError):
            ollama.parse_frames([b"x"*(ollama.MAX_FRAME_BYTES+1)])
    def test_chat_contract(self):
        with patch.object(ollama.urllib.request,"urlopen",return_value=io.BytesIO(b"".join(FIXTURE))):
            self.assertEqual(list(ollama.chat([{"role":"user","content":"fixture"}])),
                             ["The area is 12 mm2."])
    def test_no_partial_commit(self):
        with patch.object(ollama.urllib.request,"urlopen",return_value=io.BytesIO(frame("partial",False))):
            with self.assertRaises(ollama.OllamaError):
                next(ollama.chat([]))
    def test_demo_baseline_fixed(self):
        with patch.object(ollama.urllib.request,"urlopen",side_effect=AssertionError("network forbidden")):
            baseline = run_case("baseline","fixture")
            fixed = run_case("fixed","fixture")
        self.assertEqual(baseline["error"],"ValueError")
        self.assertFalse(baseline["valid"])
        self.assertTrue(fixed["valid"])
        self.assertIsNone(fixed["input_tokens"])

if __name__=="__main__":
    unittest.main()
