# -*- coding: utf-8 -*-
"""导出跨仓契约 `contract/atlas-graph.json`（给 k12-math-tutor 等消费方用）。

为什么要有这个脚本
------------------
`build/data/k12.json` + `quickref.json` 是站点内部真相源，字段名（`e`/`s`/`th`/
`lv`/`a`）短得像密码，且随时可能为排版调整。外部消费方直接读它们，等于把自己的
代码绑在内部结构上——这正是「两个仓库各自维护一份知识点清单」漂移的起点。

所以这里导出一份**自描述的、确定性的**契约：改内部结构只改本脚本，消费方不受影响。

四条硬规则
----------
1. **确定性**：排序键 + 无时间戳 + 无环境信息，同一份 build/data 必得同样的字节。
   否则每次导出都产生 diff，消费方的 `graph_version` pin 等于失效。
2. **schema**：整数主版本（当前 `SCHEMA = 1`）。删字段 / 改字段名 / 改类型或语义 /
   改例题列序等破坏性变更才 +1；新增可选字段不增。消费方读到未知 schema 应拒绝解析
   （见 contract/README.md 四条规则）。
3. **graph_version**：内容 SHA-256 前 16 位，覆盖全部内容但不含版本字段本身。
   它是内容哈希、**不表达兼容性**：不要比较大小或判断能否互读，兼容性只看 schema；
   消费方 pin 它，回答的是「我现在用的是哪一版图谱」。
4. **ID 只增不删**：`contract/ids.lock.json` 冻结节点 id / 术语词 / 公式键。
   删 id 等于把别人的深链和映射表打断，必须显式改名 + 留 alias，不能静默删。
   守卫在两处：导出时（`gone` 且无 `--allow-drop` → 拒绝写入），以及 `--check`
   时（`gone` → 退出 1）。只守 `--check` 是无效的——导出时锁已被重写，`gone`
   恒为空，冻结就名存实亡。
   锁键必须唯一：公式锁键用源数据显式 id（高中 `hs-f-NNN` / 小初 `pj-NNN`，
   见 `formula_lock_keys`），不再按同节重名顺序加 `#2`/`#3`——插入/删除同名
   公式不会让后面的键飘到另一条上（审查 M3）。导出前由 `assert_lock_unique`
   断言键不重复且条数对得上；`diff_lock` 用 `Counter` 比多重集。

用法
----
    python build/export_graph.py               # 写出 graph.json + ids.lock.json
    python build/export_graph.py --check       # 只校验：产物是否最新、有无删 id
    python build/export_graph.py --allow-drop  # 真的要从锁里删 id 时的显式确认
"""
from collections import Counter
import hashlib
import html
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, 'build', 'data')
OUT = os.path.join(ROOT, 'contract')
GRAPH = os.path.join(OUT, 'atlas-graph.json')
LOCK = os.path.join(OUT, 'ids.lock.json')
EXAMPLES = os.path.join(OUT, 'atlas-examples.json')
FIELD_TYPES = os.path.join(OUT, 'field-types.json')

SCHEMA = 1  # 整数主版本：删字段/改语义/改列序等破坏性变更才 +1；未知版本消费方应拒绝

# 例题在文件里的列顺序。用数组而不是对象：957 条 × 5 个键名重复，
# 单是键名就要多花 40 KB，而消费方只会按下标取。
EX_COLUMNS = ['scene', 'context', 'question', 'answer', 'solution']


def load(name):
    return json.load(io.open(os.path.join(DATA, name), encoding='utf-8'))


def dumps(obj):
    """规范化序列化：键排序、无多余空白、固定换行，保证字节可复现。"""
    return json.dumps(obj, ensure_ascii=False, sort_keys=True,
                      separators=(',', ':'))


def _plain(x):
    """去掉内联标签并还原实体，留纯文字。"""
    return html.unescape(re.sub(r'<[^>]+>', '', x or '')).strip()


# 分数是嵌套 span，直接剥标签会把 37/25 变成 3725——「身高 3725 米」这种答案
# 送到辅导现场，比不给例题还糟。所以先展开分数再剥标签。
# 负向断言 (?:(?!<span class="frac">).)*? 保证只匹配最内层，嵌套的靠循环逐层化开。
_FRAC = re.compile(
    r'<span class="frac">\s*<span class="fn">((?:(?!<span class="frac">).)*?)</span>'
    r'\s*<span class="fd">((?:(?!<span class="frac">).)*?)</span>\s*</span>', re.S)
