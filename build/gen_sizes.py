# -*- coding: utf-8 -*-
"""把 DEVELOPING.md 的体积表和相关叙述按实际文件重算。

    python build/gen_sizes.py           重写 AUTO 块
    python build/gen_sizes.py --check   只比对，不一致退出 1（CI 用）

为什么要有这个脚本
------------------
体积是「会自己变」的衍生事实：加一篇知识点、补一个 patch，数字就漂。
历史上手改过三次，还漏过两次（写 531.0 实际 531.9、写 570.1 实际 574.3），
每次都是靠 check_copy 事后抓出来再回头改文档。
2026-12-14 复盘后改成「标记块 + 生成」：块内手改无效，构建时自动重写。

R13 起再加一段「内嵌块体积」：四份产物里几个大头（3D 内核 b64、3D min 运行时、
速查数据 qr、三站 k12-data、中枢内联脚本）逐个量出来并设上限。超过上限就退出 1，
等于给 R18「三站重复携带资产」立一个触发线——真要超了，就该评估
「在线版外置 / 离线版内联」双产物，而不是默默把单文件撑大。

口径
----
- 三站基线取 src/*.html 字节数，产物取 dist/*.html，增量 = 产物 − 基线
- index.html 由模板与全站数据现拼，没有独立壳基线，基线列留「—」
- 叙事里的条数从 build/data 现算，不再手写
- 内嵌块体积从 dist/*.html 实测（不是拿源数据文件大小估）：
  三站带 id 的 script/style 块按标签量；quickref 在三站嵌在 k12-data 的
  payload.qr 里（按定长序列化复算，等于内嵌字节），在 index 里是 `var QR =` 行
"""
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA = os.path.join(HERE, 'data')
SRC = os.path.join(ROOT, 'src')
DIST = os.path.join(ROOT, 'dist')
DOC = os.path.join(ROOT, 'DEVELOPING.md')

BEGIN = '<!-- AUTO:sizes:begin · 由 build/gen_sizes.py 生成，块内手改无效 -->'
END = '<!-- AUTO:sizes:end -->'

SRC_FILE = {'primary.html': 'primary.html', 'junior.html': 'junior.html',
            'senior.html': 'senior.html'}

# 内嵌块体积上限（KB，R13）：触发即停，评估 R18 双产物方案。
# 取值 = 当前实测 + 约 8~20% 余量，向上取整到 10；只准涨在「先说清楚」的前提下。
LIMITS = {
    'three_b64': 200.0,   # 3D 内核压缩后 base64，三站各一份（实测约 186 KB）
    'three_min': 60.0,    # 3D 内核 min 运行时代码，三站各一份（实测约 50 KB）
    'quickref': 270.0,    # 速查数据 qr，四份产物各一份（实测约 247 KB）
    'k12_data': 460.0,    # 三站 K12 数据块（含本学段快照、图解与 qr；实测约 425 KB）
    'index_js': 780.0,    # 中枢内联脚本（app + K12/CORPUS/AUX/RES/QR + 第三维检索索引；实测约 693 KB）
}

# 整页体积上限（KB，审查 M4）：只限内嵌块挡不住 src 正文 / CSS / 运行时增长，
# 这里给五个产物各设一个整页天花板（≈ 当前实测 + 7%，showcase 为手写页留 25%）。
PAGE_LIMITS = {
    'primary.html': 3500.0,
    'junior.html': 2950.0,
    'senior.html': 4200.0,
    'index.html': 860.0,
    'history.html': 360.0,
    'showcase.html': 32.0,
}

SCRIPT_RE = re.compile(r'<(script|style)\b([^>]*)>(.*?)</\1>', re.S)
VAR_RE = re.compile(r'var (K12|CORPUS|AUX|RES|QR) = (.*?);\n', re.S)


def kb(path):
    return os.path.getsize(path) / 1024.0


