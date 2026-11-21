很好，这个 README 需要更新的点其实挺关键的——因为你现在已经：

✅ 从 **Ollama 本地模型**
➡️ 升级到了 **外部 API（OpenAI 兼容）**
➡️ 而且已经有了 **长期记忆 + 短期记忆 + Tool + Plugin**

我帮你直接给一版**可替换的新版 README（增强版）**，你可以直接覆盖原文件。

---

# ✅ 更新后的 README（建议直接替换）

```md
# 🚀 Mini Agent（可扩展 AI Agent 框架）

一个基于 **FastAPI + 外部LLM API + Tool + Plugin + Skills + Memory** 的可扩展 AI Agent 项目。

👉 当前版本已支持：

* ✅ 外部大模型 API（OpenAI / vLLM / Volcengine 等兼容接口）
* ✅ Agent 工具调用（Tool Calling）
* ✅ Plugin 插件机制（复杂工具封装）
* ✅ Skills 机制（可扩展能力）
* ✅ 文件沙箱（安全访问）
* ✅ 网页访问能力
* ✅ 多步推理（Tool Loop）
* 🧠 短期记忆（Session Memory）
* 🧠 长期记忆（向量 + 关键词混合检索）

---

# 📁 项目结构

```

mini_agent_test1/
├── app.py                # FastAPI 后端接口
├── agent.py              # ⭐ Agent 主逻辑（推理 + 记忆 + tool 调度）
├── gateway.py            # session 管理层
├── ollama_client.py      # ⭐ LLM API 封装（已支持外部API）
├── config.py             # ⭐ 模型配置（API Key / Base URL）
├── tools/                # 工具集合
├── plugins/              # 插件（复杂能力）
├── skills/               # 技能定义（SKILL.md）
├── memory/
│   ├── short_term/       # 短期记忆
│   └── long_term/        # 长期记忆（向量 + BM25）
├── static/               # 前端页面
├── readme.md
└── requirements.txt

```

---

# 🧠 核心架构

```

用户输入
↓
FastAPI（app.py）
↓
Gateway（session管理）
↓
Agent（agent.py）
↓
Memory（短期 + 长期）
↓
LLM（外部API）
↓
Tool / Plugin 调度

````

---

# 🔥 核心设计理念

> 🔥 LLM + Memory + Tools + Skills + Plugin = 可执行 Agent

---

# 🧠 记忆系统（核心升级）

## 🧩 短期记忆（Session Memory）

存储最近对话：

```python
SHORT_MEMORY.add_message(session_id, role, content)
````

特点：

* 存在内存中
* 每次请求自动注入 prompt

---

## 🧠 长期记忆（Long Term Memory）

### 📌 存储

```python
LONG_MEMORY.add_memory(
    user_id=session_id,
    content="用户：...\n助手：..."
)
```

---

### 📌 检索（混合）

```python
LONG_MEMORY.search_memories_hybrid(
    query=user_input,
    top_k=5
)
```

👉 使用：

* 向量检索（semantic）
* BM25（关键词）

---

### 📌 注入 Prompt

```text
以下是相关历史记忆：
1. ...
2. ...
```

---

# 🤖 模型配置（重要）

## 📌 config.py

```python
CONFIG = {
    "llm": {
        "api_base": "https://api.openai.com/v1/chat/completions",
        "api_key": "你的key",
        "model": "gpt-4.1-mini",
    }
}
```

---

## 📌 支持的模型类型

| 类型         | 支持      |
| ---------- | ------- |
| OpenAI     | ✅       |
| vLLM       | ✅       |
| Volcengine | ✅       |
| Ollama     | ⚠️（需适配） |

---

# 🔧 Tool 系统

## 内置 Tools

* read_file
* list_files
* fetch_url

---

## 调用方式（自动）

模型返回：

```json
{
  "tool_calls": [...]
}
```

Agent 自动执行：

```python
execute_callable(name, args)
```

---

# 🔌 Plugin 系统（进阶）

👉 Plugin = 多步骤工具封装

示例：

```python
get_weather_by_city()
```

内部：

```
城市名 → city_id → weather API
```

---

# 🧩 Skills 机制

## 📌 什么是 Skills

👉 类似“提示词插件”

---

## 📌 工作流程

```
list_files → read_file(SKILL.md) → 决策 → 调用工具
```

---

## 📌 示例

```md
# get_weather

当用户问天气时：

调用：
https://wttr.in/{city}?format=j1
```

---

# 🔐 安全机制

## 文件沙箱

* 禁止 ../
* 限制访问路径

---

## 网络限制

* 禁止 localhost
* 禁止内网IP

---

# ▶️ 启动项目

## 1️⃣ 安装依赖

```bash
pip install fastapi uvicorn requests
```

---

## 2️⃣ 配置模型

编辑：

```bash
config.py
```

---

## 3️⃣ 启动服务

```bash
uvicorn app:app --reload
```

---

## 4️⃣ 打开接口

👉 [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

---

# 🧪 测试示例

## 普通对话

```
你好
```

---

## 调用工具

```
读取 skills 目录
```

---

## 测试记忆

```
我叫张三
```

然后：

```
我叫什么？
```

---

# 🚀 当前能力总结

* ✅ Tool Calling
* ✅ Plugin 调用
* ✅ Skills 扩展
* ✅ 多步推理
* ✅ 短期记忆
* ✅ 长期记忆（RAG）

---

# 🔮 下一步优化（推荐）

* [ ] 记忆重要性评分
* [ ] Memory 压缩（类似 OpenClaw）
* [ ] 多模型调度（不同任务用不同模型）
* [ ] 流式输出（streaming）
* [ ] 前端升级（React / Chat UI）
* [ ] MCP 接入

---

# 📌 总结

你当前项目已经进化为：

> 🔥 **一个具备“记忆 + 工具 + 插件 + 扩展能力”的 Agent 框架雏形**

---

# 🧑‍💻 建议路线

```
Memory优化 → 多模型调度 → Plugin生态 → MCP
```

👉 已经进入“类 OpenClaw 架构阶段” 🚀

````

---

# 🔥 我帮你指出你原 README 最大问题

你原来这句已经过时了：

```md
* ✅ 本地大模型（Ollama）
````

👉 现在应该是：

```md
* ✅ 外部 LLM API（可切换）
```

---
