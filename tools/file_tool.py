from __future__ import annotations

from pathlib import Path




from tools.sandbox import FileSandbox, SandboxPathError


# 这里把沙箱根目录固定到 backend/skills
# 如果你以后想改成 backend/workspace，也只改这里就行
PROJECT_ROOT = Path(__file__).resolve().parent.parent
SKILLS_ROOT = PROJECT_ROOT / "skills"
sandbox = FileSandbox(SKILLS_ROOT)


def _normalize_skill_rel_path(p: str) -> str:
    p = (p or "").strip().replace("\\", "/")
    if p in ("", ".", "./"):
        return "."
    if p == "skills":
        return "."
    if p.startswith("skills/"):
        p = p[len("skills/"):]
    return p.strip("/") or "."



def read_file(file_path: str, max_chars: int = 5000) -> str:




    """
    读取 skills 目录中的文本文件内容。

    参数说明：
    - file_path: 文件路径（相对于 skills 根目录）
        - 例如："demo.txt" 或 "get_weather/SKILL.md"
        - 不要加 "skills/" 前缀（例如不要写 skills/demo.txt）
    - max_chars: 最大返回字符数（默认 5000，超过会截断）

    返回：
    - 文件的文本内容（如果过长会被截断）

    使用建议：
    - 当你已经知道具体文件路径时，使用该工具读取文件内容
    - 如果不确定文件名，可以先用 list_files 或 search_files 查找

    示例：
    - read_file("demo.txt")
    - read_file("get_weather/SKILL.md")
    """

    try:
        if not SKILLS_ROOT.exists():
            return f"Error: skills 目录不存在: {SKILLS_ROOT}"

        file_path = _normalize_skill_rel_path(file_path)
        if file_path == ".":
            return "Error: 请输入具体文件路径，而不是目录。"

        safe_path = sandbox.ensure_file(file_path)
        content = safe_path.read_text(encoding="utf-8", errors="ignore")

        if max_chars <= 0:
            max_chars = 5000

        if len(content) > max_chars:
            content = content[:max_chars] + "\n\n[内容已截断]"
        return content

    except SandboxPathError as e:
        return f"Error: {str(e)}"
    except FileNotFoundError as e:
        return f"Error: {str(e)}"
    except IsADirectoryError as e:
        return f"Error: {str(e)}"
    except Exception as e:
        return f"Error reading file: {type(e).__name__}: {str(e)}"


def list_files(dir_path: str = ".", recursive: bool = True) -> str:
    """
    列出 skills 目录中的文件和子目录。

    参数说明：
    - dir_path: 要查看的目录路径（相对于 skills 根目录）
        - "." 或空字符串 表示 skills 根目录
        - "get_weather" 表示 skills/get_weather 子目录
        - 不要加 "skills/" 前缀（例如不要写 skills/get_weather）
    - recursive: 是否递归列出子目录（默认 True）

    返回：
    - 每一行表示一个文件或目录：
        - [FILE] 文件路径
        - [DIR]  目录路径

    使用建议：
    - 当你不知道有哪些文件时，先使用该工具查看目录结构
    - 然后再使用 read_file 或 search_files 进一步操作

    示例：
    - list_files()
    - list_files("get_weather")
    """
    try:
        if not SKILLS_ROOT.exists():
            return f"Error: skills 目录不存在: {SKILLS_ROOT}"

        dir_path = _normalize_skill_rel_path(dir_path)

        items = sandbox.list_files(user_dir=dir_path, recursive=recursive, include_hidden=False)

        if not items:
            return "该目录下没有文件。"

        base_dir = sandbox.ensure_dir(dir_path)

        if recursive:
            paths = base_dir.rglob("*")
        else:
            paths = base_dir.iterdir()

        results = []
        for path in paths:
            rel = sandbox.to_relative_str(path)
            if any(part.startswith(".") for part in Path(rel).parts):
                continue
            if path.is_dir():
                results.append(f"[DIR]  {rel}")
            else:
                results.append(f"[FILE] {rel}")

        if not results:
            return "该目录为空。"

        return "\n".join(sorted(results))

    except SandboxPathError as e:
        return f"Error: {str(e)}"
    except FileNotFoundError as e:
        return f"Error: {str(e)}"
    except NotADirectoryError as e:
        return f"Error: {str(e)}"
    except Exception as e:
        return f"Error listing files: {type(e).__name__}: {str(e)}"


def search_files(keyword: str, dir_path: str = ".", max_results: int = 20) -> str:


    """
    在 skills 目录中搜索包含指定关键词的文本内容。

    参数说明：
    - keyword: 要搜索的关键词（不区分大小写）
    - dir_path: 搜索的目录路径（相对于 skills 根目录）
        - "." 或空字符串 表示在整个 skills 根目录搜索
        - "get_weather" 表示只在 skills/get_weather 子目录中搜索
        - 不要加 "skills/" 前缀（例如不要写 skills/get_weather）
    - max_results: 最大返回匹配结果数量（范围 1~100）

    返回：
    - 每一行表示一个匹配结果，格式：
      文件路径:行号: 匹配内容片段

    示例：
    - search_files("天气")
    - search_files("temperature", dir_path="get_weather")

    """



    try:
        if not SKILLS_ROOT.exists():
            return f"Error: skills 目录不存在: {SKILLS_ROOT}"

        keyword = keyword.strip()
        if not keyword:
            return "Error: keyword 不能为空。"

        dir_path = _normalize_skill_rel_path(dir_path)

        base_dir = sandbox.ensure_dir(dir_path)

        results = []
        max_results = max(1, min(max_results, 100))

        for file_path in base_dir.rglob("*"):
            if not file_path.is_file():
                continue

            try:
                text = file_path.read_text(encoding="utf-8", errors="ignore")
            except Exception:
                continue

            lines = text.splitlines()
            for idx, line in enumerate(lines, start=1):
                if keyword.lower() in line.lower():
                    rel_path = sandbox.to_relative_str(file_path)
                    snippet = line.strip()
                    results.append(f"{rel_path}:{idx}: {snippet}")

                    if len(results) >= max_results:
                        return "\n".join(results)

        if not results:
            return f"未找到包含关键词 `{keyword}` 的内容。"

        return "\n".join(results)

    except SandboxPathError as e:
        return f"Error: {str(e)}"
    except FileNotFoundError as e:
        return f"Error: {str(e)}"
    except NotADirectoryError as e:
        return f"Error: {str(e)}"
    except Exception as e:
        return f"Error searching files: {type(e).__name__}: {str(e)}"


core_file_tools = [read_file, list_files, search_files]