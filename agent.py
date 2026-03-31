import json
from pathlib import Path
from typing import Any, Dict, List

from ollama_client import ollama_chat
from tools import read_file, fetch_url, list_files
from plugins.weather_plugin import get_weather_by_city





from memory.short_term import ShortTermMemory

from memory.long_term import LongTermMemory


# ========== 1. skills 扫描 ==========
PROJECT_ROOT = Path(__file__).resolve().parent
SKILLS_DIR = PROJECT_ROOT / "skills"

# 全局缓存：当前扫描到的 skill 信息
SKILL_INDEX: Dict[str, Dict[str, str]] = {}


def scan_skills() -> Dict[str, Dict[str, str]]:
    """
    扫描项目根目录下的 skills 文件夹。
    规则：
    - 每个一级子目录视为一个 skill
    - 如果存在 SKILL.md，则认为该 skill 有效
    """
    skill_index: Dict[str, Dict[str, str]] = {}

    if not SKILLS_DIR.exists() or not SKILLS_DIR.is_dir():
        return skill_index

    for item in SKILLS_DIR.iterdir():
        if not item.is_dir():
            continue

        skill_md = item / "SKILL.md"
        if skill_md.exists() and skill_md.is_file():
            skill_name = item.name
            skill_index[skill_name] = {
                "name": skill_name,
                "skill_file": f"{skill_name}/SKILL.md",
            }

    return dict(sorted(skill_index.items(), key=lambda x: x[0]))


def refresh_skills() -> Dict[str, Dict[str, str]]:
    """
    刷新全局 SKILL_INDEX。
    """
    global SKILL_INDEX
    SKILL_INDEX = scan_skills()
    return SKILL_INDEX


def build_system_prompt() -> str:
    """
    根据当前扫描到的 skill 列表动态生成 system prompt。
    """
    if SKILL_INDEX:
        skill_lines = "\n".join(
            [f"- {name}: {info['skill_file']}" for name, info in SKILL_INDEX.items()]
        )
    else:
        skill_lines = "当前未扫描到任何可用 skill。"

    return f"""
你是一个会使用工具的助手。

当前扫描到的 skills：
{skill_lines}

规则：
1. 当用户的问题需要读取本地 skill 定义文件时，优先使用 read_file。
2. 当用户的问题需要访问网页或 API 时，使用 fetch_url。
3. 如果你怀疑某个技能存在，但不确定路径，可以先用 list_files 查看 skills 目录。
4. 不要编造文件内容或网页内容。
5. 如果工具返回了结果，请基于工具结果回答。
6. 如果用户只是普通聊天，不需要调用工具，直接回答。
7. 优先使用简洁、直接的中文回答。
8. 当你不知道 skills 目录中有哪些文件时，先调用 list_files。
9. 优先根据用户需求选择合适的 tool / plugin。
10. 当你不确定有哪些能力、某个功能该怎么用、某个业务流程该怎么走时，优先查看 skills。
11. 不要凭空编造 skill 内容；需要时先调用 list_files / read_file。
12. 能通过工具、插件或 skill 获取信息时，不要只靠猜测回答。
13. 在得到工具结果后，再组织成自然语言回复用户。
""".strip()


# ========== 2. 工具注册 ==========
TOOL_REGISTRY = {
    "read_file": read_file,
    "fetch_url": fetch_url,
    "list_files": list_files,
}
#==========3.插件注册区域=================
PLUGIN_REGISTRY = {
    "get_weather_by_city": get_weather_by_city,
}


TOOLS_SCHEMA = [
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "读取 skills 目录中的文本文件内容。适合查看 .txt、.md、.py、.json 等文本文件。",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "要读取的相对路径，例如 demo.txt 或 get_weather/SKILL.md"
                    },
                    "max_chars": {
                        "type": "integer",
                        "description": "最多读取多少字符，默认 5000"
                    }
                },
                "required": ["file_path"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "fetch_url",
            "description": "访问一个 URL 并返回网页或 API 的文本内容。",
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {
                        "type": "string",
                        "description": "要访问的完整 URL，例如 https://wttr.in/Beijing?format=j1"
                    },
                    "max_chars": {
                        "type": "integer",
                        "description": "最多返回多少字符，默认 4000"
                    }
                },
                "required": ["url"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "list_files",
            "description": "列出 skills 目录中的文件和目录。",
            "parameters": {
                "type": "object",
                "properties": {
                    "dir_path": {
                        "type": "string",
                        "description": "相对于 skills 根目录的目录路径，默认 '.'"
                    },
                    "recursive": {
                        "type": "boolean",
                        "description": "是否递归列出，默认 true"
                    }
                },
                "required": []
            }
        }
    }
]



