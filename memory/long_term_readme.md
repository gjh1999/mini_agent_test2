这段 `long_term.py` 是你项目里的**长期记忆模块**。
它不是简单存几条聊天记录，而是做了一个小型的“记忆数据库系统”：

* 原文保存成 Markdown 文件
* 元数据和分块存进 SQLite
* 支持关键词检索
* 支持向量检索
* 支持混合检索 

我按模块给你拆。

---

# 1. 这份代码整体在做什么

它的核心目标是：

> **把用户的长期记忆持久化下来，并且以后能按内容找回来。**

所以它主要分成 5 层：

1. 基础工具函数
2. 一个占位 embedding 模型 `SimpleEmbedder`
3. `LongTermMemory` 类初始化
4. 写入记忆
5. 检索记忆（关键词 / 向量 / 混合） 

---

# 2. 前面的几个辅助函数

## `_now_ts()`

```python
def _now_ts() -> int:
    return int(time.time())
```

作用很简单：

* 返回当前 Unix 时间戳
* 用来记录记忆创建时间、生成文件名等 

---

## `_safe_filename(text)`

这个函数是为了把一段文本变成“适合当文件名的字符串”。 

它做了两件事：

* 把不适合文件名的字符替换成 `_`
* 最长只保留 80 个字符

所以以后 Markdown 文件名不会太乱，也避免非法字符问题。

---

## `_chunk_text(text, max_len=300, overlap=50)`

这个函数很关键。
它把一段长文本切成多个块。 

### 规则是：

* 每块最大 300 字
* 相邻块有 50 字重叠

例如一段很长的聊天内容，不会整段直接存成一个 embedding，而会分成多个 chunk。

### 为什么要分块？

因为后面检索时，按“块”查比按整篇查更细粒度，效果更好。
这就是 RAG / 记忆系统里常见的 chunking 思路。

---

## `_cosine_similarity(v1, v2)`

这个函数用来计算两个向量的余弦相似度。 

作用：

* query 先变成向量
* 历史 chunk 也有向量
* 用余弦相似度算“谁更像”

这是向量检索的核心。

---

# 3. `SimpleEmbedder`

这是一个**占位 embedding 模型**。 

代码注释已经写得很明确：

> 不依赖第三方模型，先让系统跑起来，后面再替换成真正 embedding API 或本地模型

---

## 它怎么工作的？

### 初始化

```python
def __init__(self, dim: int = 128):
    self.dim = dim
```

默认向量维度是 128。 

### `embed(text)`

它会：

1. 把文本切成 token
2. 对每个 token 做 md5 哈希
3. 把 token 映射到 128 维向量中的某个位置
4. 做加减累积
5. 最后归一化 

这本质上是一个非常简化的“哈希向量化”方案。

---

## 优点

* 无依赖
* 很轻
* 本地即可运行
* 能先把长期记忆流程打通 

## 缺点

* 语义能力很弱
* 不是真正的 embedding
* 检索效果会比较粗糙 

所以它更适合你现在这个阶段：
**先验证系统结构，而不是追求检索质量极致。**

---

# 4. `LongTermMemory` 类初始化

## `__init__`

这里做了几件关键事：

* 设置基础目录 `base_dir`
* 设置数据库路径 `memory.db`
* 设置 Markdown 存储目录 `markdown/`
* 创建目录
* 绑定 embedding 函数
* 建立 SQLite 连接
* 调 `_init_db()` 初始化表结构 

---

## 数据存储结构

### 硬盘目录

```text
memory_store/
 ├── memory.db
 └── markdown/
      └── <user_id>/
          └── xxx.md
```

### 内存对象

* `self.embed_func`
* `self.conn`

这说明你的长期记忆是“文件 + 数据库”双存储结构。 

这个设计挺合理：

* Markdown 方便人类查看
* SQLite 方便程序检索

---

# 5. `_init_db()`：数据库初始化

这里创建了 3 个东西。 

---

