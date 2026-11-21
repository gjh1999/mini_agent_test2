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

    # 先不要开 tools，等基础对话通了再恢复
    # if tools is not None:
    #     payload["tools"] = tools
    #     payload["tool_choice"] = "auto"

    print("===== EXTERNAL API REQUEST PAYLOAD =====")
    print(json.dumps(payload, ensure_ascii=False, indent=2))

    try:
        resp = requests.post(
            API_BASE_URL,
            headers=headers,
            json=payload,
            timeout=120
        )
    except requests.exceptions.RequestException as e:
        print("===== REQUEST ERROR =====")
        print(repr(e))
        raise

    print("\n===== HTTP STATUS =====")
    print(resp.status_code)

    print("\n===== RAW RESPONSE TEXT =====")
    print(resp.text)

    if not resp.ok:
        print("\n===== API ERROR STATUS =====")
        print(resp.status_code)
        print("===== API ERROR BODY =====")
        print(resp.text)
        resp.raise_for_status()

    try:
        data = resp.json()
    except Exception as e:
        print("\n===== JSON PARSE FAILED =====")
        print(repr(e))
        raise

    print("\n===== RAW RESPONSE JSON =====")
    print(json.dumps(data, ensure_ascii=False, indent=2))

    content = ""
    tool_calls = []

    # 1. OpenAI 兼容格式
    if "choices" in data and data["choices"]:
        message = data["choices"][0].get("message", {})

        raw_content = message.get("content", "")
        if isinstance(raw_content, str):
            content = raw_content
        elif isinstance(raw_content, list):
            text_parts = []
            for item in raw_content:
                if isinstance(item, dict):
                    if item.get("type") == "text":
                        text_parts.append(item.get("text", ""))
            content = "\n".join([x for x in text_parts if x])

        raw_tool_calls = message.get("tool_calls", [])
        if raw_tool_calls:
            tool_calls = [
                {
                    "function": {
                        "name": tc["function"]["name"],
                        "arguments": tc["function"]["arguments"],
                    }
                }
                for tc in raw_tool_calls
                if "function" in tc
            ]

    # 2. Claude / Anthropic 风格
    elif "content" in data:
        raw_content = data.get("content", [])

        if isinstance(raw_content, str):
            content = raw_content
        elif isinstance(raw_content, list):
            text_parts = []
            for item in raw_content:
                if isinstance(item, dict) and item.get("type") == "text":
                    text_parts.append(item.get("text", ""))
            content = "\n".join([x for x in text_parts if x])

    # 3. 错误结构兜底
    elif "error" in data:
        err = data["error"]
        if isinstance(err, dict):
            msg = err.get("message", json.dumps(err, ensure_ascii=False))
        else:
            msg = str(err)
        raise RuntimeError(f"API返回错误: {msg}")

    else:
        print("\n===== UNKNOWN RESPONSE FORMAT =====")
        print(json.dumps(data, ensure_ascii=False, indent=2))

    adapted = {
        "message": {
            "content": content,
            "tool_calls": tool_calls
        }
    }

    print("\n===== ADAPTED RESPONSE =====")
    print(json.dumps(adapted, ensure_ascii=False, indent=2))

    return adapted