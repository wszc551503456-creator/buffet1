#!/usr/bin/env python3
"""修复超长行（>150字符）在中文句号后分段，加空行分隔。"""

import os
import sys
import re
from pathlib import Path

WIKI_DIR = Path(__file__).resolve().parent.parent / "wiki"
MAX_LINE_LENGTH = 150


def split_long_line(line):
    """在中文句号后拆分超长行。"""
    stripped = line.strip()
    if len(stripped) <= MAX_LINE_LENGTH:
        return [line]

    # 在句号、问号、感叹号后分段
    parts = re.split(r"(?<=[。！？])", stripped)
    if len(parts) <= 1:
        return [line]

    # 合并短片段以保持段落流畅性
    result = []
    current = ""
    for part in parts:
        if len(current + part) > MAX_LINE_LENGTH and current:
            result.append(current)
            current = part
        else:
            current += part
    if current:
        result.append(current)

    return result


def fix_paragraphs_in_file(filepath, dry_run=False):
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    lines = content.split("\n")
    result = []
    modified = False
    in_frontmatter = False
    fm_count = 0

    for line in lines:
        stripped = line.strip()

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

        # 跳过标题行、引用行、空行、代码块
        if stripped.startswith("#") or stripped.startswith(">") or stripped.startswith("```") or not stripped:
            result.append(line)
            continue

        if len(stripped) > MAX_LINE_LENGTH:
            parts = split_long_line(line)
            if len(parts) > 1:
                for p in parts:
                    result.append(p)
                    result.append("")  # 段落间加空行
                modified = True
                continue

        result.append(line)

    if modified and not dry_run:
        # 清理多余的连续空行
        final = []
        prev_empty = False
        for line in result:
            is_empty = line.strip() == ""
            if is_empty and prev_empty:
                continue
            final.append(line)
            prev_empty = is_empty
        with open(filepath, "w", encoding="utf-8") as f:
            f.write("\n".join(final))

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
            if fix_paragraphs_in_file(fp, dry_run=dry_run):
                fixed += 1
                action = "DRY-RUN" if dry_run else "FIXED"
                print(f"  [{action}] {fp.name}")

    print(f"\n处理 {total} 个文件，修复 {fixed} 个" + (" (dry-run)" if dry_run else ""))


if __name__ == "__main__":
    main()
