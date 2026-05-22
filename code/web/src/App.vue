<template>
  <div class="app-layout">
    <aside class="sidebar">
      <div class="sidebar-logo">
        <router-link to="/">🎩 曾川-巴菲特知识库</router-link>
      </div>

      <nav class="sidebar-nav">
        <router-link to="/" class="nav-item home-link">
          🏠 知识库首页
        </router-link>

        <div class="nav-label">索引</div>

        <router-link to="/category/concept" class="nav-item">
          <span>💡 核心概念</span>
          <span class="nav-count">{{ counts.concepts }}</span>
        </router-link>
        <router-link to="/category/company" class="nav-item">
          <span>🏢 投资公司</span>
          <span class="nav-count">{{ counts.companies }}</span>
        </router-link>
        <router-link to="/category/person" class="nav-item">
          <span>👤 关键人物</span>
          <span class="nav-count">{{ counts.people }}</span>
        </router-link>

        <div class="nav-label">来源</div>

        <router-link to="/category/interview" class="nav-item">
          <span>🎤 访谈与演讲</span>
          <span class="nav-count">{{ counts.interviews }}</span>
        </router-link>
        <router-link to="/category/letter" class="nav-item">
          <span>✉️ 股东信</span>
          <span class="nav-count">{{ counts.letters }}</span>
        </router-link>

        <div class="nav-label">工具</div>

        <router-link to="/graph" class="nav-item">
          <span>🕸️ 知识图谱</span>
        </router-link>
      </nav>

      <div class="sidebar-footer">
        <router-link to="/chat" class="chat-cta">
          <span>🧑‍💼 AI 巴菲特</span>
          <span class="new-badge">NEW</span>
        </router-link>
      </div>
    </aside>

    <main class="main-content">
      <router-view :wiki-index="wikiIndex" />
    </main>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'

const wikiIndex = ref([])
const counts = ref({
  concepts: 0,
  companies: 0,
  people: 0,
  interviews: 0,
  letters: 0,
})

onMounted(async () => {
  try {
    const res = await fetch('/data/wiki-index.json')
    wikiIndex.value = await res.json()
  } catch {
    wikiIndex.value = []
  }
  try {
    const res = await fetch('/data/counts.json')
    counts.value = await res.json()
  } catch {
    // fallback
    for (const p of wikiIndex.value) {
      const cat = p.category
      if (cat === 'concepts') counts.value.concepts++
      else if (cat === 'companies') counts.value.companies++
      else if (cat === 'people') counts.value.people++
      else if (cat === 'interviews') counts.value.interviews++
      else if (cat === 'letters') counts.value.letters++
    }
  }
})
</script>

<style scoped>
.app-layout {
  display: flex;
  min-height: 100vh;
}

.sidebar {
  width: var(--sidebar-width);
  background: var(--sidebar-bg);
  color: var(--sidebar-text);
  display: flex;
  flex-direction: column;
  position: fixed;
  top: 0;
  left: 0;
  bottom: 0;
  z-index: 100;
  font-size: 15px;
  overflow-y: auto;
}

.sidebar-logo {
  padding: 20px 20px 16px;
}

.sidebar-logo a {
  color: white;
  font-size: 16px;
  font-weight: 700;
  text-decoration: none;
}

.sidebar-nav {
  flex: 1;
  padding: 0 12px;
}

.nav-label {
  font-size: 11px;
  text-transform: uppercase;
  color: var(--sidebar-text-secondary);
  padding: 16px 12px 8px;
  letter-spacing: 0.06em;
}

.nav-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 9px 12px;
  border-radius: var(--radius-sm);
  color: var(--sidebar-text);
  text-decoration: none;
  transition: all 0.15s ease;
  margin-bottom: 2px;
}

.nav-item:hover {
  background: var(--sidebar-hover);
  color: white;
}

.nav-item.router-link-active {
  background: var(--sidebar-active-bg);
  color: var(--sidebar-active);
}

.nav-count {
  font-size: 12px;
  background: rgba(255,255,255,0.08);
  color: var(--sidebar-text-secondary);
  padding: 2px 8px;
  border-radius: 10px;
}

.sidebar-footer {
  padding: 12px;
  border-top: 1px solid var(--sidebar-border);
}

.chat-cta {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 12px;
  background: linear-gradient(135deg, rgba(197,150,27,0.25), rgba(197,150,27,0.12));
  border-radius: var(--radius-sm);
  color: var(--gold);
  text-decoration: none;
  font-weight: 600;
  transition: all 0.2s ease;
}

.chat-cta:hover {
  background: linear-gradient(135deg, rgba(197,150,27,0.35), rgba(197,150,27,0.2));
}

.new-badge {
  font-size: 10px;
  background: var(--accent);
  color: white;
  padding: 1px 6px;
  border-radius: 8px;
  font-weight: 700;
}

.main-content {
  margin-left: var(--sidebar-width);
  flex: 1;
  min-height: 100vh;
}
</style>
