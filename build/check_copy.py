# -*- coding: utf-8 -*-
"""对外文案数字自动对账（防「说了做不到」）。

    python build/check_copy.py           单独跑
    python build/build.py --check        已挂接，构建校验时自动跑

口径：每个对外数字都能回到 build/data/*.json 或 src/*.html 的真相源。
本脚本从真相源现算一遍，再扫 README.md、assets/gen.py、patch/hub_shell.html、
源页封皮（src/*.html）与展示页（dist/showcase.html）里的对外表述；只要对不上
就报错退出 1。这样审计 P0（「原创配图 690」）与 P1（体积表过时）这类漂移，
下次一跑就能被拦住。

规则本身也受校验：每条对账规则在对应文件里必须**至少匹配一次**（零匹配 = 文案
被改写或规则过期，直接判红），且用 finditer **校验全部匹配**，避免「改了一处
措辞、规则静默失效」或「只校验第一处、后面的写错没拦住」（2026-12-24 R4）。

中枢首页与资源附录的篇数一律由 build.py 按 k12.json 注入
（__N_ALL__ / __N_P__ / __N_J__ / __N_S__ / __N_BRIDGE__），模板里出现
硬编码的 215 / 216 / 94 会被直接判红——2026-12-14 加第 216 篇时正是这里漏了
11 处，线上首页还写着「215 篇」「0 / 94」。

不联网、不改文件，只读。
"""
import hashlib
import io
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA = os.path.join(HERE, 'data')
SRC = os.path.join(ROOT, 'src')
DIST = os.path.join(ROOT, 'dist')


def load(name):
    return json.load(io.open(os.path.join(DATA, name), encoding='utf-8'))


def src_text(name):
    return io.open(os.path.join(SRC, name), encoding='utf-8').read()


def copy_text(rel):
    p = os.path.join(ROOT, rel)
    return io.open(p, encoding='utf-8').read() if os.path.exists(p) else ''


def grab_balanced(text, pattern, opener, closer):
    """截取 `const X = {` / `= [` 之后到配对括号结束的片段。"""
    m = re.search(pattern, text)
    if not m:
        return ''
    i, depth = m.end(), 1
    while i < len(text) and depth:
        c = text[i]
        if c == opener:
            depth += 1
        elif c == closer:
            depth -= 1
        i += 1
    return text[m.end():i - 1]


def grab_js_const(text, name):
    """解析 `const NAME = {...}` / `= [...]` 为 Python 值（识别字符串，括号不误判）。"""
    m = re.search(r'const\s+' + re.escape(name) + r'\s*=\s*([\[{])', text)
    if not m:
        return None
    opener = m.group(1)
    closer = '}' if opener == '{' else ']'
    i = m.end() - 1
    j, depth = i, 0
    in_str, esc, quote = False, False, None
    while j < len(text):
        c = text[j]
        if in_str:
            if esc:
                esc = False
            elif c == '\\':
                esc = True
            elif c == quote:
                in_str = False
        else:
            if c in '"\'':
                in_str, quote = True, c
            elif c == opener:
                depth += 1
            elif c == closer:
                depth -= 1
                if depth == 0:
                    return json.loads(text[i:j + 1])
        j += 1
    return None


def senior_bodies():
    """解压 src/senior.html 的 BODIES_GZ_B64（高中 50 篇正文，含 38 章 + 12 导读/附录）。"""
    import sys
    if HERE not in sys.path:
        sys.path.insert(0, HERE)
    import gen_quickref
    return gen_quickref.senior_bodies()


