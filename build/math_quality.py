"""Audit the actual content embedded in dist. Only explicit reviews may approve items."""
import argparse
import base64
import collections
import gzip
import hashlib
import json
import re
import sys
from pathlib import Path
from xml.etree import ElementTree

from check_copy import grab_js_const

ROOT = Path(__file__).resolve().parents[1]
QA = ROOT / 'quality'
STAGES = {'P': 'primary', 'J': 'junior', 'S': 'senior'}
SIZES = {'P-E': 695, 'J-E': 262, 'S-E': 626, 'P-F': 120, 'J-F': 84, 'S-F': 492}
STATUSES = ('通过', '需修订', '待复核')
EX = re.compile(r'<p><strong>例 (\d+)</strong>.*?(?=<p><strong>例 \d+</strong>|<h[1-6]|\Z)', re.S)
FIG = re.compile(r'<figure[^>]*data-svg="([^"]+)"[^>]*><figcaption>(.*?)</figcaption></figure>', re.S)


def digest(value):
    text = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':'))
    return hashlib.sha256(text.encode()).hexdigest()


def packed(page, name):
    match = re.search(r'const\s+' + name + r'_GZ_B64\s*=\s*"([^"]+)"', page)
    if not match:
        raise ValueError('缺少压缩包 ' + name)
    return json.loads(gzip.decompress(base64.b64decode(match[1], validate=True)))


def inventory(folder=ROOT / 'dist'):
    """Extract examples, captions and SVGs in original chapter order."""
    items, counts = {}, collections.Counter()
    titles = {x['id']: x['title'] for x in json.loads(
        (ROOT / 'build/data/inventory_senior.json').read_text(encoding='utf8'))}

    def add(kind, node, title, slot, data, media=None):
        group = stage + '-' + kind
        counts[group] += 1
        key = f'{group}{counts[group]:03d}'
        ref = f'{stage.lower()}:{node}/{kind}/{slot}'
        fingerprint = digest([ref, title, data, media])
        items[key] = dict(ref=ref, sha256=fingerprint, node=node, title=title, data=data, svg=media)

    for stage, file in STAGES.items():
        page = (folder / (file + '.html')).read_text(encoding='utf8')
        used = []
        if stage == 'S':
            images = packed(page, 'SVGS')
            bodies = packed(page, 'BODIES')
            for node, body in sorted(bodies.items()):
                examples = list(EX.finditer(body))
                if len(examples) != body.count('<strong>解</strong>'):
                    raise ValueError(f'{node} 例题与解答没有一一对应')
                for slot, match in enumerate(examples, 1):
                    block = match[0]
                    if block.count('<strong>解</strong>') != 1:
                        raise ValueError(f'{node} 例题 {slot} 缺解或重复')
                    linked = {name: digest(images[name]) for name, _ in FIG.findall(block)}
                    add('E', node, titles[node], slot, dict(body=block, linked=linked))
                for name, caption in FIG.findall(body):
                    used.append(name)
                    add('F', node, titles[node], name, dict(c=caption), images[name])
        else:
            images = grab_js_const(page, 'MEDIA_SVGS')
            for point in grab_js_const(page, 'POINTS'):
                for slot, example in enumerate(point['ex'], 1):
                    if not all(example.get(k, '').strip() for k in ('q', 'so', 'an')):
                        raise ValueError(f"{point['id']} 第{slot}题缺题干、推导或答案")
                    add('E', point['id'], point['t'], slot, example)
                for fig in point['md']:
                    name = fig['f']
                    used.append(name)
                    add('F', point['id'], point['t'], name, fig, images[name])
        if len(used) != len(set(used)) or set(used) != set(images):
            raise ValueError(f'{file} 配图重复引用或有未引用资源，请复核编号')
        for name, svg in images.items():
            root = ElementTree.fromstring(svg)
            if not root.tag.endswith('svg') or not root.get('viewBox'):
                raise ValueError(f'{name} 缺少 SVG 或 viewBox')
    if counts != SIZES:
        raise ValueError(f'覆盖范围发生变化。实际 {dict(counts)}，预期 {SIZES}')
    return items


def reviews():
    result = {}
    for stage in STAGES.values():
        path = QA / (stage + '.jsonl')
        for line, raw in enumerate(path.read_text(encoding='utf8').splitlines(), 1):
            row = json.loads(raw)
            key = row['id']
            if key in result or STAGES[key[0]] != stage:
                raise ValueError(f'{path.name}:{line} 重复编号或学段错误 {key}')
            result[key] = row
    return result


def validate(items, rows, strict=False):
    errors = []
    for key in sorted(items.keys() | rows.keys()):
        row, item = rows.get(key), items.get(key)
        if item is None or row is None:
            errors.append(key + (' 缺少审定记录' if row is None else ' 对应内容已移除'))
            continue
        if row.get('ref') != item['ref'] or row.get('sha256') != item['sha256']:
            errors.append(f"{key} 内容或定位变化，需重审 {item['ref']}")
        if row.get('status') not in STATUSES or not isinstance(row.get('evidence'), str) or not row['evidence'].strip():
            errors.append(key + ' 缺少结论或依据')
        elif strict and row['status'] != '通过':
            errors.append(key + ' ' + row['status'])
    return errors


def check(strict=False):
    items, rows = inventory(), reviews()
    print('数学审定记录', len(items), dict(collections.Counter(r['status'] for r in rows.values())))
    return validate(items, rows, strict)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--strict', action='store_true', help='存在争议或修订项时也失败')
    parser.add_argument('--show', help='查看当前内容与已有审定记录，例如 J-E234')
    parser.add_argument('--html', type=Path, help='导出单文件审定报告')
    args = parser.parse_args()
    if args.show:
        print(json.dumps([inventory()[args.show], reviews().get(args.show)], ensure_ascii=False, indent=2))
        return 0
    errors = check(args.strict)
    if errors:
        print('\n'.join(errors[:25]))
        print(f'共 {len(errors)} 项未满足要求', file=sys.stderr)
        return 1
    if args.html:
        from math_report import write
        write(args.html, inventory(), reviews())
    return 0


if __name__ == '__main__':
    sys.exit(main())
