<template>
  <div class="category-page">
    <div class="breadcrumb">
      <router-link to="/">首页</router-link>
      <span>/</span>
      <span>{{ categoryLabel }}</span>
    </div>

    <div class="page-header">
      <h1>{{ categoryLabel }}</h1>
      <p class="subtitle">共 {{ filteredPages.length }} 个页面</p>
    </div>

    <div class="search-bar">
      <span class="search-icon">🔍</span>
      <input
        v-model="searchQuery"
        type="text"
        placeholder="搜索..."
        class="search-input"
      />
    </div>

    <div class="page-list">
      <router-link
        v-for="page in displayedPages"
        :key="page.path"
        :to="`/page/${page.category}/${page.slug}`"
        class="page-card"
      >
        <div class="page-card-title">{{ page.title }}</div>
        <div class="page-card-date">{{ page.date?.slice(0, 4) || '' }}</div>
      </router-link>
    </div>

    <div v-if="displayedPages.length === 0" class="empty">
      暂无内容
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { useRoute } from 'vue-router'

const props = defineProps({ wikiIndex: Array })

const route = useRoute()
const searchQuery = ref('')

const typeMap = {
  concept: 'concepts',
  company: 'companies',
  person: 'people',
  interview: 'interviews',
  letter: 'letters',
}

const labelMap = {
  concept: '💡 核心概念',
  company: '🏢 投资公司',
  person: '👤 关键人物',
  interview: '🎤 访谈与演讲',
  letter: '✉️ 股东信',
}

const categoryLabel = computed(() => {
  return labelMap[route.params.type] || route.params.type
})

const filteredPages = computed(() => {
  const cat = typeMap[route.params.type] || route.params.type
  let pages = (props.wikiIndex || []).filter(p => p.category === cat)
  if (searchQuery.value) {
    const q = searchQuery.value.toLowerCase()
    pages = pages.filter(p =>
      p.title.toLowerCase().includes(q) ||
      (p.summary || '').toLowerCase().includes(q)
    )
  }
  return pages
})

const displayedPages = computed(() => filteredPages.value)
</script>

<style scoped>
.category-page {
  max-width: 900px;
  margin: 0 auto;
  padding: 32px 24px;
}

.page-header {
  background: linear-gradient(135deg, #191D2B, #1E2438, #252D45);
  border-radius: var(--radius-lg);
  padding: 40px 32px;
  margin-bottom: 24px;
  color: white;
}

.page-header h1 {
  font-size: 28px;
  margin-bottom: 8px;
}

.subtitle {
  font-size: 14px;
  color: var(--sidebar-text-secondary);
}

.search-bar {
  display: flex;
  align-items: center;
  background: var(--bg-tertiary);
  border-radius: var(--radius-pill);
  padding: 10px 18px;
  margin-bottom: 20px;
  border: 1px solid transparent;
  transition: all 0.2s ease;
}

.search-bar:focus-within {
  border-color: var(--accent);
  box-shadow: 0 0 0 3px rgba(59,125,216,0.12);
}

.search-icon {
  margin-right: 10px;
  font-size: 16px;
}

.search-input {
  flex: 1;
  border: none;
  outline: none;
  font-size: 15px;
  background: transparent;
  color: var(--text-primary);
}

.page-list {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.page-card {
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: var(--bg-tertiary);
  padding: 14px 20px;
  border-radius: var(--radius-sm);
  text-decoration: none;
  color: var(--text-primary);
  transition: all 0.15s ease;
  border: 1px solid transparent;
}

.page-card:hover {
  background: var(--accent-light);
  border-color: rgba(59,125,216,0.12);
  transform: translateX(4px);
}

.page-card-title {
  font-size: 15px;
  font-weight: 500;
}

.page-card-date {
  font-size: 13px;
  color: var(--text-tertiary);
}

.empty {
  text-align: center;
  padding: 60px 0;
  color: var(--text-tertiary);
  font-size: 15px;
}
</style>
