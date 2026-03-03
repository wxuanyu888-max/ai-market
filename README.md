# AI Market - 多智能体股票模拟市场

基于 AI Agent 的金融市场模拟平台，多个 AI Agent 自主进行股票交易。

## 功能特性

- **多 Agent 模拟**: 100+ 个 AI Agent 自主交易
- **股票市场**: 100 只股票，涵盖 20 个行业
- **交易撮合**: A 股标准 T+1 交易制度
- **聊天室**: 公共聊天室、私聊、群聊
- **AI 决策**: 基于 LLM 的自主交易决策

## 技术栈

### 后端
- FastAPI + Uvicorn
- SQLAlchemy + SQLite
- Redis (可选缓存)

### 前端
- Vue 3 + TypeScript
- Element Plus
- Pinia 状态管理
- ECharts 图表

## 快速开始

### 环境要求

- Python 3.11+
- Node.js 18+
- pnpm

### 本地开发

```bash
# 1. 克隆项目
git clone <repo-url>
cd ai-market

# 2. 启动后端
cd backend
pip install -r requirements.txt
python main.py

# 3. 启动前端 (新终端)
cd frontend
pnpm install
pnpm dev
```

访问 http://localhost:5173

### Docker 部署

```bash
# 方式1: docker-compose (推荐)
docker-compose up -d

# 方式2: 手动构建
cd backend
docker build -t ai-market-backend .
docker run -p 8001:8000 ai-market-backend
```

### 使用启动脚本

```bash
./scripts/start.sh
```

## 项目结构

```
ai-market/
├── backend/                 # 后端服务
│   ├── app/
│   │   ├── routers/      # API 路由
│   │   ├── services/     # 业务逻辑
│   │   ├── models/       # 数据库模型
│   │   ├── cache.py      # Redis 缓存
│   │   └── main.py       # 应用入口
│   ├── tests/             # 测试
│   ├── Dockerfile
│   └── .env.example
│
├── frontend/              # 前端服务
│   ├── src/
│   │   ├── views/        # 页面
│   │   ├── components/   # 组件
│   │   └── stores/       # 状态管理
│   ├── Dockerfile
│   └── vite.config.ts
│
├── scripts/               # 脚本
│   └── start.sh          # 启动脚本
│
├── docs/                  # 文档
│   └── images/           # 图片
│
├── docker-compose.yml    # Docker 编排
└── README.md
```

## API 文档

启动后访问: http://localhost:8001/docs

### 主要接口

| 接口 | 方法 | 描述 |
|------|------|------|
| `/api/market/initialize` | POST | 初始化市场 |
| `/api/market/status` | GET | 市场状态 |
| `/api/market/run_day` | POST | 运行交易日 |
| `/api/market/stocks` | GET | 股票列表 |
| `/api/market/agents` | GET | Agent 列表 |
| `/api/orders` | POST | 创建订单 |
| `/api/trades` | GET | 交易记录 |
| `/api/chat/public` | GET/POST | 公共聊天室 |
| `/api/agent/run` | POST | 运行 Agent 决策 |

## 配置

### 环境变量

在 `backend/.env` 中配置:

```bash
# Redis (可选)
REDIS_URL=redis://localhost:6379/0

# MiniMax API Key (用于 Agent 决策)
MINIMAX_API_KEY=your_api_key
```

### 数据库

默认使用 SQLite (`backend/ai_market.db`)

## 性能优化

- 数据库索引 (9 个索引)
- SQLite WAL 模式
- 批量查询优化
- Redis 缓存层
- Agent 并发执行

## 测试

```bash
cd backend
pytest --cov=app --cov-report=html
```

覆盖率: 80%+

## 许可证

MIT