_SUB = re.compile(r'<sub>(.*?)</sub>', re.S)
_SUP = re.compile(r'<sup>(.*?)</sup>', re.S)
_SUB_MAP = str.maketrans('0123456789+-=()n', '₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎ₙ')
_SUP_MAP = str.maketrans('0123456789+-=()n', '⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾ⁿ')
_NEED_PAREN = re.compile(r'[+\-×÷· ]')


def _frac(a, b):
    a, b = _plain(a), _plain(b)
    # 分子分母本身带运算符时要加括号，否则 (a+b)/c 与 a+b/c 是两回事
    if _NEED_PAREN.search(a):
        a = '(%s)' % a
    if _NEED_PAREN.search(b):
        b = '(%s)' % b
    return '%s/%s' % (a, b)


def _script(txt, table, fallback):
    t = _plain(txt)
    if t and all(ch in '0123456789+-=()n' for ch in t):
        return t.translate(table)
    return fallback(t)


def _clean(s):
    """例题正文带 <span class="frac">、<sub>、<sup> 之类的排版标签，转成纯文本。

    消费方是对话模型：把 HTML 原样送进去，它要么照抄标签，要么自己猜着剥，
    两种都比这里剥干净更糟。实体一并还原（&lt; 真就是小于号）。
    """
    s = s or ''
    for _ in range(6):                      # 嵌套分数逐层化开，跑不动了就停
        new = _FRAC.sub(lambda m: _frac(m.group(1), m.group(2)), s)
        if new == s:
            break
        s = new
    s = _SUB.sub(lambda m: _script(m.group(1), _SUB_MAP, lambda t: '_' + t), s)
    s = _SUP.sub(lambda m: _script(m.group(1), _SUP_MAP, lambda t: '^(' + t + ')'), s)
    return _plain(s)


def load_examples():
    """小初例题只存在于 src 的 POINTS 里，build 之后不再单独落盘。

    为什么只抽小初：primary/junior 的知识点与例题由作者原创，随仓库 MIT；
    高中正文（含其中的例题）属第三方、仅个人非商业，只能链过去，不能导出内容。
    """
    out = {}
    for fn, prefix in (('primary.html', 'p'), ('junior.html', 'j')):
        path = os.path.join(ROOT, 'src', fn)
        if not os.path.exists(path):
            continue
        src = io.open(path, encoding='utf-8').read()
        i = src.find('POINTS = [')
        if i < 0:
            continue
        j = src.index('[', i)
        depth, k = 0, j
        while k < len(src):                      # 括号配平：字符串里也含方括号
            c = src[k]
            if c == '[':
                depth += 1
            elif c == ']':
                depth -= 1
                if depth == 0:
                    break
            k += 1
        for p in json.loads(src[j:k + 1]):
            rows = [[_clean(e.get('sc')), _clean(e.get('cx')), _clean(e.get('q')),
                     _clean(e.get('an')), _clean(e.get('so'))]
                    for e in (p.get('ex') or [])]
            if rows:
                out['%s:%s' % (prefix, p['id'])] = rows
    return out


def build_examples(ex, ver, refs):
    """例题单独成文件：不进主契约，否则 400 KB 的结构契约会被撑到 850 KB，
    而消费方 99% 的调用只想要结构。"""
    # 导出自检：分数压平过一次（37/25 → 3725，题面变成「身高 3725 米」）。
    # 这类错误不会让脚本报错，只会把错答案送到家长面前，所以每次导出都验一遍。
    probe = ('<span class="frac"><span class="fn">37</span><span class="fd">25</span>'
             '</span>')
    assert _clean(probe) == '37/25', '分数清洗回归：%r' % _clean(probe)
    by_node = {k: ex[k] for k in sorted(ex) if k in refs}
    counts = {
        s: sum(len(v) for k, v in by_node.items() if k.startswith(s + ':'))
        for s in ('p', 'j')
    }
    payload = {
        'schema': SCHEMA,
        'columns': EX_COLUMNS,
        'graph_version': ver,
        'license': ('小学/初中例题由 TTbingo 原创，随本仓库 MIT；'
                    '高中例题位于第三方正文（踏雪寻牛·多练网），未收录、不得转载，'
                    '只能通过深链回原文阅读。'),
        'counts': dict(counts, total=sum(counts.values())),
        'by_node': by_node,
    }
    payload['examples_version'] = hashlib.sha256(
        dumps(payload).encode('utf-8')).hexdigest()[:16]
    return payload


