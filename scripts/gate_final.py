#!/usr/bin/env python3
"""Separate text diagnostics, pre-research decisions and delivery authorization."""
import argparse
import json
from pathlib import Path
import sys

from gate_clarify import check as clarify_check
from gate_six_sections import check as sections_check, parse
from gate_background_meta import check as meta_check
from gate_checklist import check as checklist_check
from assurance import check as assurance_check
from request_flow import read_json, load_record, check_request, verify_transition


def arguments():
    p = argparse.ArgumentParser()
    p.add_argument("--mode", required=True, choices=["pre-research", "final", "text-only"])
    p.add_argument("--draft-file")
    source = p.add_mutually_exclusive_group()
    source.add_argument("--user-utterance", default="")
    source.add_argument("--user-utterance-file")
    p.add_argument("--clarify-state", choices=["pending", "clarified", "skipped", "not_needed"])
    p.add_argument("--fork-label")
    p.add_argument("--lang", choices=["auto", "zh", "en"])
    p.add_argument("--meta-file")
    p.add_argument("--receipt-file")
    p.add_argument("--evidence-file")
    p.add_argument("--review-file")
    a = p.parse_args()
    if a.mode != "final" and (a.evidence_file or a.review_file):
        p.error("证据与复核记录只用于 final")
    if a.mode != "pre-research" and not a.draft_file:
        p.error("检查终稿必须提供 --draft-file")
    return a


def evaluate(a):
    source = (Path(a.user_utterance_file).read_text(encoding="utf-8")
              if a.user_utterance_file else a.user_utterance)
    record = load_record(a)
    state = record['clarify_state'] if record else a.clarify_state or 'pending'
    label = record['fork_label'] if record else a.fork_label or ''
    lang = record['lang'] if record else a.lang or 'auto'
    results = {}
    sections = None
    if a.mode != "pre-research":
        draft = Path(a.draft_file).read_text(encoding="utf-8")
        sections = parse(draft)
        results["six_sections"] = sections_check(draft, lang, sections=sections)
        results["background_meta"] = meta_check(draft, sections=sections)
        results["checklist"] = checklist_check(draft, state, lang, sections=sections)
    results["clarify"] = clarify_check(source, state, label, evidence=record["evidence"] if record else "")
    if a.mode != "text-only":
        errors = check_request(source, record, sections)
        if not results['clarify']['ok']:
            errors.append("澄清检查未通过，未授权流程转换")
        if not errors:
            errors = verify_transition(a.mode, a.receipt_file, source, record)
        results['workflow'] = {'ok': not errors, 'reason': errors}
    if a.mode == "final" and all(item['ok'] for item in results.values()):
        bundle = read_json(a.evidence_file) if a.evidence_file else None
        review = read_json(a.review_file) if a.review_file else None
        if (a.evidence_file and bundle is None) or (a.review_file and review is None):
            raise ValueError("证据或复核记录不可为 null")
        results['assurance'] = assurance_check(record, source, draft, sections, bundle, review)
    reasons = [f"{key}: {why}" for key, result in results.items() for why in result["reason"]]
    return {"ok": not reasons, "mode": a.mode, "results": results, "reasons": reasons,
            "research_allowed": not reasons and a.mode == "pre-research" and record['research'] == "run",
            "delivery_allowed": not reasons and a.mode == "final"}


def main():
    a = arguments()
    try:
        output = evaluate(a)
    except (OSError, ValueError) as exc:
        print(f"文件/元数据错误：{exc}", file=sys.stderr)
        return 2
    print(json.dumps(output, ensure_ascii=False))
    if not output['ok']:
        print("门禁未过：" + "；".join(output['reasons']) + "；禁止出终稿", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
