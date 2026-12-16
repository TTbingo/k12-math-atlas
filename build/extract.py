# -*- coding: utf-8 -*-
"""从成品包抽取纯数据 → build/data/*.json（一次性脚本，改包后才重跑）。

成品包里没有构建脚本，同一份数据结构被复制在 4 个文件里、又被各站自带
融合层引用。本项目把它抽成唯一真相源，由 build.py 统一注入，避免几处手改不同步。

    python build/extract.py                 # 默认读 .tmp/v4/k12-math-atlas
    K12_PKG=路径 python build/extract.py     # 指定别的成品包

产物：
    k12.json        {levels, threads, items, bridges}
    corpus.json     中枢检索语料（215 条）
    senior_aux.json 高中导读/附录 12 条（不计入 215 分母）
    mif.json        Math is Fun 外部图解链接 {p:{id:{u,t}}, j:{...}}
"""
import io, os, json, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PKG = os.environ.get('K12_PKG', os.path.join(ROOT, '.tmp', 'v4', 'k12-math-atlas'))
DATA = os.path.join(HERE, 'data')


def slice_obj(src, marker):
    """截取 `marker = { ... }` 的对象字面量原文（按括号深度匹配，跳过字符串）"""
    i = src.index(marker)
    j = src.index('{', i)
    depth, p, instr, esc = 0, j, False, False
    while p < len(src):
        c = src[p]
        if instr:
            if esc:
                esc = False
            elif c == '\\':
                esc = True
            elif c == '"':
                instr = False
        else:
            if c == '"':
                instr = True
            elif c == '{':
                depth += 1
            elif c == '}':
                depth -= 1
                if depth == 0:
                    break
        p += 1
    return src[j:p + 1]


def slice_arr(src, marker):
    i = src.index(marker)
    j = src.index('[', i)
    depth, p, instr, esc = 0, j, False, False
    while p < len(src):
        c = src[p]
        if instr:
            if esc:
                esc = False
            elif c == '\\':
                esc = True
            elif c == '"':
                instr = False
        else:
            if c == '"':
                instr = True
            elif c == '[':
                depth += 1
            elif c == ']':
                depth -= 1
                if depth == 0:
                    break
        p += 1
    return src[j:p + 1]


def main():
    src = io.open(os.path.join(PKG, 'primary.html'), encoding='utf-8').read()
    k12 = json.loads(slice_obj(src, 'const K12 ='))

    hub = io.open(os.path.join(PKG, 'index.html'), encoding='utf-8').read()
    corpus = json.loads(slice_obj(hub, 'const HUB_CORPUS ='))
    aux = json.loads(slice_arr(hub, 'const SENIOR_AUX ='))

    # 附录 / 导读页的 search 字段只存在于高中 META 里，补上后中枢才能搜到
    senior = io.open(os.path.join(PKG, 'senior.html'), encoding='utf-8').read()
    meta = json.loads(slice_obj(senior, 'const META ='))
    by_id = {c['id']: c for c in meta['chapters']}
    for a in aux:
        c = by_id.get(a['id']) or {}
        a['v'] = c.get('short') or ''
        a['q'] = (c.get('search') or '')[:700]

    # 外部图解链接：小学只挂在 primary，初中只挂在 junior，键为不带学段前缀的 id
    mif = {}
    for st, f in (('p', 'primary.html'), ('j', 'junior.html')):
        h = io.open(os.path.join(PKG, f), encoding='utf-8').read()
        mif[st] = json.loads(slice_obj(h, 'const MIF_LINKS ='))

    os.makedirs(DATA, exist_ok=True)

    # 骨架校验：任何一项对不上就停，不产出半成品数据
    errs = []
    if set(k12) != {'levels', 'threads', 'items', 'bridges'}:
        errs.append('K12 顶层键异常：%s' % list(k12))
    if len(k12['levels']) != 6:
        errs.append('levels 不是 6 级')
    if len(k12['items']) != 215:
        errs.append('items 不是 215 条：%d' % len(k12['items']))
    for it in k12['items']:
        if not {'k', 'id', 'st', 'lv', 't', 'v', 'th', 's', 'e'} <= set(it):
            errs.append('item 缺字段：%s' % it.get('k'))
            break
        if it['st'] not in ('p', 'j', 's'):
            errs.append('学段异常：%s' % it['k'])
            break
        if not 0 <= it['lv'] <= 5:
            errs.append('lv 越界：%s' % it['k'])
            break
    keys = [it['k'] for it in k12['items']]
    if len(set(keys)) != len(keys):
        errs.append('items 有重复键')
    keyset = set(keys)
    for br in k12['bridges']:
        a, b = br[0], br[1]
        if a not in keyset or b not in keyset:
            errs.append('桥端点不存在：%s → %s' % (a, b))
            break
    missing_corpus = [it['k'] for it in k12['items'] if it['k'] not in corpus]
    if missing_corpus:
        errs.append('corpus 缺条目：%s' % missing_corpus[:3])

    # 外部链接：键必须是本学段真实存在的篇目，且 url 必须是 http(s)
    for st, m in mif.items():
        own = {it['id'] for it in k12['items'] if it['st'] == st}
        bad = [x for x in m if x not in own]
        if bad:
            errs.append('mif[%s] 有%d 个键不在本学段：%s' % (st, len(bad), bad[:3]))
        for x, v in m.items():
            if not str(v.get('u', '')).startswith('https://'):
                errs.append('mif[%s] %s 链接异常' % (st, x))
                break
    if len(mif.get('p', {})) != 68 or len(mif.get('j', {})) != 77:
        errs.append('mif 条数异常：小学 %d / 初中 %d' % (
            len(mif.get('p', {})), len(mif.get('j', {}))))

    if errs:
        print('!! 抽取校验失败：')
        for e in errs:
            print('   -', e)
        return 1

    def save(name, obj):
        io.open(os.path.join(DATA, name), 'w', encoding='utf-8').write(
            json.dumps(obj, ensure_ascii=False, separators=(',', ':')))

    save('k12.json', k12)
    save('corpus.json', corpus)
    save('senior_aux.json', aux)
    save('mif.json', mif)

    print('抽取完成')
    print('  items     : %d（小学 %d / 初中 %d / 高中 %d）' % (
        len(k12['items']),
        sum(1 for x in k12['items'] if x['st'] == 'p'),
        sum(1 for x in k12['items'] if x['st'] == 'j'),
        sum(1 for x in k12['items'] if x['st'] == 's')))
    print('  threads   : %d 条轴' % len(k12['threads']))
    print('  bridges   : %d 条' % len(k12['bridges']))
    print('  corpus    : %d 条 / %.1f KB' % (
        len(corpus), len(json.dumps(corpus, ensure_ascii=False).encode()) / 1024))
    print('  senior_aux: %d 条（不计入分母）' % len(aux))
    print('  mif       : 小学 %d / 初中 %d 条外部图解' % (
        len(mif['p']), len(mif['j'])))
    return 0


if __name__ == '__main__':
    sys.exit(main())
