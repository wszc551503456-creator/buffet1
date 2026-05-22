#!/usr/bin/env python3
"""DeepSeek API 批量摄取脚本。

读取 raw/ 中的原文，调用 DeepSeek API 生成结构化摘要（20-30% 原文长度），
自动插入 [[双向链接]]，保存到 wiki/ 对应目录。

用法:
  python ingest.py --all                    # 处理所有信件和访谈
  python ingest.py --dry-run                # 预览模式
  python ingest.py --file raw/interviews/xxx.md   # 处理单个文件
  python ingest.py --dir raw/letters/berkshire    # 处理整个目录
"""

import os
import sys
import re
import json
import argparse
from pathlib import Path
from datetime import date, datetime

from openai import OpenAI

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "raw"
WIKI_DIR = BASE_DIR / "wiki"

API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-v4-pro")

client = OpenAI(api_key=API_KEY, base_url=BASE_URL)

TODAY = date.today().isoformat()

SUMMARY_PROMPT = """你是一位巴菲特的资深研究者。请将以下巴菲特相关资料整理成结构化的知识摘要。

要求：
1. 摘要长度约为原文的 20-30%
2. 使用以下 Markdown 结构：

## 核心要点
- 用 3-5 个要点概括核心内容

## 详细摘要
按主题分段，用流畅的中文叙述

## 提到的概念
列举文中提到的投资概念（如有）

## 提到的公司
列举文中提到的公司名称（如有）

## 提到的人物
列举文中提到的人物（如有）

## 原文金句
直接引用 3-5 句最有价值的话，标注出处

3. 所有概念名、公司名、人物名用 [[名称]] 双向链接包裹
4. 中文输出，语气专业平实

原文如下：

"""


def load_entity_names():
    """收集所有已知实体名。"""
    names = set()
    for subdir in ["concepts", "companies", "people"]:
        d = WIKI_DIR / subdir
        if d.exists():
            for f in d.iterdir():
                if f.suffix == ".md":
                    names.add(f.stem)
    # 也扫描 raw/ 中的实体
    for subdir in ["concepts", "companies", "people"]:
        d = RAW_DIR / subdir
        if d.exists():
            for f in d.iterdir():
                if f.suffix == ".md":
                    names.add(f.stem)
    return names


def detect_file_type(filepath):
    """检测文件类型：letter-summary 或 interview-summary。"""
    rel = str(filepath.relative_to(RAW_DIR)).replace("\\", "/")
    if "interview" in rel.lower():
        return "interview-summary", "interviews"
    if "letter" in rel.lower() or "letters" in rel.lower():
        return "letter-summary", "letters"
    return "letter-summary", "letters"


def extract_date_from_filename(filename):
    """从文件名提取日期。"""
    m = re.search(r"(\d{4})", filename)
    if m:
        year = m.group(1)
        return f"{year}-01-01"
    return TODAY


def read_raw_file(filepath):
    """读取原始文件，去掉旧头部（如有）。"""
    with open(filepath, "r", encoding="utf-8") as f:
        lines = f.readlines()

    # 检查是否有 Source/Type 头部（访谈没有）
    has_header = any("> **Source" in line or "> **Type" in line for line in lines[:10])

    if not has_header:
        return "".join(lines)

    result = []
    past_header = False
    title_found = False
    for line in lines:
        stripped = line.strip()
        if not title_found:
            if stripped.startswith("# "):
                title_found = True
            continue
        if past_header:
            result.append(line)
            continue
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

    return "".join(result)


def call_deepseek(content, filepath):
    """调用 DeepSeek API 生成摘要。"""
    # 截取内容以避免超出上下文限制（保留前 12000 字符）
    truncated = content[:12000] if len(content) > 12000 else content

    try:
        stream = client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": "你是一位资深的巴菲特投资思想研究者，擅长将复杂内容提炼为结构化摘要。请按照用户要求的格式输出。"},
                {"role": "user", "content": SUMMARY_PROMPT + truncated},
            ],
            stream=True,
            temperature=1.0,
            max_tokens=4096,
        )

        result = ""
        for chunk in stream:
            delta = getattr(chunk.choices[0].delta, "content", None) or ""
            result += delta

        return result.strip()
    except Exception as e:
        print(f"  API 错误: {e}", file=sys.stderr)
        return None