def formula_lock_keys(formulas):
    """公式锁键＝源数据显式 id（审查 M3），与数组顺序无关。

    旧实现按「章|节|名称或条件前 40 字」取键、同节重名再按出现顺序加 `#2`/`#3`：
    在重名组中间插入或删除一条，后面的键会指向另一条公式，改条件里的错别字也会
    被当成删一条、加一条。现在每条公式在源数据里就有显式 id（高中 `hs-f-NNN`
    由 gen_quickref.py 的 formula_ids.json 维护，小初 `pj-NNN` 来自词表），
    锁键直接用它；缺失或重复直接拒绝导出。
    """
    keys, missing = [], []
    for f in formulas:
        fid = (f.get('id') or '').strip()
        if not fid:
            missing.append((f.get('chapter') or {}).get('key') or f.get('name') or '?')
        else:
            keys.append(fid)
    if missing:
        raise SystemExit('!! %d 条公式缺显式 id（如 %s）：先跑 python build/gen_quickref.py'
                         % (len(missing), missing[:5]))
    return keys


def assert_lock_unique(lock, expect=None):
    """锁键必须唯一、条数对得上，否则导出直接失败。

    diff_lock 用 Counter 比多重集：键重复时删掉其中一条只会让计数 2→1，看不出
    删的是哪条公式；所以在写锁之前就把重复挡掉，不让坏锁落盘。
    """
    for field, label in (('nodes', '节点 id'), ('terms', '术语'),
                         ('formulas', '公式')):
        keys = lock.get(field) or []
        dup = [(k, n) for k, n in Counter(keys).items() if n > 1]
        if dup:
            raise SystemExit('!! ID 锁的 %s 键重复 %d 组：%s\n'
                             '   锁键必须一一对应；请修正取键规则，不要带重复键写出。'
                             % (label, len(dup), dup[:3]))
        if expect and field in expect and len(keys) != expect[field]:
            raise SystemExit('!! ID 锁的 %s 条数 %d ≠ 实际 %d，拒绝写出。'
                             % (label, len(keys), expect[field]))


