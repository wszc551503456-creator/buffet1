# 曾川-巴菲特知识库

基于 Andrej Karpathy 的 LLM Wiki 模式，构建巴菲特投资思想知识图谱网站。

核心理念：不做每次从零检索的传统 RAG，而是让 LLM **预编译知识**成结构化 Wiki，查询时直接使用已编译好的知识回答。

## 工作流
- **Claude Code** = 程序员：写代码、生成/维护 Markdown 页面
- **Obsidian** = 查看器：打开 wiki/ 文件夹，利用关系图谱查看知识网络全貌

## 技术栈
- 知识库：Markdown + YAML frontmatter + [[双向链接]]
- 前端：Vue 3 + Vite + D3.js + markdown-it
- 后端：Express + DeepSeek API (deepseek-v4-pro) + SSE 流式输出
- 脚本：Python (openai SDK)

## 启动

```bash
cd code/web
python scripts/build-data.py
npm install
npm run dev               # 一键启动后端 :3001 + 前端 :5176
```
