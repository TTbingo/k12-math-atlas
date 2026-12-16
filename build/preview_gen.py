# -*- coding: utf-8 -*-
"""组件预览页：把坐标卡与抽屉按真实数据静态渲染成三档宽度，供验收用。

不是产物的一部分，只写到 .tmp/_preview.html（与 dist 隔离，不会被发布出去）。
"""
import io, os, json, html

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DIST = os.path.join(ROOT, 'dist')
TMP = os.path.join(ROOT, '.tmp')

LEVELS = None
ITEMS = {}
THREADS = {}
UP, DN = {}, {}


def load():
    global LEVELS
    k12 = json.loads(io.open(os.path.join(HERE, 'data', 'k12.json'), encoding='utf-8').read())
    LEVELS = k12['levels']
    for t in k12['threads']:
        THREADS[t['id']] = t
    for it in k12['items']:
        ITEMS[it['k']] = it
    for br in k12['bridges']:
        a, b, r = br[0], br[1], br[2]
        rel = br[3] if len(br) > 3 else 'prereq'
        DN.setdefault(a, []).append({'k': b, 'r': r, 'rel': rel})
        UP.setdefault(b, []).append({'k': a, 'r': r, 'rel': rel})
    for m in (UP, DN):
        for k in m:
            m[k].sort(key=lambda x: ITEMS[x['k']]['lv'])


def e(s):
    return html.escape(str(s or ''), quote=True)


SM = {'p': '小学', 'j': '初中', 's': '高中'}


def peak_target(it, dns):
    best = None
    for x in ITEMS.values():
        if x['th'] != it['th'] or x['lv'] <= it['lv']:
            continue
        if not best or x['lv'] > best['lv']:
            best = x
    if not best:
        return None
    if any(d['k'] == best['k'] for d in dns):
        return None
    return best


def card(key):
    it = ITEMS[key]
    th = THREADS.get(it['th'])
    all_ups = UP.get(key, [])
    ups = [x for x in all_ups if x.get('rel', 'prereq') == 'prereq']
    dns = DN.get(key, [])
    cells = ''.join(
        '<div class="k12-band-cell%s"><em>%s</em><span>%s</span></div>'
        % (' is-now' if i == it['lv'] else (' is-past' if i < it['lv'] else ''),
           ('当前 · L%d' % (i + 1)) if i == it['lv'] else ('L%d' % (i + 1)),
           e(n))
        for i, n in enumerate(LEVELS))

    def chip(x):
        t = ITEMS[x['k']]
        return ('<button class="k12-chip" type="button">'
                '<span class="k12-chip-tag%s">%s</span>'
                '<span class="k12-chip-body"><strong>%s</strong><small>%s ｜ %s</small></span>'
                '<span class="k12-chip-go">›</span></button>'
                % (' t-j' if t['st'] == 'j' else '', SM[t['st']], e(t['t']), e(t['v']), e(x['r'])))

    body = ''
    if ups:
        body += ('<div class="k12-cross-sec"><h4 class="k12-cross-h">向下溯源 · 它从哪里长出来</h4>'
                 + ''.join(chip(x) for x in ups) + '</div>')
    if dns:
        body += ('<div class="k12-cross-sec"><h4 class="k12-cross-h">向上延伸 · 它往哪里去</h4>'
                 + ''.join(chip(x) for x in dns) + '</div>')
    if not ups and not dns and not all_ups:
        body += ('<p class="k12-empty">本篇是%s阶段「%s」第 %d 级的独立专题，没有直接的跨学段对应章节。</p>'
                 % (SM[it['st']], e(th['name'] if th else ''), it['lv'] + 1))
    pk = peak_target(it, dns)
    if pk:
        body += ('<button class="k12-peak" type="button"><em>本轴最高落点</em>'
                 '<span>%s · L%d · %s</span><span>›</span></button>'
                 % (SM[pk['st']], pk['lv'] + 1, e(pk['t'])))

    return ('<section class="k12-band"><div class="k12-band-head">'
            '<h3 class="k12-band-title">12 年纵贯坐标 · 第 <b>%d</b> / 6 级</h3>'
            '<span class="k12-axis"><i></i>%s</span></div>'
            '<div class="k12-band-grid">%s</div>'
            '<div class="k12-cross">%s</div></section>'
            % (it['lv'] + 1, e(th['name'] if th else ''), cells, body))


