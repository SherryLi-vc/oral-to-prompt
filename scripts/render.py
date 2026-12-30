#!/usr/bin/env python3
"""Render six content fields. Output is a draft, never a delivery decision."""
import argparse
import re
import sys

from gate_checklist import EN_END, ZH_END
from gate_six_sections import EN, ZH
from request_flow import read_json

FIELDS = ('role', 'background', 'objective', 'requirements', 'style', 'constraints')


def render(parts, lang):
    if not isinstance(parts, dict) or set(parts) != set(FIELDS):
        raise ValueError('Expected exactly: ' + ', '.join(FIELDS))
    titles, ending = (ZH, ZH_END) if lang == 'zh' else (EN, EN_END)
    blocks = []
    for field, title in zip(FIELDS, titles):
        body = parts[field]
        if not isinstance(body, str) or not body.strip():
            raise ValueError('Missing content: ' + field)
        if re.search(r'^[ \t]*(?:#{1,6}(?:\s|$)|`{3,}|~{3,})', body, re.M):
            raise ValueError('Unexpected heading or fence: ' + field)
        if ZH_END in body or EN_END in body:
            raise ValueError('Omit the fixed closing sentence: ' + field)
        blocks.append(f'# {title}\n{body.strip()}')
    return '\n\n'.join(blocks) + '\n- ' + ending + '\n'


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--input', required=True)
    p.add_argument('--lang', choices=('zh', 'en'), required=True)
    a = p.parse_args()
    try:
        sys.stdout.write(render(read_json(a.input), a.lang))
    except (ValueError, OSError) as exc:
        print(exc, file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
