# SparkFlow 启动脚本 (Windows)

Write-Host "🚀 Starting SparkFlow..." -ForegroundColor Green

# 检查虚拟环境（位于 backend/venv）
if (-not (Test-Path "backend\venv")) {
    Write-Host "⚠️  Virtual environment not found. Creating backend\venv..." -ForegroundColor Yellow
    python -m venv backend\venv
}

# 激活虚拟环境
Write-Host "📦 Activating virtual environment..." -ForegroundColor Cyan
& ".\backend\venv\Scripts\Activate.ps1"

# 检查依赖
Write-Host "📥 Checking dependencies..." -ForegroundColor Cyan
pip install -q -r backend/requirements.txt

# 检查 backend/.env 文件
if (-not (Test-Path "backend\.env")) {
    Write-Host "⚠️  backend\.env not found. Creating from backend\.env.example..." -ForegroundColor Yellow
    Copy-Item backend\.env.example backend\.env
    Write-Host "📝 Please edit backend\.env with your API keys!" -ForegroundColor Red
    Write-Host "   Required: OPENAI_API_KEY, TWITTER_API_*, REDDIT_CLIENT_*"
    exit 1
}

# 启动 FastAPI 后端
Write-Host "🌐 Starting FastAPI backend..." -ForegroundColor Green
Write-Host "📍 API: http://localhost:8000  |  Docs: http://localhost:8000/docs" -ForegroundColor Cyan
python -m backend.main
