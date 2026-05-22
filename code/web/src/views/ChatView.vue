<template>
  <div class="chat-page">
    <div class="breadcrumb">
      <router-link to="/">首页</router-link>
      <span>/</span>
      <span>AI 巴菲特</span>
    </div>

    <div class="hero">
      <h1>🧑‍💼 AI 巴菲特</h1>
      <p>基于巴菲特六十余年投资智慧的智能对话</p>
    </div>

    <div class="chat-container card">
      <!-- 空态 -->
      <div v-if="messages.length === 0" class="empty-state">
        <div class="empty-icon">🎩</div>
        <h3>向 AI 巴菲特提问</h3>
        <p>基于知识库中 200+ 篇原始资料，AI 巴菲特可以回答关于投资理念、企业分析、商业智慧的问题。</p>
        <div class="sample-questions">
          <button
            v-for="q in sampleQuestions"
            :key="q"
            class="sample-btn"
            @click="ask(q)"
          >{{ q }}</button>
        </div>
      </div>

      <!-- 消息列表 -->
      <div v-else class="messages" ref="msgContainer">
        <div
          v-for="(msg, idx) in messages"
          :key="idx"
          :class="['message', msg.role === 'user' ? 'user-msg' : 'ai-msg']"
        >
          <div class="msg-avatar">{{ msg.role === 'user' ? '👤' : '🎩' }}</div>
          <div class="msg-bubble" v-html="msg.rendered"></div>
        </div>
        <div v-if="loading" class="message ai-msg">
          <div class="msg-avatar">🎩</div>
          <div class="msg-bubble thinking">思考中...</div>
        </div>
      </div>

      <!-- 输入区 -->
      <div class="input-area">
        <input
          v-model="input"
          type="text"
          placeholder="输入你的问题..."
          class="chat-input"
          @keyup.enter="send"
          :disabled="loading"
        />
        <button class="btn btn-primary" @click="send" :disabled="loading || !input.trim()">
          发送
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, nextTick, watch } from 'vue'
import MarkdownIt from 'markdown-it'

const md = new MarkdownIt({ html: true, linkify: true, breaks: true })

const messages = ref([])
const input = ref('')
const loading = ref(false)
const msgContainer = ref(null)

const sampleQuestions = [
  '什么是安全边际？为什么它很重要？',
  '巴菲特是如何看待护城河的？',
  '可口可乐的投资故事是怎样的？',
  '巴菲特和芒格的关系如何影响了他的投资？',
]

async function send() {
  const q = input.value.trim()
  if (!q || loading.value) return

  input.value = ''
  messages.value.push({ role: 'user', content: q, rendered: md.render(q) })
  loading.value = true

  // 添加 AI 占位消息
  const aiIdx = messages.value.length
  messages.value.push({ role: 'assistant', content: '', rendered: '' })

  await scrollDown()

  try {
    const res = await fetch('/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message: q }),
    })

    if (!res.ok) throw new Error(`HTTP ${res.status}`)

    const reader = res.body.getReader()
    const decoder = new TextDecoder()
    let buffer = ''

    while (true) {
      const { done, value } = await reader.read()
      if (done) break

      buffer += decoder.decode(value, { stream: true })
      const lines = buffer.split('\n')
      buffer = lines.pop() || ''

      for (const line of lines) {
        if (line.startsWith('data: ')) {
          try {
            const data = JSON.parse(line.slice(6))
            if (data.done) {
              loading.value = false
            } else if (data.text) {
              messages.value[aiIdx].content += data.text
              messages.value[aiIdx].rendered = md.render(messages.value[aiIdx].content)
            }
          } catch {
            // 忽略解析错误
          }
        }
      }
    }
  } catch (e) {
    messages.value[aiIdx].content = `错误: ${e.message}`
    messages.value[aiIdx].rendered = md.render(messages.value[aiIdx].content)
  }

  loading.value = false
  await scrollDown()
}

