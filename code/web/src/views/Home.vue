<template>
  <div class="home">
    <!-- Hero -->
    <section class="hero">
      <div class="hero-left">
        <h1>曾川-巴菲特知识库</h1>
        <p class="hero-subtitle">
          系统整理沃伦·巴菲特六十余年的投资智慧<br />
          涵盖股东信、访谈演讲、投资概念与经典案例
        </p>
        <div class="hero-buttons">
          <router-link to="/chat" class="btn btn-gold">🧑‍💼 问 AI 巴菲特</router-link>
          <router-link to="/graph" class="btn btn-outline">🕸️ 探索知识图谱</router-link>
        </div>
      </div>
      <div class="hero-right">
        <svg ref="miniGraphSvg" class="mini-graph"></svg>
      </div>
    </section>

    <!-- 统计卡片 -->
    <section class="stats-row">
      <router-link
        v-for="stat in stats"
        :key="stat.label"
        :to="stat.link"
        class="stat-card"
        :style="{ borderTopColor: stat.color }"
      >
        <div class="stat-card-inner">
          <span class="stat-emoji">{{ stat.emoji }}</span>
          <span class="stat-num">{{ stat.count }}</span>
        </div>
        <span class="stat-label">{{ stat.label }}</span>
      </router-link>
    </section>

    <!-- 搜索 -->
    <section class="search-section">
      <div class="search-box">
        <span class="search-icon">🔍</span>
        <input
          v-model="searchQuery"
          type="text"
          placeholder="搜索知识库..."
          class="search-input"
        />
      </div>
      <div v-if="searchQuery && searchResults.length" class="search-results card">
        <router-link
          v-for="r in searchResults.slice(0, 8)"
          :key="r.path"
          :to="`/page/${r.category}/${r.slug}`"
          class="search-result-item"
        >
          <span :class="`badge badge-${badgeType(r.category)}`">{{ r.category }}</span>
          <span class="result-title">{{ r.title }}</span>
          <span class="result-date">{{ r.date?.slice(0, 4) || '' }}</span>
        </router-link>
      </div>
    </section>

    <!-- TOP 15 概念 -->
    <section class="top-section top-concepts">
      <div class="top-header">
        <h2>核心投资概念</h2>
        <span class="top-badge">TOP 15</span>
      </div>
      <div class="chip-container">
        <router-link
          v-for="c in topConcepts"
          :key="c.id"
          :to="`/page/concepts/${encodeURIComponent(c.id)}`"
          class="chip chip-concept"
        >
          <span class="chip-name">{{ c.id }}</span>
          <span class="chip-num chip-num-gold">{{ c.count }}</span>
        </router-link>
      </div>
    </section>

    <!-- TOP 15 公司 -->
    <section class="top-section top-companies">
      <div class="top-header">
        <h2>重要公司</h2>
        <span class="top-badge">TOP 15</span>
      </div>
      <div class="chip-container">
        <router-link
          v-for="c in topCompanies"
          :key="c.id"
          :to="`/page/companies/${encodeURIComponent(c.id)}`"
          class="chip chip-company"
        >
          <span class="chip-name">{{ c.id }}</span>
          <span class="chip-num chip-num-green">{{ c.count }}</span>
        </router-link>
      </div>
    </section>

    <!-- 关键人物 -->
    <section class="card">
      <h2 class="section-title">👤 关键人物</h2>
      <div class="people-grid">
        <router-link
          v-for="p in topPeople"
          :key="p.id"
          :to="`/page/people/${encodeURIComponent(p.id)}`"
          class="person-card"
        >
          <div class="person-avatar" :style="{ background: avatarColor(p.id) }">
            {{ p.id[0] }}
          </div>
          <div class="person-name">{{ p.id }}</div>
          <div class="person-refs">{{ p.count }} 次引用</div>
        </router-link>
      </div>
    </section>

    <!-- 时间线 -->
    <section class="card">
      <h2 class="section-title">📅 时间线 (1957–2025)</h2>
      <div class="timeline" ref="timelineRef">
        <div
          v-for="dot in timelineDots"
          :key="dot.year + dot.type"
          class="tl-dot"
          :style="{
            left: ((dot.year - 1956) / 70 * 100) + '%',
            background: dot.color,
          }"
          :title="dot.label"
        ></div>
      </div>
      <div class="timeline-legend">
        <span><span class="dot" style="background:var(--accent)"></span> 合伙人信</span>
        <span><span class="dot" style="background:var(--color-company)"></span> 股东信</span>
        <span><span class="dot" style="background:var(--color-interview)"></span> 访谈</span>
        <span><span class="dot" style="background:#E8903A"></span> 特别信件</span>
      </div>
    </section>

    <!-- 快速导航 -->
    <section class="card">
      <h2 class="section-title">🧭 快速导航</h2>
      <div class="quick-nav">
        <router-link v-for="nav in quickNavs" :key="nav.label" :to="nav.link" class="quick-nav-btn">
          <span class="nav-emoji">{{ nav.emoji }}</span>
          <span>{{ nav.label }}</span>
        </router-link>
      </div>
    </section>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import * as d3 from 'd3'

