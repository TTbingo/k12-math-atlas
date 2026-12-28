# -*- coding: utf-8 -*-
"""生成「公式与术语速查」数据（quickref.json），供三站与中枢的独立抽屉共用。

数据源全部来自冻结的 src/ 与已入库的 build/data/，不用正则猜正文：
  - 公式 391 行：src/senior.html 的 BODIES_GZ_B64 解压后 hs-48（附录 A · 公式速查表）
    每行三列现成字段：公式富文本 f / 条件 c / 出处章节 ch+sec
  - 术语 149 词：build/data/terms.json（词 → 挂载篇目），这是检索补丁词表
  - 术语英文名与首次定义章节：src/senior 解压后 hs-49（附录 B · 术语表），仅交集词有
  - 术语「是什么 / 怎么用」：build/data/glossary_extra.json（146 条独立定义，
    由 backfill_extra_defs 按 w 精确回填）。补齐后 205 条术语全部有自己的定义，
    不再回退到「关联篇目的核心本质」；漏一条 build 就报错。

  - 小学/初中 103 条：build/data/glossary_pj.json（外部整理，已逐条核对 nodes 全在 k12 内）
    公式 44 条 / 术语 59 条；只取 plain 纯文本（expr 的 LaTeX 一律不进产物），
    nodes 作跳转篇目，st 标学段；与高中词表重名的 3 条做字段合并。

  字段约定：defn/use 是纯文本（渲染层统一 esc）；d 只放学段内的「领域」
  （数与运算 / 图形与几何…），glossary_extra 的「性质」分类另存 cat，
  两者语义不同，不共用字段。

  学段分义是「稀疏覆写」：小学口径与后续定义不同（概念跃迁，或小学只认
  直观口径）的词才写 defn_by {p|j|s}（现 27 条），没写到的学段回落到 defn
  （所以 defn 必须是能独立看懂的全貌说法）。
  5 条超纲词另带 tag（高阶拓展徽章），避免初中生误以为必考。

  关联篇目做「排序 + 折叠」而不是删：terms.json 的全站高召回关联一条不动
  （总关联数不变），由 rank_term_articles 按「首次定义章 / 标题 / 短标题 / 本质 /
  手写关键词 / 仅正文提及」打分排序，并在 core 写核心篇目数；前端首屏只展开
  min(core, 4) 张，其余进折叠区。core 为 0 的词说明只在正文顺带出现，
  前端按原文提示，不再假装是核心。

产物 build/data/quickref.json 由 build.py 注入到三站 payload 与中枢。
一次性脚本：产物入库，构建不依赖解压正文。

用法：python build/gen_quickref.py
"""
import io, os, re, sys, json, base64, zlib, html, hashlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, 'src')
DATA = os.path.join(HERE, 'data')
FORMULA_IDS = os.path.join(DATA, 'formula_ids.json')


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


def _formula_sig(row):
    raw = '%s|%s|%s|%s' % (row.get('h', ''), row.get('p', ''),
                           row.get('f', ''), row.get('c', ''))
    return hashlib.sha1(raw.encode('utf-8')).hexdigest()[:16]


def assign_formula_ids(rows):
    """给高中附录 A 的每条公式分配显式稳定 id（审查 M3）。

    旧锁键用「章|节|名称或条件前 40 字」，同节重名再按出现顺序加 #2/#3：
    在重名组中间插入/删除一条，后面的键就会指向另一条公式。这里把 id 落到源数据
    formula_ids.json（hs-f-NNN），与顺序无关：
      1. 先按内容签名（h|p|f|c）精确复用旧 id——公式重排、别处增删都不影响；
      2. 改了一个错别字导致签名变化时，按同 (h,p) 未匹配项顺序配对，仍保留原 id；
      3. 真正新增的行分配下一个未用序号。
    返回 (rows_with_id, entries)；entries 即 formula_ids.json 的 items。
    """
    old = []
    if os.path.exists(FORMULA_IDS):
        old = json.load(io.open(FORMULA_IDS, encoding='utf-8')).get('items') or []
    out = [dict(r) for r in rows]
    ids = [None] * len(out)
    used = set()
    by_sig = {}
    for e in old:
        by_sig.setdefault(e.get('sig'), []).append(e)
    for i, r in enumerate(out):            # 1) 精确签名
        for e in by_sig.get(_formula_sig(r)) or []:
            if e['id'] not in used:
                ids[i] = e['id']; used.add(e['id']); break
    for i, r in enumerate(out):            # 2) 同章同节配对（改字保留 id）
        if ids[i]:
            continue
        for e in old:
            if e['id'] in used:
                continue
            if e.get('h') == r.get('h') and e.get('p') == r.get('p'):
                ids[i] = e['id']; used.add(e['id']); break
    mx = 0
    for e in old:                          # 3) 新增行
        m = re.match(r'hs-f-(\d+)$', e.get('id') or '')
        if m:
            mx = max(mx, int(m.group(1)))
    for i in range(len(out)):
        if not ids[i]:
            mx += 1
            ids[i] = 'hs-f-%03d' % mx
    entries = []
    for r, fid in zip(out, ids):
        r['id'] = fid
        entries.append({'id': fid, 'sig': _formula_sig(r),
                        'h': r.get('h', ''), 'p': r.get('p', '')})
    return out, entries


