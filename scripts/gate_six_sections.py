#!/usr/bin/env python3
"""Enforce exactly one fixed six-heading set in the final draft."""
import argparse
import json
import re
import sys
from pathlib import Path

ZH = ["角色定位", "任务背景", "总体目标", "具体需求", "输出风格", "规则限制"]
EN = ["Role", "Background", "Objective", "Requirements", "Output Style", "Constraints"]
HEAD = re.compile(r"^[ ]{0,3}#{1,6}[ \t]+([^\r\n]*?)[ \t]*#*[ \t]*\r?$", re.M)


def parse(text):
    """Split the raw draft once. Keep repeated headings visible to the validator."""
    matches = list(HEAD.finditer(text))
    sections = []
    for i, match in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        sections.append((match.group(1).strip(), text[match.end():end].strip()))
    return sections


def language(sections):
    heads = [name for name, _ in sections]
    if heads == ZH:
        return "zh"
    if heads == EN:
        return "en"
    return None


def check(text, lang="auto", *, sections=None):
    if sections is None:
        sections = parse(text)
    actual = language(sections)
    reasons = []
    if not actual or lang not in ("auto", actual):
        reasons.append("终稿必须恰好包含一套固定六标题，顺序及语种正确且无第七段或混用")
    reasons.extend(f"「{name}」正文不能为空" for name, body in sections if not body)
    return {"ok": not reasons, "reason": reasons, "headings": [name for name, _ in sections]}


def main():
    p=argparse.ArgumentParser(); p.add_argument("draft_file"); p.add_argument("--lang",default="auto",choices=["auto","zh","en"]); a=p.parse_args()
    r=check(Path(a.draft_file).read_text(encoding="utf-8"),a.lang); print(json.dumps(r,ensure_ascii=False))
    if not r["ok"]: print("；".join(r["reason"]),file=sys.stderr); return 1
    return 0
if __name__ == "__main__": raise SystemExit(main())