def build():
    k = load('k12.json')
    q = load('quickref.json')
    ex = load_examples()

    nodes = []
    for it in k['items']:
        nodes.append({
            'id': it['id'],
            'ref': it['k'],
            'stage': it['st'],
            'grade': it.get('v') or '',
            'title': it['t'],
            'short': it.get('s') or '',
            'essence': it.get('e') or '',
            'axis': it['th'],
            'level': it['lv'],
            'hasLab': bool(it.get('lab')),
        })
    nodes.sort(key=lambda x: x['ref'])
    node_ids = {n['ref'] for n in nodes}

    bridges = []
    for br in k['bridges']:
        rel = br[3] if len(br) > 3 else 'prereq'
        if rel not in ('prereq', 'bridge', 'extend', 'analogy'):
            raise SystemExit('桥 rel 取值非法：%s' % (br[:2],))
        bridges.append({'from': br[0], 'to': br[1], 'why': br[2], 'rel': rel})
    bridges.sort(key=lambda x: (x['from'], x['to']))

    terms = []
    for t in q['terms']:
        rec = {
            'w': t['w'],
            'stages': t.get('st') or [],
            'domain': t.get('d') or '',
            'category': t.get('cat') or '',
            'defn': t.get('defn') or '',
            'use': t.get('use') or '',
            'nodes': t.get('a') or [],
            'core': t.get('core', 0),
        }
        if t.get('en'):
            rec['en'] = t['en']
        # 分义是这层契约最值钱的部分：消费方按学段取档，取不到回落到 defn
        if t.get('defn_by'):
            rec['defnBy'] = dict(t['defn_by'])
        if t.get('tag'):
            rec['tag'] = t['tag']
        if t.get('h'):
            rec['firstChapter'] = {'key': t['h'], 'section': t.get('p') or ''}
        terms.append(rec)
    terms.sort(key=lambda x: x['w'])

    formulas = []
    for f in q['formulas']:
        rec = {
            'formulaHtml': f.get('f') or '',
            'condition': f.get('c') or '',
            'stages': f.get('st') or [],
        }
        if f.get('id'):
            rec['id'] = f['id']
        if f.get('name'):
            rec['name'] = f['name']
        if f.get('d'):
            rec['domain'] = f['d']
        if f.get('nodes'):
            rec['nodes'] = f['nodes']
        if f.get('h'):
            rec['chapter'] = {'key': f['h'], 'section': f.get('p') or ''}
        formulas.append(rec)
    formulas.sort(key=lambda x: (x['chapter']['key'], x['chapter']['section'])
                  if x.get('chapter') else ('~', ''))

    payload = {
        'schema': SCHEMA,
        'notice': ('节点/桥/轴等结构与本脚本归 MIT；术语释义与公式条目源于第三方附录，'
                   '高中章节正文与配图著作权归踏雪寻牛·多练网，二者均仅限个人非商业引用，'
                   '不得转载、缓存或改写后分发。'),
        'anchor': {
            'article': '{stagePage}#open=<id>&from=<stage>:<id>',
            'stagePage': {'p': 'primary.html', 'j': 'junior.html', 's': 'senior.html'},
            'hub': 'index.html',
            'note': ('workbuddy.host 子页有 sharecode cookie 门禁，对外深链默认用 '
                     'GitHub Pages；#term/#formula/#tab 属 v2 协议，未上线前不要生成。'),
        },
        'counts': {
            'nodes': len(nodes), 'bridges': len(bridges),
            'threads': len(k['threads']), 'levels': len(k['levels']),
            'terms': len(terms), 'formulas': len(formulas),
            # 例题正文在 atlas-examples.json；这里只报数，让消费方知道该不该去取
            'examples': sum(len(v) for v in ex.values()),
        },
        'levels': k['levels'],
        'threads': [{'id': th['id'], 'name': th['name'], 'desc': th.get('desc', ''),
                     'steps': th.get('steps', [])} for th in k['threads']],
        'nodes': nodes,
        'bridges': bridges,
        'terms': terms,
        'formulas': formulas,
    }

    # 契约自洽：任何一条引用都必须落在 216 篇里，否则消费方会拿到死链
    bad = []
    for b in bridges:
        for side in ('from', 'to'):
            if b[side] not in node_ids:
                bad.append('桥 %s.%s' % (b['from'], side))
    for t in terms:
        for kk in t['nodes']:
            if kk not in node_ids:
                bad.append('术语「%s」→ %s' % (t['w'], kk))
    for f in formulas:
        for kk in f.get('nodes') or []:
            if kk not in node_ids:
                bad.append('公式「%s」→ %s' % (f['condition'][:12], kk))
    if bad:
        raise SystemExit('!! 契约引用了不存在的节点：%s\n'
                         '   （若刚删了节点：节点 id 已冻结，应改名 + 留 alias，'
                         '而不是直接删。这次导出未写入任何文件。）' % bad[:5])

    ver = hashlib.sha256(dumps(payload).encode('utf-8')).hexdigest()[:16]
    payload['graph_version'] = ver

    lock = {
        'schema': SCHEMA,
        'graph_version': ver,
        'nodes': [n['ref'] for n in nodes],
        'terms': [t['w'] for t in terms],
        'formulas': formula_lock_keys(formulas),
    }
    # 键重复或条数对不上就别写：锁是一一对应表，不是计数摘要
    assert_lock_unique(lock, {'nodes': len(nodes), 'terms': len(terms),
                              'formulas': len(formulas)})
    return payload, ver, lock, ex


def diff_lock(prev, cur):
    """比对旧锁与本次结果，返回 [(字段, 人话标签, 消失的 id, 新增的 id)]。

    两个方向必须分开：`gone` 破坏消费方兼容（深链断、映射表悬空），硬阻断；
    `add` 只是提醒「锁文件该更新了」。合成一条「ID 有变化」的报错，半年后
    就没人分得清是删了还是加了。

    按 Counter 比多重集（不是 set）：旧锁里同一键出现两次时，删掉其中一条
    set 看不出差别；Counter 会报计数缺口。锁键本身唯一（见 assert_lock_unique），
    所以正常情况下结果与 set 相同，这条兜底专防「旧锁或手改锁里带重复」。
    """
    out = []
    for field, label in (('nodes', '节点 id'), ('terms', '术语'),
                         ('formulas', '公式')):
        p, c = Counter(prev.get(field) or []), Counter(cur[field])
        out.append((field, label, sorted((p - c).elements()),
                    sorted((c - p).elements())))
    return out


