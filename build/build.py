# -*- coding: utf-8 -*-
"""K-12 数学图谱整合 · 唯一构建入口

    python build/build.py            全量构建（三站 + hub + 数学文明史）
    python build/build.py --check    只做数据与产物校验，不写文件
    python build/build.py --only p   只重建某一站（调试用）

设计原则
--------
1. src/ 三份原始 HTML 只读冻结，先在内存应用 host_fixes，再注入共享层
2. 数据只有一份真相源（build/data/*.json），三站与 hub 共用
3. 产物写 dist/，可反复重建；构建失败立即中止，不产出半成品
"""
import io, os, re, sys, json
from collections import Counter
from host_fixes import apply_host_fixes
import math_quality

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, 'src')
PATCH = os.path.join(ROOT, 'patch')
DATA = os.path.join(HERE, 'data')
DIST = os.path.join(ROOT, 'dist')

STAGES = ('p', 'j', 's')
SRC_FILE = {'p': 'primary.html', 'j': 'junior.html', 's': 'senior.html'}
OUT_FILE = {'p': 'primary.html', 'j': 'junior.html', 's': 'senior.html'}
STAGE_NAME = {'p': '小学', 'j': '初中', 's': '高中'}
MODEL_IDS = ('cuboid', 'cylinder', 'skew', 'perp', 'dihed', 'blockviews', 'orthoviews', 'netfold',
             'circumsphere', 'section', 'sectorcone', 'conevs', 'vecbasis', 'vecapp',
             'conicslice')


def read(*parts):
    with io.open(os.path.join(*parts), encoding='utf-8') as f:
        return f.read()