# ---------------------------------------------------------------- 真相源
def facts():
    f = {}
    k12 = load('k12.json')
    items = k12['items']
    f['n'] = len(items)                                   # 216
    for st in ('p', 'j', 's'):
        f['n_' + st] = sum(1 for x in items if x['st'] == st)
    f['axis'] = len(k12['threads'])                       # 7
    f['level'] = len(k12['levels'])                       # 6
    # 桥分布：p-j / j-s / p-s
    bp = {'pj': 0, 'js': 0, 'ps': 0}
    norm = {'jp': 'pj', 'pj': 'pj', 'sj': 'js', 'js': 'js', 'sp': 'ps', 'ps': 'ps'}
    for br in k12['bridges']:
        a, b = br[0], br[1]
        pair = ''.join(sorted([a[0], b[0]]))
        bp[norm[pair]] += 1
    f['bridge'] = len(k12['bridges'])                     # 196
    f['b_pj'], f['b_js'], f['b_ps'] = bp['pj'], bp['js'], bp['ps']

    # 桥 rel 分布（审查 M5）：改判一条桥后 README / DEVELOPING 的 138/29/20/9 必须同步
    rels = {'prereq': 0, 'bridge': 0, 'extend': 0, 'analogy': 0}
    for br in k12['bridges']:
        rels[br[3]] = rels.get(br[3], 0) + 1
    for rk, rv in rels.items():
        f['rel_' + rk] = rv
    f['rel_weak'] = f['bridge'] - f['rel_prereq']       # 58（三类弱关联合计）

    # 本轴最高落点覆盖：与 k12_runtime.js 的 peakTarget() 同口径——
    # 同轴比当前 lv 更高的最高篇目，若已在「本篇」出边里就没有次级入口
    out_by_src = {}
    for br in k12['bridges']:
        out_by_src.setdefault(br[0], set()).add(br[1])
    by_th = {}
    for x in items:
        by_th.setdefault(x['th'], []).append(x)
    peak = 0
    for it in items:
        best = None
        for x in by_th[it['th']]:
            if x['lv'] > it['lv'] and (best is None or x['lv'] > best['lv']):
                best = x
        if best is not None and best['k'] not in out_by_src.get(it['k'], ()):
            peak += 1
    f['peak'] = peak                                      # 182
    f['peak_none'] = f['n'] - peak                        # 34

    # 跨学段覆盖口径：向下溯源只算 rel=prereq 入边，向上延伸算任一出边
    pre_in, out = set(), set()
    for br in k12['bridges']:
        out.add(br[0])
        if len(br) > 3 and br[3] == 'prereq':
            pre_in.add(br[1])
    it_stage = {x['k']: x['st'] for x in items}
    for key, ks in (('down', pre_in), ('up', out),
                    ('none', set(it_stage) - pre_in - out)):
        f[key] = len(ks)
        for st in 'pjs':
            f[key + '_' + st] = sum(1 for k in ks if it_stage[k] == st)

    qr = load('quickref.json')
    f['term'] = len(qr['terms'])                          # 205
    f['formula'] = len(qr['formulas'])                    # 435
    f['term_link'] = sum(len(t.get('a', [])) for t in qr['terms'])   # 1116
    f['term_en'] = sum(1 for t in qr['terms'] if t.get('en'))        # 38
    f['term_cover'] = len({a for t in qr['terms'] for a in t.get('a', [])})  # 194
    f['term_staged'] = sum(1 for t in qr['terms'] if t.get('defn_by'))  # 27（R14）
    # 每站默认可见数（st 数组含该学段），供文案核对；高中术语 119 / 公式 391
    for st in 'pjs':
        f['term_' + st] = sum(1 for t in qr['terms'] if st in t.get('st', []))
        f['formula_' + st] = sum(1 for x in qr['formulas'] if st in x.get('st', []))
    # 硬约束：JSON 文案值不得含 LaTeX 反斜杠（扫值不扫 JSON 转义串）。
    # 必须递归扫嵌套字典：defn_by 是 dict，只判 str 会把分义档漏成盲区。
    def latex_path(v, path=''):
        if isinstance(v, dict):
            for k, x in v.items():
                h = latex_path(x, '%s[%s]' % (path, k))
                if h:
                    return h
            return ''
        return path if isinstance(v, str) and '\\' in v else ''
    for rec in qr['terms'] + qr['formulas']:
        hit = latex_path(rec)
        if hit:
            raise SystemExit('!! quickref 文案含 LaTeX 反斜杠（%s）：%s'
                             % (hit, str(rec)[:80]))

    mif = load('mif.json')
    f['mif_p'], f['mif_j'] = len(mif.get('p', {})), len(mif.get('j', {}))  # 68 / 77
    f['mif'] = f['mif_p'] + f['mif_j']                    # 145
    f['res'] = len(load('resources.json')['cards'])       # 4

    senior = src_text('senior.html')

    # 实验台：小初 LAB_META 顶层键，高中 SENIOR_LABS + EXTRA_14_LABS 的 id
    labs = {}
    for st, name in (('p', 'primary'), ('j', 'junior')):
        seg = grab_balanced(src_text(name + '.html'), r'const LAB_META\s*=\s*\{', '{', '}')
        labs[st] = len(re.findall(r'^  [A-Za-z_][A-Za-z0-9_]*\s*:', seg, re.M))
    ids = set()
    for pat in (r'const SENIOR_LABS\s*=\s*\[', r'const EXTRA_14_LABS\s*=\s*\['):
        seg = grab_balanced(senior, pat, '[', ']')
        ids |= set(re.findall(r"id\s*:\s*'([^']+)'", seg))
    labs['s'] = len(ids)
    f['lab_p'], f['lab_j'], f['lab_s'] = labs['p'], labs['j'], labs['s']
    f['lab'] = labs['p'] + labs['j'] + labs['s']          # 90

    # 配图与例题真相源（R4 起由「内部一致性」升级为「回源断言」）：
    #   配图 小初 = src 的 MEDIA_SVGS 键数（与 POINTS[].md[].f 互查无缺无孤）；
    #        高中 = 解压正文 50 篇的 <figure> 数（492，其中 38 章 485）
    #   例题 小初 = POINTS[].ex 条数（695 / 262）；
    #        高中 = 38 章正文 <strong>例 N</strong> 数（626）
    prim = src_text('primary.html')
    juni = src_text('junior.html')
    prim_pts, prim_ms = grab_js_const(prim, 'POINTS'), grab_js_const(prim, 'MEDIA_SVGS')
    juni_pts, juni_ms = grab_js_const(juni, 'POINTS'), grab_js_const(juni, 'MEDIA_SVGS')
    prim_pts, prim_ms = prim_pts or [], prim_ms or {}
    juni_pts, juni_ms = juni_pts or [], juni_ms or {}
    f['_media'] = {'primary.html': (prim_pts, prim_ms), 'junior.html': (juni_pts, juni_ms)}
    f['img_p'], f['img_j'] = len(prim_ms), len(juni_ms)   # 120 / 84
    bodies = senior_bodies()
    f['img_s'] = sum(len(re.findall(r'<figure\b', v)) for v in bodies.values())  # 492
    f['img'] = f['img_p'] + f['img_j'] + f['img_s']       # 696
    f['ex_p'] = sum(len(p.get('ex') or []) for p in prim_pts)   # 695
    f['ex_j'] = sum(len(p.get('ex') or []) for p in juni_pts)   # 262
    sids = {x['id'] for x in items if x['st'] == 's'}     # 38 章（不含 12 篇导读/附录）
    f['ex_s'] = sum(len(re.findall(r'<strong>\s*例\s*\d+', v))
                    for k, v in bodies.items() if k in sids)    # 626
    f['ex'] = f['ex_p'] + f['ex_j'] + f['ex_s']           # 1583
    # 高中站内 50 个页面 = 38 章正文 + 12 篇导读/附录（导读、附录不计入分母）
    f['n_s_pages'] = f['n_s'] + len(load('senior_aux.json'))   # 50
    # 第三维（数学文明史）真相源：build/data/history.json
    hist = load('history.json')
    f['h_stories'] = len(hist['stories'])
    f['h_people'] = len(hist['people'])
    f['h_sources'] = len(hist['sources'])
    f['h_labs'] = sum(1 for s in hist['stories'] if (s.get('ui') or {}).get('labExplain'))
    return f