def formulas(bodies):
    """附录 A：38 张小表，每行 = 公式 + 条件 + 出处（显式 id 由 assign_formula_ids 分配）。"""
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
      3. 词带 defn_by 的学段键 → 加该学段。写得出该学段专属定义，就是该
         学段的硬证据；漏并会让「只看本学段」把词筛掉（词明明有本站释义
         却搜不到，2026-12-14 报的 8 个「词×学段」组合就是这么漏的）
      4. 原判纯 ['s']、却一篇文章都不在高中、又不在附录 B → 去掉 's'
    其余情况一律保留原标记，宁可多标不漏标。
    """
    meta = {it['k']: (it['t'], it['st']) for it in items}
    changed = 0
    for t in terms:
        w, a, old = t['w'], t.get('a', []), list(t['st'])
        # 3. 手写分义档本身就是学段证据；键在 backfill_extra_defs 已校验过，
        #    这里再与 STAGE_KEYS 取交，防止别处塞进来的词条绕过体检。
        by = {k for k in (t.get('defn_by') or {}) if k in STAGE_KEYS}
        has_s = any(k.startswith('s:') for k in a)
        if not has_s:
            # 一篇高中篇目都不沾的词不可能是高中词（附录 B 收录了它也不行，
            # 那只说明它在术语表的「前置概念」位置上出现过）。
            # 例外：defn_by 写了 's' 档，说明作者确认它有高中说法（如拐点
            # 的「二阶导数变号」），该站要能查到——只是没有本站关联篇目。
            got = {meta[k][1] for k in a if k in meta and meta[k][1] in ('p', 'j')}
            got |= by
            new = sorted(got, key=STAGE_ORDER.index) if got else ['p']
            if new != old:
                t['st'] = new
                changed += 1
            continue
        got = set(old) | by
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



STAGE_KEYS = ('p', 'j', 's')


def _text_ok(w, field, s, minlen):
    """术语文案的通用体检：长度、LaTeX、实体、裸上下标、尖括号。"""
    if not isinstance(s, str) or len(s.strip()) < minlen:
        raise SystemExit('glossary_extra「%s」的 %s 少于 %d 字' % (w, field, minlen))
    if '\\' in s or '$' in s:
        raise SystemExit('glossary_extra「%s」的 %s 仍含 LaTeX' % (w, field))
    if re.search(r'&[a-zA-Z#0-9]+;', s):
        raise SystemExit('glossary_extra「%s」的 %s 含 HTML 实体' % (w, field))
    if re.search(r'[\^_]', s):
        raise SystemExit('glossary_extra「%s」的 %s 含裸 ^/_ 上下标' % (w, field))
    # 注意：< 和 > 在这里是合法的数学比较符（单调性 x₁ < x₂），
    # 只拦真正的标签开头（<b、</、<!），渲染层 esc() 会把比较符转成 &lt; &gt;
    if re.search(r'<[a-zA-Z/!]', s):
        raise SystemExit('glossary_extra「%s」的 %s 含 HTML 标签' % (w, field))


def backfill_extra_defs(terms):
    """从 build/data/glossary_extra.json 回填缺失的术语独立定义、学段分义与拓展标签。

    只补没有 defn 的词，已有定义（小初 59 条）一律不动，避免覆盖人工校对过的文本；
    defn_by / tag 则无条件套到命中的词上（小初条目也可能需要分义）。
    cat 是「性质」分类（核心概念 / 定理与不等式…），与 d「领域」不是一套东西，
    单独放 cat，不写进 d。

    三条体检（任一不过就中止，产物不落盘）：
    - defn_by 的键只能是 p / j / s，每档 ≥ 20 字，符号规则同 defn
    - 带 defn_by 的词必须自己有 defn：抽屉在任何学段都要有兜底说法
    - tag 是单行短标签（≤ 40 字），不能含 HTML
    """
    p = os.path.join(DATA, 'glossary_extra.json')
    if not os.path.exists(p):
        return 0, 0, 0
    extra = json.load(io.open(p, encoding='utf-8'))
    items = extra.get('items') or []
    ws = [x.get('w') for x in items]
    dup = sorted({w for w in ws if ws.count(w) > 1})
    if dup:
        raise SystemExit('glossary_extra 词条重复：%s' % dup[:5])
    for x in items:
        w = x.get('w')
        if not (x.get('defn') or '').strip() or not (x.get('use') or '').strip():
            raise SystemExit('glossary_extra「%s」缺 defn 或 use' % w)
        _text_ok(w, 'defn', x.get('defn'), 20)
        _text_ok(w, 'use', x.get('use'), 10)
        by = x.get('defn_by') or {}
        if by:
            bad = sorted(set(by) - set(STAGE_KEYS))
            if bad:
                raise SystemExit('glossary_extra「%s」的 defn_by 含非法学段键 %s'
                                 % (w, bad))
            for k, v in by.items():
                _text_ok(w, 'defn_by[%s]' % k, v, 20)
        if x.get('tag'):
            tg = x['tag']
            if len(tg.strip()) > 40 or '\n' in tg:
                raise SystemExit('glossary_extra「%s」的 tag 超过 40 字或含换行' % w)
            if re.search(r'[<>]', tg) or re.search(r'&[a-zA-Z#0-9]+;', tg):
                raise SystemExit('glossary_extra「%s」的 tag 含 HTML' % w)
    by_w = {x['w']: x for x in items}
    filled = staged = tagged = 0
    for t in terms:
        hit = by_w.get(t.get('w'))
        if not hit:
            continue
        if not t.get('defn'):
            t['defn'] = hit['defn']
            t['use'] = hit['use']
            if not t.get('cat') and hit.get('cat'):
                t['cat'] = hit['cat']
            filled += 1
        if hit.get('defn_by'):
            t['defn_by'] = dict(hit['defn_by'])
            staged += 1
        if hit.get('tag'):
            t['tag'] = hit['tag']
            tagged += 1
    return filled, staged, tagged


def check_senior_kw():
    """高中 38 章每章至少 5 个手写 kw——缺了 core=0 会暴涨（曾 41 词）。"""
    inv = json.load(io.open(os.path.join(DATA, 'inventory_senior.json'),
                            encoding='utf-8'))
    ch = [x for x in inv if x.get('kind') == 'chapter']
    thin = ['%s(%d)' % (x['id'], len(x.get('kw') or [])) for x in ch
            if len(x.get('kw') or []) < 5]
    if len(ch) != 38 or thin:
        raise SystemExit('!! 高中章 kw 缺失或不足 5 个（章数 %d）：%s'
                         % (len(ch), '、'.join(thin) or '无'))
    return len(ch)


def load_inventory_kw():
    """读取各学段 inventory_*.json 里作者手写的关键词 kw，返回 {'<st>:<id>': [kw…]}。

    inventory 的 id 不带学段前缀（m1-01-01-…），k12.json 的键是 p:m1-01-01-…，
    这里统一拼成 k12 口径；高中 38 章的 kw 已补齐（每章 5–8 个），
    缺字段或缺得过少由 check_senior_kw() 在生成时拦下。
    """
    kw_map = {}
    for st, fn in (('p', 'inventory_primary.json'),
                   ('j', 'inventory_junior.json'),
                   ('s', 'inventory_senior.json')):
        p = os.path.join(DATA, fn)
        if not os.path.exists(p):
            continue
        raw = json.load(io.open(p, encoding='utf-8'))
        rows = raw if isinstance(raw, list) else raw.get('items', [])
        for row in rows:
            rid = row.get('id')
            kws = row.get('kw') or []
            if rid and isinstance(kws, list) and kws:
                kw_map['%s:%s' % (st, rid)] = [str(x) for x in kws if x]
    return kw_map


def rank_term_articles(terms, items, pj_nodes_by_w):
    """按相关度给每条术语的关联篇目 a 排序并写核心篇目数 core。

    只排序、不删关联：terms.json 仍是全站检索的高召回词表，quickref 的总关联数
    由 terms.json 和小初词表决定，前端靠 core 决定首屏展开几张、
    其余收进折叠区。权重：
      +50：高中附录 B 的首次定义章，或小初精编表 glossary_pj.json 指定篇目
      +35：术语词直接出现在篇目标题 t 里
      +20：出现在短标题 s、核心本质 e 或作者手写关键词 kw 里
      +5 ：仅正文/旁栏提及（无任何元数据命中）
    score >= 20 计入 core。

    返回 (有核心篇目的词数, 核心关联数, 关联总数, 首屏卡片数)。
    """
    it_map = {it['k']: it for it in items}
    kw_map = load_inventory_kw()
    st_rank = {'p': 0, 'j': 1, 's': 2}
    with_core = core_links = total_links = screen = 0
    for t in terms:
        w = t.get('w', '')
        arts = t.get('a') or []
        if len(arts) != len(set(arts)):
            raise SystemExit('!! 术语「%s」的关联篇目有重复' % w)
        if not arts:
            t['core'] = 0
            continue
        first_ch = ('s:' + t['h']) if t.get('h') else None
        pj_nodes = pj_nodes_by_w.get(w, set())
        scored = []
        for k in arts:
            score = 0
            if k == first_ch or k in pj_nodes:
                score += 50
            it = it_map.get(k)
            if it:
                if w and w in (it.get('t') or ''):
                    score += 35
                blob = (it.get('s') or '') + ' ' + (it.get('e') or '')
                if w and (w in blob or any(w in x for x in kw_map.get(k, []))):
                    score += 20
            if score == 0:
                score = 5
            scored.append((score, st_rank.get(k.split(':', 1)[0], 9), k))
        scored.sort(key=lambda x: (-x[0], x[1], x[2]))
        t['a'] = [x[2] for x in scored]
        c = sum(1 for x in scored if x[0] >= 20)
        t['core'] = c
        with_core += c > 0
        core_links += c
        total_links += len(scored)
        screen += min(c, 4) if c else min(len(scored), 4)
    return with_core, core_links, total_links, screen


def main(argv=None):
    argv = argv or []
    check = '--check' in argv
    bodies = senior_bodies()
    t_pj, f_pj = glossary_pj()
    f_hs, f_entries = assign_formula_ids(formulas(bodies))
    # 按稳定 ID 补齐独立速查条件，保留冻结基线的签名及原有外部链接。
    conditions = json.load(io.open(os.path.join(DATA, 'formula_conditions.json'), encoding='utf-8'))
    if set(conditions) - {row['id'] for row in f_hs}:
        raise SystemExit('公式条件引用了未知 ID')
    for row in f_hs:
        row['c'] = conditions.get(row['id'], row['c'])
        if row['c'].startswith('同上'):
            raise SystemExit('请展开公式条件：' + row['id'])
    data, merged = merge(terms(bodies), f_hs, t_pj, f_pj)
    filled_extra, staged_n, tagged_n = backfill_extra_defs(data['terms'])
    k12 = json.load(io.open(os.path.join(DATA, 'k12.json'), encoding='utf-8'))
    fixed = refine_stages(data['terms'], k12['items'], set(appendix_b(bodies)))
    # 分义档必须落在该词的学段标记内：否则「只看本学段」会把「有本站专属
    # 定义」的词筛掉（前后端各按 st 过滤，这是唯一可见性判据）。
    miss = [(t['w'], k) for t in data['terms'] for k in (t.get('defn_by') or {})
            if k not in (t.get('st') or [])]
    if miss:
        raise SystemExit('!! defn_by 的学段键没并进 st，该学段搜不到：%s' % miss[:6])
    pj_nodes_by_w = {t['w']: set(t.get('a') or []) for t in t_pj}
    senior_ch = check_senior_kw()
    with_core, core_links, total_links, screen = rank_term_articles(
        data['terms'], k12['items'], pj_nodes_by_w)
    bare = [t['w'] for t in data['terms'] if not t.get('core')]
    if len(bare) > 15:
        raise SystemExit('!! core=0 术语 %d 条（上限 15）：%s\n'
                         '   高中 38 章每章补 5–8 个 kw 后重跑本脚本，别让高频词被判成'
                         '「只在正文顺带提及」。' % (len(bare), '、'.join(bare[:12])))
    path = os.path.join(DATA, 'quickref.json')
    payload = json.dumps(data, ensure_ascii=False, separators=(',', ':'))

    # 公式显式 id 映射（审查 M3）：与 quickref.json 一起构成源数据，必须一起提交
    ids_obj = {
        'note': ('高中附录 A 公式的稳定显式 id（与顺序无关）：'
                 'sig=sha1(h|p|f|c) 前 16 位，用于重排/改字后仍复用原 id；'
                 '由 gen_quickref.py 自动维护，不要手改。'),
        'items': f_entries,
    }
    ids_text = json.dumps(ids_obj, ensure_ascii=False, indent=1) + '\n'
    old_ids = (io.open(FORMULA_IDS, encoding='utf-8').read()
               if os.path.exists(FORMULA_IDS) else '')
    # 强断言：文案值里不得出现 LaTeX 反斜杠（扫解析后的值，不扫 JSON 转义串）。
    # 必须递归——只判 isinstance(v, str) 会跳过 defn_by 这种嵌套字典，
    # 分义档里的转义就成了门禁盲区（27 条现测 0 泄漏；增补分义时递归扫才不漏）。
    def latex_paths(v, path=''):
        if isinstance(v, dict):
            for k, x in v.items():
                for h in latex_paths(x, '%s[%s]' % (path, k)):
                    yield h
        elif isinstance(v, str) and '\\' in v:
            yield path or '?'
    for t in data['terms']:
        hit = next(latex_paths(t), None)
        if hit:
            raise SystemExit('!! 术语 %s 的 %s 含 LaTeX 反斜杠' % (t.get('w'), hit))
    for f in data['formulas']:
        hit = next(latex_paths(f), None)
        if hit:
            raise SystemExit('!! 公式 %s 的 %s 含 LaTeX 反斜杠' % (f.get('c'), hit))
    if check:
        # 幂等门禁：改了 glossary_extra / glossary_pj 却忘了重跑本脚本时，
        # 产物还是旧的，CI 必须能发现。这里只重算不落盘。
        old = io.open(path, encoding='utf-8').read() if os.path.exists(path) else ''
        if old != payload:
            a = len(json.loads(old)['terms']) if old else 0
            raise SystemExit('!! quickref.json 与重算结果不一致（旧 %d 词 / 新 %d 词，'
                             '旧 %d 字节 / 新 %d 字节）。请重跑：python build/gen_quickref.py'
                             % (a, len(data['terms']), len(old), len(payload)))
        if old_ids != ids_text:
            raise SystemExit('!! formula_ids.json 与重算结果不一致（公式显式 id 映射'
                             '过期，%d 条）。请重跑：python build/gen_quickref.py'
                             % len(f_entries))
        print('quickref.json 与重算结果一致（%d 词 / %d 行，公式显式 id %d 条）'
              % (len(data['terms']), len(data['formulas']), len(f_entries)))
    else:
        io.open(path, 'w', encoding='utf-8').write(payload)
        io.open(FORMULA_IDS, 'w', encoding='utf-8', newline='\n').write(ids_text)
    print('速查数据：术语 %d 词 / 公式 %d 行 / %.1f KB'
          % (len(data['terms']), len(data['formulas']), len(payload.encode('utf-8')) / 1024))
    print('  小初并入 %d 条，重名合并 %d 条，有英文名 %d 条'
          % (len(t_pj) + len(f_pj), merged,
             sum(1 for t in data['terms'] if t.get('en'))))
    print('  学段重标 %d 条' % fixed)
    print('  高中 %d 章 kw 已覆盖；core=0（仅正文顺带提及）%d 词：%s'
          % (senior_ch, len(bare), '、'.join(bare)))
    ratio = (100.0 * screen / total_links) if total_links else 0.0
    print('  关联排序：%d/%d 词有核心篇目，核心关联 %d/%d 条，'
          '首屏卡片 %d 张（%.0f%%）'
          % (with_core, len(data['terms']), core_links, total_links, screen, ratio))
    if not total_links or screen > 0.45 * total_links:
        raise SystemExit('!! 关联降噪退化：首屏 %d/%d 条（%.0f%% > 45%%）。'
                         '排序权重或 inventory kw 可能失效，先查 rank_term_articles'
                         % (screen, total_links, ratio))
    no_def = [t['w'] for t in data['terms'] if not t.get('defn')]
    print('  补充定义回填 %d 条（学段分义 %d 条，拓展标签 %d 条），剩余无定义 %d 条'
          % (filled_extra, staged_n, tagged_n, len(no_def)))
    # 分义只在有兜底说法时才有意义：某学段缺档时会回落到 defn，不能是空的
    orphan = [t['w'] for t in data['terms'] if t.get('defn_by') and not t.get('defn')]
    if orphan:
        raise SystemExit('!! 这些术语有 defn_by 却没有 defn 兜底：%s' % orphan[:5])
    if no_def:
        # 产物已落盘（空定义只是体验缺口，不阻断构建），但退出码非 0 提醒补齐
        raise SystemExit('!! 仍有 %d 条术语缺少独立定义：%s\n'
                         '   补法：在 build/data/glossary_extra.json 加 {\"w\":\"%s\",'
                         '\"cat\":\"核心概念\",\"defn\":\"…\",\"use\":\"…\"} 后重跑本脚本。'
                         % (len(no_def), '、'.join(no_def[:12]), no_def[0]))
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
