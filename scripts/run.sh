#!/bin/bash

# SparkFlow 启动脚本

echo "🚀 Starting SparkFlow..."

# 检查虚拟环境（位于 backend/venv）
if [ ! -d "backend/venv" ]; then
    echo "⚠️  Virtual environment not found. Creating backend/venv..."
    python3 -m venv backend/venv
fi

# 激活虚拟环境
echo "📦 Activating virtual environment..."
source backend/venv/bin/activate

# 检查依赖
echo "📥 Checking dependencies..."
pip install -q -r backend/requirements.txt

# 检查 backend/.env 文件
if [ ! -f "backend/.env" ]; then
    echo "⚠️  backend/.env not found. Creating from backend/.env.example..."
    cp backend/.env.example backend/.env
    echo "📝 Please edit backend/.env with your API keys!"
    echo "   Required: OPENAI_API_KEY, TWITTER_API_*, REDDIT_CLIENT_*"
    exit 1
fi

# 启动 FastAPI 后端
echo "🌐 Starting FastAPI backend..."
echo "📍 API: http://localhost:8000  |  Docs: http://localhost:8000/docs"
python -m backend.main
