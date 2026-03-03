import { createRouter, createWebHistory } from 'vue-router'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/',
      name: 'Dashboard',
      component: () => import('../views/Dashboard.vue')
    },
    {
      path: '/stocks',
      name: 'Stocks',
      component: () => import('../views/Stocks.vue')
    },
    {
      path: '/agents',
      name: 'Agents',
      component: () => import('../views/Agents.vue')
    },
    {
      path: '/chat',
      name: 'Chat',
      component: () => import('../views/Chat.vue')
    },
    {
      path: '/trades',
      name: 'Trades',
      component: () => import('../views/Trades.vue')
    },
    {
      path: '/control',
      name: 'Control',
      component: () => import('../views/Control.vue')
    }
  ]
})

export default router
