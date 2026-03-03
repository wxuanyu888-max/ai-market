#!/bin/bash

# AI Market 启动脚本

echo "=== AI Market 启动 ==="

# 检查 Python
if ! command -v python &> /dev/null; then
    echo "Error: Python not found"
    exit 1
fi

# 启动后端
echo "启动后端服务..."
cd backend
export PYTHONPATH=.
python -c "import uvicorn; from app.main import app; uvicorn.run(app, host='0.0.0.0', port=8001)" &
BACKEND_PID=$!

sleep 2

# 检查后端是否启动成功
if curl -s http://localhost:8001/health > /dev/null 2>&1; then
    echo "后端启动成功: http://localhost:8001"
else
    echo "后端启动失败"
fi

# 启动前端
echo "启动前端服务..."
cd ../frontend
pnpm dev &
FRONTEND_PID=$!

sleep 3

echo ""
echo "=== AI Market 启动完成 ==="
echo "后端: http://localhost:8001"
echo "前端: http://localhost:5173 (或其他可用端口)"
echo ""
echo "按 Ctrl+C 停止服务"

# 等待中断
trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit" INT TERM

wait
