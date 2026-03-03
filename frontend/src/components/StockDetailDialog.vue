<script setup lang="ts">
import { ref, watch, onMounted, onUnmounted, nextTick } from 'vue'
import * as echarts from 'echarts'
import axios from 'axios'

const props = defineProps<{
  visible: boolean
  stock: {
    id: string
    name: string
    price: number
    initial_price: number
    change_rate: number
  } | null
}>()

const emit = defineEmits(['update:visible'])

const activeTab = ref('quote')
const loading = ref(false)
const historyData = ref<{
  daily: Array<{
    date: string
    open: number
    high: number
    low: number
    close: number
    volume: number
  }>
  intraday: Array<{
    time: string
    price: number
  }>
} | null>(null)

// 五档行情
const depthData = ref<{
  bids: Array<{price: number, quantity: number}>
  asks: Array<{price: number, quantity: number}>
} | null>(null)

// 实时成交
const tradesData = ref<{
  trades: Array<{time: string, price: number, quantity: number, type: string}>
} | null>(null)

// 基本行情
const quoteData = ref<{
  stock_id: string
  name: string
  price: number
  prev_close: number
  open: number
  high: number
  low: number
  volume: number
  amount: number
  change: number
  change_rate: number
} | null>(null)

const chartRef = ref<HTMLElement>()
let chart: echarts.ECharts | null = null
let refreshTimer: number | null = null

const fetchAllData = async () => {
  if (!props.stock) return

  loading.value = true
  try {
    // 并行请求所有数据
    const [historyRes, depthRes, tradesRes, quoteRes] = await Promise.all([
      axios.get(`/api/market/stocks/${props.stock.id}/history`),
      axios.get(`/api/market/stocks/${props.stock.id}/depth`),
      axios.get(`/api/market/stocks/${props.stock.id}/trades?limit=50`),
      axios.get(`/api/market/stocks/${props.stock.id}/quote`)
    ])

    if (historyRes.data.success) {
      historyData.value = historyRes.data.data
    }
    if (depthRes.data.success) {
      depthData.value = depthRes.data.data
    }
    if (tradesRes.data.success) {
      tradesData.value = tradesRes.data.data
    }
    if (quoteRes.data.success) {
      quoteData.value = quoteRes.data.data
    }

    await nextTick()

    if (activeTab.value === 'candlestick' || activeTab.value === 'intraday') {
      initChart()
    }
  } catch (error) {
    console.error('Failed to fetch data:', error)
  } finally {
    loading.value = false
  }
}

// 启动实时刷新
const startRefresh = () => {
  if (refreshTimer) clearInterval(refreshTimer)
  refreshTimer = window.setInterval(() => {
    if (props.visible && props.stock) {
      fetchDepthAndTrades()
    }
  }, 3000)
}

// 停止实时刷新
const stopRefresh = () => {
  if (refreshTimer) {
    clearInterval(refreshTimer)
    refreshTimer = null
  }
}

// 仅刷新五档和成交
const fetchDepthAndTrades = async () => {
  if (!props.stock) return
  try {
    const [depthRes, tradesRes] = await Promise.all([
      axios.get(`/api/market/stocks/${props.stock.id}/depth`),
      axios.get(`/api/market/stocks/${props.stock.id}/trades?limit=50`)
    ])
    if (depthRes.data.success) depthData.value = depthRes.data.data
    if (tradesRes.data.success) tradesData.value = tradesRes.data.data
  } catch (e) {
    console.error('Refresh failed:', e)
  }
}

const initChart = () => {
  if (!chartRef.value || !historyData.value) return

  if (chart) {
    chart.dispose()
  }

  chart = echarts.init(chartRef.value)

  if (activeTab.value === 'candlestick') {
    renderCandlestick()
  } else if (activeTab.value === 'intraday') {
    renderIntraday()
  }
}

