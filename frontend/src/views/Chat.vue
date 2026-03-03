<script setup lang="ts">
import { onMounted, onUnmounted, ref } from 'vue'
import { useChatStore } from '../stores/chat'
import { useMarketStore } from '../stores/market'

const chatStore = useChatStore()
const marketStore = useMarketStore()

let intervalId: number | null = null
const newMessage = ref('')
const senderId = ref('agent_0001')

onMounted(() => {
  chatStore.fetchPublicMessages()
  marketStore.fetchAgents(1, 50)
  // 聊天室消息需要及时更新，改为5秒刷新
  intervalId = window.setInterval(() => {
    chatStore.fetchPublicMessages()
  }, 5000)
})

onUnmounted(() => {
  if (intervalId) clearInterval(intervalId)
})

const sendMessage = async () => {
  if (!newMessage.value.trim()) return
  await chatStore.sendPublicMessage(senderId.value, newMessage.value)
  newMessage.value = ''
}
</script>

<template>
  <div class="chat-page">
    <el-card>
      <template #header>
        <span>公共聊天室</span>
      </template>

      <div class="chat-messages" id="chat-container">
        <div
          v-for="msg in chatStore.publicMessages"
          :key="msg.id"
          class="message"
          :class="{ 'own': msg.sender_id === senderId }"
        >
          <div class="message-header">
            <span class="sender">{{ msg.sender_id }}</span>
            <span class="time">{{ new Date(msg.created_at).toLocaleTimeString() }}</span>
          </div>
          <div class="message-content">{{ msg.content }}</div>
        </div>
      </div>

      <div class="chat-input">
        <el-select v-model="senderId" placeholder="选择发送者" style="width: 150px; margin-right: 10px">
          <el-option
            v-for="agent in marketStore.agents"
            :key="agent.id"
            :label="agent.name"
            :value="agent.id"
          />
        </el-select>
        <el-input
          v-model="newMessage"
          placeholder="输入消息..."
          @keyup.enter="sendMessage"
          style="flex: 1"
        />
        <el-button type="primary" @click="sendMessage" style="margin-left: 10px">发送</el-button>
      </div>
    </el-card>
  </div>
</template>

<style scoped>
.chat-page {
  height: calc(100vh - 120px);
  display: flex;
  flex-direction: column;
}

.chat-messages {
  height: 500px;
  overflow-y: auto;
  padding: 10px;
  background: #f5f7fa;
  border-radius: 4px;
  margin-bottom: 10px;
}

.message {
  margin-bottom: 15px;
  padding: 10px;
  background: #fff;
  border-radius: 4px;
  max-width: 80%;
}

.message.own {
  margin-left: auto;
  background: #e6f7ff;
}

.message-header {
  display: flex;
  justify-content: space-between;
  margin-bottom: 5px;
  font-size: 12px;
}

.sender {
  font-weight: bold;
  color: #409eff;
}

.time {
  color: #909399;
}

.message-content {
  word-break: break-all;
}

.chat-input {
  display: flex;
  align-items: center;
}
</style>
