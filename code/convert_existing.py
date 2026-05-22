#!/usr/bin/env python3
"""批量转换 raw/ 中已有的概念/公司/人物页面到 wiki 格式（不调 API）。

- 去掉所有 > **Source**、> **Type** 行和所有 --- 分隔线（遍历每行删除）
- 添加 YAML frontmatter
- 扫描正文中的已知实体名，替换为 [[实体名]] 双向链接
- 按名称长度降序匹配
- 避免自链接
- 跳过标题行和代码块
"""

import os
import sys
import re
import argparse
from datetime import date
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "raw"
WIKI_DIR = BASE_DIR / "wiki"

TYPE_MAP = {
    "概念": "concept",
    "公司": "company",
    "人物": "person",
}

CATEGORY_DIR_MAP = {
    "concept": "concepts",
    "company": "companies",
    "person": "people",
}

TODAY = date.today().isoformat()

HEADING_PATTERNS = [
    "概念解析", "定义与起源", "核心要义", "实践应用", "常见误区",
    "巴菲特原话精选", "思想演变", "相关概念", "典型案例公司",
    "公司简介", "投资故事", "巴菲特评价精选", "投资启示", "历年提及",
    "人物简介", "关键故事", "对伯克希尔的影响",
]


def load_entity_names(raw_dir):
    """收集所有已知实体名（概念 + 公司 + 人物），去掉 .md 后缀。"""
    names = set()
    for subdir in ["concepts", "companies", "people"]:
        d = raw_dir / subdir
        if d.exists():
            for f in d.iterdir():
                if f.suffix == ".md":
                    names.add(f.stem)
    return names


def strip_existing_header(lines):
    """去掉 YAML 之前的所有现有头部行。

    规则：
    - 跳过第一行 # Title
    - 跳过空行
    - 跳过 > **Source**: ... 行
    - 跳过 > **Type**: ... 行
    - 跳过独立的 --- 行
    保留第一条 # Title 后的所有正文内容。
    """
    result = []
    past_header = False
    title_found = False
    for line in lines:
        if not title_found:
            if line.strip().startswith("# "):
                title_found = True
            continue
        if past_header:
            result.append(line)
            continue
        stripped = line.strip()
        if stripped.startswith("> **Source"):
            continue
        if stripped.startswith("> **Type"):
            continue
        if stripped == "---":
            past_header = True
            continue
        if stripped == "" and not past_header:
            continue
        past_header = True
        result.append(line)
    return result


def insert_wikilinks(text, entity_names, self_name):
    """在正文中插入 [[wikilinks]]，按名称长度降序匹配。

    不跟踪 frontmatter 状态 —— 调用方保证 text 不含 frontmatter。
    """
    sorted_names = sorted(
        [n for n in entity_names if n != self_name],
        key=len,
        reverse=True,
    )

    def replace_in_line(line, unsorted_names=None):
        if not line.strip():
            return line
        if line.startswith("#"):
            return line
        if line.startswith("```"):
            return line
        if line.startswith(">"):
            return line
        # 已经是 wikilink 则跳过
        if "[[" in line and "]]" in line:
            return line

        names_to_use = unsorted_names if unsorted_names else sorted_names
        for name in names_to_use:
            if name in line:
                # 避免替换已经是 wikilink 中的文字
                line = line.replace(name, f"[[{name}]]")
        return line

    lines = text.split("\n")
    result = []
    for line in lines:
        result.append(replace_in_line(line))
    return "\n".join(result)


def extract_title_and_type(lines):
    """从原始行中提取标题和类型。"""
    title = None
    etype = None
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("# "):
            title = stripped[2:].strip()
        if stripped.startswith("> **Type**:"):
            raw_type = stripped.split(":", 1)[1].strip()
            etype = TYPE_MAP.get(raw_type, "concept")
    return title, etype


def build_frontmatter(title, etype, source_path):
    """构建 YAML frontmatter。"""
    rel_path = source_path.relative_to(RAW_DIR)
    return (
        "---\n"
        f'title: "{title}"\n'
        f"type: {etype}\n"
        f"date: {TODAY}\n"
        f'source: "{rel_path}"\n'
        "tags: []\n"
        "related: []\n"
        f"created: {TODAY}\n"
        f"updated: {TODAY}\n"
        "---\n\n"
    )


def convert_file(filepath, entity_names, dry_run=False, verbose=False):
    """转换单个文件：去除旧头部 → 加 frontmatter → 加 wikilinks → 输出到 wiki/。"""
    with open(filepath, "r", encoding="utf-8") as f:
        original_lines = f.readlines()

    title, etype = extract_title_and_type(original_lines)
    if not title:
        if verbose:
            print(f"  SKIP {filepath.name}: no title found")
        return None, None

    body_lines = strip_existing_header(original_lines)
    body_text = "".join(body_lines).strip()
    linked_body = insert_wikilinks(body_text, entity_names, title)

    frontmatter = build_frontmatter(title, etype, filepath)
    new_content = frontmatter + linked_body + "\n"

    out_dir = WIKI_DIR / CATEGORY_DIR_MAP.get(etype, etype)
    out_path = out_dir / filepath.name

    if not dry_run:
        out_dir.mkdir(parents=True, exist_ok=True)
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(new_content)

    return title, etype


def main():
    parser = argparse.ArgumentParser(description="批量转换 raw/ 页面到 wiki/")
    parser.add_argument("--dry-run", action="store_true", help="只打印将要做什么，不写入文件")
    parser.add_argument("--category", choices=["concept", "company", "person"],
                        help="只处理指定分类")
    parser.add_argument("--verbose", "-v", action="store_true")
    args = parser.parse_args()

    entity_names = load_entity_names(RAW_DIR)
    print(f"已收集 {len(entity_names)} 个已知实体名")

    categories = [args.category] if args.category else ["concept", "company", "person"]
    dir_map = {"concept": "concepts", "company": "companies", "person": "people"}

    total = 0
    for cat in categories:
        src_dir = RAW_DIR / dir_map[cat]
        if not src_dir.exists():
            print(f"目录不存在: {src_dir}")
            continue
        files = sorted(src_dir.glob("*.md"))
        for fp in files:
            title, etype = convert_file(fp, entity_names, dry_run=args.dry_run, verbose=args.verbose)
            if title:
                total += 1
                action = "DRY-RUN" if args.dry_run else "DONE"
                print(f"  [{action}] {etype}: {title}")
            elif args.verbose:
                print(f"  SKIP {fp.name}")

    print(f"\n共处理 {total} 个文件" + (" (dry-run)" if args.dry_run else ""))


if __name__ == "__main__":
    main()
