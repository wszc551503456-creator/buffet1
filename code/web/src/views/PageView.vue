<template>
  <div class="pageview" v-if="page">
    <div class="breadcrumb">
      <router-link to="/">首页</router-link>
      <span>/</span>
      <router-link :to="`/category/${categoryType}`">{{ categoryLabel }}</router-link>
      <span>/</span>
      <span>{{ page.title }}</span>
    </div>

    <div class="page-header">
      <span :class="`badge badge-${badgeType}`">{{ typeLabel }}</span>
      <h1>{{ page.title }}</h1>
      <div class="page-date" v-if="page.date">{{ page.date }}</div>
    </div>

    <div class="content-card card">
      <div class="markdown-body" v-html="renderedContent"></div>

      <div v-if="hasSource" class="source-section">
        <div class="source-toggle" @click="showSource = !showSource">
          <span>{{ showSource ? '▼' : '▶' }} 📄 原文全文 — {{ showSource ? '收起' : '展开阅读完整原文' }}</span>
        </div>
        <div v-if="showSource" class="source-content markdown-body" v-html="renderedSource"></div>
      </div>
    </div>
  </div>

  <div v-else class="pageview empty-page">
    <p>加载中...</p>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { useRoute } from 'vue-router'
import MarkdownIt from 'markdown-it'

const md = new MarkdownIt({ html: true, linkify: true, breaks: true })

const route = useRoute()
const page = ref(null)
const showSource = ref(false)
const sourceContent = ref('')
const wikiIndex = ref([])
const titleToPath = ref({})

const categoryType = computed(() => {
  const cat = route.params.category
  const m = { concepts: 'concept', companies: 'company', people: 'person', interviews: 'interview', letters: 'letter' }
  return m[cat] || cat
})

const categoryLabel = computed(() => {
  const m = { concept: '核心概念', company: '投资公司', person: '关键人物', interview: '访谈与演讲', letter: '股东信' }
  return m[categoryType.value] || categoryType.value
})

const badgeType = computed(() => {
  const m = { concept: 'concept', company: 'company', person: 'person', interview: 'interview', letter: 'letter' }
  return m[categoryType.value] || 'concept'
})

const typeLabel = computed(() => {
  const m = { concept: '概念', company: '公司', person: '人物', interview: '访谈', letter: '股东信' }
  return m[categoryType.value] || ''
})

const hasSource = computed(() => {
  return page.value?.source && (categoryType.value === 'interview' || categoryType.value === 'letter')
})

const renderedContent = computed(() => {
  if (!page.value?.content) return ''
  return md.render(wikilinkToLink(page.value.content))
})

const renderedSource = computed(() => {
  if (!sourceContent.value) return ''
  // 过滤掉 > **Source** 和 > **Type** 行
  let text = sourceContent.value
  text = text.split('\n').filter(line => {
    const s = line.trim()
    return !s.startsWith('> **Source') && !s.startsWith('> **Type')
  }).join('\n')
  return md.render(text)
})

function wikilinkToLink(text) {
  return text.replace(/\[\[([^\]]+)\]\]/g, (_match, name) => {
    const mapped = titleToPath.value[name]
    if (mapped) {
      return `[${name}](/page/${mapped.category}/${encodeURIComponent(mapped.slug)})`
    }
    return `[${name}](/category/concept)`
  })
}

async function loadWikiIndex() {
  try {
    const res = await fetch('/data/wiki-index.json')
    const data = await res.json()
    wikiIndex.value = data || []
    const map = {}
    for (const p of wikiIndex.value) {
      if (!map[p.title]) {
        map[p.title] = { category: p.category, slug: p.slug }
      }
    }
    titleToPath.value = map
  } catch { /* ignore */ }
}

async function loadPage() {
  const cat = route.params.category
  const slug = route.params.slug
  try {
    const res = await fetch(`/data/pages/${cat}/${slug}.md`)
    if (res.ok) {
      const text = await res.text()
      const parsed = parseFrontmatter(text)
      page.value = {
        ...parsed,
        slug,
        category: cat,
      }
      // 尝试加载原文
      if (parsed.source) {
        loadSource(parsed.source)
      }
    }
  } catch {
    page.value = { title: slug, content: '页面加载失败' }
  }
}

async function loadSource(sourcePath) {
  try {
    // source 格式如 "interviews/xxx.md"
    const rawPath = sourcePath.replace(/\\/g, '/')
    const res = await fetch(`/data/raw/${rawPath}`)
    if (res.ok) {
      sourceContent.value = await res.text()
    }
  } catch {
    sourceContent.value = ''
  }
}

function parseFrontmatter(text) {
  if (!text.startsWith('---')) {
    return { title: '', content: text }
  }
  const second = text.indexOf('---', 3)
  if (second === -1) return { title: '', content: text }

  const fmText = text.slice(3, second)
  const content = text.slice(second + 3).trim()
  const meta = {}
  fmText.split('\n').forEach(line => {
    const idx = line.indexOf(':')
    if (idx > 0) {
      const key = line.slice(0, idx).trim()
      let val = line.slice(idx + 1).trim()
      val = val.replace(/^["']|["']$/g, '')
      if (val.startsWith('[') && val.endsWith(']')) {
        val = val.slice(1, -1).split(',').map(s => s.trim().replace(/["']/g, ''))
      }
      meta[key] = val
    }
  })
  return { ...meta, content }
}

onMounted(() => {
  loadWikiIndex()
  loadPage()
})
watch(() => route.params.slug, loadPage)
</script>

<style scoped>
.pageview {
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
  margin: 16px 0 8px;
}

.page-date {
  font-size: 13px;
  color: var(--sidebar-text-secondary);
}

.content-card {
  line-height: 1.8;
}

/* Markdown 正文样式 */
.markdown-body :deep(h2) {
  font-size: 20px;
  margin: 32px 0 16px;
  padding-bottom: 8px;
  border-bottom: 1px solid var(--border-light);
}

.markdown-body :deep(h3) {
  font-size: 17px;
  margin: 24px 0 12px;
}

.markdown-body :deep(p) {
  margin: 12px 0;
}

.markdown-body :deep(ul), .markdown-body :deep(ol) {
  padding-left: 24px;
  margin: 12px 0;
}

.markdown-body :deep(li) {
  margin: 6px 0;
}

.markdown-body :deep(blockquote) {
  border-left: 3px solid var(--gold);
  padding: 8px 16px;
  margin: 16px 0;
  background: var(--gold-light);
  border-radius: 0 var(--radius-sm) var(--radius-sm) 0;
  color: var(--text-secondary);
}

.markdown-body :deep(a) {
  color: var(--accent);
}

.markdown-body :deep(strong) {
  font-weight: 600;
}

.source-section {
  margin-top: 32px;
  border-top: 1px solid var(--border-light);
  padding-top: 16px;
}

.source-toggle {
  cursor: pointer;
  color: var(--accent);
  font-size: 14px;
  font-weight: 600;
  padding: 8px 0;
  user-select: none;
}

.source-toggle:hover {
  color: var(--accent-hover);
}

.source-content {
  max-height: 80vh;
  overflow-y: auto;
  margin-top: 16px;
  padding: 24px;
  background: var(--bg-secondary);
  border-radius: var(--radius-sm);
  font-size: 14px;
}

.empty-page {
  text-align: center;
  padding: 80px 0;
  color: var(--text-tertiary);
}
</style>