def write(rel, text):
    path = os.path.join(DIST, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    io.open(path, 'w', encoding='utf-8', newline='\n').write(text)
    return path


def dump(obj):
    # 内联进 <script> 的 JSON 把 < 写成 \u003c，数据里的 "</script>" / "<!--"
    # 不会提前闭合脚本（R11）；JS 与 JSON.parse 解码后与原字符完全等价
    return json.dumps(obj, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')


# ---------------------------------------------------------------- 数据层

def load_k12():
    """读 k12.json 并校验数据不变量；返回原 dict。

    条数不写死：加一篇就改一次脚本，违背单一真相源。这里只查结构自洽：
    节点 k 唯一、k=st:id、lv 落在本学段域（p 0/1、j 2/3、s 4/5）、
    th 指向真实主题轴、t/v/s/e 是非空字符串；桥两端存在、rel 是枚举值、
    方向学段严格递增（p<j<s，因此无环）、无自环、无重复对、why 非空。
    数据坏在入口就一次性列全报出，不让脏数据进 dist / 契约。
    """
    k12 = json.loads(read(DATA, 'k12.json'))
    need = {'levels', 'threads', 'items', 'bridges'}
    if set(k12) != need:
        raise SystemExit('k12.json 顶层键异常：%s' % sorted(k12))
    for f in ('levels', 'threads', 'items', 'bridges'):
        if not isinstance(k12[f], list):
            raise SystemExit('k12.json 的 %s 应为数组：%s' % (f, type(k12[f]).__name__))

    errs = []
    th_ids = {t.get('id') for t in k12['threads'] if isinstance(t, dict)}
    if len(th_ids) != len(k12['threads']) or None in th_ids:
        errs.append('threads 里有缺 id 或重复 id 的条目')

    lv_domain = {'p': {0, 1}, 'j': {2, 3}, 's': {4, 5}}
    rank = {'p': 0, 'j': 1, 's': 2}
    keys = set()
    seen_ids = {}
    stage_of = {}
    for it in k12['items']:
        k, st, nid = it.get('k'), it.get('st'), it.get('id')
        if not all(isinstance(x, str) and x for x in (k, st, nid)):
            errs.append('节点缺 k/st/id：%r' % (k,))
            continue
        if st not in STAGES:
            errs.append('节点 %s 的 st 非法：%r' % (k, st))
            continue
        if k in keys:
            errs.append('节点 k 重复：%s' % k)
        keys.add(k)
        if k != st + ':' + nid:
            errs.append('节点 k 与 st:id 不一致：%s ≠ %s:%s' % (k, st, nid))
        if nid in seen_ids:
            errs.append('节点 id 重复：%s（%s 与 %s）' % (nid, seen_ids[nid], k))
        seen_ids[nid] = k
        lv = it.get('lv')
        if type(lv) is not int or lv not in lv_domain[st]:
            errs.append('节点 %s 的 lv 越界：%r（%s 只允许 %s）'
                        % (k, lv, st, sorted(lv_domain[st])))
        if it.get('th') not in th_ids:
            errs.append('节点 %s 的 th 不存在：%r' % (k, it.get('th')))
        for f in ('t', 'v', 's', 'e'):
            v = it.get(f)
            if not isinstance(v, str) or not v.strip():
                errs.append('节点 %s 的 %s 为空或非字符串' % (k, f))
        stage_of[k] = st

    rels = ('prereq', 'bridge', 'extend', 'analogy')
    pairs = set()
    for br in k12['bridges']:
        if not isinstance(br, list) or len(br) != 4:
            errs.append('桥结构异常（应为 [from, to, why, rel]）：%s' % (br,))
            continue
        a, b, why, rel = br
        if a not in keys or b not in keys:
            errs.append('桥端点不存在：%s → %s' % (a, b))
            continue
        if a == b:
            errs.append('桥自环：%s' % a)
        elif rank[stage_of[a]] >= rank[stage_of[b]]:
            errs.append('桥方向未跨学段递增：%s(%s) → %s(%s)'
                        % (a, stage_of[a], b, stage_of[b]))
        if rel not in rels:
            errs.append('桥 rel 取值非法：%s → %s（%s）' % (a, b, rel))
        if not isinstance(why, str) or not why.strip():
            errs.append('桥 why 为空：%s → %s' % (a, b))
        if (a, b) in pairs:
            errs.append('桥重复对：%s → %s' % (a, b))
        pairs.add((a, b))

    if errs:
        lines = ['k12.json 数据不变量校验失败（%d 项）：' % len(errs)]
        lines += ['  - ' + e for e in errs[:20]]
        if len(errs) > 20:
            lines.append('  … 另 %d 项' % (len(errs) - 20))
        raise SystemExit('\n'.join(lines))
    return k12


def load_extras(k12):
    """外部图解链接 + 资源附录：都要落在 215 篇之内，不能指向不存在的篇目"""
    mif = json.loads(read(DATA, 'mif.json'))
    res = json.loads(read(DATA, 'resources.json'))
    for st in ('p', 'j'):
        own = {it['id'] for it in k12['items'] if it['st'] == st}
        bad = [x for x in mif.get(st, {}) if x not in own]
        if bad:
            raise SystemExit('mif[%s] 有键不在本学段：%s' % (st, bad[:3]))
    if not res.get('cards'):
        raise SystemExit('resources.json 没有卡片')
    for c in res['cards']:
        links = c.get('links') or []
        for arr in (c.get('linksByStage') or {}).values():
            links = links + arr
        for a in links:
            if not str(a.get('u', '')).startswith('https://'):
                raise SystemExit('资源链接不是 https：%s' % a)
    return mif, res


def load_models(k12):
    models = json.loads(read(DATA, 'models.json'))
    keys = {it['k'] for it in k12['items']}
    for k, cfg in models.items():
        if k not in keys:
            raise SystemExit('models.json 指向不存在的篇目：%s' % k)
        ms = cfg.get('models') or []
        if not ms or any(m not in MODEL_IDS for m in ms):
            raise SystemExit('models.json 模型 id 非法：%s → %s' % (k, ms))
    return models


def load_history(k12):
    """读数学史数据并校验交叉引用。

    数学史内容的风险是「故事讲得顺，却把传说、现代改写和原始史料混在一起」。
    这里把引用关系做成硬约束：人物 / 故事 / 时间轴只能引用已登记的史料；
    故事只能挂到 k12.json 里存在的知识点；三个学段的正文都要有，并按 PLAN.md
    的建议篇幅分别控制在 80–150 / 150–300 / 300–600 字（去空白后计）。
    """
    h = json.loads(read(DATA, 'history.json'))
    need = {'labels', 'people', 'stories', 'sources'}
    if set(h) != need:
        raise SystemExit('history.json 顶层键异常：%s' % sorted(h))
    errs = []
    for f in need:
        if not isinstance(h[f], list) or not h[f]:
            errs.append('%s 应为非空数组' % f)
    if errs:
        raise SystemExit('history.json 结构异常：' + '；'.join(errs))

    def nonempty_str(v):
        return isinstance(v, str) and bool(v.strip())

    def str_list(v):
        return isinstance(v, list) and bool(v) and all(nonempty_str(x) for x in v)

    labels = [x.get('name') for x in h['labels'] if isinstance(x, dict)]
    want_labels = {'史料记载', '学术研究', '传说轶事', '情境改编'}
    if set(labels) != want_labels or len(labels) != len(h['labels']):
        errs.append('history.json 的四类来源标记不完整：%s' % labels)
    for x in h['labels']:
        if not isinstance(x, dict) or not all(nonempty_str(x.get(k)) for k in ('id', 'name', 'desc')):
            errs.append('来源标记条目缺 id/name/desc：%r' % (x,))

    def unique_ids(rows, name):
        ids = [x.get('id') for x in rows if isinstance(x, dict)]
        if len(ids) != len(set(ids)) or any(not nonempty_str(x) for x in ids):
            errs.append('%s 的 id 缺失或重复' % name)
        return {x['id']: x for x in rows if isinstance(x, dict) and nonempty_str(x.get('id'))}

    sources = unique_ids(h['sources'], 'sources')
    people = unique_ids(h['people'], 'people')
    unique_ids(h['stories'], 'stories')
    for sid, x in sources.items():
        for k in ('kind', 'title', 'citation'):
            if not nonempty_str(x.get(k)):
                errs.append('史料 %s 缺 %s' % (sid, k))
        if x.get('kind') not in want_labels:
            errs.append('史料 %s 的 kind 不在四类标记里：%r' % (sid, x.get('kind')))
        if not str_list(x.get('notes')):
            errs.append('史料 %s 缺 notes' % sid)
        if not isinstance(x.get('aliases'), list) or not all(isinstance(a, str) for a in x['aliases']):
            errs.append('史料 %s 的 aliases 应为字符串数组' % sid)
        u = x.get('url', '')
        if u and not (isinstance(u, str) and u.startswith('https://')):
            errs.append('史料 %s 的链接不是 https：%r' % (sid, u))
        if x.get('quote') is not None and not nonempty_str(x.get('quote')):
            errs.append('史料 %s 的 quote 应为非空字符串或省略' % sid)

    for pid, p in people.items():
        for k in ('name', 'emblem', 'era', 'place', 'role', 'summary', 'question', 'world'):
            if not nonempty_str(p.get(k)):
                errs.append('人物 %s 缺 %s' % (pid, k))
        for k in ('bio', 'aliases', 'sources'):
            if not str_list(p.get(k)):
                errs.append('人物 %s 缺非空 %s' % (pid, k))
        for sid in p.get('sources') or []:
            if sid not in sources:
                errs.append('人物 %s 引用了不存在的史料 %s' % (pid, sid))

    node_keys = {it['k'] for it in k12['items']}
    ranges = {'p': (80, 150), 'j': (150, 300), 's': (300, 600)}
    for story in h['stories']:
        sid = story.get('id', '?')
        for k in ('id', 'no', 'title', 'subtitle', 'hook', 'era'):
            if not nonempty_str(story.get(k)):
                errs.append('故事 %s 缺 %s' % (sid, k))
        for k in ('tags', 'aliases', 'people', 'sources', 'nodes'):
            if not str_list(story.get(k)):
                errs.append('故事 %s 缺非空 %s' % (sid, k))
        hooks = story.get('hooks')
        if not isinstance(hooks, list) or not hooks:
            errs.append('故事 %s 缺非空 hooks（教学相遇点）' % sid)
        else:
            for hk in hooks:
                if not isinstance(hk, dict) or any(not nonempty_str(hk.get(k))
                                                   for k in ('node', 'title', 'text', 'cta')):
                    errs.append('故事 %s 的 hooks 条目缺 node/title/text/cta：%r' % (sid, hk))
                    continue
                if hk['node'] not in node_keys:
                    errs.append('故事 %s 的 hooks 挂到了不存在的知识点 %s' % (sid, hk['node']))
                elif hk['node'][0] not in ('p', 'j', 's'):
                    errs.append('故事 %s 的 hooks 知识点编号非法：%s' % (sid, hk['node']))
        for pid in story.get('people') or []:
            if pid not in people:
                errs.append('故事 %s 引用了不存在的人物 %s' % (sid, pid))
        for src in story.get('sources') or []:
            if src not in sources:
                errs.append('故事 %s 引用了不存在的史料 %s' % (sid, src))
        for nk in story.get('nodes') or []:
            if nk not in node_keys:
                errs.append('故事 %s 挂到了不存在的知识点 %s' % (sid, nk))
        ui = story.get('ui')
        ui_keys = ('glyph', 'timelineKicker', 'timelineTitle', 'timelineSub',
                   'questionLabel', 'questionText', 'questionSmall')
        if not isinstance(ui, dict) or any(not nonempty_str(ui.get(k)) for k in ui_keys):
            errs.append('故事 %s 的 ui 缺 %s' % (sid, '/'.join(ui_keys)))
        lab = ui.get('labExplain') if isinstance(ui, dict) else None
        if not isinstance(lab, dict) or any(not nonempty_str(lab.get(g)) for g in ranges):
            errs.append('故事 %s 的 ui.labExplain 缺 p/j/s 三档讲解' % sid)
        data = story.get('data')
        if data is not None:
            if not isinstance(data, list) or not data or any(
                    not isinstance(row, list) or len(row) != 5 or not isinstance(row[0], str)
                    or any(not isinstance(v, (int, float)) or v < 0 for v in row[1:])
                    for row in data):
                errs.append('故事 %s 的 data 应为 [月份, 平均兵力, 疾病, 战伤, 其他] 数组' % sid)
        grades = story.get('grades')
        timeline = story.get('timeline')
        if not isinstance(timeline, list) or not timeline:
            errs.append('故事 %s 缺非空 timeline' % sid)
        else:
            for item in timeline:
                if not isinstance(item, dict):
                    errs.append('故事 %s 的时间轴条目应为对象' % sid)
                    continue
                for k in ('when', 'place', 'who', 'title', 'text', 'source'):
                    if not nonempty_str(item.get(k)):
                        errs.append('故事 %s 的时间轴条目缺 %s：%r' % (sid, k, item))
                if item.get('source') not in sources:
                    errs.append('故事 %s 的时间轴引用了不存在的史料：%r' % (sid, item.get('source')))
        if not isinstance(grades, dict) or set(grades) != set(ranges):
            errs.append('故事 %s 的 grades 必须且只能含 p/j/s 三档' % sid)
            continue
        for g, (lo, hi) in ranges.items():
            if not str_list(grades[g]):
                errs.append('故事 %s 的 %s 档正文为空' % (sid, g))
                continue
            n = len(re.sub(r'\s+', '', ''.join(grades[g])))
            if not (lo <= n <= hi):
                errs.append('故事 %s 的 %s 档去空白后 %d 字，应在 %d–%d 字' % (sid, g, n, lo, hi))

    if errs:
        lines = ['history.json 数据校验失败（%d 项）：' % len(errs)]
        lines += ['  - ' + e for e in errs[:20]]
        if len(errs) > 20:
            lines.append('  … 另 %d 项' % (len(errs) - 20))
        raise SystemExit('\n'.join(lines))
    return h


def history_search_index(history):
    """把数学史压成中枢检索用的索引条目（完整正文仍只在 history.html）。"""
    out = []

    def add(kind, ident, title, sub, href, parts):
        text = ' '.join(x for x in parts if isinstance(x, str))
        out.append({'k': kind + ':' + ident, 'kind': kind, 'title': title, 'sub': sub,
                    'href': href, 'text': text})

    for s in history['stories']:
        grades = s.get('grades') or {}
        tl = s.get('timeline') or []
        add('故事', s['id'], s['title'], s['era'] + ' · ' + ' / '.join(s['tags']),
            'history.html#story=' + s['id'],
            [s['title'], s['subtitle'], s['hook'], ' '.join(s['aliases'])] +
            [p for g in ('p', 'j', 's') for p in grades.get(g, [])] +
            [t.get('when', '') + ' ' + t.get('who', '') + ' ' + t.get('title', '') +
             ' ' + t.get('text', '') for t in tl if isinstance(t, dict)])
    for p in history['people']:
        add('人物', p['id'], p['name'], p['era'] + ' · ' + p['role'],
            'history.html#person=' + p['id'],
            [p['name'], p['era'], p['role'], p['summary'], p['question'], p['world'],
             ' '.join(p['aliases']), ' '.join(p['bio'])])
    for src in history['sources']:
        add('史料', src['id'], src['title'], src['kind'] + ' · ' + src['citation'],
            'history.html#source=' + src['id'],
            [src['title'], src['kind'], src['citation'], src.get('quote', ''),
             ' '.join(src.get('notes', [])), ' '.join(src.get('aliases', []))])
    return out


def history_hooks(history):
    """把 story.hooks 压成三站运行时的教学相遇点映射（节点键 → 故事入口）。

    与原来写在 k12_runtime.js 的硬编码表口径一致：只有已经完成史实核对并上线
    发现现场的知识点才挂入口；故事正文与实验都在 history.html。
    """
    out = {}
    for s in history['stories']:
        for hk in s.get('hooks') or []:
            node = hk['node']
            if node in out:
                raise SystemExit('两个故事的教学相遇点撞到同一知识点：%s' % node)
            out[node] = {'story': s['id'], 'grade': node[0],
                         'title': hk['title'], 'text': hk['text'], 'cta': hk['cta']}
    return out


def build_history(history, k12):
    shell = read(PATCH, 'history_shell.html')
    app = read(PATCH, 'history_app.js')
    style = read(PATCH, 'history_style.css')
    for token in ('__STYLE__', '__APP__'):
        if token not in shell:
            raise SystemExit('history 模板缺占位符 %s' % token)
    used = {n for s in history['stories'] for n in s['nodes']}
    nodes = {it['k']: {'id': it['id'], 't': it['t'], 'st': it['st'], 'v': it['v']}
             for it in k12['items'] if it['k'] in used}
    app = app.replace('__HISTORY__', dump(history)).replace('__NODES__', dump(nodes))
    for token in ('__HISTORY__', '__NODES__'):
        if token in app:
            raise SystemExit('history 占位符未替换干净：%s' % token)
    return shell.replace('__STYLE__', style).replace('__APP__', app)


def build_corpus(k12):
    """把每篇的关键词并入检索语料。

    原始语料对自身关键词的覆盖率只有 37.6%（1535 个 kw 漏 958 个），
    搜「负数」「数数」「抽屉原理」都查不到。kw 是三站作者手工标注的，
    直接并入是最省事也最准的补法。

    只保留 k12 items 里存在的 215 个 key：高中 inventory 里的 10 条
    导读/附录不在知识点集合内，混进来会虚增检索面。
    """
    corpus = json.loads(read(DATA, 'corpus.json'))
    terms = json.loads(read(DATA, 'terms.json'))
    valid = {it['k'] for it in k12['items']}
    added = 0
    for st in STAGES:
        inv = json.loads(read(DATA, 'inventory_%s.json' % {
            'p': 'primary', 'j': 'junior', 's': 'senior'}[st]))
        for p in inv:
            if p.get('kind') == 'meta':
                continue
            key = st + ':' + p['id']
            if key not in valid:
                corpus.pop(key, None)
                continue
            segs = []
            for s in (corpus.get(key) or '').split(' · '):
                s = clean_segment(s.strip())
                if len(s) >= 2 and s not in segs:
                    segs.append(s)
            joined = ' · '.join(segs)
            for kw in (p.get('kw') or []):
                kw = (kw or '').strip()
                if kw and kw not in joined:
                    segs.append(kw)
                    joined += ' · ' + kw
                    added += 1
            # 正文术语补丁：方法名、定理名、模型名（见 gen_terms.py）
            for w in terms.get(key, []):
                if w not in joined:
                    segs.append(w)
                    joined += ' · ' + w
                    added += 1
            corpus[key] = ' · '.join(segs)
    # 双保险：任何不在 215 里的 key 一律清掉
    for key in list(corpus):
        if key not in valid:
            corpus.pop(key)
    return corpus, added


_ALIAS = re.compile(r'\[\[[^\]]{1,40}\]\]')
# 正文里的图槽位 id（circletan / regular-pol / tic-radicals 之类）会混进语料短语
_IDLIKE = re.compile(r'\s*[A-Za-z][A-Za-z0-9-]{5,}\s*')


def clean_segment(s):
    s = _ALIAS.sub('', s)
    s = _IDLIKE.sub(' ', s)
    s = re.sub(r'\s{2,}', ' ', s).strip(' ·，,、;；:：')
    return s


# ---------------------------------------------------------------- 站点注入

def inject_site(html, stage, payload_js, css, js, shared, has_hub,
                three_css='', three_b64='', three_js=''):
    j = js.replace('__STAGE__', stage)
    if '__STAGE__' in j or not re.search(r"var STAGE = '%s';" % stage, j):
        raise SystemExit('运行时 __STAGE__ 替换失败')

    # ① 主题预置 + 样式：</head> 之前
    # 预置脚本必须最先跑，否则暗色用户会先看到一帧白底
    if html.count('</head>') != 1:
        raise SystemExit('</head> 不唯一')
    theme_js = (
        '<script id="k12-theme">(function(){try{var t=localStorage.getItem("k12_math_theme");'
        'if(t==="dark"||t==="light")document.documentElement.setAttribute("data-theme",t);}'
        'catch(e){}})();</script>\n')
    extra_css = ('<style id="k12-3d-css">\n' + three_css + '\n</style>\n') if three_css else ''
    html = html.replace(
        '</head>', theme_js + '<script id="k12-qr-shared">\n' + shared + '\n</script>\n'
        + '<style id="k12-ui">\n' + css + '\n</style>\n'
        + extra_css + '</head>', 1)

    # ② 数据 + 运行时：</body> 之前（放在最后，宿主脚本已全部就绪）
    if html.count('</body>') != 1:
        raise SystemExit('</body> 不唯一')
    block = ('<script id="k12-data">window.K12=' + payload_js + ';</script>\n'
             '<script id="k12-runtime">\n' + j + '\n</script>\n')
    if three_b64:
        # 纯文本内嵌，首屏不解析；点开 3D 卡片时才解压执行
        block += ('<script id="k12-three-b64" type="text/plain">'
                  + three_b64 + '</script>\n'
                  + '<script id="k12-3d">\n' + three_js + '\n</script>\n')
    html = html.replace('</body>', block + '</body>', 1)
    return html


def build_site(stage, k12, css, js, shared, has_hub, mif, res, quickref,
               models, three_b64, three_js, three_css):
    payload = dict(k12)
    payload['links'] = {s: OUT_FILE[s] for s in STAGES if s != stage} if has_hub else {}
    payload['stage'] = stage
    own_models = {k: v for k, v in models.items() if k.startswith(stage + ':')}
    if own_models:
        payload['models'] = own_models
    # 每站只带自己学段的图解链接，体积才有意义（小学 68 / 初中 77）
    payload['mif'] = {stage: mif.get(stage, {})}
    # 资源附录只给小初（高中没有分年级外部题库）；高中站不打包这部分
    if stage != 's':
        payload['res'] = res
    # 公式与术语速查：149 词 + 391 行，独立抽屉共用，不进正文 DOM
    payload['qr'] = quickref
    src = read(SRC, SRC_FILE[stage])
    host = apply_host_fixes(src, stage)
    if stage == "s":
        conditions = json.loads(read(DATA, 'formula_conditions.json'))
        host = host.replace('__UPDATED_IDS__', dump(list(conditions)))
        host = host.replace("__HS_ROWS__", str(sum(1 for row in quickref["formulas"] if row.get("h"))))
    out = inject_site(host, stage, dump(payload), css, js, shared, has_hub,
                      three_css if own_models else '',
                      three_b64 if own_models else '',
                      three_js if own_models else '')
    # res 的 sub 文案带口径占位符，随 payload 进了三站，这里一并落数
    return src, apply_counts(out, count_tokens(k12), OUT_FILE[stage])


# ---------------------------------------------------------------- 口径注入

def count_tokens(k12):
    """对外篇数/桥数的唯一来源：k12.json 现算，模板里只写占位符。

    2026-12-14 教训：加到第 216 篇时，patch/hub_shell.html 的 7 处 215、
    3 处 94 与 resources.json 的 1 处全漏改，线上首页仍写「215 篇」「0 / 94」。
    模板里一旦出现硬编码总数，check_copy 会直接拦下，加第 217 篇不会再漏。
    """
    items = k12['items']
    per = {st: sum(1 for it in items if it['st'] == st) for st in STAGES}
    return {
        '__N_ALL__': str(len(items)),
        '__N_P__': str(per['p']),
        '__N_J__': str(per['j']),
        '__N_S__': str(per['s']),
        '__N_BRIDGE__': str(len(k12['bridges'])),
    }


def apply_counts(text, tok, where):
    for k, v in tok.items():
        text = text.replace(k, v)
    left = sorted(set(re.findall(r'__N_[A-Z]+__', text)))
    if left:
        raise SystemExit('%s 有未定义的口径占位符：%s' % (where, left))
    return text


# ---------------------------------------------------------------- 中枢

def build_hub(k12, corpus, aux, res, quickref, history_index):
    shell = read(PATCH, 'hub_shell.html')
    app = read(PATCH, 'hub_app.js')
    style = read(PATCH, 'hub_style.css')
    for token in ('__STYLE__', '__APP__', '__SHARED__'):
        if token not in shell:
            raise SystemExit('hub 模板缺占位符 %s' % token)
    app = app.replace('__K12__', dump(k12))
    app = app.replace('__CORPUS__', dump(corpus))
    app = app.replace('__AUX__', dump(aux))
    app = app.replace('__RES__', dump(res))
    app = app.replace('__QR__', dump(quickref))
    app = app.replace('__HISTORY__', dump(history_index))
    for token in ('__K12__', '__CORPUS__', '__AUX__', '__RES__', '__QR__', '__HISTORY__'):
        if token in app:
            raise SystemExit('hub 占位符未替换干净：%s' % token)
    html = (shell.replace('__STYLE__', style)
            .replace('__SHARED__', read(PATCH, 'shared_qr.js'))
            .replace('__APP__', app))
    # 口径占位符放在最后一步替换：resources.json 的文案是随 __RES__ 进 app 的
    return apply_counts(html, count_tokens(k12), 'index.html')


# ---------------------------------------------------------------- 校验

def load_inputs(k12, corpus, history=None):
    """构建与 --check 共用的一套输入（只读）。

    返回 (aux, quickref, mif, res, models, assets)。构建与校验走同一套装载，
    避免 --check 只验了 dist 的一部分、却漏掉 CSS / 运行时 / 3D 等注入层（加固 3）。
    """
    aux = json.loads(read(DATA, 'senior_aux.json'))
    quickref = json.loads(read(DATA, 'quickref.json'))
    mif, res = load_extras(k12)
    models = load_models(k12)
    runtime_js = apply_counts(read(PATCH, 'k12_runtime.js'), count_tokens(k12),
                              'k12_runtime.js').replace(
        '__HISTORY_HOOKS__', dump(history_hooks(history or load_history(k12))))
    if '__HISTORY_HOOKS__' in runtime_js:
        raise SystemExit('k12_runtime.js 的教学相遇点占位符未替换干净')
    assets = {
        'three_css': read(PATCH, 'k12_3d.css'),
        'three_b64': read(PATCH, 'three_iife.b64').strip(),
        'three_js': read(PATCH, 'k12_3d.min.js'),
        'css': read(PATCH, 'k12_ui.css'),
        'js': runtime_js,
        'shared': read(PATCH, 'shared_qr.js'),
    }
    return aux, quickref, mif, res, models, assets


def render_outputs(k12, corpus, aux, quickref, mif, res, models, assets, history):
    """在内存里把三站 + 中枢整套重建出来（不写盘），供 --check 逐字节比对。"""
    out = {}
    for st in STAGES:
        _, html = build_site(st, k12, assets['css'], assets['js'], assets['shared'],
                             True, mif, res, quickref, models,
                             assets['three_b64'], assets['three_js'], assets['three_css'])
        out[OUT_FILE[st]] = html
    out['history.html'] = build_history(history, k12)
    out['index.html'] = build_hub(k12, corpus, aux, res, quickref, history_search_index(history))
    return out


def check_fresh(rendered):
    """--check 的新鲜度门禁（加固 3 / 审查 H1）：内存重建必须与 dist 逐字节一致。

    覆盖数据、桥、速查、CSS、运行时、3D 资产、注入脚本任何一处陈旧；
    只读不写盘。showcase.html 是手写页，不参与。旧的 check_outputs 只逐字
    比对 CORPUS，K12 / QR / AUX / RES / models 改了没重建都发现不了。
    """
    fails = []
    for name in [OUT_FILE[s] for s in STAGES] + ['index.html', 'history.html']:
        path = os.path.join(DIST, name)
        if not os.path.exists(path):
            fails.append('缺产物 %s' % name)
            continue
        have = read(DIST, name)
        want = rendered[name]
        if have == want:
            continue
        hl, wl = have.split('\n'), want.split('\n')
        line = next((i for i in range(min(len(hl), len(wl))) if hl[i] != wl[i]),
                    min(len(hl), len(wl)))
        fails.append('%s 与内存重建不一致（dist %d 行 / 重建 %d 行，首个差异在第 %d 行；'
                     '改了 build/data、patch/ 或 src/ 后要重跑 python build/build.py）'
                     % (name, len(hl), len(wl), line + 1))
    return fails


def check_quickref(qr, node_keys=None):
    """速查数据靠结构自洽，不锁死条数。

    原先写死 205/435，往词表里加一条就得改构建脚本，违背单一真相源。
    这里只校验「不该出现的东西」：空词条、重复、学段非法、
    以及最要紧的一条——标成纯高中、却一篇高中篇目都没有。
    """
    terms, forms = qr.get('terms') or [], qr.get('formulas') or []
    fails = []
    if len(terms) < 150 or len(forms) < 300:
        fails.append('quickref 数量异常：%d 词 / %d 行，疑似只跑了一半'
                     % (len(terms), len(forms)))
    seen = set()
    for t in terms:
        w = (t.get('w') or '').strip()
        st = t.get('st') or []
        nodes = t.get('a') or []
        if not w:
            fails.append('术语存在空词条')
            continue
        if w in seen:
            fails.append('术语重复：%s' % w)
        seen.add(w)
        if not st or any(x not in ('p', 'j', 's') for x in st):
            fails.append('术语「%s」学段非法：%s' % (w, st))
        if not nodes:
            fails.append('术语「%s」没有关联篇目' % w)
        elif st == ['s'] and not any(n.startswith('s:') for n in nodes):
            fails.append('术语「%s」标成高中，却没有任何高中篇目' % w)
    for i, f in enumerate(forms):
        if not (f.get('f') or '').strip():
            fails.append('第 %d 行公式为空' % (i + 1))
        if not (f.get('st') or []):
            fails.append('第 %d 行公式缺学段标记' % (i + 1))
        # 条件列是给人读的一句话，必须已是纯文本：留标签会被前端 esc 二次转义，
        # 留 &gt; 用户就直接看到源码（2026-12-14 修过 65 条）
        c = f.get('c') or ''
        if re.search(r'<[a-zA-Z/]', c) or re.search(r'&(gt|lt|amp|quot|nbsp);', c):
            fails.append('第 %d 行条件列残留标签/实体：%s' % (i + 1, c[:40]))
    # 公式显式 id（审查 M3）：必须每行都有且唯一，契约锁键直接用它
    fids = [(f.get('id') or '').strip() for f in forms]
    if any(not x for x in fids):
        fails.append('有 %d 行公式缺显式 id（重跑 build/gen_quickref.py）'
                     % sum(1 for x in fids if not x))
    fid_dup = [k for k, n in Counter(x for x in fids if x).items() if n > 1]
    if fid_dup:
        fails.append('公式显式 id 重复：%s' % fid_dup[:5])
    # 关联篇目存在性（审查 A2）：生成链 gen_quickref 只对部分来源严格校验，
    # 这里在消费端统一兜底——术语 a 与公式 nodes 指向的键必须都在 k12 节点集合里
    if node_keys is not None:
        for t in terms:
            bad = [n for n in (t.get('a') or []) if n not in node_keys]
            if bad:
                fails.append('术语「%s」关联了不存在的篇目：%s' % (t.get('w'), bad[:3]))
        for i, f in enumerate(forms):
            bad = [n for n in (f.get('nodes') or []) if n not in node_keys]
            if bad:
                fails.append('第 %d 行公式关联了不存在的篇目：%s' % (i + 1, bad[:3]))
    for t in terms:
        for key in ('defn', 'use'):
            v = t.get(key) or ''
            if re.search(r'<[a-zA-Z/]', v) or re.search(r'&(gt|lt|amp|quot|nbsp);', v):
                fails.append('术语「%s」的 %s 残留标签/实体' % (t.get('w'), key))
    # 205/205：每条术语都要有自己的「是什么 / 怎么用」。补齐前 146 条靠
    # 「关联篇目核心本质」凑数；一旦新增术语没写定义，抽屉里就是空的。
    no_def = [t.get('w') for t in terms if len((t.get('defn') or '').strip()) < 20]
    if no_def:
        fails.append('%d 条术语缺独立定义（<20 字）：%s'
                     % (len(no_def), '、'.join(no_def[:8])))
    cats = {'核心概念', '定理与不等式', '思想与方法', '应用题模型', '数学家与人物'}
    bad_cat = ['%s:%s' % (t.get('w'), t.get('cat')) for t in terms
               if t.get('cat') and t['cat'] not in cats]
    if bad_cat:
        fails.append('术语 cat 分类不在约定集合内：%s' % bad_cat[:5])
    # 学段分义是稀疏覆写：键只能 p/j/s，每档要能独立当一段话说；
    # 缺档时抽屉会回落到 defn，所以 defn 也必须在（gen_quickref 已先拦一道）
    for t in terms:
        by = t.get('defn_by')
        if not by:
            continue
        w = t.get('w')
        bad_keys = sorted(set(by) - {'p', 'j', 's'})
        if bad_keys:
            fails.append('术语「%s」defn_by 含非法学段键：%s' % (w, bad_keys))
        for k, v in by.items():
            if len((v or '').strip()) < 20:
                fails.append('术语「%s」defn_by[%s] 少于 20 字' % (w, k))
            if re.search(r'<[a-zA-Z/]', v or ''):
                fails.append('术语「%s」defn_by[%s] 残留标签' % (w, k))
        # 分义只覆盖单学段时，其他学段靠 defn 兜底；defn 缺失就是空抽屉
        if not t.get('defn'):
            fails.append('术语「%s」有 defn_by 却没有 defn 兜底' % w)
    # 高阶拓展徽章：单行短语，不许塞整段话或 HTML
    bad_tag = ['%s:%s' % (t.get('w'), t['tag'][:16]) for t in terms
               if t.get('tag') and (len(t['tag']) > 40 or re.search(r'[<>\n]', t['tag']))]
    if bad_tag:
        fails.append('术语 tag 超长或含 HTML：%s' % bad_tag[:5])
    # 关联篇目降噪：core 是排序后「核心篇目」条数，前端按 min(core, 4) 展开首屏。
    # 排序若失效（权重全落空），core 会集体归零、首屏又铺回上千张卡片，
    # 所以既查字段范围，也盯住首屏占比不回升到 45% 以上。
    total_links = screen = 0
    for t in terms:
        w = t.get('w')
        nodes = t.get('a') or []
        c = t.get('core')
        if not isinstance(c, int) or isinstance(c, bool):
            fails.append('术语「%s」缺整数 core（关联排序没跑？）' % w)
            continue
        if c < 0 or c > len(nodes):
            fails.append('术语「%s」core=%d 超出关联篇目数 %d' % (w, c, len(nodes)))
        if len(nodes) != len(set(nodes)):
            fails.append('术语「%s」关联篇目有重复' % w)
        total_links += len(nodes)
        screen += min(c, 4) if c else min(len(nodes), 4)
    if total_links:
        ratio = screen / float(total_links)
        if ratio > 0.45:
            fails.append('关联降噪退化：首屏 %d/%d 条（%.0f%% > 45%%），'
                         'core 排序可能失效' % (screen, total_links, ratio * 100))
    return fails


def _js_block(text, name, opener):
    """取 `const NAME = {` / `= [` 之后到配对括号为止的文本；找不到返回 None。"""
    m = re.search(r'const\s+' + name + r'\s*=\s*' + re.escape(opener), text)
    if not m:
        return None
    closer = '}' if opener == '{' else ']'
    i = m.end() - 1
    depth, j = 0, i
    instr, esc, q = False, False, ''
    while j < len(text):
        c = text[j]
        if instr:
            if esc:
                esc = False
            elif c == '\\':
                esc = True
            elif c == q:
                instr = False
        elif c in '"\'':
            instr, q = True, c
        elif c == opener:
            depth += 1
        elif c == closer:
            depth -= 1
            if depth == 0:
                return text[i:j + 1]
        j += 1
    return None


def check_lab_maps(k12):
    """k12.json 的 `lab` 布尔标记与源页实验台引用逐篇对齐（R13）。

    语义：`lab=1` 只表示「这篇/章挂了实验台引用」，不是「有几套」：
    - 小学/初中：源页 `POINTS[].lab` 是 `LAB_META` 的键（空串 = 无），
      非空值必须都是真实 LAB_META 键，每个 LAB_META 键也至少被一篇引用；
    - 高中：源页 `SENIOR_LABS` + `EXTRA_14_LABS` 的 `chapters` 覆盖到哪章，哪章 lab=1。
    实验台「90 套」按 LAB_META 键 / 实验 id 计数，与「195 篇含实验台」是两个口径。
    返回 (fails, note)；note 是给 --check 输出看的一行口径摘要。
    """
    fails = []
    items = {it['k']: it for it in k12['items']}
    n_lab = 0
    n_sets = 0
    for st, name in (('p', 'primary'), ('j', 'junior')):
        html = read(SRC, name + '.html')
        pts_raw = _js_block(html, 'POINTS', '[')
        try:
            pts = json.loads(pts_raw) if pts_raw else None
        except ValueError:
            pts = None
        if not isinstance(pts, list):
            fails.append('%s.html 解析不到 POINTS（实验台映射无法核对）' % name)
            continue
        meta = _js_block(html, 'LAB_META', '{')
        if meta is None:
            fails.append('%s.html 找不到 LAB_META（实验台映射无法核对）' % name)
            continue
        keys = set(re.findall(r'^\s{2}([A-Za-z_][A-Za-z0-9_]*)\s*:', meta, re.M))
        if not keys:
            fails.append('%s.html 的 LAB_META 解析到 0 个实验台键' % name)
        used = set()
        for p in pts:
            src_lab = (p.get('lab') or '').strip()
            if src_lab:
                used.add(src_lab)
            key = st + ':' + p['id']
            it = items.get(key)
            if it is None:
                fails.append('%s.html 的 POINTS 有 k12 里不存在的篇目：%s' % (name, key))
                continue
            if bool(src_lab) != bool(it.get('lab')):
                fails.append('%s 的 lab 与源页不一致：k12=%s，%s.html POINTS.lab=%r'
                             % (key, it.get('lab'), name, src_lab))
        unknown = sorted(used - keys)
        if unknown:
            fails.append('%s.html 的 POINTS.lab 指向不存在的实验台：%s' % (name, unknown[:5]))
        orphan = sorted(keys - used)
        if orphan:
            fails.append('%s.html 的 LAB_META 有未被任何篇目引用的实验台：%s'
                         % (name, orphan[:5]))
        n_sets += len(keys)

    senior = read(SRC, 'senior.html')
    covered = set()
    n_s_sets = 0
    for nm in ('SENIOR_LABS', 'EXTRA_14_LABS'):
        seg = _js_block(senior, nm, '[')
        if seg is None:
            fails.append('senior.html 找不到 %s（实验台映射无法核对）' % nm)
            continue
        for blk in re.findall(r'\{[^{}]*\}', seg):
            n_s_sets += 1
            cm = re.search(r'chapters\s*:\s*\[([^\]]*)\]', blk)
            if not cm:
                fails.append('senior.html %s 有一项实验台缺 chapters' % nm)
                continue
            covered |= set(re.findall(r"['\"]([^'\"]+)['\"]", cm.group(1)))
    s_items = {it['id']: it for it in k12['items'] if it['st'] == 's'}
    for cid, it in s_items.items():
        want = cid in covered
        if bool(it.get('lab')) != want:
            fails.append('s:%s 的 lab 与源页实验台 chapters 覆盖不一致：k12=%s，覆盖=%s'
                         % (cid, it.get('lab'), want))
    for cid in sorted(covered - set(s_items)):
        fails.append('senior.html 实验台 chapters 指向不存在的章：%s' % cid)
    n_sets += n_s_sets
    n_lab = sum(1 for it in k12['items'] if it.get('lab'))
    note = ('实验台映射：lab=1 共 %d 篇/章（引用小初 %d 套 + 高中 %d 套 = %d 套）；'
            'lab 是引用标记不是套数' % (n_lab, n_sets - n_s_sets, n_s_sets, n_sets))
    return fails, note


def check_outputs(k12, corpus):
    fails, notes = [], []

    for st in STAGES:
        path = os.path.join(DIST, OUT_FILE[st])
        if not os.path.exists(path):
            fails.append('缺产物 %s' % OUT_FILE[st])
            continue
        html = io.open(path, encoding='utf-8').read()
        size = len(html.encode('utf-8')) / 1024
        data_m = re.search(r'<script id="k12-data">window\.K12=(.*?);</script>', html, re.S)
        checks = [
            ('样式注入', 'id="k12-ui"' in html),
            ('数据注入', 'window.K12=' in html),
            # dump() 应把 < 写成 \u003c；数据块里出现裸 < 说明转义被绕过，</script> 可断页
            ('数据块内联安全', bool(data_m) and '<' not in data_m.group(1)),
            ('运行时注入', 'id="k12-runtime"' in html),
            ('学段占位已替换', "var STAGE = '%s';" % st in html),
            ('无占位残留', '__STAGE__' not in html and '__HISTORY_HOOKS__' not in html),
            ('教学相遇点注入', 'var HISTORY_HOOKS = {' in html),
            ('外部图解挂载', '"mif":{' in html),
            ('宿主数据结构完整', html.count('const POINTS =') + html.count('const META =') >= 1),
            ('桥数据完整', '"bridges":[' in html),
            ('速查数据注入', '"qr":{"terms":' in html),
            ('速查入口存在', 'id="k12-qr-btn"' in html),
            ('速查公式排版完整', '.k12-dr-body .m-frac' in html),
            ('速查公式根号排版完整', '.k12-dr-body .m-sqrt' in html),
            ('3D 卡片按需注入', ('"models":{' in html) == ('id="k12-3d"' in html)),
            ('3D 离线资产按需注入', ('"models":{' in html) == ('id="k12-three-b64"' in html)),
            ('3D 样式按需注入', ('"models":{' in html) == ('id="k12-3d-css"' in html)),
        ]
        bad = [n for n, ok in checks if not ok]
        for n, ok in checks:
            if not ok:
                fails.append('%s ✗ %s' % (OUT_FILE[st], n))
        notes.append('%s  %6.1f KB  %s' % (OUT_FILE[st], size, '通过' if not bad else '失败'))

    hub = os.path.join(DIST, 'index.html')
    if not os.path.exists(hub):
        fails.append('缺产物 index.html')
    else:
        h = io.open(hub, encoding='utf-8').read()
        for token in ('__STYLE__', '__APP__', '__K12__', '__CORPUS__', '__AUX__', '__RES__',
                      '__QR__', '__HISTORY__'):
            if token in h:
                fails.append('index.html 残留占位符 %s' % token)
        if h.count('<html') != 1:
            fails.append('index.html 结构异常')
        if 'id="res-grid"' not in h:
            fails.append('index.html 缺资源附录容器')
        if 'id="qr-btn"' not in h:
            fails.append('index.html 缺速查抽屉入口')
        if 'var QR =' not in h:
            fails.append('index.html 缺速查数据')
        if '.k12-dr-body .m-frac' not in h:
            fails.append('index.html 缺公式排版类（分数会塌成 a+b 并排）')
        for name in ('K12', 'CORPUS', 'AUX', 'RES', 'QR'):
            dm = re.search(r'var ' + name + r' = (.*?);\n', h, re.S)
            if not dm or '<' in dm.group(1):
                fails.append('index.html 内联数据 %s 含裸 <（dump 转义失效）' % name)
        # 检索语料一致性（R13）：产物内嵌的 CORPUS 必须等于 build_corpus() 由底稿 +
        # 各篇 kw + terms.json 重建的结果。改了 inventory kw / terms.json 忘重建 dist，
        # 或 corpus.json 被误改，--check 在这里就能拦住（不再等 CI 全量构建后的 diff）
        cm = re.search(r'var CORPUS = (.*?);\n', h, re.S)
        if not cm:
            fails.append('index.html 找不到内嵌语料 CORPUS 行')
        else:
            try:
                embedded = json.loads(cm.group(1))
            except ValueError:
                fails.append('index.html 内嵌语料 CORPUS 不是合法 JSON')
            else:
                if embedded != corpus:
                    diff = [k for k in set(embedded) | set(corpus)
                            if embedded.get(k) != corpus.get(k)]
                    fails.append('index.html 内嵌语料与 build_corpus() 重建不一致（%d 条差异，'
                                 '如 %s；改了 inventory kw / terms.json 或 corpus.json 后'
                                 '要重建 dist）' % (len(diff), sorted(diff)[:3]))
        notes.append('index.html  %6.1f KB' % (len(h.encode('utf-8')) / 1024))

    hp = os.path.join(DIST, 'history.html')
    if not os.path.exists(hp):
        fails.append('缺产物 history.html')
    else:
        hist = io.open(hp, encoding='utf-8').read()
        for token in ('__STYLE__', '__APP__', '__HISTORY__', '__NODES__', '__N_'):
            if token in hist:
                fails.append('history.html 残留占位符 %s' % token)
        hchecks = [
            ('单页结构', hist.count('<html') == 1),
            ('样式注入', 'id="hist-ui"' in hist),
            ('数据注入', 'var HISTORY = {' in hist),
            ('关联知识节点注入', 'var NODES = {' in hist),
            ('互动实验容器', 'id="hist-lab"' in hist and 'id="hist-svg-arch"' in hist and 'id="hist-svg-liu"' in hist),
            ('人物区容器', 'id="hist-people"' in hist),
            ('出处区容器', 'id="hist-sources"' in hist),
            ('无外链样式或脚本', 'rel="stylesheet"' not in hist and '<script src=' not in hist),
        ]
        for n, ok in hchecks:
            if not ok:
                fails.append('history.html ✗ %s' % n)
        notes.append('history.html  %6.1f KB  %s' % (
            len(hist.encode('utf-8')) / 1024, '通过' if all(ok for _, ok in hchecks) else '失败'))

    # 数据自检：语料与知识点必须一一对应（<st>:<id>），不锁死条数
    want = {'%s:%s' % (it['st'], it['id']) for it in k12['items']}
    if len(corpus) != len(k12['items']):
        fails.append('语料条目 %d 与知识点 %d 不相等' % (len(corpus), len(k12['items'])))
    if set(corpus) != want:
        miss = sorted(want - set(corpus))[:3]
        extra = sorted(set(corpus) - want)[:3]
        fails.append('语料键与知识点不匹配：缺 %s，多 %s' % (miss, extra))

    return fails, notes


def check_copy():
    """对外文案数字对账（build/check_copy.py），返回失败数；细节由该模块打印。"""
    import check_copy as cc
    return cc.check()


def check_sizes():
    """DEVELOPING.md 体积块与实际文件对账（build/gen_sizes.py）。"""
    import gen_sizes
    return gen_sizes.check()


KW_RAW_FLOOR = 0.35      # 关键词补词前覆盖率下限（当前基线 39.2%）
CORPUS_SRC_FLOOR = 0.85  # 底稿段落能在 src 正文找到的比例下限（当前基线 88.1%）


def _draft_corpus():
    """底稿 corpus.json 按 build_corpus() 同样的清洗口径拆段（只读，不改文件）。"""
    raw = json.loads(read(DATA, 'corpus.json'))
    out = {}
    for key, text in raw.items():
        segs = []
        for s in (text or '').split(' · '):
            s = clean_segment(s.strip())
            if len(s) >= 2 and s not in segs:
                segs.append(s)
        out[key] = segs
    return raw, out


def check_corpus_draft(k12):
    """底稿语料 corpus.json 的回源门禁（审查 M1）。

    R13 的 CORPUS 比对只证明「dist 与底稿派生结果一致」，不证明底稿本身没坏；
    这里补两条：键与 items 一一对应且每篇非空、底稿段落在对应 src 正文里
    能找到的比例不低于 85%（差的是分数/根式被抽成扁平数字的片段）。
    """
    fails = []
    raw, segs = _draft_corpus()
    want = {'%s:%s' % (it['st'], it['id']) for it in k12['items']}
    if set(raw) != want:
        fails.append('corpus.json 键与 k12 知识点不一致：缺 %s，多 %s'
                     % (sorted(want - set(raw))[:3], sorted(set(raw) - want)[:3]))
    empty = [k for k in sorted(want) if k in raw and not segs.get(k)]
    if empty:
        fails.append('corpus.json 有 %d 篇底稿为空：%s' % (len(empty), empty[:5]))
    src = {st: re.sub(r'\s+', '', read(SRC, SRC_FILE[st])) for st in STAGES}
    total = hit = 0
    miss = []
    for key, parts in segs.items():
        st = key[0]
        if st not in src:
            continue
        for s in parts:
            total += 1
            if re.sub(r'\s+', '', s) in src[st]:
                hit += 1
            elif len(miss) < 6:
                miss.append('%s · %s' % (key, s))
    ratio = hit / total if total else 0.0
    if ratio < CORPUS_SRC_FLOOR:
        fails.append('corpus.json 底稿仅 %.1f%% 的段落在 src 正文里找得到（下限 %.0f%%），'
                     '疑似底稿损坏或被替换；例如 %s'
                     % (ratio * 100, CORPUS_SRC_FLOOR * 100, miss[:3]))
    note = '底稿回源：%d/%d 段落（%.1f%%）能在 src 正文找到' % (hit, total, ratio * 100)
    return fails, note


def check_kw_coverage(k12):
    """关键词覆盖率（审查 M1）：量「补词前」的底稿，不量补完后的派生语料。

    旧实现拿 build_corpus() 已并入全部 kw 的结果去统计，恒为 100%（自证循环）；
    现在统计底稿 corpus.json 里能直接找到的手工 kw 比例——底稿大幅删改会让
    它跌破下限，新增 kw 属正常写作只报告不判红。
    """
    _, segs = _draft_corpus()
    total = hit = 0
    miss = []
    for st in STAGES:
        inv = json.loads(read(DATA, 'inventory_%s.json' % {
            'p': 'primary', 'j': 'junior', 's': 'senior'}[st]))
        for p in inv:
            if p.get('kind') == 'meta':
                continue
            key = st + ':' + p['id']
            if key not in segs:
                continue
            body = ' · '.join(segs[key])
            for kw in (p.get('kw') or []):
                kw = (kw or '').strip()
                if not kw:
                    continue
                total += 1
                if kw in body:
                    hit += 1
                elif len(miss) < 8:
                    miss.append('%s · %s' % (key, kw))
    ratio = hit / total if total else 0.0
    fails = []
    if ratio < KW_RAW_FLOOR:
        fails.append('关键词补词前覆盖率 %.1f%% 低于下限 %.0f%%（%d/%d），'
                     '底稿正文疑似被大量删改'
                     % (ratio * 100, KW_RAW_FLOOR * 100, hit, total))
    note = ('关键词覆盖（补词前底稿）：%d/%d = %.1f%%（下限 %.0f%%）'
            % (hit, total, ratio * 100, KW_RAW_FLOOR * 100))
    return fails, note, miss


# ---------------------------------------------------------------- 入口

def main(argv):
    only = None
    if '--only' in argv:
        only = argv[argv.index('--only') + 1]
        if only not in STAGES:
            raise SystemExit('--only 取值 p/j/s')
    check_only = '--check' in argv

    if check_only:
        k12 = load_k12()
        history = load_history(k12)
        # 检索语料不能直接读静态 corpus.json 当产物语料：corpus.json 是原始底稿，
        # 产物内嵌的是 build_corpus() 在底稿上并入各篇 kw 与 terms.json 词条的派生
        # 结果（幂等、确定性）。--check 与构建走同一个函数重建，只读不写；再与
        # dist/index.html 内嵌的 CORPUS 逐字比对（见 check_outputs），
        # 改了 inventory kw / terms.json 忘了重建 dist 会在这里判红（R13）。
        corpus, _ = build_corpus(k12)
        aux, quickref, mif, res, models, assets = load_inputs(k12, corpus, history)
        fails, notes = check_outputs(k12, corpus)
        fails += math_quality.check()
        lab_fails, lab_note = check_lab_maps(k12)
        fails += lab_fails
        fails += check_quickref(quickref, {'%s:%s' % (it['st'], it['id']) for it in k12['items']})
        draft_fails, draft_note = check_corpus_draft(k12)
        fails += draft_fails
        kw_fails, kw_note, _kw_miss = check_kw_coverage(k12)
        fails += kw_fails
        # 新鲜度门禁（加固 3 / 审查 H1）：在内存里整套重建全部页面，与 dist 逐字节比对。
        # 改了数据/桥/速查/CSS/运行时/3D/注入脚本而没重建 dist，这里直接判红
        fails += check_fresh(render_outputs(k12, corpus, aux, quickref, mif, res,
                                            models, assets, history))
        for n in notes + [lab_note, draft_note, kw_note]:
            print('  ' + n)
        copy_fails = check_copy()
        size_fails = check_sizes()
        if fails or copy_fails or size_fails:
            if fails:
                print('!! 校验失败：')
                for f in fails:
                    print('   -', f)
            return 1
        print('校验通过')
        return 0

    k12 = load_k12()
    history = load_history(k12)
    corpus, added = build_corpus(k12)
    aux, quickref, mif, res, models, assets = load_inputs(k12, corpus)
    qr_fails = check_quickref(quickref, {it['k'] for it in k12['items']})
    if qr_fails:
        for x in qr_fails[:12]:
            print('   -', x)
        raise SystemExit('quickref 结构校验失败（先跑 gen_quickref.py）')
    three_css, three_b64, three_js = assets['three_css'], assets['three_b64'], assets['three_js']
    css, js, shared = assets['css'], assets['js'], assets['shared']

    os.makedirs(DIST, exist_ok=True)
    has_hub = True   # 本次构建会同时产出 index.html

    targets = [only] if only else list(STAGES)
    print('构建 K-12 整合包')
    for st in targets:
        src, out = build_site(st, k12, css, js, shared, has_hub, mif, res,
                              quickref, models, three_b64, three_js, three_css)
        p = write(OUT_FILE[st], out)
        print('  %-14s %6.1f → %6.1f KB  (+%.1f KB)'
              % (OUT_FILE[st],
                 len(src.encode('utf-8')) / 1024,
                 len(out.encode('utf-8')) / 1024,
                 (len(out.encode('utf-8')) - len(src.encode('utf-8'))) / 1024))

    if not only:
        hub = build_hub(k12, corpus, aux, res, quickref, history_search_index(history))
        p = write('index.html', hub)
        print('  %-14s %6.1f KB' % ('index.html', len(hub.encode('utf-8')) / 1024))
        hist_html = build_history(history, k12)
        write('history.html', hist_html)
        print('  %-14s %6.1f KB' % ('history.html', len(hist_html.encode('utf-8')) / 1024))

    print('数据：%d 篇 / %d 条桥 / 语料 %d 条（本次补入 %d 个关键词）/ 外部图解 %d 条'
          % (len(k12['items']), len(k12['bridges']), len(corpus), added,
             len(mif.get('p', {})) + len(mif.get('j', {}))))

    if not only:
        # 体积块按产物现算重写；必须在 check_copy 之前，否则校验的是旧块
        import gen_sizes
        gen_sizes.write()
        fails, notes = check_outputs(k12, corpus)
        fails += math_quality.check()
        lab_fails, lab_note = check_lab_maps(k12)
        fails += lab_fails
        notes.append(lab_note)
        draft_fails, draft_note = check_corpus_draft(k12)
        fails += draft_fails
        kw_fails, kw_note, miss = check_kw_coverage(k12)
        fails += kw_fails
        print('校验：')
        for n in notes + [draft_note, kw_note]:
            print('  ' + n)
        if miss:
            print('     补词前未命中的 kw（前 8 个，属正常，已并入派生语料）：')
            for m in miss:
                print('     漏：', m)
        copy_fails = check_copy()
        if fails or copy_fails:
            print('!! 构建校验失败：')
            for f in fails:
                print('   -', f)
            return 1
    print('完成 →', DIST)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
