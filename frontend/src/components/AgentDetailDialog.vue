<script setup lang="ts">
import { ref, watch, onMounted, onUnmounted, nextTick } from 'vue'
import * as echarts from 'echarts'
import axios from 'axios'

const props = defineProps<{
  visible: boolean
  agent: {
    id: string
    name: string
  } | null
}>()

const emit = defineEmits(['update:visible'])

const loading = ref(false)
const returnsData = ref<{
  agent_id: string
  name: string
  initial_cash: number
  current_cash: number
  holdings_value: number
  total_assets: number
  return_rate: number
  returns_history: Array<{
    date: string
    total_assets: number
    return_rate: number
  }>
} | null>(null)

const chartRef = ref<HTMLElement>()
let chart: echarts.ECharts | null = null

const fetchReturns = async () => {
  if (!props.agent) return

  loading.value = true
  try {
    const response = await axios.get(`/api/market/agents/${props.agent.id}/returns`)
    if (response.data.success) {
      returnsData.value = response.data.data
      await nextTick()
      initChart()
    }
  } catch (error) {
    console.error('Failed to fetch returns:', error)
  } finally {
    loading.value = false
  }
}

const initChart = () => {
  if (!chartRef.value || !returnsData.value) return

  if (chart) {
    chart.dispose()
  }

  chart = echarts.init(chartRef.value)

  const data = returnsData.value.returns_history
  if (data.length === 0) {
    chart.setOption({
      title: { text: '暂无数据', left: 'center', top: 'center' }
    })
    return
  }

  const dates = data.map(d => d.date)
  const returnRates = data.map(d => d.return_rate * 100)

  chart.setOption({
    tooltip: {
      trigger: 'axis',
      backgroundColor: 'rgba(255, 255, 255, 0.95)',
      borderColor: '#e5e5ea',
      textStyle: { color: '#1d1d1f' },
      formatter: (params: any) => {
        const p = params[0]
        return `${p.name}<br/>收益率: ${p.value.toFixed(2)}%`
      }
    },
    grid: { left: '10%', right: '10%', top: '15%', height: '70%' },
    xAxis: {
      type: 'category',
      data: dates,
      axisLine: { lineStyle: { color: '#e5e5ea' } },
      axisLabel: { color: '#86868b', fontSize: 11 }
    },
    yAxis: {
      type: 'value',
      axisLine: { lineStyle: { color: '#e5e5ea' } },
      splitLine: { lineStyle: { color: '#f0f0f0' } },
      axisLabel: {
        color: '#86868b',
        formatter: '{value}%'
      }
    },
    series: [{
      type: 'line',
      data: returnRates,
      smooth: true,
      symbol: 'circle',
      symbolSize: 8,
      lineStyle: { width: 2 },
      itemStyle: { borderWidth: 2, borderColor: '#fff' },
      areaStyle: {
        color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
          { offset: 0, color: 'rgba(0, 122, 255, 0.3)' },
          { offset: 1, color: 'rgba(0, 122, 255, 0.05)' }
        ])
      }
    }]
  })

  // 根据收益率正负设置颜色
  const lastRate = returnRates[returnRates.length - 1]
  if (lastRate !== undefined) {
    const color = lastRate >= 0 ? '#ff3b30' : '#34c759'
    chart.setOption({
      series: [{
        lineStyle: { color },
        itemStyle: { color }
      }]
    })
  }
}

watch(() => props.visible, (val) => {
  if (val && props.agent) {
    fetchReturns()
  }
})

watch(() => props.agent, () => {
  if (props.visible && props.agent) {
    fetchReturns()
  }
})

onMounted(() => {
  if (props.visible && props.agent) {
    fetchReturns()
  }
})

onUnmounted(() => {
  if (chart) {
    chart.dispose()
  }
})
</script>

<template>
  <el-dialog
    :model-value="visible"
    @update:model-value="emit('update:visible', $event)"
    :title="agent?.name + ' - 收益率曲线'"
    width="800px"
    :close-on-click-modal="false"
    class="agent-detail-dialog"
  >
    <div v-if="returnsData" class="agent-info">
      <div class="info-row">
        <span class="label">Agent ID</span>
        <span class="value">{{ returnsData.agent_id }}</span>
      </div>
      <div class="info-row">
        <span class="label">初始资金</span>
        <span class="value">¥{{ returnsData.initial_cash.toFixed(2) }}</span>
      </div>
      <div class="info-row">
        <span class="label">当前资金</span>
        <span class="value">¥{{ returnsData.current_cash.toFixed(2) }}</span>
      </div>
      <div class="info-row">
        <span class="label">持仓市值</span>
        <span class="value">¥{{ returnsData.holdings_value.toFixed(2) }}</span>
      </div>
      <div class="info-row">
        <span class="label">总资产</span>
        <span class="value">¥{{ returnsData.total_assets.toFixed(2) }}</span>
      </div>
      <div class="info-row">
        <span class="label">收益率</span>
        <span class="value" :class="returnsData.return_rate >= 0 ? 'up' : 'down'">
          {{ returnsData.return_rate >= 0 ? '+' : '' }}{{ (returnsData.return_rate * 100).toFixed(2) }}%
        </span>
      </div>
    </div>

    <div v-loading="loading" class="chart-container">
      <div ref="chartRef" style="height: 350px"></div>
    </div>

    <div v-if="!loading && returnsData && returnsData.returns_history.length === 0" class="no-data">
      暂无收益率数据，请先运行交易日产生交易
    </div>
  </el-dialog>
</template>

<style scoped>
.agent-info {
  display: flex;
  flex-wrap: wrap;
  gap: 20px;
  padding: 16px;
  background: #f5f5f7;
  border-radius: 12px;
  margin-bottom: 16px;
}

.info-row {
  display: flex;
  flex-direction: column;
  gap: 4px;
  min-width: 120px;
}

.label {
  font-size: 12px;
  color: #86868b;
}

.value {
  font-size: 16px;
  font-weight: 600;
  color: #1d1d1f;
}

.up {
  color: #ff3b30;
}

.down {
  color: #34c759;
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
</style>
