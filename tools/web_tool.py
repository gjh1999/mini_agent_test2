from __future__ import annotations

import ipaddress
import socket
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup



def _is_blocked_hostname(hostname: str) -> bool:
    """
    拦截本地、回环、内网、链路本地、多播、保留地址等。
    防止 Agent 访问 localhost / 127.0.0.1 / 192.168.x.x 等目标。
    """
    hostname = hostname.strip().lower()

    if hostname in {"localhost", "0.0.0.0"}:
        return True

    try:
        infos = socket.getaddrinfo(hostname, None)
    except Exception:
        # DNS 解析失败时，保守处理：拦截
        return True

    for info in infos:
        ip_str = info[4][0]
        try:
            ip = ipaddress.ip_address(ip_str)
        except ValueError:
            return True

        if (
            ip.is_private
            or ip.is_loopback
            or ip.is_link_local
            or ip.is_multicast
            or ip.is_reserved
            or ip.is_unspecified
        ):
            return True

    return False


def _extract_main_text(html: str, max_chars: int = 4000) -> str:
    """
    将 HTML 粗略提取为标题 + 正文纯文本。
    """
    soup = BeautifulSoup(html, "html.parser")

    for tag in soup(["script", "style", "noscript", "iframe", "svg"]):
        tag.decompose()

    title = "无标题"
    if soup.title and soup.title.string:
        title = soup.title.string.strip()

    text = soup.get_text(separator="\n", strip=True)
    text = "\n".join(line for line in text.splitlines() if line.strip())

    result = f"标题: {title}\n\n正文:\n{text}"

    if len(result) > max_chars:
        result = result[:max_chars] + "\n\n[内容已截断]"

    return result



def fetch_url(url: str, max_chars: int = 4000) -> str:
    """
    访问网页 URL 并返回标题和正文文本。
    仅允许 http/https。
    禁止访问 localhost、127.0.0.1、内网地址等。
    """
    try:
        parsed = urlparse(url)

        if parsed.scheme not in {"http", "https"}:
            return "Error: 只允许 http 或 https 协议。"

        if not parsed.hostname:
            return "Error: 无效 URL，缺少主机名。"

        if _is_blocked_hostname(parsed.hostname):
            return "Error: 禁止访问本地、回环或内网地址。"

        headers = {
            "User-Agent": "MiniAgent/1.0 (+safe-web-fetch)"
        }

        resp = requests.get(
            url,
            headers=headers,
            timeout=12,
            allow_redirects=True,
        )
        resp.raise_for_status()

        final_parsed = urlparse(resp.url)
        if not final_parsed.hostname:
            return "Error fetching URL: 重定向后的 URL 无效。"

        if _is_blocked_hostname(final_parsed.hostname):
            return "Error: 重定向目标为本地、回环或内网地址，已拦截。"

        content_type = resp.headers.get("Content-Type", "").lower()

        if "text/html" in content_type:
            return _extract_main_text(resp.text, max_chars=max_chars)

        text = resp.text
        if len(text) > max_chars:
            text = text[:max_chars] + "\n\n[内容已截断]"

        return text

    except requests.exceptions.Timeout:
        return "Error fetching URL: 请求超时。"
    except requests.exceptions.HTTPError as e:
        return f"Error fetching URL: HTTP 错误: {str(e)}"
    except requests.exceptions.RequestException as e:
        return f"Error fetching URL: 网络请求失败: {str(e)}"
    except Exception as e:
        return f"Error fetching URL: {type(e).__name__}: {str(e)}"


core_web_tools = [fetch_url]


