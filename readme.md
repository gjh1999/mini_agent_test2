# 🚀 Mini Agent（本地可扩展 AI Agent 框架）

一个基于 **FastAPI + Ollama + Tool + Sandbox + Skills + Memory** 的本地 AI Agent 项目。

👉 当前版本已经支持：

* ✅ 本地大模型（Ollama）
* ✅ Agent 工具调用（Tool Calling）
* ✅ 文件沙箱（安全访问）
* ✅ Skills 机制（可扩展能力）
* ✅ 网页访问能力（安全版）
* ✅ 多步推理（Tool Loop）
* 🧠 短期记忆（对话上下文）

---

# 📁 项目结构

```
mini_agent_test1/
├── app.py                # FastAPI 后端接口
├── agent.py              # Agent 主逻辑（多步推理 + tool 调度）
├── ollama_client.py      # Ollama 请求封装
├── tools/
│   ├── sandbox.py        # 文件访问沙箱（安全核心）
│   ├── file_tool.py      # 文件工具（read / list / search）
│   ├── web_tool.py       # 网页工具（fetch_url）
│   └── __init__.py       # tool 聚合
├── skills/               # ⭐ 技能目录（可扩展能力）
│   ├── demo.txt
│   └── get_weather/
│       └── SKILL.md
├── static/               # 前端资源
├── readme.md
└── requirements.txt
```

---

# 🧠 核心架构

```
用户输入
  ↓
Frontend（维护 history）
  ↓
FastAPI（app.py）
  ↓
Agent（agent.py）
  ↓
LLM（带上下文）
  ↓
Tool 调度
```

👉 本质：

> 🔥 LLM + Tools + Skills + Memory + Sandbox = 可执行 Agent

---

# 🧠 短期记忆机制（新增）

## 📌 原理

短期记忆 = 对话历史（history）

每次请求都会把历史一起传给模型：

```json
[
  {"role": "user", "content": "我叫张三"},
  {"role": "assistant", "content": "好的"},
  {"role": "user", "content": "我叫什么？"}
]
```

---

## 📌 前端实现（关键）

```js
let history = []

async function sendMessage() {
    const message = input.value

    history.push({ role: "user", content: message })

    const res = await fetch("/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
            message,
            history
        })
    })

    const data = await res.json()

    history.push({ role: "assistant", content: data.answer })
}
```

---

## 📌 测试方法

输入：

```
我叫张三
```

再输入：

```
我叫什么？
```

👉 正确结果：

```
你叫张三
```

---

## ⚠️ 常见问题

| 问题   | 原因                |
| ---- | ----------------- |
| 没有记忆 | 前端没有传 history     |
| 记忆错乱 | 没有保存 assistant 回复 |
| 每次重置 | history 写在函数内部    |

---

# 🧰 环境准备

## 1️⃣ Python（推荐 3.9+）

```bash
python --version
```

---

## 2️⃣ 安装依赖

```bash
pip install fastapi uvicorn requests beautifulsoup4
```

（可选）

```bash
pip install lxml
```

---

## 3️⃣ 安装 Ollama

👉 [https://ollama.com](https://ollama.com)

验证：

```bash
ollama --version
```

---

# 🤖 模型准备

```bash
ollama pull qwen2.5:7b
```

---

# ▶️ 启动项目

## 1️⃣ 启动 Ollama

```bash
ollama serve
```

---

## 2️⃣ 启动后端

```bash
uvicorn app:app --reload
```

---

## 3️⃣ 打开接口文档

👉 [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

---

## 4️⃣ 测试接口

```json
{
  "message": "读取 demo.txt"
}
```

---

# 🧩 Skills 机制（重点）

## 📌 什么是 Skills？

👉 Skills = 可扩展能力（类似插件）

---

## 📌 使用流程

```
1. list_files → 查看有哪些 skill
2. read_file → 读取 SKILL.md
3. 执行对应工具
```

---

## 📌 示例 SKILL.md

```md
# get_weather

当用户询问天气时：

调用：
https://wttr.in/{city}?format=j1
```

---

# 🔧 内置 Tools

## 📂 文件工具

* list_files
* read_file
* search_files

---

## 🌐 网页工具

* fetch_url

---

# 🔐 安全机制

## 文件安全

* 禁止 ../
* 禁止绝对路径

---

## 网络安全

* 禁止 localhost
* 禁止内网 IP

---

# 🧪 测试示例

## 查看技能

```
列出所有 skills
```

---

## 网页访问

```
访问 https://example.com
```

---

# 🚀 当前能力

* ✅ Tool 调用
* ✅ 多步推理
* ✅ Skills 扩展
* ✅ 短期记忆
* ✅ 安全沙箱

---

# 🔮 下一步升级（强烈推荐）

* [ ] 长期记忆（向量数据库）
* [ ] Memory 压缩（像 OpenClaw）
* [ ] Plugin 系统
* [ ] 流式输出
* [ ] React 前端
* [ ] MCP 支持

---

# 📌 总结

你现在这个项目已经从 demo 升级为：

> 🔥 **具备“记忆 + 工具 + 扩展能力”的 Agent 内核**

---

# 🧑‍💻 作者建议

下一步路线：

```
短期记忆 → 长期记忆 → Plugin → MCP
```

👉 你已经在 OpenClaw 的演进路径上了 🚀
