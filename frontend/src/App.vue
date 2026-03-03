<script setup lang="ts">
import { useMarketStore } from './stores/market'
import { onMounted } from 'vue'
import {
  TrendCharts,
  DataLine,
  User,
ChatDotRound,
Ticket,
Setting
} from '@element-plus/icons-vue'

const store = useMarketStore()

onMounted(() => {
  store.fetchMarketStatus()
})
</script>

<template>
  <el-container class="app-container">
    <el-aside width="240px">
      <div class="sidebar">
        <div class="logo">
          <div class="logo-icon">
            <svg viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
              <path d="M12 2L2 7L12 12L22 7L12 2Z" fill="url(#grad1)"/>
              <path d="M2 17L12 22L22 17" stroke="url(#grad1)" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
              <path d="M2 12L12 17L22 12" stroke="url(#grad1)" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
              <defs>
                <linearGradient id="grad1" x1="2" y1="2" x2="22" y2="22">
                  <stop stop-color="#007AFF"/>
                  <stop offset="1" stop-color="#5856D6"/>
                </linearGradient>
              </defs>
            </svg>
          </div>
          <span class="logo-text">AI Market</span>
        </div>

        <el-menu
          :default-active="$route.path"
          router
          class="el-menu-vertical"
          :collapse="false"
        >
          <el-menu-item index="/">
            <el-icon><TrendCharts /></el-icon>
            <span>市场概览</span>
          </el-menu-item>
          <el-menu-item index="/stocks">
            <el-icon><DataLine /></el-icon>
            <span>股票行情</span>
          </el-menu-item>
          <el-menu-item index="/agents">
            <el-icon><User /></el-icon>
            <span>Agent列表</span>
          </el-menu-item>
          <el-menu-item index="/chat">
            <el-icon><ChatDotRound /></el-icon>
            <span>聊天室</span>
          </el-menu-item>
          <el-menu-item index="/trades">
            <el-icon><Ticket /></el-icon>
            <span>交易记录</span>
          </el-menu-item>
          <el-menu-item index="/control">
            <el-icon><Setting /></el-icon>
            <span>控制面板</span>
          </el-menu-item>
        </el-menu>
      </div>
    </el-aside>

    <el-container>
      <el-header>
        <div class="header-content">
          <div class="header-title">市场概览</div>
          <div class="header-info">
            <div class="info-item">
              <span class="info-label">交易日</span>
              <span class="info-value">{{ store.marketStatus.day }}</span>
            </div>
            <div class="info-divider"></div>
            <div class="info-item">
              <span class="info-label">市值</span>
              <span class="info-value">{{ (store.marketStatus.total_market_value / 10000).toFixed(2) }}万</span>
            </div>
            <div class="info-divider"></div>
            <div class="info-item">
              <span class="info-label">涨跌</span>
              <span class="info-value" :class="store.marketStatus.change_rate_cumulative >= 0 ? 'positive' : 'negative'">
                {{ store.marketStatus.change_rate_cumulative >= 0 ? '+' : '' }}{{ (store.marketStatus.change_rate_cumulative * 100).toFixed(2) }}%
              </span>
            </div>
          </div>
        </div>
      </el-header>

      <el-main>
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<style>
@import url('https://fonts.googleapis.com/css2?family=SF+Pro+Display:wght@400;500;600;700&family=SF+Pro+Text:wght@400;500;600&display=swap');

* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

html, body, #app {
  height: 100%;
  font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Display', 'SF Pro Text', 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}

.app-container {
  height: 100%;
}

.el-aside {
  background: linear-gradient(180deg, #1c1c1e 0%, #2c2c2e 100%);
  border-right: 1px solid rgba(255, 255, 255, 0.1);
}

.sidebar {
  display: flex;
  flex-direction: column;
  height: 100%;
}

.logo {
  height: 64px;
  display: flex;
  align-items: center;
  justify-content: flex-start;
  padding: 0 20px;
  gap: 12px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
}

.logo-icon {
  width: 28px;
  height: 28px;
}

.logo-icon svg {
  width: 100%;
  height: 100%;
}

.logo-text {
  font-size: 18px;
  font-weight: 600;
  color: #fff;
  letter-spacing: -0.3px;
}

.el-menu-vertical {
  border-right: none;
  background: transparent;
  padding: 12px 8px;
}

.el-menu-item {
  height: 44px;
  line-height: 44px;
  border-radius: 10px;
  margin-bottom: 4px;
  color: rgba(255, 255, 255, 0.6);
  font-size: 14px;
  font-weight: 500;
  transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
}

.el-menu-item:hover {
  background: rgba(255, 255, 255, 0.08) !important;
  color: #fff;
}

.el-menu-item.is-active {
  background: linear-gradient(135deg, #007AFF 0%, #5856D6 100%) !important;
  color: #fff;
  box-shadow: 0 4px 12px rgba(0, 122, 255, 0.3);
}

.el-menu-item .el-icon {
  margin-right: 10px;
  font-size: 18px;
}

.el-header {
  background: #fff;
  border-bottom: 1px solid rgba(0, 0, 0, 0.06);
  display: flex;
  align-items: center;
  padding: 0 24px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.02);
}

.header-content {
  width: 100%;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.header-title {
  font-size: 20px;
  font-weight: 600;
  color: #1d1d1f;
  letter-spacing: -0.3px;
}

.header-info {
  display: flex;
  align-items: center;
  gap: 20px;
  background: #f5f5f7;
  padding: 10px 20px;
  border-radius: 12px;
}

.info-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 2px;
}

.info-label {
  font-size: 11px;
  font-weight: 500;
  color: #86868b;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.info-value {
  font-size: 15px;
  font-weight: 600;
  color: #1d1d1f;
}

.info-divider {
  width: 1px;
  height: 28px;
  background: rgba(0, 0, 0, 0.1);
}

.positive {
  color: #ff3b30 !important;
}

.negative {
  color: #34c759 !important;
}

.el-main {
  background: #f5f5f7;
  padding: 24px;
}

/* Element Plus overrides for Apple look */
.el-menu--vertical {
  background: transparent;
}

.el-tooltip__popper {
  border-radius: 8px;
}
</style>
