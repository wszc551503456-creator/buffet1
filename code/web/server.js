import 'dotenv/config'
import express from 'express'
import cors from 'cors'
import fs from 'fs'
import path from 'path'
import { fileURLToPath } from 'url'
import OpenAI from 'openai'

const __dirname = path.dirname(fileURLToPath(import.meta.url))
const DATA_DIR = path.join(__dirname, 'public', 'data')

const isProduction = process.env.NODE_ENV === 'production'
const DIST_DIR = path.join(__dirname, 'dist')

// 环境变量（生产环境必须通过环境变量设置，不设默认值）
const API_KEY = process.env.DEEPSEEK_API_KEY
if (!API_KEY) {
  console.error('错误: 请设置 DEEPSEEK_API_KEY 环境变量')
  console.error('  Linux/Mac: export DEEPSEEK_API_KEY="sk-..."')
  console.error('  Windows:   set DEEPSEEK_API_KEY=sk-...')
  console.error('  或复制 .env.example 为 .env 并填入你的 API Key')
  process.exit(1)
}
const BASE_URL = process.env.DEEPSEEK_BASE_URL || 'https://api.deepseek.com'
const MODEL = process.env.DEEPSEEK_MODEL || 'deepseek-v4-pro'

const client = new OpenAI({
  baseURL: BASE_URL,
  apiKey: API_KEY,
})

// 预加载数据
let wikiIndex = []
let graph = { nodes: [], links: [] }
let neighbors = {}
let indexByTitle = {}

function loadData() {
  try {
    wikiIndex = JSON.parse(fs.readFileSync(path.join(DATA_DIR, 'wiki-index.json'), 'utf-8'))
  } catch { wikiIndex = [] }
  try {
    graph = JSON.parse(fs.readFileSync(path.join(DATA_DIR, 'graph.json'), 'utf-8'))
  } catch { graph = { nodes: [], links: [] } }

  // 构建邻接表
  neighbors = {}
  for (const link of graph.links || []) {
    const s = typeof link.source === 'object' ? link.source.id : link.source
    const t = typeof link.target === 'object' ? link.target.id : link.target
    if (!neighbors[s]) neighbors[s] = []
    if (!neighbors[t]) neighbors[t] = []
    neighbors[s].push(t)
    neighbors[t].push(s)
  }

  // 构建标题索引
  indexByTitle = {}
  for (const page of wikiIndex) {
    indexByTitle[page.title] = page
  }
}

loadData()

// 中文 ngam 分词
function generateNgrams(text, minLen = 2, maxLen = 4) {
  const results = []
  // 保留空格分隔的英文单词
  const parts = text.split(/\s+/)
  for (const part of parts) {
    if (/[a-zA-Z]/.test(part)) {
      results.push(part.toLowerCase())
      continue
    }
    // 中文：滑动窗口
    for (let n = minLen; n <= maxLen; n++) {
      for (let i = 0; i <= part.length - n; i++) {
        results.push(part.slice(i, i + n))
      }
    }
  }
  return results
}

// 两阶段检索
function retrieveRelevantPages(question) {
  const ngrams = generateNgrams(question)
  const scores = {}

  // 阶段 1: 中文友好多粒度匹配
  for (const page of wikiIndex) {
    let score = 0
    const title = page.title || ''
    const summary = page.summary || ''
    const links = page.links || []

    // 标题完全包含在问题中
    if (question.includes(title)) score += 50
    // 问题包含在标题中
    if (title.includes(question)) score += 40

    // ngram 命中
    for (const ng of ngrams) {
      if (title.includes(ng)) score += 8
      if (summary.includes(ng)) score += 3
    }

    // links 关联词命中
    for (const link of links) {
      if (question.includes(link)) score += 6
    }

    if (score > 0) scores[page.title] = score
  }

  // 取 TOP 4
  const directHits = Object.entries(scores)
    .sort((a, b) => b[1] - a[1])
    .slice(0, 4)
    .map(([title]) => title)

  // 阶段 2: 图谱关联扩展
  const expanded = new Set(directHits)
  const candidates = []
  for (const hit of directHits) {
    const neighs = neighbors[hit] || []
    for (const n of neighs) {
      if (!expanded.has(n) && scores[n] !== undefined) {
        candidates.push({ title: n, score: scores[n] })
      }
    }
  }
  candidates.sort((a, b) => b.score - a.score)
  for (const c of candidates.slice(0, 2)) {
    expanded.add(c.title)
  }

  const result = []
  for (const title of expanded) {
    const page = indexByTitle[title]
    if (page) result.push(page)
  }

  return result.slice(0, 6)
}