const renderCandlestick = () => {
  if (!chart || !historyData.value) return

  const data = historyData.value.daily
  if (data.length === 0) {
    chart.setOption({
      title: { text: '暂无数据', left: 'center', top: 'center' }
    })
    return
  }

  const dates = data.map(d => d.date)
  const ohlc = data.map(d => [d.open, d.close, d.low, d.high])

  chart.setOption({
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'cross' },
      backgroundColor: 'rgba(255, 255, 255, 0.95)',
      borderColor: '#e5e5ea',
      textStyle: { color: '#1d1d1f' }
    },
    grid: [{ left: '10%', right: '10%', top: '15%', height: '70%' }],
    xAxis: {
      type: 'category',
      data: dates,
      axisLine: { lineStyle: { color: '#e5e5ea' } },
      axisLabel: { color: '#86868b', fontSize: 11 }
    },
    yAxis: {
      scale: true,
      axisLine: { lineStyle: { color: '#e5e5ea' } },
      splitLine: { lineStyle: { color: '#f0f0f0' } },
      axisLabel: { color: '#86868b', formatter: '¥{value}' }
    },
    series: [{
      type: 'candlestick',
      data: ohlc,
      itemStyle: {
        color: '#ff3b30',
        color0: '#34c759',
        borderColor: '#ff3b30',
        borderColor0: '#34c759'
      }
    }]
  })
}

const renderIntraday = () => {
  if (!chart || !historyData.value) return

  const data = historyData.value.intraday
  if (data.length === 0) {
    chart.setOption({
      title: { text: '暂无数据', left: 'center', top: 'center' }
    })
    return
  }

  const times = data.map(d => d.time)
  const prices = data.map(d => d.price)

  chart.setOption({
    tooltip: {
      trigger: 'axis',
      backgroundColor: 'rgba(255, 255, 255, 0.95)',
      borderColor: '#e5e5ea',
      textStyle: { color: '#1d1d1f' },
      formatter: (params: any) => {
        const p = params[0]
        return `${p.name}<br/>价格: ¥${p.value}`
      }
    },
    grid: { left: '10%', right: '10%', top: '15%', height: '70%' },
    xAxis: {
      type: 'category',
      data: times,
      axisLine: { lineStyle: { color: '#e5e5ea' } },
      axisLabel: { color: '#86868b', fontSize: 11, rotate: 45 }
    },
    yAxis: {
      scale: true,
      axisLine: { lineStyle: { color: '#e5e5ea' } },
      splitLine: { lineStyle: { color: '#f0f0f0' } },
      axisLabel: { color: '#86868b', formatter: '¥{value}' }
    },
    series: [{
      type: 'line',
      data: prices,
      smooth: true,
      symbol: 'circle',
      symbolSize: 6,
      lineStyle: { color: '#007AFF', width: 2 },
      itemStyle: { color: '#007AFF' },
      areaStyle: {
        color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
          { offset: 0, color: 'rgba(0, 122, 255, 0.3)' },
          { offset: 1, color: 'rgba(0, 122, 255, 0.05)' }
        ])
      }
    }]
  })
}

const handleTabChange = () => {
  if (activeTab.value === 'candlestick' || activeTab.value === 'intraday') {
    initChart()
  }
}

watch(() => props.visible, (val) => {
  if (val && props.stock) {
    fetchAllData()
    startRefresh()
  } else {
    stopRefresh()
  }
})

watch(() => props.stock, () => {
  if (props.visible && props.stock) {
    fetchAllData()
  }
})

onMounted(() => {
  if (props.visible && props.stock) {
    fetchAllData()
    startRefresh()
  }
})

onUnmounted(() => {
  stopRefresh()
  if (chart) {
    chart.dispose()
  }
})

// 格式化成交量
const formatVolume = (volume: number) => {
  if (volume >= 10000) {
    return (volume / 10000).toFixed(2) + '万'
  }
  return volume.toString()
}

// 格式化成交额
const formatAmount = (amount: number) => {
  if (amount >= 10000) {
    return (amount / 10000).toFixed(2) + '万'
  }
  return amount.toFixed(2)
}

// 获取条形图宽度
const maxQuantity = ref(0)
const getBarWidth = (quantity: number, type: string) => {
  const data = type === 'ask' ? depthData.value?.asks : depthData.value?.bids
  if (!data || data.length === 0) return 0
  const max = Math.max(...data.map(d => d.quantity))
  return max > 0 ? (quantity / max) * 100 : 0
}
</script>