def _json_type(v):
    if isinstance(v, bool):
        return 'bool'
    if isinstance(v, int):
        return 'int'
    if isinstance(v, float):
        return 'float'
    if isinstance(v, str):
        return 'str'
    if isinstance(v, list):
        return 'list'
    if isinstance(v, dict):
        return 'dict'
    return 'null' if v is None else type(v).__name__


def _shape_obj(objs):
    """一组同构对象的字段形状：{字段: {types: [...], optional: bool}}（审查 A1）。"""
    keys = set()
    for o in objs:
        keys |= set(o)
    out = {}
    for k in sorted(keys):
        types = sorted({_json_type(o[k]) for o in objs if k in o})
        out[k] = {'types': types, 'optional': any(k not in o for o in objs)}
    return out


def _shape_top(obj):
    return {k: [_json_type(v)] for k, v in sorted(obj.items())}


def field_snapshot(payload, ex_payload, lock):
    """契约字段「名字 → 类型/是否可选」快照（审查 A1）。

    只校验「字段有文档、三份 schema 一致」挡不住破坏性变更：改名/改类型后把
    文档改一下，schema 仍是 1 也能过。这份快照随契约一起提交，导出与 --check
    都会比对——删字段或改类型属于破坏性变更，必须先升 SCHEMA（见 field_diff）。
    """
    return {
        'schema': SCHEMA,
        'note': ('契约字段类型快照（仓库侧门禁，消费方可忽略）：由 export_graph.py 维护；'
                 '删字段/改类型/改可选性属破坏性变更，须同步把 SCHEMA +1 并改 '
                 'contract/README.md，否则导出与 --check 直接拒绝。新增可选字段不需升版。'),
        'graph': {
            'top': _shape_top(payload),
            'nodes': _shape_obj(payload['nodes']),
            'bridges': _shape_obj(payload['bridges']),
            'terms': _shape_obj(payload['terms']),
            'formulas': _shape_obj(payload['formulas']),
            'threads': _shape_obj(payload['threads']),
            'counts': _shape_top(payload['counts']),
            'anchor': {k: ([_json_type(v)] if not isinstance(v, dict)
                           else _shape_top(v))
                       for k, v in sorted(payload['anchor'].items())},
            'levels': [_json_type(x) for x in {_json_type(x) for x in payload['levels']}][:1],
        },
        'examples': {
            'top': _shape_top(ex_payload),
            'row': [_json_type(x) for x in {_json_type(x) for x in ex_payload['columns']}][:1],
        },
        'lock': {'top': _shape_top(lock)},
    }


def _flatten_snapshot(snap):
    """把快照压成 {路径: 值} 便于比对；schema/note 不参与形状比较。"""
    flat = {}

    def walk(prefix, v):
        if isinstance(v, dict):
            for k, x in v.items():
                walk(prefix + '.' + k if prefix else k, x)
        else:
            flat[prefix] = v

    for sect in ('graph', 'examples', 'lock'):
        walk(sect, snap.get(sect) or {})
    return flat


def field_diff(prev_snap, cur_snap):
    """返回 (breaking, added)：删字段/改类型/改可选性 → breaking；新字段 → added。"""
    a, b = _flatten_snapshot(prev_snap or {}), _flatten_snapshot(cur_snap or {})
    breaking, added = [], []
    for k in sorted(set(a) | set(b)):
        if k not in b:
            breaking.append('删除字段 %s' % k)
        elif k not in a:
            added.append('新增字段 %s' % k)
        elif a[k] != b[k]:
            breaking.append('字段 %s 形状变化 %s → %s' % (k, a[k], b[k]))
    return breaking, added


