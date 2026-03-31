import json
import requests

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL_NAME = "qwen3:8b"

def ollama_chat(messages, tools=None):
    payload = {
        "model": MODEL_NAME,
        "messages": messages,
        "stream": False
    }
    if tools is not None:
        payload["tools"] = tools

    print("===== OLLAMA REQUEST PAYLOAD =====")
    print(json.dumps(payload, ensure_ascii=False, indent=2))

    resp = requests.post(OLLAMA_URL, json=payload, timeout=120)

    if not resp.ok:
        print("===== OLLAMA ERROR STATUS =====")
        print(resp.status_code)
        print("===== OLLAMA ERROR BODY =====")
        print(resp.text)
        resp.raise_for_status()

    return resp.json()