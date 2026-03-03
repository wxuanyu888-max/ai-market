# AI Market Frontend

AI 金融市场模拟平台前端，基于 Vue 3 + TypeScript + Vite。

## 技术栈

- Vue 3 + TypeScript
- Vite 构建工具
- Pinia 状态管理
- Element Plus UI 组件库
- ECharts 图表库
- Vue Router 路由

## 项目结构

```
src/
├── views/          # 页面视图
│   ├── Dashboard.vue    # 市场概览
│   ├── Stocks.vue      # 股票行情
│   ├── Agents.vue      # Agent 列表
│   ├── Chat.vue        # 聊天室
│   ├── Trades.vue      # 交易记录
│   └── Control.vue    # 控制面板
├── components/      # 公共组件
│   ├── StockDetailDialog.vue
│   └── AgentDetailDialog.vue
├── stores/         # 状态管理
│   ├── market.ts
│   └── chat.ts
├── router/         # 路由配置
└── App.vue         # 根组件
```

## 开发

```bash
# 安装依赖
npm install

# 启动开发服务器
npm run dev

# 构建生产版本
npm run build
```

## 页面路由

| 路径 | 页面 |
|------|------|
| / | Dashboard - 市场概览 |
| /stocks | Stocks - 股票行情 |
| /agents | Agents - Agent 列表 |
| /chat | Chat - 聊天室 |
| /trades | Trades - 交易记录 |
| /control | Control - 控制面板 |

---

版本：1.0.0
更新日期：2026-03-03