## 表1：`memories`

存“整条记忆”的元数据：

* `id`
* `user_id`
* `type`
* `content`
* `tags_json`
* `md_path`
* `created_at`

可以理解成：

> 一条完整记忆的主表

---

## 表2：`memory_chunks`

存“记忆分块”：

* 属于哪条 memory
* 是第几块
* 块文本是什么
* embedding 是什么
* 创建时间 

这个表是后面检索的核心。

---

## 表3：`memory_chunks_fts`

这是 SQLite 的 FTS5 虚拟表，用来做全文检索。 

你这里把它和 `memory_chunks` 关联起来了：

* `content='memory_chunks'`
* `content_rowid='id'`

意思是：
FTS 表本质上是为 `memory_chunks` 提供全文搜索索引。

---

# 6. `_write_markdown()`

这个函数负责把记忆写成 Markdown 文件。 

写出的内容大概长这样：

```md
# Memory

- user_id: xxx
- type: chat
- tags: ...
- created_at: ...

## Content

用户：...
助手：...
```

### 作用

* 给人看
* 做备份
* 以后排查问题很方便

这个设计挺好，因为很多记忆系统只存数据库，不方便人工检查。

---

# 7. `add_memory()`：写入长期记忆

这是最核心的写入函数。 

它的流程是：

---

## 第一步：清理输入

* `tags` 默认空列表
* `content` 去空白
* 如果内容为空，直接报错

```python
if not content:
    raise ValueError("content 不能为空")
```

---

## 第二步：先写 Markdown

```python
md_path = self._write_markdown(...)
```

说明你选择的是：

> 先落文件，再入库

---

## 第三步：插入 `memories` 主表

把完整记忆作为一条记录写进去。 

得到 `memory_id`。

---

## 第四步：分块

```python
chunks = _chunk_text(content, max_len=300, overlap=50)
```

把整条记忆拆成多个 chunk。 

---

## 第五步：每个 chunk 计算 embedding

```python
emb = self.embed_func(chunk)
```

然后转成 JSON 字符串存起来。 

---

## 第六步：写入 `memory_chunks`

每个块都单独入库。 

---

## 第七步：写入 FTS 表

```python
INSERT INTO memory_chunks_fts(...)
```

这样 chunk 文本就可以被关键词搜索。 

---

## 第八步：提交事务

```python
self.conn.commit()
```

最后返回 `memory_id`。

---

# 8. `get_memories(user_id)`

这个函数是最直接的读取方式：

* 按 `user_id` 查所有记忆
* 按 id 倒序返回
* 把 `tags_json` 解析成 Python 列表 

它不做检索，只是把某个用户全部长期记忆列出来。

---

# 9. `search_memories_keyword()`

这是**关键词检索**。 

---

## 查询逻辑

它查的是：

* `memory_chunks_fts`
* 关联 `memory_chunks`
* 再关联 `memories`

然后用：

```sql
bm25(memory_chunks_fts) AS score
```

来算全文检索得分。 

---

## 特点

### 优点

* 精确匹配关键词强
* 查人名、项目名、专有词比较稳

### 缺点

* 不懂语义近义
* 换个说法可能查不到

---

## 返回结果里包含

* `chunk_text`
* `content`
* `tags`
* `md_path`
* `created_at`
* `score`
* `method = "keyword"` 

这个结构设计得比较统一，后面合并检索结果很方便。

---

# 10. `search_memories_vector()`

这是**向量检索**。 

---

## 流程

### 第一步：把 query 向量化

```python
q_emb = self.embed_func(query)
```

### 第二步：把该用户所有 chunk 取出来

注意这里不是数据库原生向量检索，而是：

> **全量读出后，在 Python 里逐条算相似度** 

### 第三步：计算余弦相似度

```python
sim = _cosine_similarity(q_emb, emb)
```

### 第四步：按分数降序排序，取 top_k

---

## 特点

### 优点

* 能做模糊语义匹配
* 不完全依赖关键词

