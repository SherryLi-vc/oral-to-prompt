#!/usr/bin/env python3
"""Check machine-verifiable final delivery checklist requirements."""
import argparse,json,re,sys
from pathlib import Path
from gate_six_sections import parse, language

ZH_END="回答前先核对：是否覆盖具体需求且未编造。"
EN_END="Think carefully before answering: cover the specific requirements without inventing facts."


# Limit hard rejections to named slots. Preserve inline links and reference labels.
SLOT = r"(?:收件人|主题|日期|recipient|subject|date)"
PLACEHOLDER = re.compile(
    rf"\[[ \t]*{SLOT}[ \t]*\](?!\(|\[|:)|\{{[ \t]*{SLOT}[ \t]*\}}", re.I
)


def check(text, state, lang="auto", *, sections=None):
    if sections is None:
        sections = parse(text)
    reasons = []
    rules = next((body for name, body in sections if name in ("规则限制", "Constraints")), "")
    if state == "skipped" and not re.search(r"须索取|须向用户索取|must ask|must request", rules, re.I):
        reasons.append("clarify_state=skipped 时规则限制须含「须索取」类要求")

    actual = language(sections) if lang == "auto" else lang
    ending = {"zh": ZH_END, "en": EN_END}.get(actual)
    last = rules.splitlines()[-1].strip() if rules else ""
    if not ending or not last.endswith(ending):
        reasons.append("规则限制末尾须使用与标题语种一致的固定收尾句")
    for token in dict.fromkeys(PLACEHOLDER.findall(text)):
        reasons.append(f"终稿含假占位符 {token}，请补充事实或改为要求执行者索取")
    return {"ok": not reasons, "reason": reasons}


def main():
    p=argparse.ArgumentParser(); p.add_argument("draft_file"); p.add_argument("--clarify-state",default="not_needed"); p.add_argument("--lang",default="auto",choices=["auto","zh","en"]); a=p.parse_args()
    r=check(Path(a.draft_file).read_text(encoding="utf-8"),a.clarify_state,a.lang); print(json.dumps(r,ensure_ascii=False))
    if not r["ok"]: print("；".join(r["reason"]),file=sys.stderr); return 1
    return 0
if __name__ == "__main__": raise SystemExit(main())
