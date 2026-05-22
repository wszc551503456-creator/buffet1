#!/usr/bin/env python3
"""修复缺失的 Markdown 标题标记（第一轮）。

检测独立短行（<=25字、前一行为空、非正文特征）自动加 ##。
处理 wiki/ 目录下的概念、公司、人物页面。
"""

import os
import sys
import re
from pathlib import Path

WIKI_DIR = Path(__file__).resolve().parent.parent / "wiki"

# 已知的子标题模式（不要求完全命中）
KNOWN_SUBHEADINGS = [
    "概念解析", "定义与起源", "核心要义", "实践应用", "常见误区",
    "巴菲特原话精选", "思想演变", "相关概念", "典型案例公司",
    "公司简介", "投资故事", "巴菲特评价精选", "投资启示", "历年提及",
    "人物简介", "关键故事", "对伯克希尔的影响",
]

# 不应被当作标题的关键词
NOT_HEADINGS = [
    "巴菲特在", "巴菲特于", "巴菲特说", "巴菲特认为",
    "详见", "参见", "参考", "来源", "原文链接",
    "注意事项", "说明", "注：", "注意：",
]


def looks_like_heading(line):
    """判断一行是否可能是缺失 ## 的标题。"""
    stripped = line.strip()
    if not stripped:
        return False
    if len(stripped) > 25:
        return False
    # 已经是标题
    if stripped.startswith("#"):
        return False
    # 是引用行
    if stripped.startswith(">"):
        return False
    # 是以数字开头的编号行
    if re.match(r"^\d+[\.\)、]", stripped):
        return False
    # 包含 URL
    if "http" in stripped:
        return False
    # 是已知子标题
    for kw in KNOWN_SUBHEADINGS:
        if stripped == kw or stripped.startswith(kw):
            return True
    # 包含不可为标题的关键词
    for kw in NOT_HEADINGS:
        if kw in stripped:
            return False
    # 以中文句号/逗号结尾的不是标题
    if stripped.endswith("。") or stripped.endswith("，"):
        return False
    return False


def fix_headings_in_file(filepath, dry_run=False):
    with open(filepath, "r", encoding="utf-8") as f:
        lines = f.readlines()

    modified = False
    result = []
    in_frontmatter = False
    fm_count = 0
    for i, line in enumerate(lines):
        stripped = line.strip()

        # 跟踪 frontmatter 状态
        if stripped == "---":
            fm_count += 1
            in_frontmatter = fm_count == 1
            result.append(line)
            continue
        if fm_count >= 2:
            in_frontmatter = False

        if in_frontmatter:
            result.append(line)
            continue

        # 检查是否需要添加 ##
        if looks_like_heading(stripped):
            prev_line = lines[i - 1].strip() if i > 0 else ""
            if prev_line == "" or prev_line.startswith("#"):
                result.append("\n")
                result.append(f"## {stripped}\n\n")
                modified = True
                continue

        result.append(line)

    if modified and not dry_run:
        with open(filepath, "w", encoding="utf-8") as f:
            f.writelines(result)

    return modified


def main():
    dry_run = "--dry-run" in sys.argv
    total = 0
    fixed = 0

    for subdir in ["concepts", "companies", "people"]:
        d = WIKI_DIR / subdir
        if not d.exists():
            continue
        for fp in sorted(d.glob("*.md")):
            total += 1
            if fix_headings_in_file(fp, dry_run=dry_run):
                fixed += 1
                action = "DRY-RUN" if dry_run else "FIXED"
                print(f"  [{action}] {fp.name}")

    print(f"\n处理 {total} 个文件，修复 {fixed} 个" + (" (dry-run)" if dry_run else ""))


if __name__ == "__main__":
    main()
