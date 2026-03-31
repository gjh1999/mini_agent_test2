from fastapi import FastAPI
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

#from agent import run_agent

from gateway import GATEWAY

app = FastAPI()

app.add_middleware(# 允许跨域  前端和后端的地址不同
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ChatRequest(BaseModel):#定义请求体格式
    message: str
    session_id: str = "default"


@app.post("/chat")#向服务器要数据
def chat(req: ChatRequest):
    try:
        print("收到 session_id:", req.session_id)


        #answer = run_agent(req.message, session_id=req.session_id)
        answer = GATEWAY.handle_chat(
            message=req.message,
            session_id=req.session_id
        )


        return {"answer": answer}
    except Exception as e:
        return {"answer": f"服务出错: {str(e)}"}


app.mount("/", StaticFiles(directory="static", html=True), name="static")