const wikiIndex = ref([])
const graphData = ref({ nodes: [], links: [] })
const searchQuery = ref('')
const timelineRef = ref(null)
const miniGraphSvg = ref(null)

// Stats
const stats = computed(() => [
  { emoji: '✉️', count: countByType('letter'), label: '股东信', color: 'var(--color-letter)', link: '/category/letter' },
  { emoji: '💡', count: countByType('concept'), label: '投资概念', color: 'var(--accent)', link: '/category/concept' },
  { emoji: '🏢', count: countByType('company'), label: '投资公司', color: 'var(--color-company)', link: '/category/company' },
  { emoji: '🎤', count: countByType('interview'), label: '访谈与演讲', color: 'var(--color-interview)', link: '/category/interview' },
])

function countByType(type) {
  return wikiIndex.value.filter(p => {
    if (type === 'concept') return p.category === 'concepts'
    if (type === 'company') return p.category === 'companies'
    if (type === 'person') return p.category === 'people'
    if (type === 'letter') return p.category === 'letters'
    if (type === 'interview') return p.category === 'interviews'
    return false
  }).length
}

// TOP entities from graph edge counts
const topConcepts = computed(() => getTopByType('concept', 15))
const topCompanies = computed(() => getTopByType('company', 15))
const topPeople = computed(() => getTopByType('person', 7))

function getTopByType(type, n) {
  const degree = {}
  const { nodes, links } = graphData.value
  links.forEach(l => {
    const sId = typeof l.source === 'object' ? l.source.id : l.source
    const tId = typeof l.target === 'object' ? l.target.id : l.target
    degree[sId] = (degree[sId] || 0) + 1
    degree[tId] = (degree[tId] || 0) + 1
  })

  return nodes
    .filter(n => n.type === type)
    .map(n => ({ id: n.id, count: degree[n.id] || 0 }))
    .sort((a, b) => b.count - a.count)
    .slice(0, n)
}

// Search
const searchResults = computed(() => {
  if (!searchQuery.value) return []
  const q = searchQuery.value.toLowerCase()
  return wikiIndex.value
    .filter(p => p.title.toLowerCase().includes(q) || (p.summary || '').toLowerCase().includes(q))
    .slice(0, 20)
})

function badgeType(cat) {
  const m = { concepts: 'concept', companies: 'company', people: 'person', interviews: 'interview', letters: 'letter' }
  return m[cat] || 'concept'
}

// Quick nav
const quickNavs = [
  { emoji: '💡', label: '核心概念', link: '/category/concept' },
  { emoji: '🏢', label: '投资公司', link: '/category/company' },
  { emoji: '👤', label: '关键人物', link: '/category/person' },
  { emoji: '🎤', label: '访谈与演讲', link: '/category/interview' },
  { emoji: '✉️', label: '股东信', link: '/category/letter' },
  { emoji: '🕸️', label: '知识图谱', link: '/graph' },
]

function avatarColor(name) {
  const colors = ['#3B7DD8', '#47956A', '#C5961B', '#7E5FAD', '#C2604A', '#3E8E8E']
  let hash = 0
  for (let i = 0; i < name.length; i++) hash = name.charCodeAt(i) + ((hash << 5) - hash)
  return colors[Math.abs(hash) % colors.length]
}

// Timeline dots
const timelineDots = computed(() => {
  const dots = []
  const ltrs = wikiIndex.value.filter(p => p.category === 'letters')
  ltrs.forEach(p => {
    const year = parseInt(p.date?.slice(0, 4))
    if (!year || year < 1956) return
    if (p.title?.includes('合伙人')) {
      dots.push({ year, label: p.title, color: 'var(--accent)' })
    } else if (p.title?.includes('特别')) {
      dots.push({ year, label: p.title, color: '#E8903A' })
    } else {
      dots.push({ year, label: p.title, color: 'var(--color-company)' })
    }
  })
  const iviews = wikiIndex.value.filter(p => p.category === 'interviews')
  iviews.forEach(p => {
    const year = parseInt(p.date?.slice(0, 4))
    if (year && year >= 1956) {
      dots.push({ year, label: p.title, color: 'var(--color-interview)' })
    }
  })
  return dots
})

