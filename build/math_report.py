"""Export a self-contained viewer for a validated inventory."""
import base64
import json
from pathlib import Path


def write(path, items, reviews):
    root = Path(__file__).resolve().parents[1]
    template = (root / 'quality/reader.html').read_text(encoding='utf8')
    source = (root / 'src/senior.html').read_text(encoding='utf8')
    css = '.math-inl {' + source.split('.math-inl {', 1)[1].split('/* ===== Detail Sidebar', 1)[0]
    records = []
    for key, item in items.items():
        record = {**reviews[key], 'title': item['title'], 'data': item['data']}
        if item['svg']:
            record['image'] = base64.b64encode(item['svg'].encode()).decode()
        records.append(record)
    payload = json.dumps(records, ensure_ascii=False).replace('<', r'\u003c')
    path.write_text(template.replace('/*MATH*/', css).replace('/*DATA*/', payload), encoding='utf8')