def drawer(key):
    it = ITEMS[key]
    th = THREADS.get(it['th'])
    dns = DN.get(key) or [{'r': ''}]
    return ('<div class="k12-drawer" style="position:static;width:100%%;height:420px;'
            'transform:none;visibility:visible;box-shadow:none;border:1px solid var(--k12-line);'
            'border-radius:12px;overflow:hidden">'
            '<div class="k12-dr-head"><strong>跨学段快照</strong>'
            '<button class="k12-dr-x" type="button">×</button></div>'
            '<div class="k12-dr-body" style="overflow:hidden">'
            '<div class="k12-dr-tags">'
            '<span class="k12-dr-tag is-stage">%s · %s</span>'
            '<span class="k12-dr-tag">L%d · %s</span>'
            '<span class="k12-dr-tag is-axis">%s</span></div>'
            '<h3 class="k12-dr-title">%s</h3>'
            '<div class="k12-dr-box is-rel"><strong>向上延伸（后续发展）</strong>%s</div>'
            '<div class="k12-dr-box"><strong>核心本质</strong>%s</div>'
            '</div>'
            '<div class="k12-dr-foot"><button class="k12-dr-go" type="button">'
            '打开「初中站」完整精讲 →</button>'
            '<p class="k12-dr-note">三份文件放在同一目录即可直达；到站后底部会留一个返回按钮。</p>'
            '</div></div>'
            % (SM[it['st']], e(it['v']), it['lv'] + 1, e(LEVELS[it['lv']]),
               e(th['name'] if th else ''), e(it['t']), e(dns[0]['r']), e(it['e'] or it['s'])))


def page(body, width, theme):
    css = io.open(os.path.join(ROOT, 'patch', 'k12_ui.css'), encoding='utf-8').read()
    return ('<!DOCTYPE html><html lang="zh-CN" data-theme="%s"><head><meta charset="utf-8">'
            '<style>body{margin:0;padding:14px;background:var(--k12-bg);'
            'font-family:var(--k12-font);color:var(--k12-ink)}'
            '.doc{font-size:13px;line-height:1.7;color:var(--k12-sub);margin-top:18px}</style>'
            '<style>%s</style></head><body><div style="max-width:%dpx">%s'
            '<p class="doc">坐标卡插在详情正文最上方，以下是正文示意。</p>'
            '</div></body></html>' % (theme, css, width, body))


def main():
    load()
    wanted = ['p:m1-01-11-positive-negative',
              'p:m4-03-01-addition-multiplication-principle',
              'j:m2-04-03-circumference-and-area']
    samples = [(k, ITEMS[k]['t']) for k in wanted if k in ITEMS]
    if len(samples) < 2:
        keys = [x['k'] for x in ITEMS.values() if x['st'] == 'p'][:3]
        samples = [(k, ITEMS[k]['t']) for k in keys]

    blocks = []
    for key, name in samples:
        for label, w, theme in (('375 · 手机 · 亮', 375, 'light'),
                                ('375 · 手机 · 暗', 375, 'dark'),
                                ('768 · 平板', 768, 'light'),
                                ('1180 · 桌面', 1180, 'light')):
            # 视口放不下宽档时按比例缩放显示，保证能看整体布局
            scale = 1.0 if w <= 480 else (430.0 / w)
            h = int(720 * scale)
            frames = ('<div style="width:%dpx;height:%dpx;overflow:hidden">'
                      '<iframe style="width:%dpx;height:720px;border:1px solid #E7E2D9;'
                      'border-radius:10px;background:#FAF8F5;transform:scale(%.3f);'
                      'transform-origin:top left" srcdoc="%s"></iframe></div>'
                      % (int(w * scale), h, w, scale,
                         html.escape(page(card(key), w, theme), quote=True)))
            blocks.append('<figure><figcaption>%s ｜ %s%s</figcaption>%s</figure>'
                          % (html.escape(name), label,
                             '' if scale == 1 else '（缩放 %.0f%%）' % (scale * 100), frames))

    dkey = samples[0][0]
    blocks.append('<figure><figcaption>快照抽屉 ｜ 430px</figcaption>'
                  '<iframe style="width:430px;height:440px;border:1px solid #E7E2D9;border-radius:10px;'
                  'background:#FAF8F5" srcdoc="%s"></iframe></figure>'
                  % html.escape(page(drawer(dkey), 430, 'light'), quote=True))

    out = ('<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">'
           '<title>K-12 组件预览</title><style>'
           'body{margin:0;padding:24px;background:#fff;font:14px/1.6 -apple-system,"Microsoft YaHei",sans-serif;color:#1C1917}'
           'h1{font-size:17px;margin:0 0 6px}p.lead{margin:0 0 22px;color:#57534E;font-size:13px}'
           'figure{margin:0 0 26px}figcaption{font:700 12px/1.4 inherit;color:#57534E;margin-bottom:7px}'
           'iframe{display:block}</style></head><body>'
           '<h1>K-12 整合包 · 组件实测</h1>'
           '<p class="lead">坐标卡与抽屉按真实数据渲染，三档宽度 + 暗色。断点按 iframe 自身宽度生效。</p>'
           + ''.join(blocks) + '</body></html>')

    if not os.path.isdir(TMP):
        os.makedirs(TMP)
    path = os.path.join(TMP, '_preview.html')
    io.open(path, 'w', encoding='utf-8').write(out)
    print('preview -> %s  (%.1f KB)' % (path, len(out.encode()) / 1024))


if __name__ == '__main__':
    main()