<template>
  <el-dialog
    :model-value="visible"
    @update:model-value="emit('update:visible', $event)"
    :title="stock?.name || '股票详情'"
    width="900px"
    :close-on-click-modal="false"
    class="stock-detail-dialog"
  >
    <!-- 基本行情信息 -->
    <div v-if="quoteData" class="quote-panel">
      <div class="quote-main">
        <div class="quote-price" :class="quoteData.change >= 0 ? 'up' : 'down'">
          ¥{{ quoteData.price.toFixed(2) }}
        </div>
        <div class="quote-change">
          <span :class="quoteData.change >= 0 ? 'up' : 'down'">
            {{ quoteData.change >= 0 ? '+' : '' }}{{ quoteData.change.toFixed(2) }}
          </span>
          <span :class="quoteData.change_rate >= 0 ? 'up' : 'down'">
            ({{ quoteData.change_rate >= 0 ? '+' : '' }}{{ (quoteData.change_rate * 100).toFixed(2) }}%)
          </span>
        </div>
      </div>
      <div class="quote-details">
        <div class="quote-item">
          <span class="label">昨收</span>
          <span class="value">¥{{ quoteData.prev_close.toFixed(2) }}</span>
        </div>
        <div class="quote-item">
          <span class="label">今开</span>
          <span class="value">¥{{ quoteData.open.toFixed(2) }}</span>
        </div>
        <div class="quote-item">
          <span class="label">最高</span>
          <span class="value up">¥{{ quoteData.high.toFixed(2) }}</span>
        </div>
        <div class="quote-item">
          <span class="label">最低</span>
          <span class="value down">¥{{ quoteData.low.toFixed(2) }}</span>
        </div>
        <div class="quote-item">
          <span class="label">成交量</span>
          <span class="value">{{ formatVolume(quoteData.volume) }}</span>
        </div>
        <div class="quote-item">
          <span class="label">成交额</span>
          <span class="value">¥{{ formatAmount(quoteData.amount) }}</span>
        </div>
      </div>
    </div>

    <!-- 无数据时显示基本信息 -->
    <div v-else-if="stock" class="quote-panel">
      <div class="quote-main">
        <div class="quote-price" :class="stock.change_rate >= 0 ? 'up' : 'down'">
          ¥{{ stock.price.toFixed(2) }}
        </div>
        <div class="quote-change">
          <span :class="stock.change_rate >= 0 ? 'up' : 'down'">
            {{ stock.change_rate >= 0 ? '+' : '' }}{{ (stock.change_rate * 100).toFixed(2) }}%
          </span>
        </div>
      </div>
    </div>

    <el-tabs v-model="activeTab" @tab-change="handleTabChange" class="detail-tabs">
      <el-tab-pane label="盘口" name="depth">
        <div class="depth-container">
          <!-- 卖盘 -->
          <div class="depth-section sell">
            <div class="depth-header">
              <span>卖出</span>
              <span>数量</span>
            </div>
            <div v-if="depthData?.asks.length" class="depth-list">
              <div v-for="(ask, i) in depthData.asks" :key="'ask-'+i" class="depth-row">
                <span class="price up">{{ ask.price.toFixed(2) }}</span>
                <span class="quantity">{{ formatVolume(ask.quantity) }}</span>
                <div class="depth-bar sell" :style="{width: getBarWidth(ask.quantity, 'ask') + '%'}"></div>
              </div>
            </div>
            <div v-else class="no-data">暂无卖单</div>
          </div>

          <!-- 买盘 -->
          <div class="depth-section buy">
            <div class="depth-header">
              <span>买入</span>
              <span>数量</span>
            </div>
            <div v-if="depthData?.bids.length" class="depth-list">
              <div v-for="(bid, i) in depthData.bids" :key="'bid-'+i" class="depth-row">
                <span class="price down">{{ bid.price.toFixed(2) }}</span>
                <span class="quantity">{{ formatVolume(bid.quantity) }}</span>
                <div class="depth-bar buy" :style="{width: getBarWidth(bid.quantity, 'bid') + '%'}"></div>
              </div>
            </div>
            <div v-else class="no-data">暂无买单</div>
          </div>
        </div>
      </el-tab-pane>

      <el-tab-pane label="成交" name="trades">
        <div class="trades-container">
          <div class="trades-header">
            <span>时间</span>
            <span>价格</span>
            <span>数量</span>
            <span>方向</span>
          </div>
          <div v-if="tradesData?.trades.length" class="trades-list">
            <div v-for="(trade, i) in tradesData.trades" :key="i" class="trades-row">
              <span class="time">{{ trade.time }}</span>
              <span class="price" :class="trade.type === 'buy' ? 'up' : 'down'">
                ¥{{ trade.price.toFixed(2) }}
              </span>
              <span class="quantity">{{ formatVolume(trade.quantity) }}</span>
              <span class="type" :class="trade.type === 'buy' ? 'up' : 'down'">
                {{ trade.type === 'buy' ? '买入' : '卖出' }}
              </span>
            </div>
          </div>
          <div v-else class="no-data">暂无成交记录</div>
        </div>
      </el-tab-pane>

      <el-tab-pane label="K线" name="candlestick">
        <div v-loading="loading" class="chart-container">
          <div ref="chartRef" style="height: 350px"></div>
        </div>
        <div v-if="!loading && historyData && historyData.daily.length === 0" class="no-data">
          暂无历史数据，请先运行交易日产生交易
        </div>
      </el-tab-pane>

      <el-tab-pane label="分时图" name="intraday">
        <div v-loading="loading" class="chart-container">
          <div ref="chartRef" style="height: 350px"></div>
        </div>
        <div v-if="!loading && historyData && historyData.intraday.length === 0" class="no-data">
          暂无分时数据，请先运行交易日产生交易
        </div>
      </el-tab-pane>
    </el-tabs>
  </el-dialog>