# ---------------------------------------------------------------- 对账项
# (名称, 真相值, [(文件, 期望出现的表述)]) —— 表述用正则，数字写成 (\d+) 由脚本比对。
# 规则：每条 (文件, 正则) 必须至少匹配一次，且 finditer 的每个匹配都必须等于真相值。
def expectations(f):
    rd, gen = 'README.md', 'assets/gen.py'
    E = []
    E.append(('核心知识点总数', f['n'], [(rd, r'知识点\s*(\d+)'), (gen, r'\("(\d+)",\s*"个",\s*"核心知识点"')]))
    E.append(('小学篇数', f['n_p'], [(rd, r'\*\*知识点\s*\d+\*\*：小学\s*(\d+)\s*/\s*初中'), (gen, r'\("小学",\s*(\d+),')]))
    E.append(('初中篇数', f['n_j'], [(rd, r'\*\*知识点\s*\d+\*\*：小学\s*\d+\s*/\s*初中\s*(\d+)\s*/\s*高中'), (gen, r'\("初中",\s*(\d+),')]))
    E.append(('高中章数', f['n_s'], [(rd, r'高中\s*(\d+)\s*章(?=[，,（])'), (rd, r'高中是\s*(\d+)\s*章'), (gen, r'\("高中",\s*(\d+),')]))
    E.append(('跨学段桥总数', f['bridge'], [(rd, r'(\d+)\s*条跨学段桥'), (gen, r'(\d+) 条跨学段桥|全站共\s*<b[^>]*>(\d+)</b>'), (gen, r'\("(\d+)",\s*"条",\s*"跨学段桥"')]))
    E.append(('桥 p→j', f['b_pj'], [(rd, r'小学→初中\s*(\d+)\s*条'), (gen, r'<div class="lbl">(\d+) 条桥</div>\s*</div>\s*<div class="stage s2">')]))
    E.append(('桥 j→s', f['b_js'], [(rd, r'初中→高中\s*(\d+)\s*条'), (gen, r'<div class="lbl">(\d+) 条桥</div>\s*</div>\s*<div class="stage s3">')]))
    E.append(('桥 p→s', f['b_ps'], [(rd, r'小学直连高中\s*(\d+)\s*条'), (gen, r'另有\s*<b[^>]*>(\d+) 条</b>')]))
    E.append(('纵贯主线数', f['axis'], [(rd, r'(\d+)\s*条纵贯主线'), (gen, r'(\d+) 条主线铺在')]))
    E.append(('坐标级数', f['level'], [(rd, r'(\d+)\s*级坐标'), (gen, r'(\d+) 级坐标')]))
    E.append(('术语数', f['term'], [(rd, r'术语\s*(\d+)\s*条'), (gen, r'\("(\d+)",\s*"条",\s*"术语速查"')]))
    E.append(('公式行数', f['formula'], [(rd, r'公式\s*(\d+)\s*行'), (gen, r'\("(\d+)",\s*"行",\s*"公式速查"')]))
    E.append(('术语关联数', f['term_link'], [(rd, r'(\d+)\s*条关联'), (gen, r'(\d+) 关联')]))
    E.append(('术语英文名数', f['term_en'], [(rd, r'(\d+)\s*条附英文名')]))
    E.append(('术语覆盖篇数', f['term_cover'], [(rd, r'与\s*(\d+)\s*篇知识点建立'), (gen, r'/ (\d+) 篇')]))
    E.append(('术语分义档数', f['term_staged'], [(rd, r'其中\s*(\d+)\s*条[^。]*?按学段分义')]))
    E.append(('外部图解总数', f['mif'], [(rd, r'外部图解\s*(\d+)')]))
    E.append(('外部图解 小学', f['mif_p'], [(rd, r'外部图解[^\n]*?小学\s*(\d+)\s*/\s*初中\s*\d+')]))
    E.append(('外部图解 初中', f['mif_j'], [(rd, r'外部图解[^\n]*?小学\s*\d+\s*/\s*初中\s*(\d+)')]))
    E.append(('资源入口数', f['res'], [(rd, r'资源入口\s*(\d+)\s*个'), (gen, r'\("(\d+)",\s*"个",\s*"权威资源入口"')]))
    E.append(('实验台总数', f['lab'], [
        (rd, r'\*\*④\s*(\d+)\s*套实验台：真能动手\*\*'),
        (rd, r'\|\s*(\d+)\s*套实验台\s*\|'),
        (rd, r'alt="[^"]*?(\d+)\s*套实验台'),
        (gen, r'\("(\d+)",\s*"套",\s*"互动实验台"'),
    ]))
    E.append(('实验台 小学', f['lab_p'], [(rd, r'小学\s*(\d+)\s*套教具')]))
    E.append(('实验台 初中', f['lab_j'], [(rd, r'初中\s*(\d+)\s*套')]))
    E.append(('实验台 高中', f['lab_s'], [(rd, r'高中\s*(\d+)\s*套')]))
    # 速查分学段（README「小学 67 术语 / 23 公式，初中 82 / 21，高中 119 / 391」）
    E.append(('速查 小学术语', f['term_p'], [(rd, r'小学\s*(\d+)\s*术语\s*/')]))
    E.append(('速查 小学公式', f['formula_p'], [(rd, r'小学\s*\d+\s*术语\s*/\s*(\d+)\s*公式')]))
    E.append(('速查 初中术语', f['term_j'], [(rd, r'初中\s*(\d+)\s*/\s*\d+，高中')]))
    E.append(('速查 初中公式', f['formula_j'], [(rd, r'初中\s*\d+\s*/\s*(\d+)，高中')]))
    E.append(('速查 高中术语', f['term_s'], [(rd, r'高中\s*(\d+)\s*/\s*\d+。')]))
    E.append(('速查 高中公式', f['formula_s'], [(rd, r'高中\s*\d+\s*/\s*(\d+)。')]))
    # 中级首页里的实验台胶囊仍是字面量（不随篇数变），一并纳入对账
    E.append(('中枢实验台胶囊', f['lab'], [('patch/hub_shell.html', r'<b>(\d+)</b>\s*套实验台')]))
    return E