def dump(obj):
    """与 build.dump() 同算法：紧凑 JSON + `<` 写成 \\u003c（R11）。"""
    return json.dumps(obj, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')


def chunks():
    """量四份产物里的内嵌块体积（KB）；全部从 dist 实测。

    返回 (c, issues)。应存在的块缺失或解析失败时不再静默记 0（审查 M4）：
    之前 id 改名、正则失配都会让上限检查照样通过；issues 非空由 limit_fails 判红。
    """
    issues = []
    site = {}
    for name in ('primary.html', 'junior.html', 'senior.html'):
        path = os.path.join(DIST, name)
        if not os.path.exists(path):
            issues.append('缺产物 %s' % name)
            site[name] = {}
            continue
        text = io.open(path, encoding='utf-8').read()
        blk = {}
        for m in SCRIPT_RE.finditer(text):
            idm = re.search(r'id="([^"]+)"', m.group(2))
            if idm:
                blk[idm.group(1)] = len(m.group(3).encode('utf-8')) / 1024.0
        dm = re.search(r'<script id="k12-data">window\.K12=(.*);</script>', text, re.S)
        if not dm:
            issues.append('%s 找不到 k12-data 块（id 改名或注入失败）' % name)
        else:
            try:
                payload = json.loads(dm.group(1))
            except ValueError:
                issues.append('%s 的 k12-data 不是合法 JSON' % name)
                payload = None
            if payload is not None:
                qr = payload.get('qr')
                if qr is None:
                    issues.append('%s 的 k12-data 缺 qr（速查数据未注入）' % name)
                else:
                    blk['quickref'] = len(dump(qr).encode('utf-8')) / 1024.0
                if 'models' in payload:
                    for req in ('k12-three-b64', 'k12-3d'):
                        if blk.get(req, 0.0) <= 0:
                            issues.append('%s 带 models 却缺 %s 块' % (name, req))
        site[name] = blk

    itext = ''
    ipath = os.path.join(DIST, 'index.html')
    if not os.path.exists(ipath):
        issues.append('缺产物 index.html')
    else:
        itext = io.open(ipath, encoding='utf-8').read()
    scripts = []
    for m in SCRIPT_RE.finditer(itext):
        if m.group(1) == 'script':
            scripts.append(len(m.group(3).encode('utf-8')) / 1024.0)
    vars_ = {}
    for m in VAR_RE.finditer(itext):
        vars_[m.group(1)] = len(m.group(2).encode('utf-8')) / 1024.0
    if itext and not scripts:
        issues.append('index.html 找不到任何内联 <script> 块')
    if itext and 'QR' not in vars_:
        issues.append('index.html 找不到 var QR 行（速查数据未注入）')

    c = {
        'three_b64': max(site[n].get('k12-three-b64', 0.0) for n in site),
        'three_min': max(site[n].get('k12-3d', 0.0) for n in site),
        'quickref': max([site[n].get('quickref', 0.0) for n in site]
                        + [vars_.get('QR', 0.0)]),
        'k12_data': max(site[n].get('k12-data', 0.0) for n in site),
        'k12_data_file': max(site, key=lambda n: site[n].get('k12-data', 0.0)),
        'index_js': max(scripts) if scripts else 0.0,
        'index_vars': vars_,
    }
    return c, issues


def limit_fails(c=None):
    """逐个比对内嵌块与整页上限；返回超限/解析失败说明列表（空 = 全在内）。"""
    issues = []
    if c is None:
        c, issues = chunks()
    fails = list(issues)
    for key in ('three_b64', 'three_min', 'quickref', 'k12_data', 'index_js'):
        if c[key] > LIMITS[key]:
            fails.append('%s 实测 %.1f KB 超过上限 %.0f KB'
                         % (key, c[key], LIMITS[key]))
    for name, lim in PAGE_LIMITS.items():
        path = os.path.join(DIST, name)
        if not os.path.exists(path):
            fails.append('缺产物 %s' % name)
            continue
        size = kb(path)
        if size > lim:
            fails.append('整页 %s 实测 %.1f KB 超过上限 %.0f KB' % (name, size, lim))
    return fails


def facts():
    k12 = json.load(io.open(os.path.join(DATA, 'k12.json'), encoding='utf-8'))
    qr = json.load(io.open(os.path.join(DATA, 'quickref.json'), encoding='utf-8'))
    return {
        'n': len(k12['items']),
        'bridge': len(k12['bridges']),
        'axis': len(k12['threads']),
        'formula': len(qr['formulas']),
        'term': len(qr['terms']),
        'qr_kb': kb(os.path.join(DATA, 'quickref.json')),
    }


def render():
    f = facts()
    rows = ['| 文件 | 纯净基线 | 产物 | 增量 |', '|---|---|---|---|']
    for name in ('primary.html', 'junior.html', 'senior.html'):
        base = kb(os.path.join(SRC, SRC_FILE[name]))
        out = kb(os.path.join(DIST, name))
        rows.append('| %s | %.1f KB | %.1f KB | +%.1f KB |'
                    % (name, base, out, out - base))
    idx = kb(os.path.join(DIST, 'index.html'))
    rows.append('| index.html | — | %.1f KB | — |' % idx)
    hist = kb(os.path.join(DIST, 'history.html'))
    rows.append('| history.html | — | %.1f KB | — |' % hist)
    body = '\n'.join(rows)
    note = (
        '\n\n增量全部是内嵌数据（%d 篇快照 + %d 桥 + %d 轴 + 本学段外部图解'
        ' + 速查抽屉的 %d 行公式 / %d 条术语）与运行时，无外部请求：'
        '单文件拷到手机，抽屉内容仍然完整可读。速查数据 `quickref.json` %.1f KB，'
        '四份产物各内嵌一份。\n\n'
        '中枢 `index.html` 与 `history.html` 由模板与数据现拼，没有独立的壳基线，故基线列留空。'
        % (f['n'], f['bridge'], f['axis'], f['formula'], f['term'], f['qr_kb'])
    )

    c, issues = chunks()
    if issues:
        raise SystemExit('!! 内嵌块缺失或解析失败，先跑 python build/build.py 重建：\n  - '
                         + '\n  - '.join(issues))
    v = c['index_vars']
    chunk_rows = [
        '内嵌块体积（R13 上限；超限即停，重新评估 R18「在线版外置 / 离线版内联」）：',
        '',
        '| 内嵌块 | 出现位置 | 实测 | 上限 |',
        '|---|---|---|---|',
        '| 3D 内核 base64（`k12-three-b64`） | 三站各 1 份 | %.1f KB | %.0f KB |'
        % (c['three_b64'], LIMITS['three_b64']),
        '| 3D 内核运行时代码（`k12-3d`） | 三站各 1 份 | %.1f KB | %.0f KB |'
        % (c['three_min'], LIMITS['three_min']),
        '| 速查数据（`qr` / `QR`） | 四份各 1 份 | %.1f KB | %.0f KB |'
        % (c['quickref'], LIMITS['quickref']),
        '| 三站 K12 数据块（`k12-data`） | 三站，最大 %s | %.1f KB | %.0f KB |'
        % (c['k12_data_file'], c['k12_data'], LIMITS['k12_data']),
        '| 中枢内联脚本（`index.html`） | 中枢 1 份 | %.1f KB | %.0f KB |'
        % (c['index_js'], LIMITS['index_js']),
    ]
    chunk_note = (
        '\n\n中枢内联脚本含 K12 %.1f / CORPUS %.1f / AUX %.1f / RES %.1f / QR %.1f KB 与 app 逻辑；'
        '三站 `k12-data` 含本学段 K12 快照、图解与 %.1f KB 的 `qr`（同一份速查数据四端各嵌一次）。'
        % (v.get('K12', 0.0), v.get('CORPUS', 0.0), v.get('AUX', 0.0),
           v.get('RES', 0.0), v.get('QR', 0.0), c['quickref'])
    )
    page_rows = [
        '',
        '',
        '整页体积上限（审查 M4；含 src 正文、CSS、运行时与全部内嵌块）：',
        '',
        '| 页面 | 实测 | 上限 |',
        '|---|---|---|',
    ]
    for name, lim in PAGE_LIMITS.items():
        page_rows.append('| %s | %.1f KB | %.0f KB |'
                         % (name, kb(os.path.join(DIST, name)), lim))
    return (body + note + '\n\n' + '\n'.join(chunk_rows) + chunk_note
            + '\n'.join(page_rows))


def replace_block(text, body):
    i = text.find(BEGIN)
    j = text.find(END)
    if i < 0 or j < 0 or j < i:
        raise SystemExit('DEVELOPING.md 找不到体积标记块，先补上：\n%s\n…\n%s'
                         % (BEGIN, END))
    return text[:i + len(BEGIN)] + '\n' + body + '\n' + text[j:]


def current(doc_text):
    i = doc_text.find(BEGIN)
    j = doc_text.find(END)
    if i < 0 or j < 0:
        return None
    return doc_text[i + len(BEGIN):j].strip('\n')


def check():
    # 先看上限：超限比「块内文字没跟上」更严重，单独报出来（R13）
    bad = limit_fails()
    if bad:
        print('!! 内嵌块/整页体积超上限或解析失败（R13/M4；内嵌块超限先评估 R18 在线版外置 / 离线版内联）：')
        for b in bad:
            print('   -', b)
        return 1
    doc = io.open(DOC, encoding='utf-8').read()
    have = current(doc)
    want = render()
    if have is None:
        print('!! DEVELOPING.md 缺体积标记块')
        return 1
    if have.strip() != want.strip():
        print('!! 体积块与实际文件不一致，跑 python build/gen_sizes.py 重写')
        for a, b in zip(have.splitlines(), want.splitlines()):
            if a != b:
                print('   现在：%s' % a)
                print('   应为：%s' % b)
        return 1
    print('体积块与实际文件一致，内嵌块均未超上限')
    return 0


def write():
    doc = io.open(DOC, encoding='utf-8').read()
    new = replace_block(doc, render())
    if new == doc:
        print('体积块未变')
        return 0
    io.open(DOC, 'w', encoding='utf-8', newline='\n').write(new)
    print('体积块已重写')
    return 0


if __name__ == '__main__':
    sys.exit(check() if '--check' in sys.argv else write())