// Mini graph in hero
function drawMiniGraph() {
  if (!miniGraphSvg.value) return
  const svg = d3.select(miniGraphSvg.value)
  svg.selectAll('*').remove()

  const width = 240
  const height = 150
  svg.attr('width', width).attr('height', height)

  const { nodes, links } = graphData.value
  if (!nodes.length) return

  const miniNodes = nodes.filter(n => n.type !== 'unknown').slice(0, 40)
  const nodeIds = new Set(miniNodes.map(n => n.id))
  const miniLinks = links.filter(l => {
    const s = typeof l.source === 'object' ? l.source.id : l.source
    const t = typeof l.target === 'object' ? l.target.id : l.target
    return nodeIds.has(s) && nodeIds.has(t)
  }).slice(0, 60)

  const colorMap = {
    concept: '#3B7DD8',
    company: '#47956A',
    person: '#C5961B',
    interview: '#7E5FAD',
    letter: '#C2604A',
  }

  const simulation = d3.forceSimulation(miniNodes)
    .force('link', d3.forceLink(miniLinks).id(d => d.id).distance(30))
    .force('charge', d3.forceManyBody().strength(-50))
    .force('center', d3.forceCenter(width / 2, height / 2))

  const g = svg.append('g')

  g.append('g')
    .selectAll('line')
    .data(miniLinks)
    .join('line')
    .attr('stroke', 'rgba(255,255,255,0.3)')
    .attr('stroke-width', 0.4)

  g.append('g')
    .selectAll('circle')
    .data(miniNodes)
    .join('circle')
    .attr('r', 2.5)
    .attr('fill', d => colorMap[d.type] || '#fff')
    .attr('stroke', 'transparent')

  simulation.on('tick', () => {
    g.selectAll('line')
      .attr('x1', d => d.source.x)
      .attr('y1', d => d.source.y)
      .attr('x2', d => d.target.x)
      .attr('y2', d => d.target.y)
    g.selectAll('circle')
      .attr('cx', d => d.x)
      .attr('cy', d => d.y)
  })

  setTimeout(() => simulation.stop(), 4000)
}

onMounted(async () => {
  try {
    const [idxRes, graphRes] = await Promise.all([
      fetch('/data/wiki-index.json'),
      fetch('/data/graph.json'),
    ])
    wikiIndex.value = (await idxRes.json()) || []
    graphData.value = (await graphRes.json()) || { nodes: [], links: [] }
  } catch {
    wikiIndex.value = []
    graphData.value = { nodes: [], links: [] }
  }
  drawMiniGraph()
})
</script>

<style scoped>
.home {
  max-width: 1100px;
  margin: 0 auto;
  padding: 32px 24px;
}

/* Hero */
.hero {
  background: linear-gradient(135deg, #191D2B, #1E2438, #252D45);
  border-radius: var(--radius-lg);
  padding: 48px 40px;
  margin-bottom: 32px;
  display: flex;
  align-items: center;
  gap: 40px;
  color: white;
}

.hero-left {
  flex: 1;
}

.hero-left h1 {
  font-size: 24px;
  font-weight: 700;
  margin-bottom: 12px;
}

.hero-subtitle {
  font-size: 13px;
  color: #9BA0B8;
  line-height: 1.8;
  margin-bottom: 24px;
}

.hero-buttons {
  display: flex;
  gap: 12px;
}

.hero-right {
  flex-shrink: 0;
}

.mini-graph {
  display: block;
}

/* 统计卡片 */
.stats-row {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
  margin-bottom: 32px;
}

.stat-card {
  background: var(--bg-tertiary);
  border-radius: var(--radius-md);
  padding: 24px;
  text-decoration: none;
  color: var(--text-primary);
  border-top: 3px solid;
  box-shadow: var(--shadow-sm);
  transition: all 0.2s ease;
  display: block;
}

.stat-card:hover {
  transform: translateY(-2px);
  box-shadow: var(--shadow-md);
}

.stat-card-inner {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 8px;
}

.stat-emoji {
  font-size: 24px;
}

.stat-num {
  font-size: 32px;
  font-weight: 700;
  letter-spacing: -0.02em;
}

.stat-label {
  font-size: 13px;
  color: var(--text-secondary);
}

/* 搜索 */
.search-section {
  margin-bottom: 32px;
}

.search-box {
  display: flex;
  align-items: center;
  background: var(--bg-tertiary);
  border-radius: var(--radius-pill);
  padding: 12px 20px;
  border: 1px solid transparent;
  transition: all 0.2s ease;
}

.search-box:focus-within {
  border-color: var(--accent);
  box-shadow: 0 0 0 3px rgba(59,125,216,0.12);
}

.search-icon {
  font-size: 16px;
  margin-right: 10px;
}

.search-input {
  flex: 1;
  border: none;
  outline: none;
  font-size: 15px;
  background: transparent;
  color: var(--text-primary);
}

.search-results {
  margin-top: 8px;
  position: absolute;
  z-index: 10;
  width: calc(100% - 48px);
  max-width: 1052px;
  max-height: 400px;
  overflow-y: auto;
}

.search-result-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 16px;
  text-decoration: none;
  color: var(--text-primary);
  transition: background 0.1s;
}

