# -*- coding: utf-8 -*-
"""生成「公式与术语速查」数据（quickref.json），供三站与中枢的独立抽屉共用。

数据源全部来自冻结的 src/ 与已入库的 build/data/，不用正则猜正文：
  - 公式 391 行：src/senior.html 的 BODIES_GZ_B64 解压后 hs-48（附录 A · 公式速查表）
    每行三列现成字段：公式富文本 f / 条件 c / 出处章节 ch+sec
  - 术语 149 词：build/data/terms.json（词 → 挂载篇目），这是检索补丁词表
  - 术语英文名与首次定义章节：src/senior 解压后 hs-49（附录 B · 术语表），仅交集词有
  - 术语「释义」不另存：关联篇目的作者手写本质在 window.K12.items 里已有，
    抽屉打开时现场查 it.s/it.e，零重复存储、零误标

产物 build/data/quickref.json 由 build.py 注入到三站 payload 与中枢。
一次性脚本：产物入库，构建不依赖解压正文。

用法：python build/gen_quickref.py
"""
import io, os, re, json, base64, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, 'src')
DATA = os.path.join(HERE, 'data')


def senior_bodies():
    s = io.open(os.path.join(SRC, 'senior.html'), encoding='utf-8').read()
    m = re.search(r'BODIES_GZ_B64\s*=\s*["\']([A-Za-z0-9+/=]+)["\']', s)
    if not m:
        raise SystemExit('src/senior.html 找不到 BODIES_GZ_B64')
    return json.loads(zlib.decompress(base64.b64decode(m.group(1)),
                                     16 + zlib.MAX_WBITS).decode('utf-8'))


def tds_of(tr):
    return re.findall(r'<td>([\s\S]*?)</td>', tr)


def jump_of(html):
    ch = re.search(r'data-jump-ch="([^"]+)"', html)
    sec = re.search(r'data-jump-sec="([^"]+)"', html)
    return (ch.group(1) if ch else '', sec.group(1) if sec else '')


def formulas(bodies):
    """附录 A：38 张小表，每行 = 公式 + 条件 + 出处。"""
    out = []
    a = bodies['hs-48']
    for table in re.findall(r'<table>[\s\S]*?</table>', a):
        for tr in re.findall(r'<tr>([\s\S]*?)</tr>', table):
            tds = tds_of(tr)
            if len(tds) != 3:
                continue
            ch, sec = jump_of(tds[2])
            out.append({
                'f': tds[0].strip(),   # 公式富文本（保留上下标）
                'c': re.sub(r'<[^>]+>', '', tds[1]).strip(),  # 条件/何时用
                'h': ch,               # 出处章节 id，如 hs-03
                'p': sec,              # 节号，如 1.2
            })
    return out


def appendix_b(bodies):
    """附录 B：中文术语 → 英文名 + 首次定义章节（给交集词补全元数据）。"""
    out = {}
    for tr in re.findall(r'<tr>([\s\S]*?)</tr>', bodies['hs-49']):
        tds = tds_of(tr)
        if len(tds) < 3:
            continue
        w = re.sub(r'<[^>]+>', '', tds[0]).strip()
        en = re.sub(r'<[^>]+>', '', tds[1]).strip()
        ch, sec = jump_of(tds[2])
        if w:
            out[w] = {'en': en, 'h': ch, 'p': sec}
    return out


def terms(bodies):
    """149 检索词：词 → 有效挂载篇目 + 附录 B 元数据（若有）。"""
    raw = json.load(io.open(os.path.join(DATA, 'terms.json'), encoding='utf-8'))
    k12 = json.load(io.open(os.path.join(DATA, 'k12.json'), encoding='utf-8'))
    valid = {it['k'] for it in k12['items']}
    en = appendix_b(bodies)
    w2a = {}
    for art, words in raw.items():
        if art not in valid:
            continue
        for w in words:
            w2a.setdefault(w, []).append(art)
    out = []
    for w in sorted(w2a):
        rec = {'w': w, 'a': sorted(set(w2a[w]))}
        meta = en.get(w)
        if meta:
            rec.update(meta)
        out.append(rec)
    return out


def main():
    bodies = senior_bodies()
    data = {'terms': terms(bodies), 'formulas': formulas(bodies)}
    path = os.path.join(DATA, 'quickref.json')
    io.open(path, 'w', encoding='utf-8').write(
        json.dumps(data, ensure_ascii=False, separators=(',', ':')))
    print('速查数据：术语 %d 词 / 公式 %d 行 / %.1f KB'
          % (len(data['terms']), len(data['formulas']),
             os.path.getsize(path) / 1024))
    print('  交集词有英文名：%d' % sum(1 for t in data['terms'] if t.get('en')))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