### 缺点

* 现在的 embedding 很弱
* 全量扫描效率一般，数据多了会慢 

也就是说，这个版本更偏“能跑通逻辑”，还不是高性能方案。

---

# 11. `search_memories_hybrid()`

这是**混合检索**，也是你这个类里最像正式 RAG 的部分。 

---

## 流程

### 先做两路检索

```python
vec_res = self.search_memories_vector(...)
kw_res = self.search_memories_keyword(...)
```

默认都先取 `top_k * 3`，给后面融合留余量。 

---

## 处理关键词分数

因为 SQLite FTS 的 `bm25` 分数是：

> 越小越好

而向量相似度是：

> 越大越好

所以你这里做了归一化转换：

```python
kw_score = 1.0 - (abs(item["score"]) / max_kw ...)
```

把 keyword score 也转成“越大越好”的形式。 

这个思路是对的。

---

## 合并结果

你用 `chunk_id` 作为 key，把两路结果合到一个字典里。 

每条结果最终都有：

* `vector_score`
* `keyword_score`

---

## 最终得分

```python
final_score = (
    vector_weight * vector_score
    + keyword_weight * keyword_score
)
```

默认权重是：

* 向量 0.7
* 关键词 0.3 

这说明你当前更相信语义匹配，而不是关键词匹配。

---

## 最后输出

* 按最终分数排序
* 取前 `top_k`
* `method` 标成 `"hybrid"` 

---

# 12. 这份代码的优点

这份代码整体思路其实挺完整，优点不少。

## 1）真正做到了“持久化”

不是只存在内存里，而是：

* Markdown 落盘
* SQLite 持久化 

## 2）同时支持三种读取方式

* 全量读
* 关键词检索
* 向量检索
* 混合检索 

## 3）结构清晰

主表和 chunk 表分开，很利于以后扩展。 

## 4）设计上可替换

`embed_func` 是可注入的，说明以后你可以很容易换成：

* OpenAI embedding
* 本地 embedding 模型
* 其他向量服务 

---

# 13. 这份代码目前的不足

## 1）embedding 只是占位版

`SimpleEmbedder` 只能算“能跑”，语义能力有限。 

## 2）向量检索是全表扫描

```python
SELECT ... FROM memory_chunks WHERE mc.user_id = ?
```

然后 Python 里逐个算相似度。
数据一多就会慢。 

## 3）SQLite 连接长期复用但没更细的并发保护

虽然 `check_same_thread=False` 能跨线程，但如果以后并发高，SQLite 这层可能要更谨慎。 

## 4）没有删除 / 更新记忆接口

目前只有新增、读取、搜索，没有：

* 删除某条记忆
* 修改某条记忆
* 重建 embedding 

## 5）FTS 分数归一化比较粗糙

现在 keyword score 只是简单按最大值线性转换，能用，但还比较初级。 

---

# 14. 从你整个项目架构里看，它处于什么位置

在你的项目里，大概是这样：

```text
app.py
  ↓
gateway.py
  ↓
agent.py
  ↓
long_term.py
```

也就是：

* `app.py` 接 HTTP 请求
* `gateway.py` 管 session
* `agent.py` 决定什么时候查记忆 / 写记忆
* `long_term.py` 真正负责长期记忆存储与检索

所以 `long_term.py` 更像一个：

> **长期记忆存储引擎 + 检索引擎**

---

# 15. 一句话总结

这段 `long_term.py` 本质上实现了一个轻量级长期记忆系统：
它把记忆原文保存为 Markdown，同时把结构化数据和分块向量存进 SQLite，支持基于 FTS5 的关键词检索、基于余弦相似度的向量检索，以及两者加权融合的混合检索。 

你前面要的那个任务我也记得：把 `gateway` 和 `app` 的分析整理成两个 `.md` 文件。你把 `agent`、`long_term` 都发出来了，我建议我下一步直接给你整理成 4 个分析文档会更完整。
