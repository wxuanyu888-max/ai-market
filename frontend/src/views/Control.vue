<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useMarketStore } from '../stores/market'
import { ElMessage } from 'element-plus'

const store = useMarketStore()

const config = ref({
  initial_agents: 100,
  initial_cash: 10000,
  initial_stocks: 100,
  initial_shares: 100,
  initial_price: 100,
  trades_per_day: 20,
  new_agent_threshold: 0.1,
  new_agent_count: 10,
  new_agent_cash: 5000
})

const initializing = ref(false)
const running = ref(false)
const marketStatus = ref<any>(null)

// 获取市场状态
const fetchStatus = async () => {
  try {
    await store.fetchMarketStatus()
    marketStatus.value = store.status
  } catch (e) {
    console.error('获取市场状态失败', e)
  }
}

onMounted(() => {
  fetchStatus()
})

const handleInitialize = async () => {
  initializing.value = true
  try {
    await store.initializeMarket(config.value)
    ElMessage.success('市场初始化成功')
    await fetchStatus()
  } catch (e) {
    ElMessage.error('初始化失败')
  } finally {
    initializing.value = false
  }
}

// 运行一个交易日
const handleRunDay = async () => {
  running.value = true
  try {
    const response = await fetch('/api/market/run_day', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' }
    })
    const result = await response.json()
    
    if (result.success) {
      ElMessage.success(`交易日结束：成交 ${result.data.trades_count} 笔，新引入 ${result.data.new_agents} 个 Agent`)
    } else {
      ElMessage.error(result.error?.message || '运行失败')
    }
    await fetchStatus()
  } catch (e) {
    ElMessage.error('运行交易日失败')
  } finally {
    running.value = false
  }
}
</script>

<template>
  <div class="control-page">
    <el-card>
      <template #header>
        <span>市场控制面板</span>
      </template>

      <el-form :model="config" label-width="150px">
        <el-form-item label="初始Agent数量">
          <el-input-number v-model="config.initial_agents" :min="1" :max="1000" />
        </el-form-item>
        <el-form-item label="初始资金">
          <el-input-number v-model="config.initial_cash" :min="1000" :max="100000" :step="1000" />
        </el-form-item>
        <el-form-item label="股票数量">
          <el-input-number v-model="config.initial_stocks" :min="1" :max="1000" />
        </el-form-item>
        <el-form-item label="每只股票股数">
          <el-input-number v-model="config.initial_shares" :min="1" :max="10000" :step="100" />
        </el-form-item>
        <el-form-item label="初始价格">
          <el-input-number v-model="config.initial_price" :min="1" :max="10000" :step="10" />
        </el-form-item>
        <el-form-item label="每日撮合次数">
          <el-input-number v-model="config.trades_per_day" :min="1" :max="100" />
        </el-form-item>
        <el-form-item label="新Agent触发涨幅">
          <el-input-number v-model="config.new_agent_threshold" :min="0.01" :max="1" :step="0.01" />
        </el-form-item>
        <el-form-item label="每次引入数量">
          <el-input-number v-model="config.new_agent_count" :min="1" :max="100" />
        </el-form-item>
        <el-form-item label="新Agent初始资金">
          <el-input-number v-model="config.new_agent_cash" :min="1000" :max="100000" :step="1000" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="handleInitialize" :loading="initializing">
            初始化市场
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 交易日控制 -->
    <el-card style="margin-top: 20px" v-if="marketStatus">
      <template #header>
        <span>交易日控制 - 第 {{ marketStatus.day }} 天</span>
      </template>
      <el-descriptions :column="2" border>
        <el-descriptions-item label="当前交易日">{{ marketStatus.day }}</el-descriptions-item>
        <el-descriptions-item label="Agent数量">{{ marketStatus.total_agents }}</el-descriptions-item>
        <el-descriptions-item label="当前市值">{{ marketStatus.total_market_value.toFixed(2) }} 元</el-descriptions-item>
        <el-descriptions-item label="累计涨幅">{{ (marketStatus.change_rate_cumulative * 100).toFixed(2) }}%</el-descriptions-item>
      </el-descriptions>
      <div style="margin-top: 20px">
        <el-button type="success" @click="handleRunDay" :loading="running" :disabled="!marketStatus || marketStatus.total_agents === 0">
          运行一个交易日
        </el-button>
      </div>
    </el-card>
  </div>
</template>

<style scoped>
.control-page {
  max-width: 600px;
}
</style>