PLUGIN_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "get_weather_by_city",
            "description": "根据城市名称查询实时天气。内部会自动先查询城市ID，再查询天气。",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {
                        "type": "string",
                        "description": "城市名称，例如 北京、上海、Singapore"
                    }
                },
                "required": ["city"]
            }
        }
    }
]



#==========全局参数================
ALL_SCHEMAS = TOOLS_SCHEMA + PLUGIN_SCHEMAS

#=============短期记忆实例==============
SHORT_MEMORY = ShortTermMemory(max_messages=12)


#=============长期记忆实例==============
LONG_MEMORY = LongTermMemory(base_dir="./memory_store")


def execute_callable(name, args):
    """
    统一执行 tool / plugin
    优先查 plugin，其次查 tool
    """

    fn = None

    # 1️⃣ 先查 plugin
    if name in PLUGIN_REGISTRY:
        fn = PLUGIN_REGISTRY[name]

    # 2️⃣ 再查 tool
    elif name in TOOL_REGISTRY:
        fn = TOOL_REGISTRY[name]

    else:
        return f"未找到可执行项: {name}"

    try:
        # 兼容 langchain @tool（你现在可以不用了，但保留也没问题）
        if hasattr(fn, "invoke"):
            result=fn.invoke(args)
        else:
            result = fn(**args)

        if not isinstance(result, str):
            result = json.dumps(result, ensure_ascii=False)

        return result

    except Exception as e:
        return f"执行错误: {name} -> {str(e)}"


def extract_tool_calls(response_json: Dict[str, Any]) -> List[Dict[str, Any]]:
    message = response_json.get("message", {})
    tool_calls = message.get("tool_calls", [])
    if not isinstance(tool_calls, list):
        return []
    return tool_calls

def format_long_term_memories(memories: List[Dict[str, Any]]) -> str:
    if not memories:
        return ""

    lines = ["以下是检索到的长期记忆："]
    for i, item in enumerate(memories, 1):
        chunk_text = item.get("chunk_text", "") or item.get("content", "")
        method = item.get("method", "")
        score = item.get("score", 0.0)
        lines.append(f"{i}. [{method} score={score:.4f}] {chunk_text}")

    return "\n".join(lines)

'''
def run_agent(
    user_input: str,
    session_id: str = "default",
    #history: Optional[List[Dict[str, str]]] = None,
    max_steps: int = 5,
    auto_refresh_skills: bool = False
) -> str:
    """
    Agent 主循环。
    auto_refresh_skills=True 时，每次请求前都会重新扫描 skills 目录，
    这样新加 skill 不用重启服务也能生效。
    """


    if auto_refresh_skills:
        refresh_skills()

    messages: List[Dict[str, Any]] = [
        {"role": "system", "content": build_system_prompt()}
    ]


    recent_history = SHORT_MEMORY.get_messages(session_id)

    for msg in recent_history:
        role = msg.get("role")
        content = msg.get("content", "")
        if role in ("user", "assistant"):
            messages.append({"role": role, "content": content})

    messages.append({"role": "user", "content": user_input})



    for step in range(max_steps):
        #response_json = ollama_chat(messages=messages, tools=TOOLS_SCHEMA)
        response_json = ollama_chat(messages=messages, tools=ALL_SCHEMAS)

        print("\n================ LLM 原始返回 ================")
        print(json.dumps(response_json, ensure_ascii=False, indent=2))
        print("=============================================\n")

        message = response_json.get("message", {})
        assistant_content = message.get("content", "") or ""
        tool_calls = extract_tool_calls(response_json)

        print("assistant_content =", assistant_content)
        print("tool_calls =", json.dumps(tool_calls, ensure_ascii=False, indent=2))

        # if not tool_calls:
        #     return assistant_content.strip() or "模型没有返回内容。"

        if not tool_calls:
            final_answer = assistant_content.strip() or "模型没有返回内容。"

            # 只在最终回答时写入短期记忆
            SHORT_MEMORY.add_message(session_id, "user", user_input)
            SHORT_MEMORY.add_message(session_id, "assistant", final_answer)

            return final_answer

        assistant_msg: Dict[str, Any] = {
            "role": "assistant",
            "content": assistant_content
        }

        if tool_calls:
            assistant_msg["tool_calls"] = tool_calls

        messages.append(assistant_msg)

        for tc in tool_calls:
            function_info = tc.get("function", {})
            tool_name = function_info.get("name", "")
            raw_arguments = function_info.get("arguments", {})

            if isinstance(raw_arguments, str):
                try:
                    arguments = json.loads(raw_arguments)
                except json.JSONDecodeError:
                    arguments = {}
            elif isinstance(raw_arguments, dict):
                arguments = raw_arguments
            else:
                arguments = {}

            tool_result = execute_callable(tool_name, arguments)



            tool_msg = {
                "role": "tool",
                "name": tool_name,
                "content": tool_result
            }
            messages.append(tool_msg)

    final_answer = "工具调用轮数超过上限，任务已停止。"
    SHORT_MEMORY.add_message(session_id, "user", user_input)
    SHORT_MEMORY.add_message(session_id, "assistant", final_answer)
    return final_answer
    #return "工具调用轮数超过上限，任务已停止。"addMessage
'''


