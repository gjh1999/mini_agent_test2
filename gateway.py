from typing import Dict, Any
from agent import run_agent
# 检查session_id   如果是旧的返回对话 如果是新的就新建一个对话   主要是维护一个session字典    然后就是根据id来把消息发给agent  然后把agent返回的消息返回对应的session

class Gateway:
    def __init__(self):
        self.sessions: Dict[str, Dict[str, Any]] = {}

    def get_or_create_session(self, session_id: str):
        if session_id not in self.sessions:
            self.sessions[session_id] = {
                "session_id": session_id,
                "agent": "main"
            }
        return self.sessions[session_id]

    def handle_chat(self, message: str, session_id: str) -> str:
        session = self.get_or_create_session(session_id)

        print(f"[Gateway] session={session_id}")

        answer = run_agent(
            user_input=message,
            session_id=session_id
        )

        return answer


# 全局单例
GATEWAY = Gateway()



