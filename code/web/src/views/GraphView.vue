<template>
  <div class="graph-page">
    <div class="breadcrumb">
      <router-link to="/">首页</router-link>
      <span>/</span>
      <span>知识图谱</span>
    </div>

    <div class="hero">
      <h1>🕸️ 知识图谱</h1>
      <p>
        <span class="stat">🟢 {{ nodes.length }} 个节点</span>
        <span class="stat">🔗 {{ links.length }} 条连接</span>
      </p>
    </div>

    <div class="legend">
      <span class="legend-item"><span class="dot" style="background:var(--color-concept)"></span> 概念</span>
      <span class="legend-item"><span class="dot" style="background:var(--color-company)"></span> 公司</span>
      <span class="legend-item"><span class="dot" style="background:var(--color-person)"></span> 人物</span>
      <span class="legend-item"><span class="dot" style="background:var(--color-interview)"></span> 访谈</span>
      <span class="legend-item"><span class="dot" style="background:var(--color-letter)"></span> 信件</span>
    </div>

    <div class="card graph-container-wrapper">
      <svg ref="svgRef"></svg>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import * as d3 from 'd3'

const router = useRouter()
const svgRef = ref(null)
const nodes = ref([])
const links = ref([])

const colorMap = {
  concept: '#3B7DD8',
  company: '#47956A',
  person: '#C5961B',
  interview: '#7E5FAD',
  letter: '#C2604A',
  unknown: '#999',
}

const sizeMap = {
  unknown: 3,
}

function getNodeSize(d) {
  return sizeMap[d.type] || 6
}

onMounted(async () => {
  try {
    const res = await fetch('/data/graph.json')
    const data = await res.json()
    nodes.value = data.nodes || []
    links.value = data.links || []
  } catch {
    nodes.value = []
    links.value = []
  }

  if (!svgRef.value || nodes.value.length === 0) return

  const container = svgRef.value.parentElement
  const width = container.clientWidth - 48
  const height = Math.max(window.innerHeight - 320, 500)

  const svg = d3.select(svgRef.value)
    .attr('width', width)
    .attr('height', height)

  svg.selectAll('*').remove()

  const g = svg.append('g')

  // Zoom
  const zoom = d3.zoom()
    .scaleExtent([0.2, 5])
    .on('zoom', (event) => {
      g.attr('transform', event.transform)
    })
  svg.call(zoom)

  // 初始居中
  svg.call(zoom.transform, d3.zoomIdentity.translate(width / 2, height / 2))

  // 过滤只保留有连接的节点（减少渲染压力），但保留主要节点
  const linkedIds = new Set()
  links.value.forEach(l => {
    linkedIds.add(typeof l.source === 'object' ? l.source.id : l.source)
    linkedIds.add(typeof l.target === 'object' ? l.target.id : l.target)
  })

  let graphNodes = nodes.value.filter(n => linkedIds.has(n.id) || n.type !== 'unknown')
  // 限制节点数量防止性能问题
  if (graphNodes.length > 600) {
    const topIds = new Set()
    // 按连接数排序取 top 600
    const degree = {}
    links.value.forEach(l => {
      const s = typeof l.source === 'object' ? l.source.id : l.source
      const t = typeof l.target === 'object' ? l.target.id : l.target
      degree[s] = (degree[s] || 0) + 1
      degree[t] = (degree[t] || 0) + 1
    })
    graphNodes.sort((a, b) => (degree[b.id] || 0) - (degree[a.id] || 0))
    graphNodes = graphNodes.slice(0, 600)
    // 重新计算相关连接
    const nodeIds = new Set(graphNodes.map(n => n.id))
    links.value = links.value.filter(l => {
      const s = typeof l.source === 'object' ? l.source.id : l.source
      const t = typeof l.target === 'object' ? l.target.id : l.target
      return nodeIds.has(s) && nodeIds.has(t)
    })
  }

  const simulation = d3.forceSimulation(graphNodes)
    .force('link', d3.forceLink(links.value).id(d => d.id).distance(60))
    .force('charge', d3.forceManyBody().strength(-120))
    .force('center', d3.forceCenter(0, 0))
    .force('collision', d3.forceCollide(12))

  const link = g.append('g')
    .selectAll('line')
    .data(links.value)
    .join('line')
    .attr('stroke', '#E5E5EA')
    .attr('stroke-width', 0.5)
    .attr('stroke-opacity', 0.4)

  const node = g.append('g')
    .selectAll('circle')
    .data(graphNodes)
    .join('circle')
    .attr('r', d => getNodeSize(d))
    .attr('fill', d => colorMap[d.type] || colorMap.unknown)
    .attr('stroke', 'white')
    .attr('stroke-width', 1.5)
    .attr('cursor', 'pointer')
    .on('click', (_event, d) => {
      if (d.type && d.type !== 'unknown') {
        const cmap = { concept: 'concepts', company: 'companies', person: 'people', interview: 'interviews', letter: 'letters' }
        const cat = cmap[d.type] || d.type
        router.push(`/page/${cat}/${encodeURIComponent(d.id)}`)
      }
    })
    .call(d3.drag()
      .on('start', (event, d) => {
        if (!event.active) simulation.alphaTarget(0.3).restart()
        d.fx = d.x
        d.fy = d.y
      })
      .on('drag', (event, d) => {
        d.fx = event.x
        d.fy = event.y
      })
      .on('end', (event, d) => {
        if (!event.active) simulation.alphaTarget(0)
        d.fx = null
        d.fy = null
      })
    )

  const label = g.append('g')
    .selectAll('text')
    .data(graphNodes.filter(d => d.type !== 'unknown'))
    .join('text')
    .text(d => d.id.length > 12 ? d.id.slice(0, 12) + '...' : d.id)
    .attr('font-size', 9)
    .attr('fill', '#999')
    .attr('text-anchor', 'middle')
    .attr('dx', 0)
    .attr('dy', d => -getNodeSize(d) - 4)
    .style('pointer-events', 'none')

  simulation.on('tick', () => {
    link
      .attr('x1', d => d.source.x)
      .attr('y1', d => d.source.y)
      .attr('x2', d => d.target.x)
      .attr('y2', d => d.target.y)

    node
      .attr('cx', d => d.x)
      .attr('cy', d => d.y)

    label
      .attr('x', d => d.x)
      .attr('y', d => d.y)
  })

  // 4秒后停止模拟
  setTimeout(() => {
    simulation.stop()
  }, 4000)
})
</script>

<style scoped>
.graph-page {
  max-width: 1200px;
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
  margin-bottom: 12px;
}

.stat {
  font-size: 14px;
  color: var(--sidebar-text-secondary);
  margin-right: 20px;
}

.legend {
  display: flex;
  gap: 16px;
  margin-bottom: 16px;
  padding: 0 4px;
  font-size: 13px;
  color: var(--text-secondary);
}

.legend-item {
  display: flex;
  align-items: center;
  gap: 6px;
}

.dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  display: inline-block;
}

.graph-container-wrapper {
  padding: 24px;
  overflow: hidden;
}

.graph-container-wrapper :deep(svg) {
  display: block;
}
</style>
