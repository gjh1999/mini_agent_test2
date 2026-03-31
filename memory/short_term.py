from typing import List, Dict, Optional
import copy


class ShortTermMemory:
    """
    短期记忆：
    1. 保存最近若干条消息
    2. 支持按 session_id 隔离会话
    3. 可直接给 LLM 作为 messages 上下文
    """

    def __init__(self, max_messages: int = 12):
        self.max_messages = max_messages
        self.sessions: Dict[str, List[Dict[str, str]]] = {}

    def _ensure_session(self, session_id: str) -> None:
        if session_id not in self.sessions:
            self.sessions[session_id] = []

    def add_message(self, session_id: str, role: str, content: str) -> None:
        """
        添加一条消息到指定会话
        :param session_id: 会话ID
        :param role: user / assistant / system / tool
        :param content: 消息内容
        """
        self._ensure_session(session_id)

        message = {
            "role": role,
            "content": content
        }
        self.sessions[session_id].append(message)

        # 裁剪超长消息
        if len(self.sessions[session_id]) > self.max_messages:
            self.sessions[session_id] = self.sessions[session_id][-self.max_messages:]

    def add_turn(
        self,
        session_id: str,
        user_message: str,
        assistant_message: Optional[str] = None
    ) -> None:
        """
        一次性添加一轮对话
        """
        self.add_message(session_id, "user", user_message)
        if assistant_message is not None:
            self.add_message(session_id, "assistant", assistant_message)

    def get_messages(self, session_id: str) -> List[Dict[str, str]]:
        """
        获取指定会话的全部短期记忆
        返回副本，避免外部误修改
        """
        self._ensure_session(session_id)
        return copy.deepcopy(self.sessions[session_id])

    def get_recent_messages(self, session_id: str, limit: int = 6) -> List[Dict[str, str]]:
        """
        获取最近 limit 条消息
        """
        self._ensure_session(session_id)
        return copy.deepcopy(self.sessions[session_id][-limit:])

    def clear_session(self, session_id: str) -> None:
        """
        清空指定会话
        """
        self.sessions[session_id] = []

    def delete_session(self, session_id: str) -> None:
        """
        删除整个会话
        """
        if session_id in self.sessions:
            del self.sessions[session_id]

    def list_sessions(self) -> List[str]:
        """
        查看当前所有 session_id
        """
        return list(self.sessions.keys())

    def session_exists(self, session_id: str) -> bool:
        return session_id in self.sessions

    def message_count(self, session_id: str) -> int:
        self._ensure_session(session_id)
        return len(self.sessions[session_id])