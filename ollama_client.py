# import json
# import requests
#
# OLLAMA_URL = "http://localhost:11434/api/chat"
# MODEL_NAME = "qwen3:8b"
#
# def ollama_chat(messages, tools=None):
#     payload = {
#         "model": MODEL_NAME,
#         "messages": messages,
#         "stream": False
#     }
#     if tools is not None:
#         payload["tools"] = tools
#
#     print("===== OLLAMA REQUEST PAYLOAD =====")
#     print(json.dumps(payload, ensure_ascii=False, indent=2))
#
#     resp = requests.post(OLLAMA_URL, json=payload, timeout=120)
#
#     if not resp.ok:
#         print("===== OLLAMA ERROR STATUS =====")
#         print(resp.status_code)
#         print("===== OLLAMA ERROR BODY =====")
#         print(resp.text)
#         resp.raise_for_status()
#
#     return resp.json()



import json
import requests
from config import CONFIG

LLM = CONFIG["llm"]

API_BASE_URL = LLM["api_base"]
API_KEY = LLM["api_key"]
MODEL_NAME = LLM["model"]



def ollama_chat(messages, tools=None):
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json",
    }

    payload = {
        "model": MODEL_NAME,
        "messages": messages,
        "stream": False,
    }

    if tools is not None:
        payload["tools"] = tools
        payload["tool_choice"] = "auto"

    print("===== EXTERNAL API REQUEST PAYLOAD =====")
    print(json.dumps(payload, ensure_ascii=False, indent=2))

    resp = requests.post(
        API_BASE_URL,
        headers=headers,
        json=payload,
        timeout=120
    )

    if not resp.ok:
        print("===== API ERROR STATUS =====")
        print(resp.status_code)
        print("===== API ERROR BODY =====")
        print(resp.text)
        resp.raise_for_status()

    data = resp.json()

    # ===== 适配返回结构 =====
    choice = data["choices"][0]["message"]

    adapted = {
        "message": {
            "content": choice.get("content", "") or "",
            "tool_calls": []
        }
    }

    if "tool_calls" in choice and choice["tool_calls"]:
        adapted["message"]["tool_calls"] = [
            {
                "function": {
                    "name": tc["function"]["name"],
                    "arguments": tc["function"]["arguments"]
                }
            }
            for tc in choice["tool_calls"]
        ]

    return adapted