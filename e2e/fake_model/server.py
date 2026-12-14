"""A fake OpenAI Responses API that returns the fictional statement, so e2e tests never call a real model.

It answers POST /v1/responses by recognising the backend's two document-analysis prompts, and plays
the assistant: asked about a haircut, it calls add_manual_expense, then replies once the tool has run.
"""

import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "fixtures"))
from statement_data import SUMMARY, TRANSACTIONS  # noqa: E402


def answer(prompt: str) -> dict:
    if "Classify using the document types" in prompt:
        return SUMMARY
    if "Extract only posted transaction rows" in prompt:
        page_text = " ".join(prompt.split("Document text follows:", 1)[-1].split())
        return {"transactions": [row for row in TRANSACTIONS if row["excerpt"] in page_text]}
    return {"error": "The fake model does not recognise this prompt."}


def assistant_turn(items: list) -> dict:
    """One scripted assistant step: call the expense tool for a haircut, then reply in text."""
    last = items[-1]
    if last.get("type") == "function_call_output":
        return {"status": "completed", "output": [{"type": "message", "content": [
            {"type": "output_text", "text": "Your haircut is ready to confirm."}]}]}
    if "haircut" in str(last.get("content", "")).lower():
        arguments = {"name": "Haircut", "amount": 35, "category": "others", "date": "2026-12-13"}
        return {"status": "completed", "output": [{"type": "function_call", "call_id": "call-1",
                                                   "name": "add_manual_expense", "arguments": json.dumps(arguments)}]}
    return {"status": "completed", "output_text": "The fake model only knows about haircuts."}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        self._send(200, {"status": "ok"})

    def do_POST(self) -> None:
        if self.path.rstrip("/") != "/v1/responses":
            self._send(404, {"error": {"code": "not_found"}})
            return
        payload = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
        if isinstance(payload.get("input"), list):
            self._send(200, assistant_turn(payload["input"]))
            return
        output = json.dumps(answer(payload.get("input", "")))
        self._send(200, {"status": "completed", "output_text": output})

    def _send(self, status: int, body: dict) -> None:
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, format: str, *args) -> None:
        print(f"fake-model {self.command} {self.path}", flush=True)


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
