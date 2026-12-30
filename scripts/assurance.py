"""Offline evidence checks and review binding. Never retrieve URLs or sign reviews."""
import json
import re
import unicodedata
from urllib.parse import urlsplit

from gate_clarify import load_roles
from request_flow import fingerprint


def compact(value):
    return ''.join(unicodedata.normalize('NFKC', value).casefold().split())


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def validate_bundle(bundle, sections, source, research):
    require(isinstance(bundle, dict) and set(bundle) == {'sources', 'claims'}, '证据包字段不完整')
    sources, claims = bundle['sources'], bundle['claims']
    require(isinstance(sources, dict) and isinstance(claims, list) and claims, '证据列表无效')
    require(research or not sources, '未授权调研，不得引入外部来源')
    hosts = {}
    for key, item in sources.items():
        require(nonempty(key) and isinstance(item, dict)
                and set(item) == {'url', 'publisher', 'excerpt'}
                and all(nonempty(v) for v in item.values()), '来源缺少网址、发布者或摘录')
        url = urlsplit(item['url'])
        require(url.scheme in ('https', 'http') and url.hostname and not url.username
                and not re.search(r'\s', item['url']), '来源网址无效')
        hosts[key] = url.hostname.lower().rstrip('.').removeprefix('www.')

    seen, used = set(), set()
    inferred = 0
    for claim in claims:
        require(isinstance(claim, dict) and set(claim) == {'section', 'text', 'kind', 'refs'},
                '主张字段不完整')
        name, text, kind, refs = (claim[k] for k in ('section', 'text', 'kind', 'refs'))
        require(nonempty(name) and nonempty(text) and text in sections.get(name, ''),
                '主张片段未出现在指定段落')
        require((name, text) not in seen, '主张重复')
        seen.add((name, text))
        require(isinstance(refs, dict) and refs.keys() <= sources.keys(), '引用来源不存在')
        if kind == 'user':
            require(not refs and text in source, '用户事实必须逐字来自用户输入')
        elif kind == 'inference':
            require(not refs, '推断不能冒充来源')
            inferred += 1
        else:
            require(kind in ('source', 'synthesis') and research, '来源类型或调研状态错误')
            require(len(refs) == 1 if kind == 'source' else len(refs) >= 2, '引用数量错误')
            for key, quote in refs.items():
                require(nonempty(quote) and quote in sources[key]['excerpt'], '引文无法在来源摘录中定位')
            if kind == 'synthesis':
                for values in ([hosts[k] for k in refs],
                               [compact(sources[k]['publisher']) for k in refs],
                               [compact(sources[k]['excerpt']) for k in refs]):
                    require(len(set(values)) == len(refs), '多来源综合存在重复域名、发布者或摘录')
            used.update(refs)
    require(not research or used, '调研路径至少需要一条可追溯的外部主张')
    require(used == set(sources), '存在未引用来源')
    return round(100 * inferred / len(claims), 2)


def role_status(record, role, source):
    label = compact(record['fork_label'])
    if not label:
        return 'unlocked'
    body = compact(role)
    if re.search(r'(?:不是|并非|不担任|不能担任|不得担任|不扮演|not|never)(?:一名|一个|an?|the)?'
                 + re.escape(label), body):
        return 'denied'
    # A label mentioned in an example or in another section is not an identity.
    head = re.split(r'[，,。.!！;；\n]', role, 1)[0]
    identity = compact(head).strip('-*+')
    prefix = r'(?:(?:你是|你将担任|你扮演|担任|作为)(?:一名|一个)?|youare(?:an?|the)?|actas(?:an?|the)?)?'
    # The fork may be a domain, e.g. 企业采购系统 + 产品经理.
    candidates = {label}
    for role_name in load_roles():
        title = compact(role_name)
        if title in compact(source):
            candidates.add(label + title)
    if label in compact(source) and any(re.fullmatch(prefix + re.escape(name), identity)
                                        for name in candidates):
        return 'literal'
    return 'review'


def check(record, source, draft, sections, bundle, review):
    research = record['research'] == 'run'
    fallback = record['research'] == 'inference_only'
    role = role_status(record, sections[0][1] + '\n' + sections[1][1], source)
    errors, warnings = [], []
    result = dict(role=role, reason=errors, warnings=warnings, review_id=None,
                  inference_percent=0, review_status='not_reviewed')
    if role == 'denied':
        errors.append('角色定位明确否定请求角色，请修改终稿')
    if role == 'review':
        warnings.append('角色标签未在原话及角色首句同时定位，请复核角色与原意')
    if bundle is not None or research or fallback:
        try:
            result['inference_percent'] = validate_bundle(bundle, dict(sections), source, research)
            if fallback:
                require(any(c['kind'] == 'inference' for c in bundle['claims']), '降级需列出推断')
        except ValueError as exc:
            errors.append('证据检查失败：' + str(exc))
        if result['inference_percent'] > 20:
            warnings.append('推断比例超过 20%，请核实推断边界')

    if errors and role == 'review':
        errors.append(warnings[0])
    if not errors and (research or fallback or role == 'review' or review is not None or warnings):
        binding = json.dumps(['review-v1', record, source, draft, bundle],
                             ensure_ascii=False, sort_keys=True)
        result['review_id'] = fingerprint(binding)
        required = ['intent', 'role', 'coverage'] + (['sources'] if research else [])
        result['required_checks'] = required
        if (isinstance(review, dict) and review.get('review_id') == result['review_id']
                and nonempty(review.get('reviewer')) and review.get('decision') == 'approve'
                and isinstance(review.get('checks'), list)
                and all(k in review['checks'] for k in required)):
            result['review_status'] = 'approval_recorded'
        else:
            errors.append('须由独立复核者核对角色、原意及证据，提交与本稿匹配的通过记录')
            result['review_status'] = 'required'
    result['ok'] = not errors
    return result
