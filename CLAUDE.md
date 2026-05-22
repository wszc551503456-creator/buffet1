# 曾川-巴菲特知识库

## 项目概述
基于 LLM Wiki 模式的巴菲特投资思想知识图谱网站。核心理念：让 AI 预编译原始资料为结构化 Wiki，查询时直接使用已编译知识。

## 技术栈
- **知识库**: Markdown + YAML frontmatter + [[双向链接]]
- **前端**: Vue 3 + Vite + D3.js + markdown-it
- **后端**: Express + DeepSeek API (deepseek-v4-pro) + SSE 流式
- **脚本**: Python (openai SDK)

## 目录约定
- `raw/` — 原始数据（只读）
- `wiki/` — 结构化知识页面（LLM 生成和维护）
- `code/` — Python 脚本 + Web 前后端

## 启动
```bash
cd code/web
python scripts/build-data.py   # 从 wiki/ 生成前端 JSON（数据变更后需重新运行）
npm install
npm run dev                    # 一键启动后端 :3001 + 前端 :5176
```
访问 http://localhost:5176

## 常用操作
- 添加新原始资料 → `raw/` 对应子目录 → 运行 `python code/ingest.py --file <path>` 生成摘要
- 批量转换 → `python code/convert_existing.py`
- 更新数据 → `python scripts/build-data.py && python ../update_index.py`

## 设计系统
深邃蓝金配色：侧边栏 #191D2B，页面底色 #E8E6E1，强调色 #3B7DD8（蓝）/ #C5961B（金）
