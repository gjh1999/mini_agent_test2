import os
import time
from pathlib import Path

import jwt
import requests


# ====== 配置区 ======
API_HOST = "https://p56r6ykhuh.re.qweatherapi.com"
QW_KID = os.getenv("QW_KID", "TMWDY8HRKA")
QW_PROJECT_ID = os.getenv("QW_PROJECT_ID", "29E48PW8A5")

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PRIVATE_KEY_PATH = Path(os.getenv(
    "QW_PRIVATE_KEY_PATH",
    PROJECT_ROOT / "Get_weather_api_process" / "ed25519-private.pem"
))


def load_private_key() -> bytes:
    if not PRIVATE_KEY_PATH.exists():
        raise FileNotFoundError(f"私钥文件不存在: {PRIVATE_KEY_PATH}")
    return PRIVATE_KEY_PATH.read_bytes()


def build_jwt_token() -> str:
    """
    生成和风天气 JWT
    """
    private_key = load_private_key()
    now = int(time.time())

    payload = {
        "sub": QW_PROJECT_ID,
        "iat": now - 30,
        "exp": now + 3600,
    }

    headers = {
        "alg": "EdDSA",
        "kid": QW_KID,
    }

    token = jwt.encode(
        payload=payload,
        key=private_key,
        algorithm="EdDSA",
        headers=headers,
    )
    return token


def get_weather(location_id: str) -> dict:
    """
    根据 location_id 获取实时天气
    """
    if not location_id or not str(location_id).strip():
        return {
            "success": False,
            "data": None,
            "error": "location_id 不能为空"
        }

    url = f"{API_HOST}/v7/weather/now"

    try:
        token = build_jwt_token()

        headers = {
            "Authorization": f"Bearer {token}"
        }

        params = {
            "location": str(location_id).strip()
        }

        resp = requests.get(url, headers=headers, params=params, timeout=10)

        if resp.status_code != 200:
            return {
                "success": False,
                "data": {
                    "status_code": resp.status_code,
                    "response_text": resp.text
                },
                "error": f"请求失败，status_code={resp.status_code}"
            }

        data = resp.json()

        if data.get("code") != "200":
            return {
                "success": False,
                "data": data,
                "error": f"API返回错误，code={data.get('code')}"
            }

        now_data = data.get("now", {})

        return {
            "success": True,
            "data": {
                "location_id": location_id,
                "temp": now_data.get("temp"),
                "feels_like": now_data.get("feelsLike"),
                "text": now_data.get("text"),
                "wind_dir": now_data.get("windDir"),
                "wind_scale": now_data.get("windScale"),
                "wind_speed": now_data.get("windSpeed"),
                "humidity": now_data.get("humidity"),
                "pressure": now_data.get("pressure"),
                "precip": now_data.get("precip"),
                "vis": now_data.get("vis"),
                "cloud": now_data.get("cloud"),
                "dew": now_data.get("dew"),
                "obs_time": data.get("updateTime")
            },
            "error": None
        }

    except Exception as e:
        return {
            "success": False,
            "data": None,
            "error": f"{type(e).__name__}: {str(e)}"
        }


if __name__ == "__main__":
    result = get_weather("101010100")
    print(result)