function ask(q) {
  input.value = q
  send()
}

async function scrollDown() {
  await nextTick()
  if (msgContainer.value) {
    msgContainer.value.scrollTop = msgContainer.value.scrollHeight
  }
}
</script>

<style scoped>
.chat-page {
  max-width: 900px;
  margin: 0 auto;
  padding: 32px 24px;
}

.hero {
  background: linear-gradient(135deg, #191D2B, #1E2438, #252D45);
  border-radius: var(--radius-lg);
  padding: 32px;
  margin-bottom: 24px;
  color: white;
}

.hero h1 {
  font-size: 24px;
  margin-bottom: 8px;
}

.hero p {
  font-size: 14px;
  color: var(--sidebar-text-secondary);
}

.chat-container {
  display: flex;
  flex-direction: column;
  height: calc(100vh - 300px);
  min-height: 500px;
  padding: 0;
  overflow: hidden;
}

.empty-state {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 48px 24px;
  text-align: center;
}

.empty-icon {
  font-size: 56px;
  margin-bottom: 16px;
}

.empty-state h3 {
  font-size: 20px;
  margin-bottom: 8px;
}

.empty-state p {
  font-size: 14px;
  color: var(--text-secondary);
  max-width: 420px;
  margin-bottom: 24px;
}

.sample-questions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  justify-content: center;
  max-width: 500px;
}

.sample-btn {
  padding: 8px 16px;
  background: var(--accent-light);
  color: var(--accent);
  border: 1px solid rgba(59,125,216,0.15);
  border-radius: var(--radius-pill);
  font-size: 13px;
  cursor: pointer;
  transition: all 0.15s ease;
}

.sample-btn:hover {
  background: var(--accent);
  color: white;
}

.messages {
  flex: 1;
  overflow-y: auto;
  padding: 24px;
}

.message {
  display: flex;
  gap: 10px;
  margin-bottom: 20px;
}

.user-msg {
  flex-direction: row-reverse;
}

.msg-avatar {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 18px;
  flex-shrink: 0;
  background: var(--bg-secondary);
}

.msg-bubble {
  max-width: 70%;
  padding: 12px 18px;
  border-radius: 18px;
  font-size: 14px;
  line-height: 1.6;
}

.user-msg .msg-bubble {
  background: var(--accent);
  color: white;
  border-bottom-right-radius: 6px;
}

.ai-msg .msg-bubble {
  background: var(--bg-secondary);
  border-bottom-left-radius: 6px;
}

.msg-bubble.thinking {
  color: var(--text-tertiary);
  font-style: italic;
}

.msg-bubble :deep(p) {
  margin: 6px 0;
}

.msg-bubble :deep(ul), .msg-bubble :deep(ol) {
  padding-left: 20px;
  margin: 6px 0;
}

.msg-bubble :deep(li) {
  margin: 4px 0;
}

.msg-bubble :deep(blockquote) {
  border-left: 2px solid var(--gold);
  padding: 4px 12px;
  margin: 8px 0;
  font-size: 13px;
  opacity: 0.9;
}

.msg-bubble :deep(code) {
  font-size: 13px;
  background: rgba(0,0,0,0.06);
  padding: 1px 4px;
  border-radius: 3px;
}

.msg-bubble :deep(pre) {
  font-size: 13px;
  background: rgba(0,0,0,0.06);
  padding: 12px;
  border-radius: var(--radius-sm);
  overflow-x: auto;
}

.input-area {
  display: flex;
  gap: 10px;
  padding: 16px 24px;
  border-top: 1px solid var(--border-light);
}

.chat-input {
  flex: 1;
  padding: 10px 18px;
  border: 1px solid var(--border);
  border-radius: var(--radius-pill);
  font-size: 14px;
  outline: none;
  transition: all 0.2s ease;
}

.chat-input:focus {
  border-color: var(--accent);
  box-shadow: 0 0 0 3px rgba(59,125,216,0.1);
}
</style>
