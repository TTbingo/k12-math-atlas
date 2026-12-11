# -*- coding: utf-8 -*-
"""把 v4 成品包还原成"纯净基线"：剥掉它自带的融合层，只留知识内容。

v4 相对 v3 的三类改动：
  1. 真内容 —— 初中新增 12 个零依赖交互实验台（842 行）、小学人教版册次与单元归并（POINTS 的 vs/tb/tbn）
  2. 自带融合层 —— <style id="k12-fusion-css"> + <script id="k12-fusion-js">（导航条/抽屉/跨学段卡片）
  3. 外部资源 —— const MIF_LINKS（小学 68 / 初中 77）

本项目只吸收 1、3 的数据部分，融合层一律丢弃（由 patch/ 下的统一运行时接管）。
剥离后写入 src/，旧基线备份到 .tmp/src_prev/。
"""
import io, os, re, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, 'src')
V4 = os.environ.get('K12_V4', os.path.join(ROOT, '.tmp', 'v4', 'k12-math-atlas'))
BAK = os.path.join(ROOT, '.tmp', 'src_prev')

FILES = ('primary.html', 'junior.html', 'senior.html')
CSS_MARK = '<style id="k12-fusion-css">'
JS_MARK = '<script id="k12-fusion-js">'


def strip_block(html, mark, close):
    if mark not in html:
        return html, 0
    i = html.find(mark)
    j = html.find(close, i)
    if j < 0:
        raise SystemExit('找不到 %s 的结束标记' % mark)
    end = j + len(close)
    # 连带吃掉前后的空行与缩进，避免留下连续空行
    start = i
    while start > 0 and html[start - 1] in ' \t':
        start -= 1
    if start > 0 and html[start - 1] == '\n':
        start -= 1
    while end < len(html) and html[end] in ' \t':
        end += 1
    if end < len(html) and html[end] == '\n':
        end += 1
    return html[:start] + html[end:], len(html) - (len(html[:start]) + len(html[end:]))


def strip_const(html, name):
    """删掉顶层 `const NAME = {...};`（单行，JSON 字面量）"""
    m = re.search(r'\n[ \t]*const %s = ' % re.escape(name), html)
    if not m:
        return html, 0
    i = m.start()
    j = html.index('{', m.end())
    depth, p, instr, esc = 0, j, False, False
    while p < len(html):
        c = html[p]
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
    end = html.find(';', p) + 1
    # 吃掉行尾换行
    if end < len(html) and html[end] == '\n':
        end += 1
    return html[:i] + html[end:], len(html) - (len(html[:i]) + len(html[end:]))


def main():
    if not os.path.isdir(V4):
        raise SystemExit('找不到 v4 包：%s' % V4)
    if not os.path.isdir(BAK):
        shutil.copytree(SRC, BAK)
        print('旧基线已备份 →', BAK)

    for f in FILES:
        html = io.open(os.path.join(V4, f), encoding='utf-8').read()
        n0 = len(html)
        html, c1 = strip_block(html, CSS_MARK, '</style>')
        html, c2 = strip_block(html, JS_MARK, '</script>')
        html, c3 = strip_const(html, 'MIF_LINKS')
        left = [w for w in ('k12-fusion', 'MIF_LINKS', 'k12-ribbon', 'k12-drawer',
                            'k12-lv-bar', 'k12-ext-row', 'k12-res-card')
                if w in html]
        if left:
            raise SystemExit('%s 仍残留融合层标记：%s' % (f, left))
        out = os.path.join(SRC, f)
        io.open(out, 'w', encoding='utf-8', newline='\n').write(html)
        print('%-14s %7.1f → %7.1f KB  (css -%.1f / js -%.1f / mif -%.1f KB)'
              % (f, n0 / 1024, len(html) / 1024, c1 / 1024, c2 / 1024, c3 / 1024))
    print('完成')


if __name__ == '__main__':
    main()
