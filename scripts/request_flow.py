"""Validate one request and bind the decision to the exact input and metadata."""
import hashlib
import json
from pathlib import Path
import re

FIELDS = {'version', 'request_id', 'lang', 'clarify_state', 'fork_label',
          'evidence', 'research', 'missing_items'}
ROUTES = {'run', 'pure_task', 'provided', 'polish', 'no_search', 'unresolved', 'inference_only'}
NO_SEARCH = re.compile(r"别搜|别调研|不(?:要|许|用|得|可|需|允许)(?:联网|搜索|检索|调研)|禁止(?:联网|搜索|检索|调研)|"
                       r"\b(?:do not|don't|don’t|no|never)\s+(?:web\s+)?(?:search|browse|research)\b", re.I)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'), object_pairs_hook=unique_object)


def load_record(args):
    if not args.meta_file:
        return None
    record = read_json(args.meta_file)
    if not isinstance(record, dict) or set(record) != FIELDS:
        raise ValueError("请求记录须完整使用 v1 字段，见 scripts/README.md")
    if type(record['version']) is not int or record['version'] != 1:
        raise ValueError("仅接受整数版本 1")
    for field in FIELDS - {'version', 'missing_items'}:
        if not isinstance(record[field], str):
            raise ValueError(f"{field} 须为字符串")
    if not record['request_id'].strip():
        raise ValueError("request_id 不能为空")
    items = record['missing_items']
    if not isinstance(items, list) or not all(isinstance(i, str) and i.strip() for i in items):
        raise ValueError("missing_items 须为非空字符串组成的列表，可为空列表")
    if (record['lang'] not in {'zh', 'en'} or record['research'] not in ROUTES
            or record['clarify_state'] not in {'pending', 'clarified', 'not_needed', 'skipped'}):
        raise ValueError("lang、research 或 clarify_state 枚举无效")
    for field in ('lang', 'clarify_state', 'fork_label'):
        flag = getattr(args, field)
        if flag is not None and flag != record[field]:
            raise ValueError(f"{field} 与命令行冲突")
    return record


def check_request(source, record, sections):
    reasons = []
    if not source.strip():
        reasons.append("缺少用户原话")
    if not record:
        return reasons + ["缺少 v1 请求记录和澄清或免问依据"]
    state = record['clarify_state']
    quote = record['evidence'].strip()
    route = record['research']
    fork = record['fork_label'].strip()
    items = record['missing_items']
    if not quote or quote not in source:
        reasons.append("依据须逐字引用用户原话")
    if state == 'pending':
        reasons.append("澄清尚未完成")
    if state == 'skipped':
        if not items or route not in {'unresolved', 'no_search'}:
            reasons.append("拒答需记录待索取项，未锁定分叉不得调研")
    elif route == 'unresolved':
        reasons.append("unresolved 仅用于拒答")
    if route == 'run' and (not fork or NO_SEARCH.search(source)):
        reasons.append("缺少分叉标签或用户禁止搜索，不得调研")
    if sections is not None and items:
        constraints = dict(sections).get('规则限制' if record['lang'] == 'zh' else 'Constraints', '')
        if any(item.casefold() not in constraints.casefold() for item in items):
            reasons.append("规则限制未列全待索取项")
    return reasons


def fingerprint(value):
    return hashlib.sha256(value.encode('utf-8')).hexdigest()


def verify_transition(mode, filename, source, record):
    if not filename:
        return ["缺少流程回执路径 --receipt-file"]
    path = Path(filename)
    decision = {
        'version': 1, 'stage': 'pre-research',
        'source_sha256': fingerprint(source),
        'record_sha256': fingerprint(json.dumps(record, sort_keys=True, ensure_ascii=False)),
        'research': record['research'],
    }
    if mode == 'pre-research':
        try:
            with path.open('x', encoding='utf-8') as handle:
                json.dump(decision, handle, sort_keys=True)
        except FileExistsError:
            return ["回执已存在，请为新决定指定新路径"]
    else:
        try:
            saved = read_json(path)
        except FileNotFoundError:
            return ["缺少前置回执，请先运行 pre-research"]
        if json.dumps(saved, sort_keys=True) != json.dumps(decision, sort_keys=True):
            return ["回执与原话或请求决定不一致，请重新运行前置检查"]
    return []
