import os
import re
import json
import math
import time
import sqlite3
import hashlib
from pathlib import Path
from typing import List, Dict, Optional, Callable

# 长期记忆  把对话切片之后转换成向量 然后分别储存 普通表每个切片存一条向量 切片文字存在FES里面   然后用BMS关键词匹配算法来搜索  一条记忆 → 多个 chunk → 每个 chunk 一条向量 + 一条 FTS记录
def _now_ts() -> int:
    return int(time.time())


def _safe_filename(text: str) -> str:
    text = re.sub(r"[^\w\u4e00-\u9fff-]+", "_", text)
    return text[:80].strip("_") or "memory"


def _chunk_text(text: str, max_len: int = 300, overlap: int = 50) -> List[str]:
    text = (text or "").strip()
    if not text:
        return []

    if len(text) <= max_len:
        return [text]

    chunks = []
    start = 0
    n = len(text)
    while start < n:
        end = min(start + max_len, n)
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= n:
            break
        start = max(end - overlap, start + 1)
    return chunks


def _cosine_similarity(v1: List[float], v2: List[float]) -> float:
    if not v1 or not v2 or len(v1) != len(v2):
        return 0.0
    dot = sum(a * b for a, b in zip(v1, v2))
    n1 = math.sqrt(sum(a * a for a in v1))
    n2 = math.sqrt(sum(b * b for b in v2))
    if n1 == 0 or n2 == 0:
        return 0.0
    return dot / (n1 * n2)


class SimpleEmbedder:
    """
    一个不依赖第三方模型的占位 embedding。
    作用：让系统先跑起来。
    后面你可以替换成真正的 embedding API / 本地模型。
    """
    def __init__(self, dim: int = 128):
        self.dim = dim

    def embed(self, text: str) -> List[float]:
        vec = [0.0] * self.dim
        tokens = re.findall(r"[\u4e00-\u9fff]+|[A-Za-z0-9_]+", (text or "").lower())
        if not tokens:
            return vec

        for tok in tokens:
            h = int(hashlib.md5(tok.encode("utf-8")).hexdigest(), 16)
            idx = h % self.dim
            sign = 1.0 if ((h >> 8) & 1) == 0 else -1.0
            vec[idx] += sign

        norm = math.sqrt(sum(x * x for x in vec))
        if norm > 0:
            vec = [x / norm for x in vec]
        return vec


