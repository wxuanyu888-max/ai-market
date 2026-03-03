<script setup lang="ts">
import { onMounted, onUnmounted, ref } from 'vue'
import { useMarketStore } from '../stores/market'
import StockDetailDialog from '../components/StockDetailDialog.vue'

const store = useMarketStore()
let intervalId: number | null = null

const searchQuery = ref('')
const detailDialogVisible = ref(false)
const selectedStock = ref<{
  id: string
  name: string
  price: number
  initial_price: number
  change_rate: number
} | null>(null)

const filteredStocks = () => {
  if (!searchQuery.value) return store.stocks
  return store.stocks.filter((s: any) =>
    s.id.includes(searchQuery.value) || s.name.includes(searchQuery.value)
  )
}

const handleRowClick = (row: any) => {
  selectedStock.value = {
    id: row.id,
    name: row.name,
    price: row.price,
    initial_price: row.initial_price,
    change_rate: row.change_rate
  }
  detailDialogVisible.value = true
}

onMounted(() => {
  store.fetchStocks()
  // 股票数据变化较慢，改为60秒刷新一次
  intervalId = window.setInterval(() => store.fetchStocks(), 60000)
})

onUnmounted(() => {
  if (intervalId) clearInterval(intervalId)
})
</script>

<template>
  <div class="stocks-page">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>股票行情</span>
          <el-input
            v-model="searchQuery"
            placeholder="搜索股票"
            style="width: 200px"
            size="small"
          />
        </div>
      </template>

      <el-table :data="filteredStocks()" size="small" max-height="600" @row-click="handleRowClick">
        <el-table-column prop="id" label="代码" width="100" />
        <el-table-column prop="name" label="名称" width="120" />
        <el-table-column prop="price" label="当前价" width="100">
          <template #default="{ row }">
            {{ row.price.toFixed(2) }}
          </template>
        </el-table-column>
        <el-table-column prop="initial_price" label="开盘价" width="100">
          <template #default="{ row }">
            {{ row.initial_price.toFixed(2) }}
          </template>
        </el-table-column>
        <el-table-column prop="change_rate" label="涨跌幅" width="100">
          <template #default="{ row }">
            <span :class="row.change_rate >= 0 ? 'positive' : 'negative'">
              {{ (row.change_rate * 100).toFixed(2) }}%
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="total_shares" label="总股数" width="100" />
      </el-table>
    </el-card>

    <StockDetailDialog
      v-model:visible="detailDialogVisible"
      :stock="selectedStock"
    />
  </div>
</template>

<style scoped>
.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.positive {
  color: #f56c6c;
}

.negative {
  color: #67c23a;
}
</style>
