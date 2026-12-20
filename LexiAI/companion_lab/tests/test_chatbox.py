"""Offline tests for the browser chat API (requires httpx for TestClient)."""
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.chatbox import app
from app.services.ollama import OllamaError


class ChatboxTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.addCleanup(self.client.close)

    def test_page(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("Improve last reply", response.text)

    @patch("app.chatbox.chat", return_value=iter(["new reply"]))
    def test_revision_keeps_roles_and_feedback_in_order(self, generate):
        response = self.client.post("/reply", json={
            "history": [{"prompt": "Sketch", "reply": "v1"},
                        {"prompt": "Use mm", "revise": True, "reply": "v2"}],
            "prompt": "Add tolerances", "revise": True,
        })
        self.assertEqual(response.json(), {"reply": "new reply"})
        generate.assert_called_once_with([
            {"role": "user", "content": "Sketch"},
            {"role": "assistant", "content": "v1"},
            {"role": "user", "content": "Revise your previous answer using this feedback:\nUse mm"},
            {"role": "assistant", "content": "v2"},
            {"role": "user", "content": "Revise your previous answer using this feedback:\nAdd tolerances"},
        ])

    @patch("app.chatbox.chat")
    def test_invalid_inputs_are_rejected_before_inference(self, generate):
        turn = {"prompt": "p", "reply": "r"}
        for body in ({"prompt": " "}, {"revise": True, "prompt": "fix"},
                     {"prompt": "p", "history": [turn] * 5}, {"prompt": "p" * 8001}):
            with self.subTest(body=str(body)[:80]):
                self.assertEqual(self.client.post("/reply", json=body).status_code, 422)
        generate.assert_not_called()

    @patch("app.chatbox.chat", side_effect=OllamaError("Incomplete stream"))
    def test_model_error(self, _generate):
        response = self.client.post("/reply", json={"prompt": "hello"})
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["detail"], "Incomplete stream")