.search-result-item:hover {
  background: var(--accent-light);
}

.result-title {
  flex: 1;
  font-size: 14px;
}

.result-date {
  font-size: 12px;
  color: var(--text-tertiary);
}

/* TOP 概念 / 公司 区块 */
.top-section {
  border-radius: var(--radius-lg);
  padding: 28px;
  margin-bottom: 24px;
}

.top-concepts {
  background: #F7F3EC;
}

.top-companies {
  background: #F0F4EF;
}

.top-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 20px;
}

.top-concepts .top-header h2 {
  color: var(--gold-dark);
  font-size: 22px;
  font-weight: 700;
}

.top-companies .top-header h2 {
  color: #3D7A52;
  font-size: 22px;
  font-weight: 700;
}

.top-badge {
  font-size: 13px;
  color: var(--text-tertiary);
  font-weight: 600;
}

.chip-container {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}

.chip {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 8px 16px;
  background: var(--bg-tertiary);
  border: 1px solid #E0DCD5;
  border-radius: var(--radius-pill);
  text-decoration: none;
  color: var(--text-primary);
  font-size: 14px;
  font-weight: 500;
  transition: all 0.15s ease;
}

.chip:hover {
  transform: translateY(-1px);
  box-shadow: var(--shadow-sm);
}

.chip-name {
  font-size: 14px;
}

.chip-num {
  width: 22px;
  height: 22px;
  border-radius: 11px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 11px;
  font-weight: 700;
  color: white;
}

.chip-num-gold {
  background: var(--gold-bright);
}

.chip-num-green {
  background: var(--color-company);
}

/* 人物 */
.section-title {
  font-size: 18px;
  margin-bottom: 20px;
}

.people-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(120px, 1fr));
  gap: 16px;
}

.person-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 20px 12px;
  text-decoration: none;
  color: var(--text-primary);
  border-radius: var(--radius-sm);
  transition: all 0.2s ease;
}

.person-card:hover {
  transform: translateY(-3px);
  background: var(--accent-light);
}

.person-avatar {
  width: 48px;
  height: 48px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
  font-size: 20px;
  font-weight: 700;
  margin-bottom: 10px;
}

.person-name {
  font-size: 14px;
  font-weight: 700;
  margin-bottom: 4px;
}

.person-refs {
  font-size: 11px;
  color: var(--text-tertiary);
}

/* 时间线 */
.timeline {
  position: relative;
  height: 36px;
  margin: 24px 0 16px;
  background: var(--bg-secondary);
  border-radius: 4px;
}

.tl-dot {
  position: absolute;
  top: 50%;
  transform: translate(-50%, -50%);
  width: 8px;
  height: 8px;
  border-radius: 50%;
  cursor: pointer;
  transition: transform 0.15s ease;
}

.tl-dot:hover {
  transform: translate(-50%, -50%) scale(2);
  z-index: 2;
}

.timeline-legend {
  display: flex;
  gap: 16px;
  font-size: 12px;
  color: var(--text-secondary);
}

.timeline-legend .dot {
  display: inline-block;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  margin-right: 4px;
}

/* 快速导航 */
.quick-nav {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 10px;
}

.quick-nav-btn {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 14px 18px;
  border: 1px solid var(--border-light);
  border-radius: var(--radius-sm);
  text-decoration: none;
  color: var(--text-primary);
  font-size: 14px;
  font-weight: 500;
  transition: all 0.15s ease;
}

.quick-nav-btn:hover {
  border-color: var(--accent);
  background: var(--accent-light);
  transform: translateY(-1px);
}

.nav-emoji {
  font-size: 18px;
}

@media (max-width: 768px) {
  .hero {
    flex-direction: column;
    padding: 32px 24px;
  }
  .stats-row {
    grid-template-columns: repeat(2, 1fr);
  }
  .quick-nav {
    grid-template-columns: repeat(2, 1fr);
  }
  .people-grid {
    grid-template-columns: repeat(auto-fill, minmax(90px, 1fr));
  }
}
</style>
