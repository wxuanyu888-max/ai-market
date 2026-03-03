"""
FastAPI 应用入口
"""
import os
import time
from pathlib import Path
from dotenv import load_dotenv

# 加载 .env 文件
env_path = Path(__file__).parent.parent / ".env"
load_dotenv(env_path)

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from app.database import init_db
from app.logging_config import logger
from app.routers import market, orders, chat, agent

app = FastAPI(
    title="AI Market API",
    description="AI金融市场模拟平台API",
    version="1.0.0"
)

# 请求日志中间件
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """记录请求日志"""
    start_time = time.time()

    # 记录请求
    logger.info(f"Request: {request.method} {request.url.path}")

    response = await call_next(request)

    # 记录响应
    process_time = time.time() - start_time
    logger.info(
        f"Response: {request.method} {request.url.path} "
        f"status={response.status_code} time={process_time:.3f}s"
    )

    return response


# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(market.router)
app.include_router(orders.router)
app.include_router(chat.router)
app.include_router(agent.router)


@app.on_event("startup")
def startup():
    """启动时初始化数据库"""
    logger.info("AI Market API 启动中...")
    init_db()
    logger.info("数据库初始化完成")


@app.get("/")
def root():
    return {
        "message": "AI Market API",
        "version": "1.0.0"
    }


@app.get("/health")
def health():
    return {"status": "ok"}
