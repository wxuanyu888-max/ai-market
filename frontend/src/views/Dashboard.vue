<script setup lang="ts">
import { ref, onMounted, onUnmounted } from 'vue'
import { useMarketStore } from '../stores/market'
import * as echarts from 'echarts'

const store = useMarketStore()
const chartRef = ref<HTMLElement>()
let chart: echarts.ECharts | null = null
let intervalId: number | null = null

const fetchData = async () => {
  await store.fetchMarketStatus()
  await store.fetchStocks()
  await store.fetchTrades()
  updateChart()
}

const updateChart = () => {
  if (!chart) return

  const stocks = store.stocks.slice(0, 10).map((s: any) => ({
    name: s.name,
    value: s.change_rate * 100
  }))

  chart.setOption({
    series: [{
      data: stocks
    }]
  })
}

onMounted(() => {
  fetchData()

  // 创建涨跌幅排行图
  if (chartRef.value) {
    chart = echarts.init(chartRef.value)
    chart.setOption({
      title: {
        text: '涨跌幅排行 TOP 10',
        left: 'center',
        textStyle: {
          fontSize: 14,
          fontWeight: 600,
          color: '#1d1d1f'
        }
      },
      tooltip: {
        trigger: 'axis',
        axisPointer: { type: 'shadow' },
        backgroundColor: 'rgba(255, 255, 255, 0.95)',
        borderColor: '#e5e5ea',
        borderWidth: 1,
        textStyle: {
          color: '#1d1d1f'
        }
      },
      grid: { left: '3%', right: '4%', bottom: '3%', containLabel: true },
      xAxis: {
        type: 'value',
        axisLabel: { formatter: '{value}%' },
        axisLine: { lineStyle: { color: '#e5e5ea' } },
        splitLine: { lineStyle: { color: '#f0f0f0' } }
      },
      yAxis: {
        type: 'category',
        data: [],
        inverse: true,
        axisLine: { show: false },
        axisTick: { show: false },
        axisLabel: { color: '#86868b', fontSize: 12 }
      },
      series: [{
        type: 'bar',
        data: [],
        barWidth: '60%',
        itemStyle: {
          borderRadius: [0, 4, 4, 0],
          color: (params: any) => params.data >= 0 ? '#ff3b30' : '#34c759'
        }
      }]
    })
  }

  // 定时刷新 - 改为30秒避免请求风暴
  intervalId = window.setInterval(fetchData, 30000)
})

onUnmounted(() => {
  if (intervalId) clearInterval(intervalId)
  if (chart) chart.dispose()
})
</script>

