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

口径
----
- 三站基线取 src/*.html 字节数，产物取 dist/*.html，增量 = 产物 − 基线
- index.html 由模板与全站数据现拼，没有独立壳基线，基线列留「—」
- 叙述里的条数从 build/data 现算，不再手写
"""
import io
import json
import os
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


def kb(path):
    return os.path.getsize(path) / 1024.0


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
    body = '\n'.join(rows)
    note = (
        '\n\n增量全部是内嵌数据（%d 篇快照 + %d 桥 + %d 轴 + 本学段外部图解'
        ' + 速查抽屉的 %d 行公式 / %d 条术语）与运行时，无外部请求：'
        '单文件拷到手机，抽屉内容仍然完整可读。速查数据 `quickref.json` %.1f KB，'
        '四份产物各内嵌一份。\n\n'
        '中枢 `index.html` 由模板与全站数据现拼，没有独立的壳基线，故基线列留空。'
        % (f['n'], f['bridge'], f['axis'], f['formula'], f['term'], f['qr_kb'])
    )
    return body + note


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
    print('体积块与实际文件一致')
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