class LongTermMemory:
    """
    长期记忆：
    1. 记忆原文保存到硬盘 markdown
    2. SQLite 持久化
    3. FTS5 关键词检索
    4. 预计算 embedding，支持向量检索
    """

    def __init__(
        self,
        base_dir: str = "./memory_store",
        embed_func: Optional[Callable[[str], List[float]]] = None,
    ):
        self.base_dir = Path(base_dir)
        self.db_path = self.base_dir / "memory.db"
        self.md_dir = self.base_dir / "markdown"
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self.md_dir.mkdir(parents=True, exist_ok=True)

        self.embed_func = embed_func or SimpleEmbedder().embed
        self.conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self.conn.row_factory = sqlite3.Row

        self._init_db()

    def _init_db(self) -> None:
        cur = self.conn.cursor()

        cur.execute("""
        CREATE TABLE IF NOT EXISTS memories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            type TEXT NOT NULL,
            content TEXT NOT NULL,
            tags_json TEXT NOT NULL,
            md_path TEXT NOT NULL,
            created_at INTEGER NOT NULL
        )
        """)

        cur.execute("""
        CREATE TABLE IF NOT EXISTS memory_chunks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            memory_id INTEGER NOT NULL,
            user_id TEXT NOT NULL,
            chunk_index INTEGER NOT NULL,
            chunk_text TEXT NOT NULL,
            embedding_json TEXT,
            created_at INTEGER NOT NULL,
            FOREIGN KEY(memory_id) REFERENCES memories(id)
        )
        """)

        cur.execute("""
        CREATE VIRTUAL TABLE IF NOT EXISTS memory_chunks_fts
        USING fts5(
            user_id,
            chunk_text,
            content='memory_chunks',
            content_rowid='id'
        )
        """)

        self.conn.commit()

    def close(self) -> None:
        self.conn.close()

    def _write_markdown(
        self,
        user_id: str,
        memory_type: str,
        content: str,
        tags: List[str],
    ) -> str:
        ts = _now_ts()
        title = _safe_filename(content[:40])
        user_dir = self.md_dir / user_id
        user_dir.mkdir(parents=True, exist_ok=True)

        md_path = user_dir / f"{ts}_{memory_type}_{title}.md"

        md_text = [
            f"# Memory",
            "",
            f"- user_id: {user_id}",
            f"- type: {memory_type}",
            f"- tags: {', '.join(tags) if tags else ''}",
            f"- created_at: {ts}",
            "",
            "## Content",
            "",
            content.strip(),
            "",
        ]

        md_path.write_text("\n".join(md_text), encoding="utf-8")
        return str(md_path)

    def add_memory(
        self,
        user_id: str,
        memory_type: str,
        content: str,
        tags: Optional[List[str]] = None,
    ) -> int:
        tags = tags or []
        content = (content or "").strip()
        if not content:
            raise ValueError("content 不能为空")

        md_path = self._write_markdown(user_id, memory_type, content, tags)
        created_at = _now_ts()

        cur = self.conn.cursor()
        cur.execute(
            """
            INSERT INTO memories (user_id, type, content, tags_json, md_path, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (user_id, memory_type, content, json.dumps(tags, ensure_ascii=False), md_path, created_at),
        )
        memory_id = cur.lastrowid

        chunks = _chunk_text(content, max_len=300, overlap=50)
        for idx, chunk in enumerate(chunks):
            emb = self.embed_func(chunk)
            emb_json = json.dumps(emb, ensure_ascii=False)

            cur.execute(
                """
                INSERT INTO memory_chunks (memory_id, user_id, chunk_index, chunk_text, embedding_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (memory_id, user_id, idx, chunk, emb_json, created_at),
            )
            chunk_row_id = cur.lastrowid

            cur.execute(
                """
                INSERT INTO memory_chunks_fts(rowid, user_id, chunk_text)
                VALUES (?, ?, ?)
                """,
                (chunk_row_id, user_id, chunk),
            )

        self.conn.commit()
        return memory_id

    def get_memories(self, user_id: str) -> List[Dict]:
        cur = self.conn.cursor()
        cur.execute(
            """
            SELECT id, user_id, type, content, tags_json, md_path, created_at
            FROM memories
            WHERE user_id = ?
            ORDER BY id DESC
            """,
            (user_id,),
        )
        rows = cur.fetchall()

        result = []
        for r in rows:
            result.append({
                "id": r["id"],
                "user_id": r["user_id"],
                "type": r["type"],
                "content": r["content"],
                "tags": json.loads(r["tags_json"] or "[]"),
                "md_path": r["md_path"],
                "created_at": r["created_at"],
            })
        return result

    def search_memories_keyword(
        self,
        user_id: str,
        query: str,
        top_k: int = 5,
    ) -> List[Dict]:
        cur = self.conn.cursor()
        cur.execute(
            """
            SELECT
                mc.id AS chunk_id,
                mc.memory_id,
                mc.user_id,
                mc.chunk_index,
                mc.chunk_text,
                m.type,
                m.content,
                m.tags_json,
                m.md_path,
                m.created_at,
                bm25(memory_chunks_fts) AS score
            FROM memory_chunks_fts
            JOIN memory_chunks mc ON memory_chunks_fts.rowid = mc.id
            JOIN memories m ON mc.memory_id = m.id
            WHERE memory_chunks_fts MATCH ?
              AND mc.user_id = ?
            ORDER BY score
            LIMIT ?
            """,
            (query, user_id, top_k),
        )
        rows = cur.fetchall()

        result = []
        for r in rows:
            result.append({
                "memory_id": r["memory_id"],
                "chunk_id": r["chunk_id"],
                "type": r["type"],
                "chunk_text": r["chunk_text"],
                "content": r["content"],
                "tags": json.loads(r["tags_json"] or "[]"),
                "md_path": r["md_path"],
                "created_at": r["created_at"],
                "score": float(r["score"]),
                "method": "keyword",
            })
        return result

    def search_memories_vector(
        self,
        user_id: str,
        query: str,
        top_k: int = 5,
    ) -> List[Dict]:
        q_emb = self.embed_func(query)

        cur = self.conn.cursor()
        cur.execute(
            """
            SELECT
                mc.id AS chunk_id,
                mc.memory_id,
                mc.user_id,
                mc.chunk_index,
                mc.chunk_text,
                mc.embedding_json,
                m.type,
                m.content,
                m.tags_json,
                m.md_path,
                m.created_at
            FROM memory_chunks mc
            JOIN memories m ON mc.memory_id = m.id
            WHERE mc.user_id = ?
            """,
            (user_id,),
        )
        rows = cur.fetchall()

        scored = []
        for r in rows:
            emb_json = r["embedding_json"]
            if not emb_json:
                continue
            emb = json.loads(emb_json)
            sim = _cosine_similarity(q_emb, emb)

            scored.append({
                "memory_id": r["memory_id"],
                "chunk_id": r["chunk_id"],
                "type": r["type"],
                "chunk_text": r["chunk_text"],
                "content": r["content"],
                "tags": json.loads(r["tags_json"] or "[]"),
                "md_path": r["md_path"],
                "created_at": r["created_at"],
                "score": float(sim),
                "method": "vector",
            })

        scored.sort(key=lambda x: x["score"], reverse=True)
        return scored[:top_k]

    def search_memories_hybrid(
        self,
        user_id: str,
        query: str,
        top_k: int = 5,
        vector_weight: float = 0.7,
        keyword_weight: float = 0.3,
    ) -> List[Dict]:
        vec_res = self.search_memories_vector(user_id, query, top_k=top_k * 3)
        kw_res = self.search_memories_keyword(user_id, query, top_k=top_k * 3)

        # keyword 的 bm25 越小越好，这里转成越大越好的分数
        kw_scores = [abs(x["score"]) for x in kw_res] or [1.0]
        max_kw = max(kw_scores) if kw_scores else 1.0

        merged: Dict[int, Dict] = {}

        for item in vec_res:
            key = item["chunk_id"]
            merged[key] = {
                **item,
                "vector_score": item["score"],
                "keyword_score": 0.0,
            }

        for item in kw_res:
            key = item["chunk_id"]
            kw_score = 1.0 - (abs(item["score"]) / max_kw if max_kw > 0 else 0.0)

            if key in merged:
                merged[key]["keyword_score"] = kw_score
            else:
                merged[key] = {
                    **item,
                    "vector_score": 0.0,
                    "keyword_score": kw_score,
                }

        final_list = []
        for _, item in merged.items():
            final_score = (
                vector_weight * item.get("vector_score", 0.0)
                + keyword_weight * item.get("keyword_score", 0.0)
            )
            item["score"] = float(final_score)
            item["method"] = "hybrid"
            final_list.append(item)

        final_list.sort(key=lambda x: x["score"], reverse=True)
        return final_list[:top_k]