<template>
  <div class="dashboard">
    <!-- Stats Cards -->
    <el-row :gutter="20" class="stats-row">
      <el-col :span="6">
        <div class="stat-card">
          <div class="stat-icon" style="background: linear-gradient(135deg, #007AFF 0%, #5856D6 100%)">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path d="M12 2v20M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"/>
            </svg>
          </div>
          <div class="stat-content">
            <div class="stat-title">市场总市值</div>
            <div class="stat-value">{{ (store.marketStatus.total_market_value / 10000).toFixed(2) }}万</div>
          </div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="stat-card">
          <div class="stat-icon" :class="store.marketStatus.change_rate_cumulative >= 0 ? 'positive-gradient' : 'negative-gradient'">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path v-if="store.marketStatus.change_rate_cumulative >= 0" d="M18 15l-6-6-6 6"/>
              <path v-else d="M6 9l6 6 6-6"/>
            </svg>
          </div>
          <div class="stat-content">
            <div class="stat-title">累计涨跌幅</div>
            <div class="stat-value" :class="store.marketStatus.change_rate_cumulative >= 0 ? 'positive' : 'negative'">
              {{ store.marketStatus.change_rate_cumulative >= 0 ? '+' : '' }}{{ (store.marketStatus.change_rate_cumulative * 100).toFixed(2) }}%
            </div>
          </div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="stat-card">
          <div class="stat-icon" style="background: linear-gradient(135deg, #34C759 0%, #30D158 100%)">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/>
              <circle cx="9" cy="7" r="4"/>
              <path d="M23 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75"/>
            </svg>
          </div>
          <div class="stat-content">
            <div class="stat-title">Agent数量</div>
            <div class="stat-value">{{ store.marketStatus.total_agents }}</div>
          </div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="stat-card">
          <div class="stat-icon" style="background: linear-gradient(135deg, #FF9500 0%, #FF3B30 100%)">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <rect x="3" y="4" width="18" height="18" rx="2" ry="2"/>
              <line x1="16" y1="2" x2="16" y2="6"/>
              <line x1="8" y1="2" x2="8" y2="6"/>
              <line x1="3" y1="10" x2="21" y2="10"/>
            </svg>
          </div>
          <div class="stat-content">
            <div class="stat-title">交易日</div>
            <div class="stat-value">Day {{ store.marketStatus.day }}</div>
          </div>
        </div>
      </el-col>
    </el-row>

    <!-- Chart and Recent Trades -->
    <el-row :gutter="20" style="margin-top: 20px">
      <el-col :span="12">
        <div class="apple-card chart-card">
          <div ref="chartRef" style="height: 320px"></div>
        </div>
      </el-col>
      <el-col :span="12">
        <div class="apple-card">
          <div class="card-header">
            <h3>最新交易</h3>
            <span class="badge">实时</span>
          </div>
          <div class="trades-list">
            <div v-for="trade in store.trades.slice(0, 8)" :key="trade.id" class="trade-item">
              <div class="trade-info">
                <span class="trade-stock">{{ trade.stock_id }}</span>
                <span class="trade-time">{{ new Date(trade.trade_time).toLocaleTimeString() }}</span>
              </div>
              <div class="trade-details">
                <span class="trade-price">¥{{ trade.price }}</span>
                <span class="trade-quantity">x{{ trade.quantity }}</span>
              </div>
            </div>
            <div v-if="store.trades.length === 0" class="no-data">
              暂无交易数据
            </div>
          </div>
        </div>
      </el-col>
    </el-row>
  </div>
</template>

<style scoped>
.dashboard {
  padding: 0;
}

.stats-row {
  margin-bottom: 4px;
}

.stat-card {
  background: #fff;
  border-radius: 16px;
  padding: 20px;
  display: flex;
  align-items: center;
  gap: 16px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.04);
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}

.stat-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.08);
}

.stat-icon {
  width: 48px;
  height: 48px;
  border-radius: 14px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.stat-icon svg {
  width: 24px;
  height: 24px;
  color: #fff;
}

.positive-gradient {
  background: linear-gradient(135deg, #ff3b30 0%, #ff6961 100%);
}

.negative-gradient {
  background: linear-gradient(135deg, #34c759 0%, #30d158 100%);
}

.stat-content {
  flex: 1;
  min-width: 0;
}

.stat-title {
  font-size: 13px;
  font-weight: 500;
  color: #86868b;
  margin-bottom: 4px;
}

.stat-value {
  font-size: 22px;
  font-weight: 700;
  color: #1d1d1f;
  letter-spacing: -0.5px;
}

.positive {
  color: #ff3b30 !important;
}

.negative {
  color: #34c759 !important;
}

.chart-card {
  padding: 16px;
}

.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 16px;
}

.card-header h3 {
  font-size: 16px;
  font-weight: 600;
  color: #1d1d1f;
  margin: 0;
}

.badge {
  background: linear-gradient(135deg, #34c759 0%, #30d158 100%);
  color: #fff;
  font-size: 11px;
  font-weight: 600;
  padding: 4px 10px;
  border-radius: 20px;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.trades-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.trade-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 14px;
  background: #f5f5f7;
  border-radius: 10px;
  transition: all 0.2s ease;
}

.trade-item:hover {
  background: #efeff1;
}

.trade-info {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.trade-stock {
  font-size: 14px;
  font-weight: 600;
  color: #1d1d1f;
}

.trade-time {
  font-size: 12px;
  color: #86868b;
}

.trade-details {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 2px;
}

.trade-price {
  font-size: 14px;
  font-weight: 600;
  color: #1d1d1f;
}

.trade-quantity {
  font-size: 12px;
  color: #86868b;
}

.no-data {
  text-align: center;
  padding: 40px 20px;
  color: #86868b;
  font-size: 14px;
}
</style>
