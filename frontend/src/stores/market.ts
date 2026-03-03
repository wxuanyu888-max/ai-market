import { defineStore } from 'pinia'
import axios from 'axios'

const API_BASE = '' // 使用代理，相对路径

export const useMarketStore = defineStore('market', {
  state: () => ({
    status: {
      day: 0,
      total_agents: 0,
      total_stocks: 0,
      total_market_value: 0,
      initial_market_value: 0,
      prev_market_value: 0,
      change_rate: 0,
      change_rate_cumulative: 0,
      is_running: false
    },
    stocks: [] as any[],
    agents: [] as any[],
    trades: [] as any[],
    loading: false
  }),

  getters: {
    marketStatus(): any {
      return this.status
    }
  },

  actions: {
    async initializeMarket(params: any) {
      this.loading = true
      try {
        const res = await axios.post(`${API_BASE}/api/market/initialize`, params)
        await this.fetchMarketStatus()
        return res.data
      } finally {
        this.loading = false
      }
    },

    async fetchMarketStatus() {
      try {
        const res = await axios.get(`${API_BASE}/api/market/status`)
        if (res.data.success) {
          this.status = res.data.data
        }
      } catch (e) {
        console.error('Failed to fetch market status:', e)
      }
    },

    async fetchStocks() {
      try {
        const res = await axios.get(`${API_BASE}/api/market/stocks`)
        if (res.data.success) {
          this.stocks = res.data.data
        }
      } catch (e) {
        console.error('Failed to fetch stocks:', e)
      }
    },

    async fetchAgents(page = 1, limit = 20) {
      try {
        const res = await axios.get(`${API_BASE}/api/market/agents`, { params: { page, limit } })
        if (res.data.success) {
          this.agents = res.data.data
        }
      } catch (e) {
        console.error('Failed to fetch agents:', e)
      }
    },

    async fetchTrades(page = 1, limit = 50) {
      try {
        const res = await axios.get(`${API_BASE}/api/trades`, { params: { page, limit } })
        if (res.data.success) {
          this.trades = res.data.data
        }
      } catch (e) {
        console.error('Failed to fetch trades:', e)
      }
    },

    async createOrder(order: any) {
      try {
        const res = await axios.post(`${API_BASE}/api/orders`, order)
        return res.data
      } catch (e: any) {
        return e.response?.data || { success: false, error: { message: 'Unknown error' } }
      }
    },

    async getAgentDecision(agentId: string) {
      try {
        const res = await axios.post(`${API_BASE}/api/agent/decision`, { agent_id: agentId })
        return res.data
      } catch (e) {
        console.error('Failed to get agent decision:', e)
        return null
      }
    },

    async agentAction(agentId: string, action: any) {
      try {
        const res = await axios.post(`${API_BASE}/api/agent/action`, null, {
          params: { agent_id: agentId, action }
        })
        return res.data
      } catch (e) {
        console.error('Failed to execute agent action:', e)
        return null
      }
    }
  }
})
