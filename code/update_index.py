#!/usr/bin/env python3
"""扫描 wiki/ 所有页面，重新生成 index.md（按分类组织的表格目录）。"""

import os
import sys
from pathlib import Path
from datetime import date

WIKI_DIR = Path(__file__).resolve().parent.parent / "wiki"

CATEGORY_INFO = {
    "concepts": ("💡 核心概念", "concept"),
    "companies": ("🏢 投资公司", "company"),
    "people": ("👤 关键人物", "person"),
    "interviews": ("🎤 访谈与演讲", "interview-summary"),
    "letters": ("✉️ 股东信", "letter-summary"),
    "insights": ("🔍 交叉分析", "insight"),
}


def scan_wiki_pages():
    """扫描 wiki/ 下所有 .md 文件（排除 SCHEMA.md, README.md, index.md, log.md）。"""
    pages = []
    excluded = {"SCHEMA.md", "README.md", "index.md", "log.md"}
    for subdir_name, (label, ptype) in CATEGORY_INFO.items():
        d = WIKI_DIR / subdir_name
        if not d.exists():
            continue
        for fp in sorted(d.glob("*.md")):
            if fp.name in excluded:
                continue
            title, date_str = extract_meta(fp)
            pages.append({
                "title": title or fp.stem,
                "type": ptype,
                "category": subdir_name,
                "date": date_str or "",
                "path": f"{subdir_name}/{fp.name}",
            })
    return pages


def extract_meta(filepath):
    """从 YAML frontmatter 提取 title 和 date。"""
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            content = f.read()
    except Exception:
        return None, None
    title = None
    date_str = None
    lines = content.split("\n")
    in_fm = False
    for line in lines:
        if line.strip() == "---":
            if not in_fm:
                in_fm = True
                continue
            else:
                break
        if in_fm:
            if line.startswith("title:"):
                title = line.split(":", 1)[1].strip().strip('"')
            elif line.startswith("date:"):
                date_str = line.split(":", 1)[1].strip()
    return title, date_str


def generate_index(pages):
    """生成 index.md 内容。"""
    today = date.today().isoformat()
    lines = [
        "---",
        'title: "知识库索引"',
        "type: index",
        f"date: {today}",
        "tags: []",
        "related: []",
        f"created: {today}",
        f"updated: {today}",
        "---",
        "",
        "# 📚 知识库索引",
        "",
        f"共 **{len(pages)}** 个知识页面。",
        "",
        "---",
        "",
    ]

    for cat_key, (label, _) in CATEGORY_INFO.items():
        cat_pages = [p for p in pages if p["category"] == cat_key]
        if not cat_pages:
            continue
        lines.append(f"## {label}（{len(cat_pages)}）")
        lines.append("")
        lines.append("| 标题 | 日期 |")
        lines.append("|------|------|")
        for p in cat_pages:
            lines.append(f"| [[{p['title']}]] | {p['date']} |")
        lines.append("")

    lines.append("---")
    lines.append(f"*自动生成于 {today}*")
    return "\n".join(lines)


def main():
    pages = scan_wiki_pages()
    print(f"扫描到 {len(pages)} 个页面")

    index_content = generate_index(pages)
    index_path = WIKI_DIR / "index.md"
    with open(index_path, "w", encoding="utf-8") as f:
        f.write(index_content)
    print(f"已生成 {index_path}")


if __name__ == "__main__":
    main()
