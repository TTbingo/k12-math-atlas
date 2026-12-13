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


# ---------------------------------------------------------------- 富文本 → 纯文本
# 条件列（第三列「什么时候用」）是给人读的一句话，不是要排版的公式：它最终由
# 前端 esc() 转义后塞进 <span class="qr-row-c">，所以必须在这里就变成纯文本。
# 只 re.sub('<[^>]+>','') 会出两类事故（2026-12-14 修）：
#   ① \frac{1}{a} 去掉标签后分子分母并排 → 页面上读成 1a，除法变乘法；
#   ② 单元格里的 &gt; 原样留下，前端 esc 再转一次 → 用户看到 "a &gt; b"。
# 所以按结构换写成数学写法，最后统一 html.unescape 一次。

SUP_MAP = {'0': '⁰', '1': '¹', '2': '²', '3': '³', '4': '⁴', '5': '⁵', '6': '⁶',
           '7': '⁷', '8': '⁸', '9': '⁹', '+': '⁺', '-': '⁻', '−': '⁻', '=': '⁼',
           '(': '⁽', ')': '⁾', 'n': 'ⁿ', 'i': 'ⁱ', 'k': 'ᵏ', 'm': 'ᵐ', 'p': 'ᵖ',
           't': 'ᵗ', 'x': 'ˣ', 'y': 'ʸ', 'a': 'ᵃ', 'b': 'ᵇ', 'c': 'ᶜ', 'd': 'ᵈ',
           'e': 'ᵉ', 'α': 'ᵅ', 'β': 'ᵝ', 'γ': 'ᵞ', 'θ': 'ᶿ', 'φ': 'ᵠ'}
SUB_MAP = {'0': '₀', '1': '₁', '2': '₂', '3': '₃', '4': '₄', '5': '₅', '6': '₆',
           '7': '₇', '8': '₈', '9': '₉', '+': '₊', '-': '₋', '−': '₋', '=': '₌',
           '(': '₍', ')': '₎', 'n': 'ₙ', 'i': 'ᵢ', 'j': 'ⱼ', 'k': 'ₖ', 'm': 'ₘ',
           'a': 'ₐ', 'e': 'ₑ', 'o': 'ₒ', 'x': 'ₓ', 'h': 'ₕ', 'l': 'ₗ', 'p': 'ₚ',
           's': 'ₛ', 't': 'ₜ', 'u': 'ᵤ', 'v': 'ᵥ'}
# 这些字符出现在分子/分母里时不必加括号，直接写成 a/b；含 √ 的分子要括号，
# 否则 \frac{\sqrt{3}}{2} 会写成 √3/2，读起来像 √3 除以 2i。
_NOPAREN = re.compile(r'^[^\s()（）+\-−×÷·=<>≤≥,，、√]+$')


def _span_body(s, i):
    """s[i:] 以一个 <span ...> 开头，返回 (内部 HTML, 结束下标)。按嵌套配对，不吃亏。"""
    j = s.index('>', i) + 1
    depth, k = 1, j
    while depth:
        a = s.find('<span', k)
        b = s.find('</span>', k)
        if b < 0:
            raise ValueError('span 未闭合：%r' % s[i:i + 80])
        if 0 <= a < b:
            depth, k = depth + 1, a + 5
        else:
            depth, k = depth - 1, b + 7
    return s[j:k - 7], k


def _brace(x):
    return x if _NOPAREN.match(x) else '(%s)' % x


def _two_children(body):
    """取 m-frac 里的 m-num / m-den 两段内部 HTML。"""
    i = body.find('<span')
    if i < 0:
        return body, ''
    a, end = _span_body(body, i)
    rest = body[end:]
    j = rest.find('<span')
    b = rest
    if j >= 0:
        b, _ = _span_body(rest, j)
    return a, b


def rich_to_plain(s):
    """把附录 A 条件列的富文本换成可读纯文本（分数写成 a/b，不再依赖 CSS）。"""
    s = str(s or '')
    out, i = [], 0
    while True:
        a = s.find('<span', i)
        if a < 0:
            out.append(s[i:])
            break
        out.append(s[i:a])
        body, end = _span_body(s, a)
        cls = re.search(r'class="([^"]*)"', s[a:s.index('>', a) + 1])
        cls = cls.group(1) if cls else ''
        inner = rich_to_plain(body)
        if 'm-frac' in cls:
            num, den = _two_children(body)
            num_s, den_s = _brace(rich_to_plain(num)), _brace(rich_to_plain(den))
            if s[end:end + 1] == 'i':
                # \frac{\sqrt{3}}{2}i 要写成 (√3/2)i：写成 (√3)/2i 会被读成 √3 除以 2i
                if num_s[:1] == '(' and num_s[-1:] == ')':
                    num_s = num_s[1:-1]
                out.append('(%s/%s)i' % (num_s, den_s))
                i = end + 1
                continue
            out.append('%s/%s' % (num_s, den_s))
        elif 'm-rad' in cls:
            # 根号线是画出来的，纯文本里用括号交代它的范围
            out.append(_brace(inner))
        elif 'm-sqrt' in cls:
            out.append(inner)              # 根号是源码里的字面 √，这里不再补一个
        elif 'm-rt-idx' in cls:
            out.append(''.join(SUP_MAP.get(ch, ch) for ch in inner))
        elif 'm-vec' in cls:
            out.append(inner + '\u20d7')
        elif 'm-hat' in cls:
            out.append(inner + '\u0302')
        elif 'm-over' in cls:
            out.append(inner + '\u0305')
        else:                       # math-inl / m-bf / m-rm / m-txt / m-cases …
            out.append(inner)
        i = end
    s = ''.join(out)

    def sup(m):
        raw = m.group(1)
        if '<sub' in raw:          # 上标套下标（p₁^a₁）没有现成字符，退回 ^(…) 写法
            inner = re.sub(r'<sub[^>]*>([\s\S]*?)</sub>',
                           lambda x: ''.join(SUB_MAP.get(c, c) for c in x.group(1)), raw)
            return '^(%s)' % re.sub(r'<[^>]+>', '', inner).strip()
        t = re.sub(r'<[^>]+>', '', raw).strip()
        conv = ''.join(SUP_MAP.get(ch, '') for ch in t)
        return conv if conv and len(conv) == len(t) else '^(%s)' % t

    def sub(m):
        t = re.sub(r'<[^>]+>', '', m.group(1)).strip()
        conv = ''.join(SUB_MAP.get(ch, '') for ch in t)
        return conv if conv and len(conv) == len(t) else '_(%s)' % t

    s = re.sub(r'<sup[^>]*>([\s\S]*?)</sup>', sup, s)
    s = re.sub(r'<sub[^>]*>([\s\S]*?)</sub>', sub, s)
    s = re.sub(r'<[^>]+>', '', s)          # 只剩 <br> 之类
    s = html.unescape(s)                   # &gt; → >（只此一次，前端 esc 才不会再转义）
    return re.sub(r'[ \t\u00a0]+', ' ', s).strip()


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
                'c': rich_to_plain(tds[1]),   # 条件/何时用（纯文本，分数写 a/b，不留实体）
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