def extract_title(text, filepath=None):
    """从文本提取标题，或从文件名提取。"""
    for line in text.split("\n"):
        stripped = line.strip()
        if stripped.startswith("# "):
            return stripped[2:].strip()
    # 访谈等文件从文件名提取标题
    if filepath:
        name = filepath.stem
        if name.startswith("extra_"):
            name = name[6:]
        return name
    return "未命名"


def build_page(title, etype, summary, source_path, file_date):
    """构建完整的 wiki 页面。"""
    rel_path = source_path.relative_to(RAW_DIR)
    return (
        "---\n"
        f'title: "{title}"\n'
        f"type: {etype}\n"
        f"date: {file_date}\n"
        f'source: "{rel_path}"\n'
        "tags: []\n"
        "related: []\n"
        f"created: {TODAY}\n"
        f"updated: {TODAY}\n"
        "---\n\n"
        f"# {title}\n\n"
        f"{summary}\n"
    )


def update_log(filepath, title):
    """更新操作日志。"""
    log_path = WIKI_DIR / "log.md"
    if log_path.exists():
        with open(log_path, "r", encoding="utf-8") as f:
            log_content = f.read()
    else:
        log_content = ""

    entry = f"- [{TODAY}] 生成 [[{title}]] 摘要（{filepath.name}）\n"
    if entry not in log_content:
        log_content += entry
        with open(log_path, "w", encoding="utf-8") as f:
            f.write(log_content)


def process_file(filepath, dry_run=False, verbose=False):
    """处理单个文件。"""
    etype, subdir = detect_file_type(filepath)
    content = read_raw_file(filepath)
    title = extract_title(content, filepath)

    if not title or len(content.strip()) < 50:
        if verbose:
            print(f"  SKIP {filepath.name}: too short or no title")
        return None

    if dry_run:
        print(f"  [DRY-RUN] {etype}: {title} ({len(content)} 字符)")
        return title

    print(f"  生成 {title} 的摘要... ({len(content)} 字符)")

    summary = call_deepseek(content, filepath)
    if not summary:
        print(f"  FAILED: {title}")
        return None

    file_date = extract_date_from_filename(filepath.name)
    page = build_page(title, etype, summary, filepath, file_date)

    out_dir = WIKI_DIR / subdir
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / filepath.name
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(page)

    update_log(filepath, title)
    print(f"  [DONE] {title} → wiki/{subdir}/{filepath.name}")
    return title


def main():
    parser = argparse.ArgumentParser(description="DeepSeek API 批量摄入")
    parser.add_argument("--all", action="store_true", help="处理所有信件和访谈")
    parser.add_argument("--dry-run", action="store_true", help="只显示将要处理的文件")
    parser.add_argument("--file", help="处理单个文件")
    parser.add_argument("--dir", help="处理整个目录")
    parser.add_argument("--verbose", "-v", action="store_true")
    args = parser.parse_args()

    files_to_process = []

    if args.file:
        fp = Path(args.file)
        if not fp.is_absolute():
            fp = BASE_DIR / fp
        if fp.exists():
            files_to_process.append(fp)
        else:
            print(f"文件不存在: {fp}")
            sys.exit(1)
    elif args.dir:
        dp = Path(args.dir)
        if not dp.is_absolute():
            dp = BASE_DIR / dp
        if dp.exists():
            files_to_process = sorted(dp.glob("*.md"))
        else:
            print(f"目录不存在: {dp}")
            sys.exit(1)
    elif args.all:
        for subdir in ["interviews"]:
            d = RAW_DIR / subdir
            if d.exists():
                files_to_process.extend(sorted(d.glob("*.md")))
        for subdir in ["letters/berkshire", "letters/partnership", "letters/special"]:
            d = RAW_DIR / subdir
            if d.exists():
                files_to_process.extend(sorted(d.glob("*.md")))
    else:
        print("请指定 --all, --file, 或 --dir")
        sys.exit(1)

    total = len(files_to_process)
    print(f"找到 {total} 个文件待处理")
    if args.dry_run:
        print("(dry-run 模式，仅预览)\n")

    success = 0
    for i, fp in enumerate(files_to_process, 1):
        if fp.name == "SUMMARY.md":
            continue
        print(f"\n[{i}/{total}]", end=" ")
        result = process_file(fp, dry_run=args.dry_run, verbose=args.verbose)
        if result:
            success += 1

    print(f"\n完成: {success}/{total} 个文件" + (" (dry-run)" if args.dry_run else ""))


if __name__ == "__main__":
    main()
