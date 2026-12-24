# -*- coding: utf-8 -*-
"""对外文案数字自动对账（防「说了做不到」）。

    python build/check_copy.py           单独跑
    python build/build.py --check        已挂接，构建校验时自动跑

口径：每个对外数字都能回到 build/data/*.json 或 src/*.html 的真相源。
本脚本从真相源现算一遍，再扫 README.md、assets/gen.py 与 patch/hub_shell.html
里的对外表述；只要对不上就报错退出 1。这样审计 P0（「原创配图 690」）与 P1
（体积表过时）这类漂移，下次一跑就能被拦住。

中枢首页与资源附录的篇数一律由 build.py 按 k12.json 注入
（__N_ALL__ / __N_P__ / __N_J__ / __N_S__ / __N_BRIDGE__），模板里出现
硬编码的 215 / 216 / 94 会被直接判红——2026-12-14 加第 216 篇时正是这里漏了
11 处，线上首页还写着「215 篇」「0 / 94」。

不联网、不改文件，只读。
"""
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


# ---------------------------------------------------------------- 真相源
def facts():
    f = {}
    k12 = load('k12.json')
    items = k12['items']
    f['n'] = len(items)                                   # 215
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
    f['bridge'] = len(k12['bridges'])                     # 185
    f['b_pj'], f['b_js'], f['b_ps'] = bp['pj'], bp['js'], bp['ps']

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
    f['term_link'] = sum(len(t.get('a', [])) for t in qr['terms'])   # 1130
    f['term_en'] = sum(1 for t in qr['terms'] if t.get('en'))        # 38
    f['term_cover'] = len({a for t in qr['terms'] for a in t.get('a', [])})  # 194
    # 每站默认可见数（st 数组含该学段），供文案核对；高中=149/391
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

    # 配图：120/84/492 来自冻结 src 内的压缩配图数据，无法在 Python 侧稳定重算。
    # 故不设真相源断言，改由文案内部一致性保证（READ_ME/信息图的分项之和=总数），见 check()。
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
    return f


