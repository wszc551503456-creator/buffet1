# Wiki 结构规则

## 通用规则

1. 所有页面必须用 Markdown 格式
2. 必须包含 YAML frontmatter
3. 必须使用 `[[双向链接]]` 关联实体
4. 每个实体必须有独立页面

## YAML Frontmatter

```yaml
---
title: "页面标题"
type: letter-summary | interview-summary | concept | company | person | insight | index
date: YYYY-MM-DD
source: "原始文件路径"
tags: [标签1, 标签2]
related: []
created: YYYY-MM-DD
updated: YYYY-MM-DD
---
```

## 6 种页面类型

| 类型 | 目录 | 说明 |
|------|------|------|
| concept | wiki/concepts/ | 投资概念 |
| company | wiki/companies/ | 投资公司 |
| person | wiki/people/ | 关键人物 |
| letter-summary | wiki/letters/ | 股东信摘要 |
| interview-summary | wiki/interviews/ | 访谈摘要 |
| insight | wiki/insights/ | 交叉分析 |

## 摘要页结构

```
# 标题
## 核心要点
## 详细摘要
## 提到的概念
## 提到的公司
## 提到的人物
## 原文金句
```
