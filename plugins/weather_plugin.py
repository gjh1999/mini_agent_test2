from __future__ import annotations

from typing import Any, Dict

from tools.get_city_id import get_city_id
from tools.get_weather import get_weather


def get_weather_by_city(city: str) -> Dict[str, Any]:
    """
    根据城市名称查询实时天气。
    内部流程：
    1. 先根据城市名获取 location_id
    2. 再根据 location_id 获取实时天气
    3. 返回统一结构
    """
    if not city or not city.strip():
        return {
            "success": False,
            "data": None,
            "error": "city 参数不能为空"
        }

    city = city.strip()

    city_result = get_city_id(city)
    if not city_result.get("success"):
        return {
            "success": False,
            "data": {
                "city_result": city_result
            },
            "error": f"获取城市ID失败: {city_result.get('error')}"
        }

    city_data = city_result.get("data") or {}
    location_id = city_data.get("location_id")

    if not location_id:
        return {
            "success": False,
            "data": {
                "city_result": city_result
            },
            "error": "未获取到 location_id"
        }

    weather_result = get_weather(location_id)
    if not weather_result.get("success"):
        return {
            "success": False,
            "data": {
                "city_result": city_result,
                "weather_result": weather_result
            },
            "error": f"获取天气失败: {weather_result.get('error')}"
        }

    weather_data = weather_result.get("data") or {}

    return {
        "success": True,
        "data": {
            "query_city": city,
            "matched_name": city_data.get("matched_name"),
            "location_id": location_id,
            "country": city_data.get("country"),
            "adm1": city_data.get("adm1"),
            "adm2": city_data.get("adm2"),
            "temp": weather_data.get("temp"),
            "feels_like": weather_data.get("feels_like"),
            "text": weather_data.get("text"),
            "wind_dir": weather_data.get("wind_dir"),
            "wind_scale": weather_data.get("wind_scale"),
            "wind_speed": weather_data.get("wind_speed"),
            "humidity": weather_data.get("humidity"),
            "pressure": weather_data.get("pressure"),
            "precip": weather_data.get("precip"),
            "vis": weather_data.get("vis"),
            "cloud": weather_data.get("cloud"),
            "dew": weather_data.get("dew"),
            "obs_time": weather_data.get("obs_time"),
        },
        "error": None
    }


if __name__ == "__main__":
    result = get_weather_by_city("北京")
    print(result)