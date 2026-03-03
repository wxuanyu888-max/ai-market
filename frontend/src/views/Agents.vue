<script setup lang="ts">
import { onMounted, onUnmounted, ref } from 'vue'
import { useMarketStore } from '../stores/market'
import AgentDetailDialog from '../components/AgentDetailDialog.vue'

const store = useMarketStore()
let intervalId: number | null = null
const currentPage = ref(1)

const detailDialogVisible = ref(false)
const selectedAgent = ref<{
  id: string
  name: string
} | null>(null)

const loadAgents = () => {
  store.fetchAgents(currentPage.value, 20)
}

const handleRowClick = (row: any) => {
  selectedAgent.value = {
    id: row.id,
    name: row.name
  }
  detailDialogVisible.value = true
}

// 计算收益率
const calculateReturnRate = (agent: any) => {
  if (!agent.initial_cash || agent.initial_cash === 0) return 0
  return (agent.total_assets - agent.initial_cash) / agent.initial_cash
}

onMounted(() => {
  loadAgents()
  // Agent数据变化较慢，改为60秒刷新一次
  intervalId = window.setInterval(loadAgents, 60000)
})

onUnmounted(() => {
  if (intervalId) clearInterval(intervalId)
})

const handlePageChange = (page: number) => {
  currentPage.value = page
  loadAgents()
}
</script>

<template>
  <div class="agents-page">
    <el-card>
      <template #header>
        <span>Agent列表</span>
      </template>

      <el-table :data="store.agents" size="small" max-height="600" @row-click="handleRowClick">
        <el-table-column prop="id" label="ID" width="120" />
        <el-table-column prop="name" label="名称" width="120" />
        <el-table-column prop="cash" label="可用资金" width="120">
          <template #default="{ row }">
            {{ (row.cash || 0).toFixed(2) }}
          </template>
        </el-table-column>
        <el-table-column prop="frozen_cash" label="冻结资金" width="100">
          <template #default="{ row }">
            {{ (row.frozen_cash || 0).toFixed(2) }}
          </template>
        </el-table-column>
        <el-table-column label="持仓" width="150">
          <template #default="{ row }">
            <span v-if="Object.keys(row.holdings).length === 0">-</span>
            <span v-else>{{ Object.keys(row.holdings).length }}只股票</span>
          </template>
        </el-table-column>
        <el-table-column prop="total_assets" label="总资产" width="120">
          <template #default="{ row }">
            {{ (row.total_assets || 0).toFixed(2) }}
          </template>
        </el-table-column>
        <el-table-column label="收益率" width="100">
          <template #default="{ row }">
            <span :class="calculateReturnRate(row) >= 0 ? 'positive' : 'negative'">
              {{ calculateReturnRate(row) >= 0 ? '+' : '' }}{{ (calculateReturnRate(row) * 100).toFixed(2) }}%
            </span>
          </template>
        </el-table-column>
      </el-table>

      <el-pagination
        v-model:current-page="currentPage"
        :page-size="20"
        :total="store.marketStatus.total_agents"
        layout="total, prev, pager, next"
        style="margin-top: 20px; justify-content: center"
        @current-change="handlePageChange"
      />
    </el-card>

    <AgentDetailDialog
      v-model:visible="detailDialogVisible"
      :agent="selectedAgent"
    />
  </div>
</template>

<style scoped>
:deep(.el-table__row) {
  cursor: pointer;
}

:deep(.el-table__row:hover) {
  background-color: #f5f5f7;
}

.positive {
  color: #ff3b30;
}

.negative {
  color: #34c759;
}
</style>
