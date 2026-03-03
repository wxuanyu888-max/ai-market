<script setup lang="ts">
import { onMounted, onUnmounted, ref } from 'vue'
import { useMarketStore } from '../stores/market'

const store = useMarketStore()
let intervalId: number | null = null
const currentPage = ref(1)

const loadTrades = () => {
  store.fetchTrades(currentPage.value, 50)
}

onMounted(() => {
  loadTrades()
  // 交易数据变化频繁，改为10秒刷新
  intervalId = window.setInterval(loadTrades, 10000)
})

onUnmounted(() => {
  if (intervalId) clearInterval(intervalId)
})

const handlePageChange = (page: number) => {
  currentPage.value = page
  loadTrades()
}

const formatTime = (time: string) => {
  return new Date(time).toLocaleString()
}
</script>

<template>
  <div class="trades-page">
    <el-card>
      <template #header>
        <span>交易记录</span>
      </template>

      <el-table :data="store.trades" size="small" max-height="600">
        <el-table-column prop="trade_time" label="时间" width="160">
          <template #default="{ row }">
            {{ formatTime(row.trade_time) }}
          </template>
        </el-table-column>
        <el-table-column prop="buyer_id" label="买方" width="100" />
        <el-table-column prop="seller_id" label="卖方" width="100" />
        <el-table-column prop="stock_id" label="股票" width="100" />
        <el-table-column prop="price" label="成交价" width="80">
          <template #default="{ row }">
            {{ row.price.toFixed(2) }}
          </template>
        </el-table-column>
        <el-table-column prop="quantity" label="数量" width="60" />
        <el-table-column prop="total" label="总额" width="100">
          <template #default="{ row }">
            {{ row.total.toFixed(2) }}
          </template>
        </el-table-column>
      </el-table>

      <el-pagination
        v-model:current-page="currentPage"
        :page-size="50"
        :total="1000"
        layout="total, prev, pager, next"
        style="margin-top: 20px; justify-content: center"
        @current-change="handlePageChange"
      />
    </el-card>
  </div>
</template>

<style scoped>
</style>