</template>

<style scoped>
/* 行情面板 */
.quote-panel {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 12px;
  padding: 20px;
  margin-bottom: 16px;
  color: white;
}

.quote-main {
  display: flex;
  align-items: baseline;
  gap: 16px;
  margin-bottom: 16px;
}

.quote-price {
  font-size: 36px;
  font-weight: 700;
}

.quote-change {
  font-size: 16px;
}

.quote-details {
  display: flex;
  gap: 24px;
  flex-wrap: wrap;
}

.quote-item {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.quote-item .label {
  font-size: 12px;
  opacity: 0.8;
}

.quote-item .value {
  font-size: 14px;
  font-weight: 500;
}

/* 盘口 */
.depth-container {
  display: flex;
  gap: 20px;
}

.depth-section {
  flex: 1;
  background: #fafafa;
  border-radius: 8px;
  padding: 12px;
}

.depth-section.sell {
  border: 1px solid #ffebee;
}

.depth-section.buy {
  border: 1px solid #e8f5e9;
}

.depth-header {
  display: flex;
  justify-content: space-between;
  padding-bottom: 8px;
  border-bottom: 1px solid #eee;
  margin-bottom: 8px;
  font-size: 12px;
  color: #666;
}

.depth-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 4px 0;
  position: relative;
}

.depth-row .price {
  font-size: 14px;
  font-weight: 500;
}

.depth-row .quantity {
  font-size: 14px;
  color: #666;
}

.depth-bar {
  position: absolute;
  right: 0;
  top: 50%;
  transform: translateY(-50%);
  height: 16px;
  opacity: 0.2;
}

.depth-bar.sell {
  background: #ff3b30;
}

.depth-bar.buy {
  background: #34c759;
}

/* 成交 */
.trades-container {
  background: #fafafa;
  border-radius: 8px;
  padding: 12px;
  max-height: 350px;
  overflow-y: auto;
}

.trades-header {
  display: grid;
  grid-template-columns: 1fr 1fr 1fr 1fr;
  padding: 8px 12px;
  font-size: 12px;
  color: #666;
  border-bottom: 1px solid #eee;
  position: sticky;
  top: 0;
  background: #fafafa;
}

.trades-row {
  display: grid;
  grid-template-columns: 1fr 1fr 1fr 1fr;
  padding: 8px 12px;
  font-size: 13px;
  border-bottom: 1px solid #f5f5f5;
}

.trades-row .time {
  color: #666;
}

.trades-row .price {
  font-weight: 500;
}

.trades-row .type {
  font-weight: 500;
}

/* 通用样式 */
.up {
  color: #ff3b30;
}

.down {
  color: #34c759;
}

.chart-tabs {
  margin-bottom: 16px;
}

.chart-container {
  min-height: 350px;
}

.no-data {
  text-align: center;
  padding: 40px;
  color: #86868b;
  font-size: 14px;
}

:deep(.el-dialog__header) {
  padding: 16px 20px;
  border-bottom: 1px solid #e5e5ea;
}

:deep(.el-dialog__title) {
  font-size: 18px;
  font-weight: 600;
  color: #1d1d1f;
}

:deep(.el-tabs__item) {
  font-size: 14px;
}

:deep(.detail-tabs) {
  margin-top: 16px;
}
</style>