# ---------------------------------------------------------------- 对账项
# (名称, 真相值, [(文件, 期望出现的表述)]) —— 表述用正则，数字写成 (\d+) 由脚本比对
def expectations(f):
    rd, gen = 'README.md', 'assets/gen.py'
    E = []
    E.append(('核心知识点总数', f['n'], [(rd, r'知识点\s*(\d+)'), (gen, r'\("(\d+)",\s*"个",\s*"核心知识点"')]))
    E.append(('小学篇数', f['n_p'], [(rd, r'小学\s*(\d+)\s*/\s*初中'), (gen, r'\("小学",\s*(\d+),'), (gen, r'>小学 (\d+)<')]))
    E.append(('初中篇数', f['n_j'], [(rd, r'初中\s*(\d+)\s*/\s*高中'), (gen, r'\("初中",\s*(\d+),'), (gen, r'>初中 (\d+)<')]))
    E.append(('高中章数', f['n_s'], [(rd, r'高中\s*(\d+)\s*章'), (gen, r'\("高中",\s*(\d+),'), (gen, r'>高中 (\d+)<')]))
    E.append(('跨学段桥总数', f['bridge'], [(rd, r'(\d+)\s*条跨学段桥'), (gen, r'(\d+) 条跨学段桥|全站共\s*<b[^>]*>(\d+)</b>'), (gen, r'\("(\d+)",\s*"条",\s*"跨学段桥"')]))
    E.append(('桥 p→j', f['b_pj'], [(rd, r'小学→初中\s*(\d+)\s*条'), (gen, r'<div class="lbl">(\d+) 条桥</div>', 0)]))
    E.append(('桥 j→s', f['b_js'], [(rd, r'初中→高中\s*(\d+)\s*条'), (gen, r'<div class="lbl">(\d+) 条桥</div>', 1)]))
    E.append(('桥 p→s', f['b_ps'], [(rd, r'小学→高中\s*(\d+)\s*条'), (gen, r'另有\s*<b[^>]*>(\d+) 条</b>')]))
    E.append(('纵贯主线数', f['axis'], [(rd, r'(\d+)\s*条纵贯主线'), (gen, r'(\d+) 条主线铺在')]))
    E.append(('坐标级数', f['level'], [(rd, r'(\d+)\s*级坐标'), (gen, r'(\d+) 级坐标')]))
    E.append(('术语数', f['term'], [(rd, r'术语\s*(\d+)\s*条'), (gen, r'\("(\d+)",\s*"条",\s*"术语速查"')]))
    E.append(('公式行数', f['formula'], [(rd, r'公式\s*(\d+)\s*行'), (gen, r'\("(\d+)",\s*"行",\s*"公式速查"')]))
    E.append(('术语关联数', f['term_link'], [(rd, r'(\d+)\s*条关联'), (gen, r'(\d+) 关联')]))
    E.append(('术语英文名数', f['term_en'], [(rd, r'(\d+)\s*条附英文名')]))
    E.append(('术语覆盖篇数', f['term_cover'], [(rd, r'与\s*(\d+)\s*篇知识点建立'), (gen, r'/ (\d+) 篇')]))
    E.append(('外部图解总数', f['mif'], [(rd, r'外部图解\s*(\d+)')]))
    E.append(('外部图解 小学', f['mif_p'], [(rd, r'小学\s*(\d+)\s*/\s*初中\s*77')]))
    E.append(('外部图解 初中', f['mif_j'], [(rd, r'小学\s*68\s*/\s*初中\s*(\d+)')]))
    E.append(('资源入口数', f['res'], [(rd, r'资源入口\s*(\d+)\s*个'), (gen, r'\("(\d+)",\s*"个",\s*"权威资源入口"')]))
    E.append(('实验台总数', f['lab'], [(rd, r'(\d+)\s*套实验台'), (gen, r'\("(\d+)",\s*"套",\s*"互动实验台"')]))
    E.append(('实验台 小学', f['lab_p'], [(rd, r'小学\s*(\d+)\s*套教具')]))
    E.append(('实验台 初中', f['lab_j'], [(rd, r'初中\s*(\d+)\s*套')]))
    E.append(('实验台 高中', f['lab_s'], [(rd, r'高中\s*(\d+)\s*套')]))
    # 速查分学段（README「小学 65 术语 / 23 公式，初中 77 / 21，高中 118 / 391」）
    E.append(('速查 小学术语', f['term_p'], [(rd, r'小学\s*(\d+)\s*术语\s*/')]))
    E.append(('速查 小学公式', f['formula_p'], [(rd, r'小学\s*\d+\s*术语\s*/\s*(\d+)\s*公式')]))
    E.append(('速查 初中术语', f['term_j'], [(rd, r'初中\s*(\d+)\s*/\s*\d+，高中')]))
    E.append(('速查 初中公式', f['formula_j'], [(rd, r'初中\s*\d+\s*/\s*(\d+)，高中')]))
    E.append(('速查 高中术语', f['term_s'], [(rd, r'高中\s*(\d+)\s*/\s*\d+。')]))
    E.append(('速查 高中公式', f['formula_s'], [(rd, r'高中\s*\d+\s*/\s*(\d+)。')]))
    # 中枢首页里的实验台胶囊仍是字面量（不随篇数变），一并纳入对账
    E.append(('中枢实验台胶囊', f['lab'], [('patch/hub_shell.html', r'<b>(\d+)</b>\s*套实验台')]))
    return E


