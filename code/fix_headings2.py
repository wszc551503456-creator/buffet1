#!/usr/bin/env python3
"""基于已知标题列表精确匹配（第二轮）。

对已由 fix_headings.py 处理过的文件进行第二轮修复，
确保所有已知子标题都正确加上了 ## 标记和前后空行。
"""

import os
import sys
import re
from pathlib import Path

WIKI_DIR = Path(__file__).resolve().parent.parent / "wiki"

EXACT_HEADINGS = [
    "概念解析",
    "定义与起源",
    "核心要义",
    "实践应用",
    "常见误区",
    "巴菲特原话精选",
    "思想演变",
    "相关概念",
    "典型案例公司",
    "公司简介",
    "投资故事",
    "巴菲特评价精选",
    "投资启示",
    "历年提及",
    "人物简介",
    "关键故事",
    "对伯克希尔的影响",
]


def fix_exact_headings(filepath, dry_run=False):
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    modified = False
    lines = content.split("\n")
    result = []

    for i, line in enumerate(lines):
        stripped = line.strip()
        matched_heading = None

        for h in EXACT_HEADINGS:
            # 匹配：以标题开头，后面没有其他文字，或者有文字（应该被空格分开的情况才会匹配）
            if stripped == h:
                matched_heading = h
                break
            # 匹配后面紧跟字母/数字的情况（如 "概念解析ABC"）
            if stripped.startswith(h) and len(stripped) > len(h):
                next_char = stripped[len(h)]
                if not next_char.isalpha() or next_char in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ":
                    pass
                else:
                    matched_heading = h
                    break

        if matched_heading:
            if not stripped.startswith("## "):
                # 确保前后有空行
                result.append(f"\n## {matched_heading}\n")
                modified = True
                continue
            else:
                # 已经是 ## 标题，确保前后有空行
                prev_is_empty = i > 0 and lines[i - 1].strip() == ""
                if not prev_is_empty:
                    result.append("")
                result.append(line)
                continue

        result.append(line)

    if modified and not dry_run:
        with open(filepath, "w", encoding="utf-8") as f:
            f.write("\n".join(result))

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
            if fix_exact_headings(fp, dry_run=dry_run):
                fixed += 1
                action = "DRY-RUN" if dry_run else "FIXED"
                print(f"  [{action}] {fp.name}")

    print(f"\n处理 {total} 个文件，修复 {fixed} 个" + (" (dry-run)" if dry_run else ""))


if __name__ == "__main__":
    main()