def bridge_changes(old_graph, new_bridges):
    """对比旧契约与本次重算的桥，返回新增/删除/改判清单（审查 M3）。

    桥不在 ID 锁里：删一条再加一条、总数不变时锁不会报警，--check 之前也只说
    「不一致」不说改了什么。这里以已提交的 contract/atlas-graph.json 为基线逐条
    对比 from/to/why/rel，供提交前复核（R6 那类改判桥的改动不再静默）。
    """
    old = {}
    for b in (old_graph or {}).get('bridges') or []:
        old[(b.get('from'), b.get('to'))] = b
    new = {(b['from'], b['to']): b for b in new_bridges}
    out = []
    for key in sorted(set(new) - set(old)):
        b = new[key]
        out.append('新增 %s → %s [%s]' % (key[0], key[1], b.get('rel')))
    for key in sorted(set(old) - set(new)):
        out.append('删除 %s → %s [%s]' % (key[0], key[1], old[key].get('rel')))
    for key in sorted(set(old) & set(new)):
        a, b = old[key], new[key]
        diffs = []
        if a.get('why') != b.get('why'):
            diffs.append('why')
        if a.get('rel') != b.get('rel'):
            diffs.append('rel %s→%s' % (a.get('rel'), b.get('rel')))
        if diffs:
            out.append('改判 %s → %s（%s）' % (key[0], key[1], '、'.join(diffs)))
    return out


def read(path):
    if not os.path.exists(path):
        return ''
    return io.open(path, encoding='utf-8', newline='').read()


def write(path, text):
    if not os.path.isdir(os.path.dirname(path)):
        os.makedirs(os.path.dirname(path))
    # newline='' —— 文本模式默认会把 \n 翻成 \r\n，那样字节就不再可复现
    io.open(path, 'w', encoding='utf-8', newline='').write(text)