def run_agent(
    user_input: str,
    session_id: str = "default",
    max_steps: int = 5,
    auto_refresh_skills: bool = False
) -> str:
    """
    Agent 主循环。
    auto_refresh_skills=True 时，每次请求前都会重新扫描 skills 目录，
    这样新加 skill 不用重启服务也能生效。
    """

    if auto_refresh_skills:
        refresh_skills()

    messages: List[Dict[str, Any]] = [
        {"role": "system", "content": build_system_prompt()}
    ]

    # ===== 1. 先检索长期记忆 =====
    long_memories = LONG_MEMORY.search_memories_hybrid(
        user_id=session_id,
        query=user_input,
        top_k=5
    )
    long_memory_text = format_long_term_memories(long_memories)

    if long_memory_text:
        messages.append({
            "role": "system",
            "content": (
                "下面是和当前问题相关的历史长期记忆，请优先参考，但不要编造：\n"
                + long_memory_text
            )
        })

    # ===== 2. 再拼短期记忆 =====
    recent_history = SHORT_MEMORY.get_messages(session_id)

    for msg in recent_history:
        role = msg.get("role")
        content = msg.get("content", "")
        if role in ("user", "assistant"):
            messages.append({"role": role, "content": content})

    # ===== 3. 当前用户输入 =====
    messages.append({"role": "user", "content": user_input})

    for step in range(max_steps):
        response_json = ollama_chat(messages=messages, tools=ALL_SCHEMAS)

        print("\n================ LLM 原始返回 ================")
        print(json.dumps(response_json, ensure_ascii=False, indent=2))
        print("=============================================\n")

        message = response_json.get("message", {})
        assistant_content = message.get("content", "") or ""
        tool_calls = extract_tool_calls(response_json)

        print("assistant_content =", assistant_content)
        print("tool_calls =", json.dumps(tool_calls, ensure_ascii=False, indent=2))

        if not tool_calls:
            final_answer = assistant_content.strip() or "模型没有返回内容。"

            # ===== 4. 写入短期记忆 =====
            SHORT_MEMORY.add_message(session_id, "user", user_input)
            SHORT_MEMORY.add_message(session_id, "assistant", final_answer)

            # ===== 5. 写入长期记忆 =====
            LONG_MEMORY.add_memory(
                user_id=session_id,
                memory_type="chat",
                content=f"用户：{user_input}\n助手：{final_answer}",
                tags=["chat"]
            )

            return final_answer

        assistant_msg: Dict[str, Any] = {
            "role": "assistant",
            "content": assistant_content
        }

        if tool_calls:
            assistant_msg["tool_calls"] = tool_calls

        messages.append(assistant_msg)

        for tc in tool_calls:#如果模型没有要求调用工具了 就是这轮结束了  得到最终的答案了

            function_info = tc.get("function", {})
            tool_name = function_info.get("name", "")
            raw_arguments = function_info.get("arguments", {})

            if isinstance(raw_arguments, str):
                try:
                    arguments = json.loads(raw_arguments)
                except json.JSONDecodeError:
                    arguments = {}
            elif isinstance(raw_arguments, dict):
                arguments = raw_arguments
            else:
                arguments = {}

            tool_result = execute_callable(tool_name, arguments)

            tool_msg = {
                "role": "tool",
                "name": tool_name,
                "content": tool_result
            }
            messages.append(tool_msg)

    final_answer = "工具调用轮数超过上限，任务已停止。"

    SHORT_MEMORY.add_message(session_id, "user", user_input)
    SHORT_MEMORY.add_message(session_id, "assistant", final_answer)

    LONG_MEMORY.add_memory(
        user_id=session_id,
        memory_type="chat",
        content=f"用户：{user_input}\n助手：{final_answer}",
        tags=["chat", "failed"]
    )

    return final_answer


# 程序启动时先扫一次
refresh_skills()