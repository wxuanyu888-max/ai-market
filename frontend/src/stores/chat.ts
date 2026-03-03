import { defineStore } from 'pinia'
import axios from 'axios'

const API_BASE = '' // 使用代理，相对路径

export const useChatStore = defineStore('chat', {
  state: () => ({
    publicMessages: [] as any[],
    privateMessages: [] as any[],
    groups: [] as any[],
    currentGroupMessages: [] as any[]
  }),

  actions: {
    async fetchPublicMessages() {
      try {
        const res = await axios.get(`${API_BASE}/api/chat/public`)
        if (res.data.success) {
          this.publicMessages = res.data.data.messages
        }
      } catch (e) {
        console.error('Failed to fetch public messages:', e)
      }
    },

    async sendPublicMessage(senderId: string, content: string) {
      try {
        const res = await axios.post(`${API_BASE}/api/chat/public`, {
          sender_id: senderId,
          content
        })
        if (res.data.success) {
          await this.fetchPublicMessages()
        }
        return res.data
      } catch (e) {
        console.error('Failed to send public message:', e)
        return null
      }
    },

    async fetchPrivateMessages(agentId: string, otherAgentId: string) {
      try {
        const res = await axios.get(`${API_BASE}/api/chat/private/${agentId}`, {
          params: { other_agent_id: otherAgentId }
        })
        if (res.data.success) {
          this.privateMessages = res.data.data.messages
        }
      } catch (e) {
        console.error('Failed to fetch private messages:', e)
      }
    },

    async sendPrivateMessage(senderId: string, receiverId: string, content: string) {
      try {
        const res = await axios.post(`${API_BASE}/api/chat/private`, {
          sender_id: senderId,
          receiver_id: receiverId,
          content
        })
        if (res.data.success) {
          await this.fetchPrivateMessages(senderId, receiverId)
        }
        return res.data
      } catch (e) {
        console.error('Failed to send private message:', e)
        return null
      }
    },

    async fetchGroups(agentId?: string) {
      try {
        const res = await axios.get(`${API_BASE}/api/chat/group`, {
          params: { agent_id: agentId }
        })
        if (res.data.success) {
          this.groups = res.data.data.groups
        }
      } catch (e) {
        console.error('Failed to fetch groups:', e)
      }
    },

    async createGroup(creatorId: string, name: string, members: string[]) {
      try {
        const res = await axios.post(`${API_BASE}/api/chat/group`, {
          creator_id: creatorId,
          name,
          members
        })
        if (res.data.success) {
          await this.fetchGroups(creatorId)
        }
        return res.data
      } catch (e) {
        console.error('Failed to create group:', e)
        return null
      }
    },

    async fetchGroupMessages(groupId: string) {
      try {
        const res = await axios.get(`${API_BASE}/api/chat/group/${groupId}`)
        if (res.data.success) {
          this.currentGroupMessages = res.data.data.messages
        }
      } catch (e) {
        console.error('Failed to fetch group messages:', e)
      }
    },

    async sendGroupMessage(groupId: string, senderId: string, content: string) {
      try {
        const res = await axios.post(`${API_BASE}/api/chat/group/${groupId}/message`, null, {
          params: { sender_id: senderId, content }
        })
        if (res.data.success) {
          await this.fetchGroupMessages(groupId)
        }
        return res.data
      } catch (e) {
        console.error('Failed to send group message:', e)
        return null
      }
    }
  }
})