def check():
    f = facts()
    texts = {k: copy_text(k) for k in ('README.md', 'assets/gen.py',
                                       'patch/hub_shell.html')}
    fails, rows = [], []
    for name, want, pats in expectations(f):
        seen = []
        for spec in pats:
            fn, pat = spec[0], spec[1]
            nth = spec[2] if len(spec) > 2 else 0
            ms = list(re.finditer(pat, texts.get(fn, '')))
            if nth >= len(ms):
                continue  # 某文件没写这个数字不算错，写了才校验
            m = ms[nth]
            got = next((g for g in m.groups() if g is not None), None)
            if got is not None:
                seen.append((fn, int(got)))
        bad = [(fn, got) for fn, got in seen if got != want]
        rows.append('  %-14s 真相=%-5s 文案=%s' % (
            name, want, ','.join('%s:%d' % x for x in seen) or '未出现'))
        for fn, got in bad:
            fails.append('%s 《%s》写 %d，真相源是 %d' % (fn, name, got, want))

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
    )
    for name, fn, pat, wants in cov:
        t = texts.get(fn)
        if t is None:
            t = copy_text(fn)
        m = re.search(pat, t)
        if not m:
            fails.append('%s 《%s》缺少覆盖口径/桥数表述' % (fn, name))
            continue
        got = [int(x) for x in m.groups()]
        if got != wants:
            fails.append('%s 《%s》写 %s，真相源是 %s' % (fn, name, got, wants))
        rows.append('  %-14s 真相=%-12s 文案=%s' % (name, wants, got))
    sc = copy_text('dist/showcase.html')
    if re.search(r'(?<![\d.])187(?![\d.])', sc):
        fails.append('dist/showcase.html 仍残留旧桥总数 187')

    # 配图：真相源在冻结 src 内无法稳定重算，改查文案内部一致性（分项之和=总数，两处口径相同）
    img_pats = (
        ('README.md', r'配图\s*(\d+)\*\*[：:]\s*小学\s*(\d+)\s*/\s*初中\s*(\d+)\s*/\s*高中\s*(\d+)'),
        ('assets/gen.py', r'\("(\d+)",\s*"张",\s*"配图",\s*"(\d+)\s*/\s*(\d+)\s*/\s*(\d+)'),
    )
    img_totals = {}
    for fn, pat in img_pats:
        m = re.search(pat, texts.get(fn, ''))
        if m:
            g = [int(x) for x in m.groups()]
            total, parts = g[0], g[1:4]
            if sum(parts) != total:
                fails.append('%s 配图分项 %s 之和 ≠ 总数 %d' % (fn, parts, total))
            img_totals[fn] = (total, parts)
            rows.append('  %-14s %s 分项 %s 和=%d' % ('内嵌配图一致性', fn, parts, total))
    if len(img_totals) == 2 and len({v[0] for v in img_totals.values()}) != 1:
        fails.append('两处配图口径不一致：%s'
                     % '；'.join('%s=%d' % (k, v[0]) for k, v in img_totals.items()))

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
               'showcase.html'):
        t = copy_text('dist/' + fn)
        if t and '__N_' in t:
            fails.append('dist/%s 残留未替换的口径占位符 __N_*__' % fn)
    # 旧口径只在宣传面查：三站正文里 94、215 会作为正常数值出现（例题/公式）
    for fn in ('index.html', 'showcase.html'):
        t = copy_text('dist/' + fn)
        if not t:
            continue
        # 旧总数 215 在宣传面上任何写法都算残留；94 只在口径短语里算（94vw 是 CSS 宽度）
        old = re.findall(r'(?<![\d.])215(?![\d.])'
                         r'|94\s*(?:篇|个知识点)|/\s*94(?![\d.vw])|小学\s*94', t)
        if old:
            fails.append('dist/%s 残留旧口径 %d 处：%s'
                         % (fn, len(old), sorted(set(old))[:4]))
    idx = copy_text('dist/index.html')
    if idx and not re.search(r'%d\s*篇' % f['n'], idx):
        fails.append('dist/index.html 找不到新总数「%d 篇」' % f['n'])

    # P1：体积表对照 dist 实际 KB（容差 0.3 KB）
    for rel in ('primary.html', 'junior.html', 'senior.html', 'index.html'):
        p = os.path.join(DIST, rel)
        if not os.path.exists(p):
            continue
        real = len(io.open(p, 'rb').read()) / 1024
        doc = copy_text('DEVELOPING.md')
        m = re.search(r'\|\s*' + re.escape(rel) + r'\s*\|[^|]*\|\s*([\d.]+)\s*KB', doc)
        if m and abs(float(m.group(1)) - real) > 0.3:
            fails.append('DEVELOPING.md 体积表 %s 写 %s KB，产物实际 %.1f KB'
                         % (rel, m.group(1), real))

    print('对外文案数字对账（真相源 → README / 信息图脚本）')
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
