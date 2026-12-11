# -*- coding: utf-8 -*-
"""生成「公式与术语速查」数据（quickref.json），供三站与中枢的独立抽屉共用。

数据源全部来自冻结的 src/ 与已入库的 build/data/，不用正则猜正文：
  - 公式 391 行：src/senior.html 的 BODIES_GZ_B64 解压后 hs-48（附录 A · 公式速查表）
    每行三列现成字段：公式富文本 f / 条件 c / 出处章节 ch+sec
  - 术语 149 词：build/data/terms.json（词 → 挂载篇目），这是检索补丁词表
  - 术语英文名与首次定义章节：src/senior 解压后 hs-49（附录 B · 术语表），仅交集词有
  - 术语「释义」不另存：关联篇目的作者手写本质在 window.K12.items 里已有，
    抽屉打开时现场查 it.s/it.e，零重复存储、零误标

  - 小学/初中 103 条：build/data/glossary_pj.json（外部整理，已逐条核对 nodes 全在 k12 内）
    公式 44 条 / 术语 59 条；只取 plain 纯文本（expr 的 LaTeX 一律不进产物），
    nodes 作跳转篇目，st 标学段；与高中词表重名的 3 条做字段合并。

产物 build/data/quickref.json 由 build.py 注入到三站 payload 与中枢。
一次性脚本：产物入库，构建不依赖解压正文。

用法：python build/gen_quickref.py
"""
import io, os, re, json, base64, zlib, html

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


def glossary_pj():
    """小学/初中 103 条：返回 (术语列表, 公式列表)，字段对齐现有 QR 结构。

    只用 plain（已脱 LaTeX 的纯文本）并做 HTML 转义，expr 一个字符都不取；
    st 标学段供抽屉过滤，src='pj' 供详情走 nodes 跳转而非高中章节 h。
    """
    raw = json.load(io.open(os.path.join(DATA, 'glossary_pj.json'), encoding='utf-8'))
    k12 = json.load(io.open(os.path.join(DATA, 'k12.json'), encoding='utf-8'))
    valid = {it['k']: it['st'] for it in k12['items']}
    esc = lambda s: html.escape(s, quote=False)

    ts, fs = [], []
    for x in raw['items']:
        for n in x['nodes']:
            if n not in valid:
                raise SystemExit('glossary %s 挂了不存在的篇目 %s' % (x['id'], n))
            if valid[n] != x['stage']:
                raise SystemExit('glossary %s 学段错配 %s' % (x['id'], n))
        if '\\' in x['plain'] or '$' in x['plain']:
            raise SystemExit('glossary %s 的 plain 仍含 LaTeX' % x['id'])
        base = {'st': [x['stage']], 'src': 'pj', 'd': x['domain'], 'id': x['id']}
        if x['type'] == 'term':
            # defn/use 是纯文本，留原文，渲染层统一 esc()
            ts.append(dict(base, w=x['name'], a=sorted(set(x['nodes'])),
                           defn=x['plain'], use=x['usage']))
        else:
            # f 直接进 innerHTML，先转义；c 是纯文本留原文由渲染 esc()
            fs.append(dict(base, f=esc(x['plain']), c=x['usage'],
                           name=x['name'], nodes=sorted(set(x['nodes']))))
    return ts, fs


STAGE_ORDER = ['p', 'j', 's']


def refine_stages(terms, items, appb):
    """术语学段以「证据」为准，不按来源一刀切。

    高中词表（terms.json）是全站检索词表，149 词原本被一律标成 ['s']，
    导致「公倍数」「鸡兔同笼」这类纯小学词在抽屉里被当成高中词，
    按小学筛选时反而消失。

    判定规则（只加不减，唯一例外是硬证据）：
      1. 词在附录 B（作者手写术语表）→ 加 's'
      2. 词出现在某学段篇目的**标题**里 → 加该学段（标题命中精度高，
         正文子串命中会带出「复数 → 1~20 的认识」这种噪声，不用）
      3. 原判纯 ['s']、却一篇文章都不在高中、又不在附录 B → 去掉 's'
    其余情况一律保留原标记，宁可多标不漏标。
    """
    meta = {it['k']: (it['t'], it['st']) for it in items}
    changed = 0
    for t in terms:
        w, a, old = t['w'], t.get('a', []), list(t['st'])
        has_s = any(k.startswith('s:') for k in a)
        if not has_s:
            # 一篇高中篇目都不沾的词不可能是高中词（附录 B 收录了它也不行，
            # 那只说明它在术语表的「前置概念」位置上出现过）。
            got = {meta[k][1] for k in a if k in meta and meta[k][1] in ('p', 'j')}
            new = sorted(got, key=STAGE_ORDER.index) if got else ['p']
            if new != old:
                t['st'] = new
                changed += 1
            continue
        got = set(old)
        if w in appb:
            got.add('s')
        for k in a:
            m = meta.get(k)
            if m and w in m[0]:
                got.add(m[1])
        new = sorted(got, key=STAGE_ORDER.index) if got else ['s']
        if new != old:
            t['st'] = new
            changed += 1
    return changed


def merge(terms_hs, forms_hs, terms_pj, forms_pj):
    """合并：高中条目标 st=['s']；小初重名术语并入现有词（保留 en/h/p，补 defn/use）。"""
    for t in terms_hs:
        t['st'] = ['s']
    for f in forms_hs:
        f['st'] = ['s']
    by_w = {t['w']: t for t in terms_hs}
    merged = 0
    for t in terms_pj:
        old = by_w.get(t['w'])
        if not old:
            terms_hs.append(t)
            by_w[t['w']] = t
            continue
        # 重名：保留高中的 en/h/p + 小初的定义/用途，篇目取并集，学段标记为多段
        old['defn'] = t['defn']
        old['use'] = t['use']
        old['d'] = t['d']
        old['a'] = sorted(set(old['a']) | set(t['a']))
        old['st'] = sorted(set(old['st']) | set(t['st']))
        merged += 1
    return {'terms': terms_hs, 'formulas': forms_hs + forms_pj}, merged


def main():
    bodies = senior_bodies()
    t_pj, f_pj = glossary_pj()
    data, merged = merge(terms(bodies), formulas(bodies), t_pj, f_pj)
    k12 = json.load(io.open(os.path.join(DATA, 'k12.json'), encoding='utf-8'))
    fixed = refine_stages(data['terms'], k12['items'], set(appendix_b(bodies)))
    path = os.path.join(DATA, 'quickref.json')
    io.open(path, 'w', encoding='utf-8').write(
        json.dumps(data, ensure_ascii=False, separators=(',', ':')))
    # 强断言：文案值里不得出现 LaTeX 反斜杠（扫解析后的值，不扫 JSON 转义串）
    def bad(s):
        return isinstance(s, str) and '\\' in s
    for t in data['terms']:
        for v in t.values():
            if bad(v):
                raise SystemExit('!! 术语 %s 含 LaTeX 反斜杠' % t.get('w'))
    for f in data['formulas']:
        for v in f.values():
            if bad(v):
                raise SystemExit('!! 公式 %s 含 LaTeX 反斜杠' % f.get('c'))
    print('速查数据：术语 %d 词 / 公式 %d 行 / %.1f KB'
          % (len(data['terms']), len(data['formulas']),
             os.path.getsize(path) / 1024))
    print('  小初并入 %d 条，重名合并 %d 条，有英文名 %d 条'
          % (len(t_pj) + len(f_pj), merged,
             sum(1 for t in data['terms'] if t.get('en'))))
    print('  学段重标 %d 条' % fixed)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