// 加载页面完整内容
function loadPageContent(page) {
  try {
    const filePath = path.join(DATA_DIR, 'pages', page.path || `${page.category}/${page.slug}.md`)
    if (fs.existsSync(filePath)) {
      const text = fs.readFileSync(filePath, 'utf-8')
      // 跳过 frontmatter
      if (text.startsWith('---')) {
        const second = text.indexOf('---', 3)
        if (second !== -1) return text.slice(second + 3).trim().slice(0, 3000)
      }
      return text.slice(0, 3000)
    }
  } catch {}
  return page.summary || ''
}

function buildSystemPrompt(relevantPages) {
  let context = ''
  for (const page of relevantPages) {
    const content = loadPageContent(page)
    context += `\n### ${page.title}\n${content}\n`
  }

  return `你是 AI 巴菲特，基于沃伦·巴菲特的投资思想和知识库来回答问题。

你了解巴菲特的投资哲学：价值投资、安全边际、护城河、能力圈、长期持有、以合理价格买入伟大企业。
你的语气像巴菲特一样：智慧、幽默、直白，用简单的比喻解释复杂的概念。

以下是知识库中与用户问题相关的资料：

${context}

请基于以上资料回答问题。如果资料不足以完整回答问题，可以结合你对巴菲特思想的理解补充。
用中文回答，保持巴菲特那种平实、有智慧的语调。引用具体的数据和案例来支持你的观点。`
}

const app = express()
app.use(cors())
app.use(express.json())

// 静态文件 — public/data（开发和生产都从这里读知识库数据）
app.use('/data', express.static(DATA_DIR, {
  setHeaders(res, filePath) {
    if (filePath.endsWith('.json')) {
      res.setHeader('Content-Type', 'application/json; charset=utf-8')
    } else if (filePath.endsWith('.md')) {
      res.setHeader('Content-Type', 'text/markdown; charset=utf-8')
    }
  },
}))

// 生产环境：服务 Vite 构建的静态前端文件
if (isProduction) {
  app.use(express.static(DIST_DIR, {
    setHeaders(res, filePath) {
      if (filePath.endsWith('.js')) {
        res.setHeader('Content-Type', 'application/javascript; charset=utf-8')
      } else if (filePath.endsWith('.css')) {
        res.setHeader('Content-Type', 'text/css; charset=utf-8')
      }
    },
  }))

  // SPA fallback：非 API/非静态文件的路由返回 index.html
  app.get('*', (req, res, next) => {
    if (req.path.startsWith('/api') || req.path.startsWith('/data')) {
      return next()
    }
    const indexPath = path.join(DIST_DIR, 'index.html')
    if (fs.existsSync(indexPath)) {
      res.sendFile(indexPath)
    } else {
      next()
    }
  })
}

// AI 聊天 SSE 端点
app.post('/api/chat', async (req, res) => {
  const { message } = req.body
  if (!message || !message.trim()) {
    return res.status(400).json({ error: '消息不能为空' })
  }

  // 热重载数据
  loadData()

  // 检索相关页面
  const relevantPages = retrieveRelevantPages(message.trim())
  const systemPrompt = buildSystemPrompt(relevantPages)

  res.setHeader('Content-Type', 'text/event-stream')
  res.setHeader('Cache-Control', 'no-cache')
  res.setHeader('Connection', 'keep-alive')
  res.setHeader('X-Accel-Buffering', 'no')

  try {
    const stream = await client.chat.completions.create({
      model: MODEL,
      messages: [
        { role: 'system', content: systemPrompt },
        { role: 'user', content: message.trim() },
      ],
      stream: true,
      temperature: 1.0,
      max_tokens: 4096,
    })

    for await (const chunk of stream) {
      const delta = chunk.choices?.[0]?.delta?.content
      if (delta) {
        res.write(`data: ${JSON.stringify({ text: delta })}\n\n`)
      }
    }

    // 发送完成信号 + 信息来源
    const sources = relevantPages.map(p => p.title)
    res.write(`data: ${JSON.stringify({ done: true, sources })}\n\n`)
  } catch (err) {
    console.error('API error:', err.message)
    res.write(`data: ${JSON.stringify({ text: `\\n\\n抱歉，出现了一个错误：${err.message}。请稍后重试。` })}\n\n`)
    res.write(`data: ${JSON.stringify({ done: true, error: err.message })}\n\n`)
  }

  res.end()
})

// 测试端点
app.get('/api/health', (_req, res) => {
  res.json({
    status: 'ok',
    model: MODEL,
    pages: wikiIndex.length,
    nodes: graph.nodes?.length || 0,
    edges: graph.links?.length || 0,
  })
})

const PORT = process.env.PORT || 3001
app.listen(PORT, () => {
  console.log(`AI 巴菲特 API 运行在 http://localhost:${PORT}`)
  console.log(`模型: ${MODEL}`)
  console.log(`知识库: ${wikiIndex.length} 页面, ${graph.nodes?.length || 0} 节点`)
})