def check():
    f = facts()
    texts = {k: copy_text(k) for k in ('README.md', 'assets/gen.py',
                                       'patch/hub_shell.html')}
    fails, rows = [], []
    for name, want, pats in expectations(f):
        seen = []
        for fn, pat in pats:
            ms = list(re.finditer(pat, texts.get(fn, '')))
            if not ms:
                fails.append('%s 《%s》对账规则零匹配（文案被改写或规则过期）：%s'
                             % (fn, name, pat))
                continue
            for m in ms:
                got = next((g for g in m.groups() if g is not None), None)
                if got is None:
                    fails.append('%s 《%s》正则捕获组为空：%s' % (fn, name, pat))
                    continue
                val = int(got)
                if (fn, val) not in seen:
                    seen.append((fn, val))
                if val != want:
                    fails.append('%s 《%s》写 %d，真相源是 %d' % (fn, name, val, want))
        rows.append('  %-14s 真相=%-5s 文案=%s' % (
            name, want, ','.join('%s:%d' % x for x in seen) or '未匹配'))

    # 覆盖口径与展示页：README / dist/showcase.html 的数字都要从 k12.json 现算核对
    cov = (
        ('README 向下溯源', 'README.md',
         r'覆盖\s*(\d+)\s*篇（初中\s*(\d+)\s*\+\s*高中\s*(\d+)',
         [f['down'], f['down_j'], f['down_s']]),
        ('README 向上延伸', 'README.md',
         r'覆盖\s*(\d+)\s*篇（小学\s*(\d+)\s*\+\s*初中\s*(\d+)',
         [f['up'], f['up_p'], f['up_j']]),
        ('README 两栏皆无', 'README.md',
         r'两栏皆无\s*(\d+)\s*篇（小学\s*(\d+)\s*/\s*初中\s*(\d+)\s*/\s*高中\s*(\d+)',
         [f['none'], f['none_p'], f['none_j'], f['none_s']]),
        ('展示页 向下覆盖', 'dist/showcase.html',
         r'初中\s*(\d+)\s*篇、高中\s*(\d+)\s*章会列出', [f['down_j'], f['down_s']]),
        ('展示页 向上覆盖', 'dist/showcase.html',
         r'小学\s*(\d+)\s*篇、初中\s*(\d+)\s*篇都有这一块', [f['up_p'], f['up_j']]),
        ('展示页 桥总数(标题)', 'dist/showcase.html',
         r'(\d+)\s*条来龙去脉', [f['bridge']]),
        ('展示页 桥总数(KPI)', 'dist/showcase.html',
         r'kpi-num teal">(\d+)<', [f['bridge']]),
        ('展示页 桥总数(页脚)', 'dist/showcase.html',
         r'(\d+)\s*条跨学段关联', [f['bridge']]),
        # 桥 rel 分布（审查 M5）：138/29/20/9 与弱关联合计 58，README 与 DEVELOPING 双处核对
        ('README 桥 rel 分布', 'README.md',
         r'其中\s*(\d+)\s*条是真正的前置/衔接关系（[^）]*），其余\s*(\d+)\s*条为工具衔接\s*(\d+)、主题延伸\s*(\d+)、类比\s*(\d+)',
         [f['rel_prereq'], f['rel_weak'], f['rel_bridge'], f['rel_extend'], f['rel_analogy']]),
        ('DEVELOPING 桥 rel 分布', 'DEVELOPING.md',
         r'`prereq`（[^）]*，(\d+)\s*条）、`bridge`（[^）]*，(\d+)\s*条）、`extend`（[^）]*，(\d+)\s*条）、`analogy`（[^）]*，(\d+)\s*条）',
         [f['rel_prereq'], f['rel_bridge'], f['rel_extend'], f['rel_analogy']]),
        # 本轴最高落点 182/216 与「剩下 34 篇」（审查 M5），与 peakTarget 口径一致
        ('README 最高落点', 'README.md',
         r'(\d+)/(\d+)\s*篇有一个次级入口', [f['peak'], f['n']]),
        ('README 无最高落点', 'README.md',
         r'剩下\s*(\d+)\s*篇要么本身就是该轴顶点', [f['peak_none']]),
        ('DEVELOPING 最高落点', 'DEVELOPING.md',
         r'本轴最高落点\s*(\d+)/(\d+)\s*篇', [f['peak'], f['n']]),
    )
    for name, fn, pat, wants in cov:
        t = texts.get(fn)
        if t is None:
            t = copy_text(fn)
        ms = list(re.finditer(pat, t))
        if not ms:
            fails.append('%s 《%s》缺少覆盖口径/桥数表述（零匹配）' % (fn, name))
            continue
        for m in ms:
            got = [int(x) for x in m.groups()]
            if got != wants:
                fails.append('%s 《%s》写 %s，真相源是 %s' % (fn, name, got, wants))
        rows.append('  %-14s 真相=%-12s 文案=%s' % (name, wants, [int(x) for x in ms[0].groups()]))
    sc = copy_text('dist/showcase.html')
    if re.search(r'(?<![\d.])187(?![\d.])', sc):
        fails.append('dist/showcase.html 仍残留旧桥总数 187')

    # R10：展示页坐标只描述位置，不得出现「算早/算晚」的超前落后判断；
    # 中枢 7×6 主线默认折叠（details#thread-fold 不带 open），否则首页又铺满一屏。
    for bad in ('算早', '算晚'):
        if bad in sc:
            fails.append('dist/showcase.html 出现越界措辞「%s」（L1–L6 只是学段坐标，不能判断超前/落后）' % bad)
    hub_shell = texts.get('patch/hub_shell.html') or ''
    mf = re.search(r'<details\b[^>]*\bid="thread-fold"[^>]*>', hub_shell)
    if not mf:
        fails.append('patch/hub_shell.html 缺少 7×6 主线折叠容器 details#thread-fold')
    elif re.search(r'\sopen(?=[\s>=])', mf.group(0)):
        fails.append('patch/hub_shell.html 的 details#thread-fold 带了 open，7×6 矩阵应默认折叠')
    else:
        rows.append('  %-14s 展示页无「算早/算晚」；中枢 7×6 默认折叠' % '文案红线')

    # R14：术语分学段——「小学档查到的释义必须是小学口径」（见 DEVELOPING 约定）：
    #   ① defn_by 的每个学段键都得在该词 st 里，否则那个学段按学段筛时看不见这档；
    #   ② st 含 p 的词只要带 defn_by，就必须有 p 档——小学要么用小学单列口径，
    #      要么回落 defn；不能出现「小学看初中分义」的半截覆盖；
    #   ③ 小学可见定义（defn_by.p 或回落的 defn）不得出现初/高中专有词；
    #   ④ use 不得回退到审计前的冲突说法（长方体「六个面都是长方形」等）。
    qr_terms = {t['w']: t for t in load('quickref.json')['terms']}
    term_bad = []
    for w, t in qr_terms.items():
        st = set(t.get('st') or [])
        by = t.get('defn_by') or {}
        extra_keys = sorted(set(by) - st)
        if extra_keys:
            term_bad.append('%s 的 defn_by 键 %s 不在 st %s 里' % (w, extra_keys, sorted(st)))
        if 'p' in st and by and 'p' not in by:
            term_bad.append('%s 小学可见却缺 p 档分义（会直接显示初/高中定义）' % w)
        pdef = by.get('p') or t.get('defn') or ''
        if 'p' in st:
            hitw = [x for x in ('圆周角', '刚体', '非负度量', '直四棱柱', '旋转体',
                                '平面直角坐标系', '矩阵', '⌈', '有理数', '无理数',
                                '全等', '集合', '有限可加') if x in pdef]
            if hitw:
                term_bad.append('%s 的小学可见定义出现越级词 %s' % (w, hitw))
        for bad in ('，六个面都是长方形，', '也就是无理数', '不一定是全局最高或最低'):
            if bad in (t.get('use') or ''):
                term_bad.append('%s 的 use 仍是已修掉的冲突说法「%s」' % (w, bad))
    if term_bad:
        fails.extend(['术语分学段：' + x for x in term_bad])
    else:
        rows.append('  %-14s %d 条分义档（含 p 档的词都齐），小学可见定义无越级词'
                    % ('术语分学段', f['term_staged']))

    # 手机版结构图的桥汇总行（gen.py 的 bridges 条）：92 / 94 / 10 / 全站 196 一次校全
    gm = texts.get('assets/gen.py') or ''
    mb = re.search(r'class="bridges">(\d+) 条桥 · (\d+) 条桥 · (\d+) 条长桥 · 全站 (\d+) 条<', gm)
    want_b = [f['b_pj'], f['b_js'], f['b_ps'], f['bridge']]
    if not mb:
        fails.append('assets/gen.py 缺少手机版桥汇总行（92 条桥 · 94 条桥 · 10 条长桥 · 全站 196 条）')
    else:
        got_b = [int(x) for x in mb.groups()]
        if got_b != want_b:
            fails.append('assets/gen.py 手机版桥汇总写 %s，真相源是 %s' % (got_b, want_b))
        rows.append('  %-14s 真相=%-12s 文案=%s' % ('手机版桥汇总', want_b, got_b))

    # 配图：真相源 = src 的 MEDIA_SVGS 键数（小初）+ 正文 <figure> 数（高中）
    img_pats = (
        ('README.md', r'配图\s*(\d+)\*\*[：:]\s*小学\s*(\d+)\s*/\s*初中\s*(\d+)\s*/\s*高中\s*(\d+)',
         r'配图\s*\d+\*\*：小学\s*\d+\s*/\s*初中\s*\d+\s*/\s*高中\s*\d+'),
        ('assets/gen.py', r'\("(\d+)",\s*"张",\s*"配图",\s*"(\d+)\s*/\s*(\d+)\s*/\s*(\d+)',
         r'\("\d+",\s*"张",\s*"配图",\s*"\d+\s*/\s*\d+\s*/\s*\d+'),
    )
    want_img = [f['img'], f['img_p'], f['img_j'], f['img_s']]
    for fn, pat, _dup in img_pats:
        ms = list(re.finditer(pat, texts.get(fn, '')))
        if not ms:
            fails.append('%s 缺少配图总数/分项表述（零匹配）：%s' % (fn, pat))
            continue
        for m in ms:
            g = [int(x) for x in m.groups()]
            if sum(g[1:4]) != g[0]:
                fails.append('%s 配图分项 %s 之和 ≠ 总数 %d' % (fn, g[1:4], g[0]))
            if g != want_img:
                fails.append('%s 配图口径写 %s，真相源是 %s' % (fn, g, want_img))
        rows.append('  %-14s 真相=%-12s 文案=%s' % ('内嵌配图', want_img, [int(x) for x in ms[0].groups()]))

    # 例题：小初 POINTS[].ex 条数 + 高中 38 章 <strong>例 N> 数；README 两处 + gen 墙口径
    want_ex = [f['ex'], f['ex_p'], f['ex_j'], f['ex_s']]
    ex_pats = (
        ('README.md', r'例题\s*(\d+)\*\*：小学\s*(\d+)\s*/\s*初中\s*(\d+)\s*/\s*高中\s*(\d+)'),
        ('README.md', r'这里写的\s*(\d+)\s*是三站合计（小学\s*(\d+)\s*/\s*初中\s*(\d+)\s*/\s*高中\s*(\d+)）'),
        ('assets/gen.py', r'\("(\d+)",\s*"道",\s*"分级例题",\s*"(\d+)\s*/\s*(\d+)\s*/\s*(\d+)'),
    )
    for fn, pat in ex_pats:
        ms = list(re.finditer(pat, texts.get(fn, '')))
        if not ms:
            fails.append('%s 缺少例题总数/分项表述（零匹配）：%s' % (fn, pat))
            continue
        for m in ms:
            g = [int(x) for x in m.groups()]
            if g != want_ex:
                fails.append('%s 例题口径写 %s，真相源是 %s' % (fn, g, want_ex))
        rows.append('  %-14s 真相=%-12s 文案=%s' % ('分级例题', want_ex, [int(x) for x in ms[0].groups()]))

    # 源页封皮（R4）：title / brand-badge / cmd-sub 的篇数、原图、实验台必须等真相源
    cover_specs = (
        ('src/primary.html', '小学封皮标题',
         r'<title>[^<]*（(\d+)\s*篇\s*·\s*(\d+)\s*原图\s*·\s*(\d+)\s*套互动教具）</title>',
         [f['n_p'], f['img_p'], f['lab_p']]),
        ('src/primary.html', '小学封皮徽章',
         r'class="brand-badge">(\d+)篇·(\d+)图·(\d+)教具<',
         [f['n_p'], f['img_p'], f['lab_p']]),
        ('src/primary.html', '小学封皮副标题',
         r'(\d+)\s*篇审核正文\s*·\s*(\d+)\s*张原图\s*·\s*(\d+)\s*套互动教具',
         [f['n_p'], f['img_p'], f['lab_p']]),
        ('src/junior.html', '初中封皮标题',
         r'<title>[^<]*（(\d+)\s*篇\s*·\s*(\d+)\s*原图\s*·\s*(\d+)\s*套互动教具）</title>',
         [f['n_j'], f['img_j'], f['lab_j']]),
        ('src/junior.html', '初中封皮徽章',
         r'class="brand-badge">(\d+)篇·(\d+)图·(\d+)教具<',
         [f['n_j'], f['img_j'], f['lab_j']]),
        ('src/junior.html', '初中封皮副标题',
         r'(\d+)\s*篇全量正文\s*·\s*(\d+)\s*张原图\s*·\s*(\d+)\s*套互动实验台',
         [f['n_j'], f['img_j'], f['lab_j']]),
        ('src/senior.html', '高中封皮标题',
         r'<title>[^<]*（(\d+)\s*篇\s*·\s*(\d+)\s*原图\s*·\s*(\d+)\s*套互动实验台）</title>',
         [f['n_s_pages'], f['img_s'], f['lab_s']]),
        ('src/senior.html', '高中封皮徽章',
         r'class="brand-badge">(\d+)篇 · (\d+)原图 · (\d+)教具<',
         [f['n_s_pages'], f['img_s'], f['lab_s']]),
    )
    cover_cache = {}
    for rel, name, pat, wants in cover_specs:
        t = cover_cache.get(rel)
        if t is None:
            t = cover_cache[rel] = copy_text(rel)
        ms = list(re.finditer(pat, t))
        if not ms:
            fails.append('%s 《%s》封皮表述零匹配（文案被改写或规则过期）：%s' % (rel, name, pat))
            continue
        for m in ms:
            got = [int(x) for x in m.groups()]
            if got != wants:
                fails.append('%s 《%s》写 %s，真相源是 %s' % (rel, name, got, wants))
        rows.append('  %-14s 真相=%-12s 文案=%s' % (name, wants, [int(x) for x in ms[0].groups()]))

    # 配图引用一致性：POINTS[].md[].f ↔ MEDIA_SVGS，无缺图、无孤儿
    for rel, (pts, ms) in f['_media'].items():
        refs = [m.get('f') for p in pts for m in (p.get('md') or []) if m.get('f')]
        missing = sorted(set(refs) - set(ms))
        orphan = sorted(set(ms) - set(refs))
        if missing:
            fails.append('%s POINTS.md 引用了不存在的配图：%s' % (rel, missing[:5]))
        if orphan:
            fails.append('%s MEDIA_SVGS 有 %d 张无篇目引用的孤儿配图：%s'
                         % (rel, len(orphan), orphan[:5]))
        rows.append('  %-14s %d 个键 / %d 处引用（缺图 %d，孤儿 %d）'
                    % (rel + ' 配图', len(ms), len(refs), len(missing), len(orphan)))

    # 展示墙（dist/showcase.html 手写）：8 张卡的数字与分项全部对齐真相源；
    # 2026-12-24 R3/R4：术语/公式卡只允许全站口径（裸 149 / 391 判红）。
    wall_pat = (r'<div class="wall-i"><div class="wall-n">([^<]+)</div>'
                r'<div class="wall-l">([^<]+)</div><div class="wall-d">([^<]+)</div></div>')
    cards = list(re.finditer(wall_pat, sc))
    wall_specs = (
        ('篇知识卡', f['n'], [f['n_p'], f['n_j'], f['n_s']]),
        ('道分级例题', f['ex'], [f['ex_p'], f['ex_j'], f['ex_s']]),
        ('张配图', f['img'], [f['img_p'], f['img_j'], f['img_s']]),
        ('套互动实验台', f['lab'], [f['lab_p'], f['lab_j'], f['lab_s']]),
        ('个外部图解与测验', f['mif'], None),
        ('条术语', f['term'], [f['term_p'], f['term_j'], f['term_s']]),
        ('行公式', f['formula'], [f['formula_s'], f['formula_p'], f['formula_j']]),
        ('个权威资源入口', f['res'], None),
    )
    if len(cards) != len(wall_specs):
        fails.append('dist/showcase.html 展示墙卡片数 %d ≠ %d（改版后请同步墙卡规则）'
                     % (len(cards), len(wall_specs)))
    else:
        for i, (c, spec) in enumerate(zip(cards, wall_specs)):
            n, label, detail = c.group(1), c.group(2), c.group(3)
            want_label, want_n, want_parts = spec
            if label != want_label:
                fails.append('展示墙第 %d 张卡标签「%s」≠「%s」' % (i + 1, label, want_label))
            if n != str(want_n):
                fails.append('展示墙《%s》数字写 %s，真相源是 %d' % (want_label, n, want_n))
            if want_parts is not None:
                got_parts = [int(x) for x in re.findall(r'\d+', detail)][:3]
                if got_parts != want_parts:
                    fails.append('展示墙《%s》分项写 %s，真相源是 %s'
                                 % (want_label, got_parts, want_parts))
        rows.append('  %-14s 8 张墙卡 数字/分项 全部对齐真相源' % '展示墙')
    if re.search(r'<div class="wall-n">(?:149|391)</div>', sc):
        fails.append('dist/showcase.html 展示墙仍有未带学段限定的旧口径 149 / 391')

    # 第三维（数学文明史）：故事 / 人物 / 出处 / 互动发现现场四个数字
    # 在 README、展示页、信息图三处必须同时等于 history.json 真相源。
    h_want = (f['h_stories'], f['h_people'], f['h_sources'], f['h_labs'])
    h_pats = (
        ('README.md',
         r'\*\*第三维规模\*\*：(\d+)\s*个旗舰故事\s*/\s*(\d+)\s*位人物\s*/\s*(\d+)\s*条出处\s*/\s*(\d+)\s*个互动发现现场'),
        ('dist/showcase.html',
         r'id="hist-scale">(\d+)\s*个旗舰故事\s*·\s*(\d+)\s*位人物\s*·\s*(\d+)\s*条出处\s*·\s*(\d+)\s*个互动发现现场<'),
        ('assets/gen.py',
         r'\("(\d+)",\s*"个",\s*"数学史故事",\s*"(\d+)\s*位人物\s*/\s*(\d+)\s*条出处\s*/\s*(\d+)\s*个互动发现现场"'),
    )
    for rel, pat in h_pats:
        ms = list(re.finditer(pat, texts.get(rel) or copy_text(rel)))
        if not ms:
            fails.append('%s 缺少第三维规模表述（零匹配）：%s' % (rel, pat))
            continue
        for m in ms:
            got = tuple(int(x) for x in m.groups())
            if got != h_want:
                fails.append('%s 第三维规模写 %s，真相源是 %s' % (rel, got, h_want))
        rows.append('  %-14s 真相=%-16s 文案=%s' % ('第三维规模', h_want,
                                                     tuple(int(x) for x in ms[0].groups())))
    if 'id="history"' not in sc or 'href="history.html#story=' not in sc:
        fails.append('dist/showcase.html 缺少第三维入口（id="history" 或 history.html#story=）')
    dev = texts.get('DEVELOPING.md') or copy_text('DEVELOPING.md')
    dm = re.search(r'history\.json\s+数学文明史数据：四类来源标记、(\d+) 位人物、(\d+) 个旗舰故事.*?、(\d+) 条出处', dev)
    if not dm:
        fails.append('DEVELOPING.md 缺少 history.json 数据口径表述（零匹配）')
    elif tuple(int(x) for x in dm.groups()) != (f['h_people'], f['h_stories'], f['h_sources']):
        fails.append('DEVELOPING.md 数学史规模写 %s，真相源是 %s'
                     % (tuple(int(x) for x in dm.groups()),
                        (f['h_people'], f['h_stories'], f['h_sources'])))

    # P0：失实措辞不得出现（排除「勿称/不是/不可称」这类否定式正确表述）
    for fn in ('README.md', 'DEVELOPING.md', 'assets/gen.py'):
        t = texts.get(fn) or copy_text(fn)
        for m in re.finditer(r'原创\s*配图\s*\d+|原创\s*\d+\s*张|原创\s*\d+', t):
            ctx = t[max(0, m.start() - 16):m.start()]
            if re.search(r'勿称|不是|不可称|非|勿写|禁|不得|失实', ctx):
                continue
            fails.append('%s 出现失实措辞「原创配图 690」（高中 492 为原作者素材）' % fn)

    # P0：中枢首页与资源附录的篇数口径只能走 __N_*__ 注入
    # 2026-12-14：加到第 216 篇时，hub_shell.html 的 7 处 215 / 3 处 94、
    # resources.json 的 1 处全漏改，线上首页仍写「215 篇」「0 / 94」。
    for rel in ('patch/hub_shell.html', 'patch/hub_app.js',
                'patch/k12_runtime.js', 'build/data/resources.json'):
        t = copy_text(rel)
        for m in re.finditer(r'(?<![\d.])(?:215|216|94)(?![\d.])', t):
            line = t.count('\n', 0, m.start()) + 1
            fails.append('%s 第 %d 行硬编码篇数「%s」，应改用 __N_ALL__ / __N_P__ 占位符'
                         % (rel, line, m.group(0)))

    for fn in ('index.html', 'primary.html', 'junior.html', 'senior.html',
               'history.html', 'showcase.html'):
        t = copy_text('dist/' + fn)
        if t and '__N_' in t:
            fails.append('dist/%s 残留未替换的口径占位符 __N_*__' % fn)
    # 旧口径只在宣传面查：三站正文里 94、215 会作为正常数值出现（例题/公式）
    for fn in ('index.html', 'showcase.html'):
        t = copy_text('dist/' + fn)
        if not t:
            continue
        # 旧总数 215 在宣传面上任何写法都算残留；94 只在口径短语里算（94vw 是 CSS 宽度）
        # 前置排除连字符/字母：公式显式 id（hs-f-215）里的数字不是旧口径
        old = re.findall(r'(?<![\w.-])215(?![\d.])'
                         r'|94\s*(?:篇|个知识点)|/\s*94(?![\d.vw])|小学\s*94', t)
        if old:
            fails.append('dist/%s 残留旧口径 %d 处：%s'
                         % (fn, len(old), sorted(set(old))[:4]))
    idx = copy_text('dist/index.html')
    if idx and not re.search(r'%d\s*篇' % f['n'], idx):
        fails.append('dist/index.html 找不到新总数「%d 篇」' % f['n'])

    # P1：体积表对照 dist 实际 KB（容差 0.3 KB）；表格行缺失也判红，不静默跳过
    doc = copy_text('DEVELOPING.md')
    for rel in ('primary.html', 'junior.html', 'senior.html', 'index.html', 'history.html'):
        p = os.path.join(DIST, rel)
        if not os.path.exists(p):
            fails.append('dist/%s 缺失，先跑 python build/build.py' % rel)
            continue
        real = len(io.open(p, 'rb').read()) / 1024
        m = re.search(r'\|\s*' + re.escape(rel) + r'\s*\|[^|]*\|\s*([\d.]+)\s*KB', doc)
        if not m:
            fails.append('DEVELOPING.md 体积表缺少 %s 行（零匹配）' % rel)
        elif abs(float(m.group(1)) - real) > 0.3:
            fails.append('DEVELOPING.md 体积表 %s 写 %s KB，产物实际 %.1f KB'
                         % (rel, m.group(1), real))

    # README 离线体积同样回 dist 实际（容差 0.3 KB）：此前只对账 DEVELOPING 表，
    # README 的「当前体积」在 R10–R14 后一直停在旧值没人发现（审查 M5 延伸）
    rm = copy_text('README.md')
    for rel in ('primary.html', 'junior.html', 'senior.html', 'index.html', 'history.html'):
        p = os.path.join(DIST, rel)
        if not os.path.exists(p):
            continue
        real = len(io.open(p, 'rb').read()) / 1024.0
        ms = list(re.finditer(r'`' + re.escape(rel) + r'`\s*(\d+(?:\.\d+)?)\s*KB', rm))
        if not ms:
            fails.append('README.md 缺少离线体积 `%s` 表述（零匹配）' % rel)
        for m in ms:
            if abs(float(m.group(1)) - real) > 0.3:
                fails.append('README.md 离线体积 `%s` 写 %s KB，产物实际 %.1f KB'
                             % (rel, m.group(1), real))

    # 契约文档体积：contract/README.md 的 KB 与比例必须等实际文件（容差 0.3 KB）
    crm = copy_text('contract/README.md')
    cdir = os.path.join(ROOT, 'contract')
    gkb = os.path.getsize(os.path.join(cdir, 'atlas-graph.json')) / 1024.0
    ekb = os.path.getsize(os.path.join(cdir, 'atlas-examples.json')) / 1024.0
    ck_specs = (
        ('主契约体积（消费方义务）', r'(\d+(?:\.\d+)?)\s*KB 全塞进对话', gkb),
        ('主契约体积（例题说明）', r'主契约（(\d+(?:\.\d+)?)\s*KB）的', gkb),
        ('例题文件体积', r'例题为什么单独一个文件：(\d+(?:\.\d+)?)\s*KB', ekb),
    )
    for label, pat, real in ck_specs:
        ms = list(re.finditer(pat, crm))
        if not ms:
            fails.append('contract/README.md 缺少%s表述（零匹配）：%s' % (label, pat))
            continue
        for m in ms:
            if abs(float(m.group(1)) - real) > 0.3:
                fails.append('contract/README.md %s 写 %s KB，实际 %.1f KB'
                             % (label, m.group(1), real))
    mpct = re.search(r'例题为什么单独一个文件：[^。]*的\s*(\d+)%', crm)
    real_pct = round(ekb / gkb * 100)
    if not mpct:
        fails.append('contract/README.md 缺少例题占主契约百分比表述（零匹配）')
    elif int(mpct.group(1)) != real_pct:
        fails.append('contract/README.md 例题占主契约写 %s%%，实际 %d%%'
                     % (mpct.group(1), real_pct))
    rows.append('  %-14s 主契约 %.1f KB / 例题 %.1f KB / %d%%'
                % ('契约文档体积', gkb, ekb, real_pct))

    # 契约文档对齐（R12）：契约 JSON 实际出现的每个字段都要在 contract/README.md
    # 以 `字段` 形式写明；`schema` 是整数主版本，文档写的「当前 N」须等于三份产物
    # 的值且三份一致。新增契约字段忘补文档、升了 schema 忘改文档，都直接判红。
    gpath = os.path.join(cdir, 'atlas-graph.json')
    epath = os.path.join(cdir, 'atlas-examples.json')
    lpath = os.path.join(cdir, 'ids.lock.json')
    if crm and os.path.exists(gpath) and os.path.exists(epath) and os.path.exists(lpath):
        gdoc = json.load(io.open(gpath, encoding='utf-8'))
        edoc = json.load(io.open(epath, encoding='utf-8'))
        ldoc = json.load(io.open(lpath, encoding='utf-8'))
        keys = set(gdoc) | set(edoc)
        for grp in ('nodes', 'bridges', 'terms', 'formulas'):
            for obj in gdoc.get(grp) or []:
                keys |= set(obj)
        missing = sorted(k for k in keys if ('`%s`' % k) not in crm)
        if missing:
            fails.append('contract/README.md 未写明契约字段：%s（契约新增字段须补文档）'
                         % ', '.join(missing))
        sch = gdoc.get('schema')
        mschema = re.search(r'`schema`（当前\s*`(\d+)`）', crm)
        if not mschema:
            fails.append('contract/README.md 缺少 schema 主版本表述（零匹配）：`schema`（当前 `N`）')
        elif (not isinstance(sch, int) or isinstance(sch, bool)
              or int(mschema.group(1)) != sch):
            fails.append('contract/README.md schema 写 %s，契约实际 %r（应为整数）'
                         % (mschema.group(1), sch))
        if not (isinstance(sch, int) and not isinstance(sch, bool)
                and edoc.get('schema') == sch and ldoc.get('schema') == sch):
            fails.append('三份契约文件 schema 不一致或非整数：graph=%r examples=%r lock=%r'
                         % (sch, edoc.get('schema'), ldoc.get('schema')))
        rows.append('  %-14s 契约 %d 个字段已写入 contract/README.md，schema=%r 三份一致'
                    % ('契约字段文档', len(keys), sch))

    # 信息图哈希：gen.py 与 5 张 PNG 由 assets/gen.manifest.json 绑定；
    # 改了 gen.py 忘重生成、或 PNG 被单独替换，都会在这里红。
    mp = os.path.join(ROOT, 'assets', 'gen.manifest.json')
    if not os.path.exists(mp):
        fails.append('assets/gen.manifest.json 缺失：跑 python assets/gen.py 重新生成')
    else:
        man = json.load(io.open(mp, encoding='utf-8'))
        gen_sha = hashlib.sha256(
            io.open(os.path.join(ROOT, 'assets', 'gen.py'), 'rb').read()).hexdigest()
        if man.get('gen_sha256') != gen_sha:
            fails.append('assets/gen.py 已改动但信息图未重新生成（gen.manifest.json 哈希不符）：'
                         '跑 python assets/gen.py')
        pngs = man.get('png') or {}
        bad_png = []
        for name in sorted(pngs):
            p = os.path.join(ROOT, 'assets', name)
            if not os.path.exists(p):
                bad_png.append(name + '(缺失)')
                continue
            if hashlib.sha256(io.open(p, 'rb').read()).hexdigest() != pngs[name]:
                bad_png.append(name)
        if bad_png:
            fails.append('assets 信息图与 gen.manifest.json 哈希不符：%s（跑 python assets/gen.py）'
                         % ', '.join(bad_png))
        rows.append('  %-14s gen.py + %d 张 PNG 哈希与 manifest 一致' % ('信息图哈希', len(pngs)))

    print('对外文案数字对账（真相源 → README / 信息图 / 源页封皮 / 展示墙）')
    print('\n'.join(rows))
    if fails:
        print('!! 对账失败 %d 项：' % len(fails))
        for x in fails:
            print('   -', x)
        return 1
    print('对账通过：%d 项数字全部一致，且无失实措辞。' % len(rows))
    return 0


if __name__ == '__main__':
    raise SystemExit(check())
