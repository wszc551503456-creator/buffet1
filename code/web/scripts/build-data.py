#!/usr/bin/env python3
"""扫描 wiki/ + raw/ 生成前端所需的 JSON 数据文件和页面副本。

输出:
  public/data/wiki-index.json  — 所有页面的索引
  public/data/graph.json       — 从 [[双向链接]] 提取的节点和边
  public/data/counts.json      — 各分类数量统计
  public/data/pages/           — wiki markdown 副本
  public/data/raw/             — raw 原文副本（信件+访谈）
"""

import os
import re
import json
import shutil
from pathlib import Path
from datetime import date

BASE_DIR = Path(__file__).resolve().parent.parent
WIKI_DIR = BASE_DIR.parent.parent / "wiki"
RAW_DIR = BASE_DIR.parent.parent / "raw"
PUBLIC_DATA = BASE_DIR / "public" / "data"

CATEGORY_MAP = {
    "concepts": "concept",
    "companies": "company",
    "people": "person",
    "interviews": "interview",
    "letters": "letter",
    "insights": "insight",
}

TODAY = date.today().isoformat()


def parse_frontmatter(text):
    """解析 YAML frontmatter。"""
    if not text.startswith("---"):
        return {}, text
    second = text.find("---", 3)
    if second == -1:
        return {}, text
    fm_text = text[3:second]
    content = text[second + 3:].strip()
    meta = {}
    for line in fm_text.split("\n"):
        line = line.strip()
        if ":" in line:
            key, _, val = line.partition(":")
            key = key.strip()
            val = val.strip().strip('"').strip("'")
            if val.startswith("[") and val.endswith("]"):
                val = [s.strip().strip('"').strip("'") for s in val[1:-1].split(",") if s.strip()]
            meta[key] = val
    return meta, content


def extract_links(content):
    """提取 [[wikilinks]]。"""
    return re.findall(r"\[\[([^\]]+)\]\]", content)


def get_category(page_type):
    """将 wiki type 映射到分类名。"""
    m = {
        "concept": "concepts",
        "company": "companies",
        "person": "people",
        "interview-summary": "interviews",
        "letter-summary": "letters",
        "insight": "insights",
    }
    return m.get(page_type, "concepts")


def build_wiki_index():
    """扫描 wiki/ 生成所有页面的索引。"""
    pages = []
    for cat_dir, cat_type in CATEGORY_MAP.items():
        d = WIKI_DIR / cat_dir
        if not d.exists():
            continue
        for fp in sorted(d.glob("*.md")):
            if fp.name in ("SCHEMA.md", "README.md", "index.md", "log.md"):
                continue
            try:
                with open(fp, "r", encoding="utf-8") as f:
                    text = f.read()
            except Exception:
                continue

            meta, content = parse_frontmatter(text)
            title = meta.get("title", fp.stem)
            ptype = meta.get("type", cat_type)
            pdate = str(meta.get("date", ""))
            source = meta.get("source", "")
            summary = ""
            # 取前 200 字作为摘要
            if content:
                summary = content[:200].replace("\n", " ")

            cat = get_category(ptype)
            slug = fp.stem

            pages.append({
                "title": title,
                "type": ptype,
                "date": pdate,
                "category": cat,
                "slug": slug,
                "path": f"{cat}/{fp.name}",
                "summary": summary,
                "source": source,
                "links": extract_links(content),
                "tags": meta.get("tags", []),
            })

    return pages


def build_graph(pages):
    """从页面和 [[wikilinks]] 构建图数据。"""
    # 收集所有页面作为节点
    nodes = []
    node_ids = set()
    for p in pages:
        node_id = p["title"]
        if node_id not in node_ids:
            nodes.append({
                "id": node_id,
                "type": p["type"].replace("-summary", ""),
                "category": p["category"],
            })
            node_ids.add(node_id)

    # 从 links 构建边
    edges = []
    for p in pages:
        source = p["title"]
        for link in p["links"]:
            target = link.strip()
            if target and target != source:
                edges.append({
                    "source": source,
                    "target": target,
                })

    # 为被链接但无独立页面的实体添加 unknown 类型节点
    linked_ids = set()
    for e in edges:
        linked_ids.add(e["source"])
        linked_ids.add(e["target"])

    for lid in linked_ids:
        if lid not in node_ids:
            nodes.append({
                "id": lid,
                "type": "unknown",
                "category": "unknown",
            })
            node_ids.add(lid)

    return {"nodes": nodes, "links": edges}


def copy_pages(pages):
    """复制 wiki markdown 到 public/data/pages/。"""
    dest = PUBLIC_DATA / "pages"
    dest.mkdir(parents=True, exist_ok=True)
    for p in pages:
        src = WIKI_DIR / p["path"]
        dst = dest / p["path"]
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.exists():
            shutil.copy2(src, dst)


def copy_raw():
    """复制 raw/ 原文到 public/data/raw/。"""
    dest = PUBLIC_DATA / "raw"
    dest.mkdir(parents=True, exist_ok=True)
    for subdir in ["letters", "interviews"]:
        src_dir = RAW_DIR / subdir
        dst_dir = dest / subdir
        if src_dir.exists():
            if dst_dir.exists():
                shutil.rmtree(dst_dir)
            shutil.copytree(src_dir, dst_dir)


def build_counts(pages):
    """生成各分类统计。"""
    counts = {}
    for cat_key in ["concepts", "companies", "people", "interviews", "letters"]:
        counts[cat_key] = len([p for p in pages if p["category"] == cat_key])
    return counts


def main():
    PUBLIC_DATA.mkdir(parents=True, exist_ok=True)

    print("扫描 wiki/ 页面...")
    pages = build_wiki_index()
    print(f"  共 {len(pages)} 个页面")

    print("构建图数据...")
    graph = build_graph(pages)
    print(f"  {len(graph['nodes'])} 个节点, {len(graph['links'])} 条边")

    print("生成 JSON...")
    with open(PUBLIC_DATA / "wiki-index.json", "w", encoding="utf-8") as f:
        json.dump(pages, f, ensure_ascii=False, indent=2)
    with open(PUBLIC_DATA / "graph.json", "w", encoding="utf-8") as f:
        json.dump(graph, f, ensure_ascii=False, indent=2)
    with open(PUBLIC_DATA / "counts.json", "w", encoding="utf-8") as f:
        json.dump(build_counts(pages), f, ensure_ascii=False, indent=2)

    print("复制 wiki 页面...")
    copy_pages(pages)

    print("复制 raw 原文...")
    copy_raw()

    print("完成！")


if __name__ == "__main__":
    main()
