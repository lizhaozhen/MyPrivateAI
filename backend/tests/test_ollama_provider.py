import httpx2

from app.providers import ollama_api


def test_embeddings_use_local_ollama_endpoint(monkeypatch):
    captured = {}

    def fake_post(url, json, timeout):
        captured.update(url=url, json=json, timeout=timeout)
        request = httpx2.Request("POST", url)
        return httpx2.Response(200, json={"embeddings": [[0.1, 0.2]]}, request=request)

    monkeypatch.setattr(ollama_api.httpx2, "post", fake_post)
    result = ollama_api.create_embeddings(["local text"], "http://127.0.0.1:11434", "embed-model")

    assert result == [[0.1, 0.2]]
    assert captured["url"] == "http://127.0.0.1:11434/api/embed"
    assert captured["json"] == {"model": "embed-model", "input": ["local text"]}


def test_json_chat_uses_local_ollama_endpoint(monkeypatch):
    captured = {}

    def fake_post(url, json, timeout):
        captured.update(url=url, json=json)
        request = httpx2.Request("POST", url)
        return httpx2.Response(
            200, json={"message": {"content": '{"name":"Andy"}'}}, request=request
        )

    monkeypatch.setattr(ollama_api.httpx2, "post", fake_post)
    result = ollama_api.generate_text("Return JSON", "http://localhost:11434", "chat-model", 80, True)

    assert result == '{"name":"Andy"}'
    assert captured["url"] == "http://localhost:11434/api/chat"
    assert captured["json"]["format"] == "json"
    assert captured["json"]["stream"] is False
    assert captured["json"]["think"] is False
    assert captured["json"]["options"]["num_predict"] == 80