def main(argv=None):
    argv = argv or []
    check = '--check' in argv
    allow_drop = '--allow-drop' in argv
    payload, ver, lock, ex = build()
    text = dumps(payload) + '\n'
    lock_text = dumps(lock) + '\n'
    ex_payload = build_examples(ex, ver, {n['ref'] for n in payload['nodes']})
    ex_text = dumps(ex_payload) + '\n'
    snap = field_snapshot(payload, ex_payload, lock)
    snap_text = dumps(snap) + '\n'
    old_snap_text = read(FIELD_TYPES)
    prev_snap = None
    if old_snap_text:
        try:
            prev_snap = json.loads(old_snap_text)
        except ValueError:
            raise SystemExit('!! contract/field-types.json 不是合法 JSON（被手改？）'
                             '：删掉后重跑 python build/export_graph.py 重新生成')

    old_lock = read(LOCK)
    prev = json.loads(old_lock) if old_lock else None

    old = read(GRAPH)
    try:
        old_doc = json.loads(old) if old else None
    except ValueError:
        old_doc = None
    changes = bridge_changes(old_doc, payload['bridges'])
    if changes:
        print('%s桥变更（相对已提交的 atlas-graph.json，共 %d 条）：'
              % ('注意：' if check else '  ', len(changes)))
        for line in changes[:20]:
            print('   -', line)
        if len(changes) > 20:
            print('   … 另 %d 条' % (len(changes) - 20))

    if check:
        if old != text:
            raise SystemExit('!! contract/atlas-graph.json 与重算结果不一致。'
                             '改了 build/data 就重跑：python build/export_graph.py')
        if not prev:
            raise SystemExit('!! 缺 contract/ids.lock.json，先跑一次 export_graph.py')
        # 锁里的 schema 是导出时的主版本：不认识的版本直接拒绝，别当旧锁继续比对
        if prev.get('schema') != SCHEMA or prev.get('graph_version') != ver:
            raise SystemExit(
                '!! contract/ids.lock.json 的 schema/graph_version 与当前契约不符'
                '（锁 %r/%s，当前 %r/%s）。\n'
                '   锁文件被手改过或导出中断：请重跑 python build/export_graph.py。'
                % (prev.get('schema'), prev.get('graph_version'), SCHEMA, ver))
        if read(EXAMPLES) != ex_text:
            raise SystemExit('!! contract/atlas-examples.json 与重算结果不一致。'
                             '例题改动后重跑：python build/export_graph.py')
        if not prev_snap:
            raise SystemExit('!! 缺 contract/field-types.json，先跑一次 export_graph.py')
        if prev_snap.get('schema') != SCHEMA:
            raise SystemExit('!! field-types.json 的 schema=%r 与当前 SCHEMA=%r 不符：'
                             '升/降 schema 后要重跑 export_graph.py 更新快照'
                             % (prev_snap.get('schema'), SCHEMA))
        if old_snap_text != snap_text:
            breaking, added = field_diff(prev_snap, snap)
            detail = breaking + added
            raise SystemExit('!! 契约字段形状与 field-types.json 快照不一致：%s\n'
                             '   新增可选字段：重跑 python build/export_graph.py 更新快照即可；\n'
                             '   删字段 / 改类型 / 改可选性：属破坏性变更，须把 SCHEMA +1、'
                             '改 contract/README.md 后再导出。'
                             % ('；'.join(detail[:6]) or '（字节不一致）'))
        for field, label, gone, add in diff_lock(prev, lock):
            if gone:
                raise SystemExit('!! 已冻结的%s消失 %d 个：%s。'
                                 'ID 只增不删——改名请留 alias，或确认消费方已迁移后再删。'
                                 % (label, len(gone), gone[:3]))
            if add:
                raise SystemExit('!! 出现新的%s %d 个（%s…），请跑一次不带 --check 的'
                                 ' export_graph.py 更新锁文件后提交'
                                 % (label, len(add), add[:2]))
        print('契约一致：%s（%d 节点 / %d 术语 / %d 公式，ID 无删除）'
              % (ver, len(lock['nodes']), len(lock['terms']), len(lock['formulas'])))
        return 0

    # 字段形状守卫（审查 A1）：删字段/改类型/改可选性是破坏性变更，schema 未升就拒绝写出；
    # 新增可选字段允许不升版，只更新快照。不能靠「重跑一次导出」把破坏性变更静默洗白。
    if prev_snap:
        breaking, added = field_diff(prev_snap, snap)
        if breaking and prev_snap.get('schema') == SCHEMA:
            raise SystemExit('!! 契约字段形状有破坏性变更，但 schema 仍是 %d（拒绝写出）：\n   - %s\n'
                             '   请把 SCHEMA +1（build/export_graph.py 顶部），同步改 '
                             'contract/README.md 后再导出；新增可选字段无需升版。'
                             % (SCHEMA, '\n   - '.join(breaking[:8])))
        if breaking:
            print('  ! schema %s → %d，已确认以下破坏性变更：%s'
                  % (prev_snap.get('schema'), SCHEMA, '；'.join(breaking[:6])))
        elif added:
            print('  + 新增字段（不升 schema）：%s' % '；'.join(added[:8]))

    # 导出期守卫：删 id 是破坏性动作，必须显式确认，不能靠「跑一次导出」静默完成。
    # （否则 --check 永远在看到新锁之后才跑，gone 恒为空，冻结名存实亡。）
    if prev:
        for field, label, gone, add in diff_lock(prev, lock):
            if not gone:
                continue
            if not allow_drop:
                raise SystemExit(
                    '!! 本次导出会删掉 %d 个已冻结的%s：%s。\n'
                    '   ID 只增不删：改名请留 alias，或先确认消费方已迁移。\n'
                    '   确实要删，加 --allow-drop 显式确认（会写进提交记录，便于审计）。'
                    % (len(gone), label, gone[:5]))
            print('  ! --allow-drop 已删除 %s %d 个：%s' % (label, len(gone), gone[:5]))

    write(GRAPH, text)
    write(LOCK, lock_text)
    write(EXAMPLES, ex_text)
    write(FIELD_TYPES, snap_text)
    print('契约已导出 → contract/atlas-graph.json（%.1f KB）'
          % (len(text.encode('utf-8')) / 1024))
    print('  graph_version %s：%d 节点 / %d 桥 / %d 术语 / %d 公式 / %d 轴 / %d 级'
          % (ver, len(payload['nodes']), len(payload['bridges']),
             len(payload['terms']), len(payload['formulas']),
             len(payload['threads']), len(payload['levels'])))
    print('  例题 → contract/atlas-examples.json（%.1f KB，%d 道，%s %s）'
          % (len(ex_text.encode('utf-8')) / 1024, ex_payload['counts']['total'],
             ex_payload['examples_version'],
             '小学 %d / 初中 %d' % (ex_payload['counts']['p'], ex_payload['counts']['j'])))
    print('  ID 锁 → contract/ids.lock.json（%d 条）'
          % (len(lock['nodes']) + len(lock['terms']) + len(lock['formulas'])))
    print('  字段类型快照 → contract/field-types.json（schema=%d）' % SCHEMA)
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
