from memory.short_term import ShortTermMemory


class MemoryManager:
    def __init__(self, short_max_messages: int = 12):
        self.short_term = ShortTermMemory(max_messages=short_max_messages)

    def add_user_message(self, session_id: str, content: str) -> None:
        self.short_term.add_message(session_id, "user", content)

    def add_assistant_message(self, session_id: str, content: str) -> None:
        self.short_term.add_message(session_id, "assistant", content)

    def get_context_messages(self, session_id: str):
        return self.short_term.get_messages(session_id)

    def clear_session(self, session_id: str) -> None:
        self.short_term.clear_session(session_id)