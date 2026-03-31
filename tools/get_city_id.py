import os
import time
from pathlib import Path

import jwt
import requests


# ====== 配置区 ======
API_HOST = "https://p56r6ykhuh.re.qweatherapi.com"   # 必须带 https://
QW_KID = os.getenv("QW_KID", "TMWDY8HRKA")
QW_PROJECT_ID = os.getenv("QW_PROJECT_ID", "29E48PW8A5")


PROJECT_ROOT = Path(__file__).resolve().parent.parent

PRIVATE_KEY_PATH = os.getenv(
    "QW_PRIVATE_KEY_PATH",
    str(PROJECT_ROOT / "Get_weather_api_process" / "ed25519-private.pem")
)


def load_private_key() -> bytes:
    key_path = Path(PRIVATE_KEY_PATH)
    if not key_path.exists():
        raise FileNotFoundError(f"私钥文件不存在: {key_path.resolve()}")
    return key_path.read_bytes()


def build_jwt_token() -> str:
    """
    生成和风天气 JWT
    Header:
      alg = EdDSA
      kid = 凭据ID
    Payload:
      sub = 项目ID
      iat = 当前时间前30秒
      exp = 当前时间后1小时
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


def get_city_id(city: str) -> dict:
    """
    根据城市名称获取 Location ID
    """
    if not city or not city.strip():
        return {
            "success": False,
            "data": None,
            "error": "city 参数不能为空"
        }

    url = f"{API_HOST}/geo/v2/city/lookup"

    try:
        token = build_jwt_token()

        headers = {
            "Authorization": f"Bearer {token}"
        }

        params = {
            "location": city.strip()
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

        locations = data.get("location", [])
        if not locations:
            return {
                "success": False,
                "data": data,
                "error": f"未找到城市: {city}"
            }

        loc = locations[0]

        return {
            "success": True,
            "data": {
                "city": city,
                "matched_name": loc.get("name"),
                "location_id": loc.get("id"),
                "lat": loc.get("lat"),
                "lon": loc.get("lon"),
                "adm1": loc.get("adm1"),
                "adm2": loc.get("adm2"),
                "country": loc.get("country"),
                "tz": loc.get("tz"),
                "utc_offset": loc.get("utcOffset"),
                "type": loc.get("type"),
                "rank": loc.get("rank"),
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
    result = get_city_id("北京")
    print(result)