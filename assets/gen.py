# -*- coding: utf-8 -*-
"""生成 README 用的信息图（手写 SVG/HTML -> Chrome headless 截图 2x PNG）。

用法：python assets/gen.py
产物：assets/hero.png / structure.png / capabilities.png / numbers.png
"""
import hashlib
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

BASE = """
*{margin:0;padding:0;box-sizing:border-box}
html,body{width:__W__px;height:__H__px;overflow:hidden}
body{background:#FAF8F5;color:#1C1917;position:relative;
  font-family:"Microsoft YaHei","PingFang SC",-apple-system,BlinkMacSystemFont,sans-serif;
  -webkit-font-smoothing:antialiased}
body::before{content:"";position:absolute;inset:0;pointer-events:none;
  background-image:radial-gradient(#E7E2D9 1px,transparent 1px);
  background-size:22px 22px;opacity:.55}
body::after{content:"";position:absolute;inset:0;pointer-events:none;
  background:radial-gradient(900px 460px at 12% 0%,#FFF6EE 0%,rgba(255,246,238,0) 70%)}
.wrap{position:relative;z-index:2;width:100%;height:100%}
"""


def page(w, h, css, body):
    return ("<!doctype html><html lang=\"zh-CN\"><head><meta charset=\"utf-8\">"
            "<style>" + BASE.replace("__W__", str(w)).replace("__H__", str(h)) + css +
            "</style></head><body><div class=\"wrap\">" + body + "</div></body></html>")


# ---------------------------------------------------------------- 1. hero
HERO_CSS = """
.hero{display:flex;align-items:center;height:100%;padding-left:76px}
.left{width:740px;flex:0 0 740px}
.eyebrow{display:inline-flex;align-items:center;gap:9px;font-size:15px;font-weight:700;
  letter-spacing:.12em;color:#8A8178;margin-bottom:26px}
.eyebrow i{width:8px;height:8px;border-radius:50%;background:#C2410C;display:block}
h1{font-size:72px;line-height:1.14;font-weight:800;letter-spacing:-1px}
h1 em{font-style:normal;color:#C2410C}
.sub{margin-top:26px;font-size:21px;line-height:1.78;color:#57534E}
.pills{display:flex;gap:10px;margin-top:34px;flex-wrap:wrap}
.pill{display:flex;align-items:baseline;gap:7px;background:#fff;border:1px solid #E7E2D9;
  border-radius:999px;padding:9px 18px;font-size:14px;color:#57534E;
  box-shadow:0 1px 2px rgba(28,25,23,.04)}
.pill b{font-size:19px;font-weight:800;color:#1C1917}
.pill.t b{color:#0F766E}.pill.a b{color:#C2410C}
.right{flex:1;display:flex;align-items:center;justify-content:center}
"""

STAGES = [
    # name, count, unit, sub, color, x, y, w, h
    ("小学", 95, "篇", "L1–L2 · 30 套教具", "#0F766E", 10, 300),
    ("初中", 83, "篇", "L3–L4 · 30 套实验台", "#C2410C", 248, 208),
    ("高中", 38, "章", "L5–L6 · 30 套实验台", "#1C1917", 486, 116),
]
CW, CH = 196, 114


def stage_svg():
    out = []
    for name, n, unit, sub, color, x, y in STAGES:
        out.append(
            '<g filter="url(#sh)"><rect x="%d" y="%d" width="%d" height="%d" rx="18" fill="#fff" '
            'stroke="#E7E2D9"/></g>' % (x, y, CW, CH))
        out.append('<rect x="%d" y="%d" width="5" height="%d" rx="2.5" fill="%s"/>'
                   % (x, y, CH, color))
        out.append('<text x="%d" y="%d" font-size="14.5" fill="%s" font-weight="700" '
                   'letter-spacing="1">%s</text>' % (x + 26, y + 38, color, name))
        out.append('<text x="%d" y="%d" font-size="42" font-weight="800" fill="#1C1917">%s</text>'
                   % (x + 26, y + 84, n))
        out.append('<text x="%d" y="%d" font-size="14" fill="#8A8178">%s</text>'
                   % (x + 26 + (60 if n > 9 else 32), y + 84, unit))
        out.append('<text x="%d" y="%d" font-size="12" fill="#8A8178">%s</text>'
                   % (x + 26, y + 103, sub))
    return "".join(out)


def ruler_svg():
    x0, seg = 10, 111
    colors = ["#0F766E"] * 2 + ["#C2410C"] * 2 + ["#1C1917"] * 2
    labels = ["小学 1–3", "小学 4–6", "初中 7", "初中 8–9", "高中必修", "高中选必"]
    out = []
    for i in range(6):
        x = x0 + i * seg
        out.append('<rect x="%d" y="452" width="%d" height="10" rx="5" fill="%s" opacity=".26"/>'
                   % (x, seg - 3, colors[i]))
        out.append('<text x="%.1f" y="440" text-anchor="middle" font-size="11" fill="#B5AEA5">L%d</text>'
                   % (x + seg / 2, i + 1))
        out.append('<text x="%.1f" y="486" text-anchor="middle" font-size="11.5" fill="#8A8178">%s</text>'
                   % (x + seg / 2, labels[i]))
    return "".join(out)


HERO_SVG = """
<svg width="700" height="520" viewBox="0 0 720 520" fill="none">
  <defs>
    <filter id="sh" x="-20%" y="-20%" width="140%" height="150%">
      <feDropShadow dx="0" dy="6" stdDeviation="10" flood-color="#1C1917" flood-opacity=".08"/>
    </filter>
    <marker id="ar" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto">
      <path d="M0 0 L10 5 L0 10 z" fill="#C2410C"/>
    </marker>
  </defs>

  <text x="10" y="40" font-size="13" font-weight="700" fill="#57534E" letter-spacing="1.5">7 条主线 · 6 级坐标</text>
  <text x="10" y="64" font-size="12" fill="#8A8178">数的扩充 / 代数与方程 / 函数与变化 / 平面与解析几何</text>
  <text x="10" y="83" font-size="12" fill="#8A8178">空间立体几何 / 统计与概率 / 逻辑、计数与建模</text>

  __STAGES__

  <!-- 桥不是单线：三股交织 + 一条小学直连高中的长弧，让「连成一张网」落在图形上 -->
  <g fill="none">
    <path d="M206 350 C 230 344, 224 278, 248 262" stroke="#0F766E" stroke-width="1.2" opacity=".45"/>
    <path d="M206 356 C 228 356, 226 266, 248 266" stroke="#C2410C" stroke-width="1.9" marker-end="url(#ar)"/>
    <path d="M206 362 C 226 364, 230 274, 248 272" stroke="#C2410C" stroke-width="1.2" opacity=".38"/>
    <path d="M444 258 C 466 252, 462 188, 486 170" stroke="#0F766E" stroke-width="1.2" opacity=".45"/>
    <path d="M444 264 C 466 264, 464 174, 486 174" stroke="#C2410C" stroke-width="1.9" marker-end="url(#ar)"/>
    <path d="M444 270 C 464 272, 468 182, 486 180" stroke="#C2410C" stroke-width="1.2" opacity=".38"/>
    <path d="M206 392 C 300 448, 396 342, 486 236" stroke="#0F766E" stroke-width="1.35" opacity=".34"/>
  </g>
  <rect x="196" y="286" width="48" height="23" rx="11.5" fill="#FDF0E8"/>
  <text x="220" y="302" text-anchor="middle" font-size="12" fill="#C2410C" font-weight="700">92 桥</text>
  <rect x="434" y="194" width="48" height="23" rx="11.5" fill="#FDF0E8"/>
  <text x="458" y="210" text-anchor="middle" font-size="12" fill="#C2410C" font-weight="700">94 桥</text>

  __RULER__
  <text x="10" y="510" font-size="11.5" fill="#0F766E">另有 10 条小学直连高中的长桥，全站共 196 条</text>
</svg>
""".replace("__STAGES__", stage_svg()).replace("__RULER__", ruler_svg())

HERO_BODY = """
<div class="hero">
  <div class="left">
    <div class="eyebrow"><i></i>K-12 数学图谱 · 整合包</div>
    <h1>十二年数学<br><em>连成一张网</em></h1>
    <p class="sub">小学 95 篇 · 初中 83 篇 · 高中 38 章<br>
      打开任何一篇，都能看见它的来路与去路。</p>
    <div class="pills">
      <span class="pill a"><b>216</b> 个知识点</span>
      <span class="pill"><b>196</b> 条跨学段桥</span>
      <span class="pill t"><b>90</b> 套互动实验台</span>
      <span class="pill"><b>1583</b> 道分级例题</span>
    </div>
  </div>
  <div class="right">""" + HERO_SVG + """</div>
</div>
"""


# ------------------------------------------------------- 2. structure
ST_CSS = """
.pad{padding:54px 72px 0}
.head{display:flex;align-items:flex-end;justify-content:space-between;margin-bottom:32px}
.head h2{font-size:40px;font-weight:800;letter-spacing:-.5px}
.head h2 span{color:#C2410C}
.head p{font-size:15.5px;color:#8A8178;text-align:right;line-height:1.65}
.band{display:flex;align-items:center}
.stage{background:#fff;border:1px solid #E7E2D9;border-radius:16px;padding:20px 24px;
  box-shadow:0 1px 2px rgba(28,25,23,.04);flex:1}
.stage .nm{font-size:14px;font-weight:700;letter-spacing:1px;margin-bottom:8px}
.stage .num{font-size:44px;font-weight:800;line-height:1;display:flex;align-items:baseline;gap:6px}
.stage .num i{font-size:15px;font-style:normal;font-weight:400;color:#8A8178}
.stage .meta{font-size:12.5px;color:#8A8178;margin-top:10px}
.s1 .nm{color:#0F766E}.s2 .nm{color:#C2410C}.s3 .nm{color:#1C1917}
.arrowwrap{flex:0 0 166px;text-align:center}
.arrowwrap svg{display:block;margin:0 auto 2px}
.arrowwrap .lbl{font-size:13px;font-weight:700;color:#C2410C;background:#FDF0E8;
  border-radius:999px;padding:5px 12px;display:inline-block}
.note{font-size:13px;color:#8A8178;margin:14px 0 0 2px}
.matrix{margin-top:30px;background:#fff;border:1px solid #E7E2D9;border-radius:18px;
  padding:24px 30px 18px;box-shadow:0 1px 2px rgba(28,25,23,.04)}
.mhead{display:flex;align-items:center;justify-content:space-between;margin-bottom:14px}
.mhead .t{font-size:15px;font-weight:700;color:#57534E}
.legend{display:flex;align-items:center;gap:18px;font-size:12.5px;color:#8A8178}
.legend i{display:inline-block;border-radius:50%;margin-right:6px;vertical-align:-1px}
table{width:100%;border-collapse:collapse}
th{font-size:12px;font-weight:600;color:#8A8178;padding:0 0 8px;text-align:center}
th.axis{text-align:left;padding-left:6px;font-size:13px;color:#57534E}
th em{font-style:normal;display:block;font-size:10.5px;color:#B5AEA5;margin-top:3px;font-weight:400}
td{text-align:center;height:47px;border-top:1px solid #F2EEE6}
td.axis{text-align:left;font-size:14px;font-weight:600;color:#1C1917;padding-left:6px;white-space:nowrap}
td.tot{font-size:15px;font-weight:800;color:#C2410C}
"""

AXES = [
    ("数的扩充", [14, 9, 8, 0, 1, 0], 32),
    ("代数与方程", [12, 8, 14, 7, 2, 0], 43),
    ("函数与变化", [0, 3, 2, 8, 9, 2], 24),
    ("平面与解析几何", [6, 7, 5, 27, 3, 6], 54),
    ("空间立体几何", [2, 4, 1, 1, 2, 2], 12),
    ("统计与概率", [2, 4, 2, 7, 2, 4], 21),
    ("逻辑、计数与建模", [5, 18, 1, 0, 2, 3], 29),
]
COLS = ["L1", "L2", "L3", "L4", "L5", "L6"]
COL_SUB = ["1–3 年级", "4–6 年级", "7 年级", "8–9 年级", "必修", "选必"]
COL_COLOR = ["#0F766E", "#0F766E", "#C2410C", "#C2410C", "#1C1917", "#1C1917"]


def matrix_rows():
    out = []
    for name, vals, tot in AXES:
        cells = []
        for i, v in enumerate(vals):
            if v == 0:
                cells.append('<td><svg width="62" height="36"><circle cx="31" cy="18" r="3.2" '
                             'fill="none" stroke="#E7E2D9" stroke-width="1.6"/></svg></td>')
            else:
                # 单层实心圆：小屏缩略时双层圆会糊成一团，单层靠直径与透明度表达数量
                r = 4.8 + (v ** 0.62) * 1.2
                cells.append(
                    '<td><svg width="62" height="36"><circle cx="31" cy="18" r="%.1f" '
                    'fill="%s" opacity=".76"/></svg></td>' % (r, COL_COLOR[i]))
        out.append('<tr><td class="axis">%s</td>%s<td class="tot">%d</td></tr>'
                   % (name, "".join(cells), tot))
    return "".join(out)


ST_BODY = """
<div class="pad">
  <div class="head">
    <h2>一张图看懂<span>它长什么样</span></h2>
    <p>三站各自完整，靠 196 条桥接咬合成一条链路<br>7 条主线 × 6 级坐标，216 篇全部有归属</p>
  </div>

  <div class="band">
    <div class="stage s1"><div class="nm">小学</div>
      <div class="num">95<i>篇</i></div>
      <div class="meta">L1–L2 · 30 套教具 · 695 道例题</div></div>
    <div class="arrowwrap">
      <svg width="132" height="46" viewBox="0 0 132 46"><defs><marker id="a2" viewBox="0 0 10 10" refX="8" refY="5"
        markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0 L10 5 L0 10 z" fill="#C2410C"/>
        </marker></defs>
        <path d="M4 23 C 42 3, 80 43, 126 23" stroke="#0F766E" stroke-width="1.2" opacity=".45" fill="none"/>
        <path d="M4 23 H126" stroke="#C2410C" stroke-width="1.9" marker-end="url(#a2)"/>
        <path d="M4 23 C 42 43, 80 3, 126 23" stroke="#C2410C" stroke-width="1.2" opacity=".38" fill="none"/>
        <circle cx="65" cy="23" r="2.6" fill="#C2410C" opacity=".5"/></svg>
      <div class="lbl">92 条桥</div>
    </div>
    <div class="stage s2"><div class="nm">初中</div>
      <div class="num">83<i>篇</i></div>
      <div class="meta">L3–L4 · 30 套实验台 · 262 道例题</div></div>
    <div class="arrowwrap">
      <svg width="132" height="46" viewBox="0 0 132 46">
        <path d="M4 23 C 42 43, 80 3, 126 23" stroke="#0F766E" stroke-width="1.2" opacity=".45" fill="none"/>
        <path d="M4 23 H126" stroke="#C2410C" stroke-width="1.9" marker-end="url(#a2)"/>
        <path d="M4 23 C 42 3, 80 43, 126 23" stroke="#C2410C" stroke-width="1.2" opacity=".38" fill="none"/>
        <circle cx="65" cy="23" r="2.6" fill="#C2410C" opacity=".5"/></svg>
      <div class="lbl">94 条桥</div>
    </div>
    <div class="stage s3"><div class="nm">高中</div>
      <div class="num">38<i>章</i></div>
      <div class="meta">L5–L6 · 30 套实验台 · 626 道例题</div></div>
  </div>
  <div class="note">另有 <b style="color:#0F766E">10 条</b>小学直连高中的长桥（如「面积 → 勾股定理 → 解三角形」），全站共
    <b style="color:#1C1917">196</b> 条。</div>

  <div class="matrix">
    <div class="mhead">
      <div class="t">7 条主线在 6 级坐标上的分布（圆越大，篇目越多）</div>
      <div class="legend">
        <span><i style="width:8px;height:8px;background:#0F766E"></i>小学</span>
        <span><i style="width:8px;height:8px;background:#C2410C"></i>初中</span>
        <span><i style="width:8px;height:8px;background:#1C1917"></i>高中</span>
        <span><i style="width:7px;height:7px;border:1.6px solid #E7E2D9"></i>本级无篇目</span>
      </div>
    </div>
    <table>
      <tr><th class="axis">主线</th>%s<th>合计</th></tr>
      %s
    </table>
  </div>
</div>
""" % ("".join('<th>%s<em>%s</em></th>' % (c, s) for c, s in zip(COLS, COL_SUB)),
       matrix_rows())


# -------------------------------------------- 2b. structure 手机简化版
ST_M_CSS = """
.pad{padding:36px 40px 28px}
h2{font-size:28px;font-weight:800;letter-spacing:-.5px}
h2 span{color:#C2410C}
.sub{font-size:13.5px;color:#8A8178;margin-top:7px;line-height:1.6}
.stages{display:flex;gap:10px;margin:22px 0 12px}
.sd{flex:1;background:#fff;border:1px solid #E7E2D9;border-radius:12px;padding:12px 14px}
.sd .nm{font-size:12px;font-weight:700}
.sd .nn{font-size:26px;font-weight:800;line-height:1.2}
.sd .nn i{font-size:12px;font-style:normal;font-weight:400;color:#8A8178}
.s1 .nm{color:#0F766E}.s2 .nm{color:#C2410C}.s3 .nm{color:#1C1917}
.bridges{display:inline-block;font-size:12px;font-weight:700;color:#C2410C;background:#FDF0E8;
  border-radius:999px;padding:5px 12px}
.rows{margin-top:18px;background:#fff;border:1px solid #E7E2D9;border-radius:14px;padding:14px 16px}
.rh{font-size:12.5px;font-weight:700;color:#57534E;margin-bottom:8px}
.row{display:grid;grid-template-columns:104px 30px 1fr;align-items:center;gap:8px;padding:5px 0;
  border-top:1px solid #F2EEE6}
.rname{font-size:12px;font-weight:600;white-space:nowrap}
.rtot{font-size:13px;font-weight:800;color:#C2410C;text-align:right}
.heat{display:grid;grid-template-columns:repeat(6,1fr);gap:4px}
.cell{height:13px;border-radius:3px;background:#F2EEE6}
.cell.empty{background:transparent;border:1px solid #E7E2D9}
.note{font-size:11px;color:#B5AEA5;margin-top:10px}
"""


def mobile_rows():
    out = []
    for name, vals, tot in AXES:
        cells = []
        for v, color in zip(vals, COL_COLOR):
            if v == 0:
                cells.append('<div class="cell empty"></div>')
            else:
                op = 0.2 + min(v, 27) / 27 * 0.7
                cells.append('<div class="cell" style="background:%s;opacity:%.2f"></div>'
                             % (color, op))
        out.append('<div class="row"><div class="rname">%s</div><div class="rtot">%d</div>'
                   '<div class="heat">%s</div></div>' % (name, tot, "".join(cells)))
    return "".join(out)


ST_M_BODY = """
<div class="pad">
  <h2>一张图看懂<span>它长什么样</span></h2>
  <p class="sub">手机上只看主干：三学段篇目 + 桥 + 7 条主线在 6 级坐标上的分布。</p>
  <div class="stages">
    <div class="sd s1"><div class="nm">小学</div><div class="nn">95<i> 篇</i></div></div>
    <div class="sd s2"><div class="nm">初中</div><div class="nn">83<i> 篇</i></div></div>
    <div class="sd s3"><div class="nm">高中</div><div class="nn">38<i> 章</i></div></div>
  </div>
  <div class="bridges">92 条桥 · 94 条桥 · 10 条长桥 · 全站 196 条</div>
  <div class="rows">
    <div class="rh">主线 / 合计 / L1–L6 分布（色块越实，篇目越多）</div>
    %s
    <div class="note">完整 7×6 圆点矩阵见桌面版结构图。L1–L2 小学 · L3–L4 初中 · L5–L6 高中</div>
  </div>
</div>
""" % mobile_rows()


# ----------------------------------------------------- 3. capabilities
CAP_CSS = """
.pad{padding:52px 72px 0}
.head{margin-bottom:30px}
.head .eyebrow{font-size:13px;font-weight:700;letter-spacing:.14em;color:#C2410C;margin-bottom:12px}
.head h2{font-size:40px;font-weight:800;letter-spacing:-.5px}
.head p{font-size:15.5px;color:#8A8178;margin-top:10px}
.grid{display:flex;flex-wrap:wrap;gap:18px}
.card{width:456px;height:264px;background:#fff;border:1px solid #E7E2D9;border-radius:18px;
  padding:24px 26px;box-shadow:0 1px 2px rgba(28,25,23,.04);position:relative}
.card .ic{width:44px;height:44px;border-radius:12px;display:flex;align-items:center;
  justify-content:center;margin-bottom:14px}
.card h3{font-size:21px;font-weight:800;letter-spacing:-.2px;margin-bottom:8px}
.card .d{font-size:14px;line-height:1.7;color:#57534E}
.card .use{margin-top:12px;font-size:13.5px;color:#0F766E;display:flex;gap:6px;line-height:1.6}
.card .use b{flex:0 0 auto;font-weight:700}
.tag{position:absolute;top:26px;right:26px;font-size:11.5px;color:#B5AEA5;letter-spacing:.05em}
.i1{background:#FDF0E8}.i2{background:#E6F2EF}.i3{background:#F2EEE6}
"""

ICON_SEARCH = """<svg width="23" height="23" viewBox="0 0 24 24" fill="none" stroke="#C2410C"
 stroke-width="1.9" stroke-linecap="round"><circle cx="10.5" cy="10.5" r="6.5"/>
 <path d="M15.5 15.5 L21 21"/><path d="M8 10.5 h5"/></svg>"""
ICON_AXIS = """<svg width="23" height="23" viewBox="0 0 24 24" fill="none" stroke="#0F766E"
 stroke-width="1.9" stroke-linecap="round"><path d="M3 21 V4"/><path d="M3 21 H21"/>
 <path d="M7 16 L11 10 L15 13 L20 6"/><circle cx="20" cy="6" r="1.7" fill="#0F766E"
 stroke="none"/></svg>"""
ICON_BRIDGE = """<svg width="23" height="23" viewBox="0 0 24 24" fill="none" stroke="#C2410C"
 stroke-width="1.9" stroke-linecap="round"><path d="M2 16 H22"/><path d="M2 12 C7 4, 17 4, 22 12"/>
 <path d="M7 16 V11"/><path d="M12 16 V8.4"/><path d="M17 16 V11"/></svg>"""
ICON_DRAWER = """<svg width="23" height="23" viewBox="0 0 24 24" fill="none" stroke="#0F766E"
 stroke-width="1.9" stroke-linecap="round"><rect x="3" y="4" width="18" height="16" rx="2.5"/>
 <path d="M3 9 H21"/><path d="M8 13 H16"/><path d="M8 16.5 H13"/></svg>"""
ICON_LAB = """<svg width="23" height="23" viewBox="0 0 24 24" fill="none" stroke="#C2410C"
 stroke-width="1.9" stroke-linecap="round"><path d="M9 3 h6"/><path d="M10 3 v6 L5.5 18 a2.2 2.2 0 0 0 2 3.2 h9 a2.2 2.2 0 0 0 2-3.2 L14 9 V3"/>
 <path d="M7.6 15 H16.4"/></svg>"""
ICON_SIGMA = """<svg width="23" height="23" viewBox="0 0 24 24" fill="none" stroke="#1C1917"
 stroke-width="1.9" stroke-linecap="round"><path d="M17 5 H7 L13 12 L7 19 H17"/></svg>"""
ICON_HISTORY = """<svg width="23" height="23" viewBox="0 0 24 24" fill="none" stroke="#B45309"
 stroke-width="1.9" stroke-linecap="round"><circle cx="12" cy="12" r="9"/>
 <path d="M12 7 V12 L16 14"/><path d="M4 12 H6 M18 12 H20"/></svg>"""

CAPS = [
    ("全域搜索", ICON_SEARCH, "i1",
     "216 篇正文切成不超过 800 字的检索块，输入「面积」「勾股」「配方法」，直接命中篇目与段落，不在站内绕圈。",
     "搜出来的每一条都能点进去，落到具体那一段。", "216 篇全量"),
    ("七轴纵贯", ICON_AXIS, "i2",
     "7 条主线铺在 L1–L6 六级坐标上，同一轴从一年级拉到高三，看得到这条线在哪一级变陡、在哪一级留白。",
     "选「函数与变化」，从一年级的规律题一路看到导数。", "7 轴 × 6 级"),
    ("跨学段溯源", ICON_BRIDGE, "i1",
     "详情页按关联展示「向下溯源」与「向上延伸」，196 条桥把前置与后续写死，不靠人脑回忆。",
     "点开初中「勾股定理」，能直接跳回小学「面积」那篇。", "196 条桥"),
    ("快照抽屉", ICON_DRAWER, "i2",
     "不想跳走？点一下就地弹出对方学段的正文快照，读完关掉，位置不丢；要深读再进原页面。",
     "查前置概念不用离开当前这篇，回来还在原位。", "就地预览"),
    ("90 套实验台", ICON_LAB, "i1",
     "小学 30 套教具、初中 30 套、高中 30 套，全是可拖可点的原生图形互动，不用插件、不联网。",
     "正方体展开图能切换不同展开方式、高亮相对面；函数参数能拖着看曲线变。", "30 + 30 + 30"),
    ("公式与术语速查", ICON_SIGMA, "i3",
     "顶栏「∑ 速查」独立抽屉：435 行公式、205 条术语连到 194 篇知识点，默认按本学段显示。",
     "点「判别式」看英文名、首次定义章节与关联篇目；正文一个字不动。", "435 + 205"),
    ("数学文明史", ICON_HISTORY, "i3",
     "第三维发现手稿：16 份旗舰故事按小学 / 初中 / 高中分档讲，每则配一个可动手的发现现场与逐条登记的史料出处。",
     "拖滑块看刘徽与阿基米德怎样夹住 π；从课堂知识点的「历史相遇点」直接跳进故事。", "16 个故事"),
]


def cards():
    out = []
    for name, icon, cls, desc, use, tag in CAPS:
        out.append(
            '<div class="card"><div class="ic %s">%s</div>'
            '<div class="tag">%s</div><h3>%s</h3><div class="d">%s</div>'
            '<div class="use"><b>→</b><span>%s</span></div></div>'
            % (cls, icon, tag, name, desc, use))
    return "".join(out)


CAP_BODY = """
<div class="pad">
  <div class="head">
    <div class="eyebrow">能做什么</div>
    <h2>七件事，打开就能用</h2>
    <p>不需要注册，不需要装环境，一个 HTML 文件双击即可。</p>
  </div>
  <div class="grid">%s</div>
</div>
""" % cards()


# --------------------------------------------------------- 4. numbers
NUM_CSS = """
.pad{padding:54px 72px 0}
.head{display:flex;align-items:flex-end;justify-content:space-between;margin-bottom:28px}
.head h2{font-size:38px;font-weight:800}
.head p{font-size:14px;color:#8A8178;text-align:right;line-height:1.65}
.grid{display:flex;flex-wrap:wrap;gap:16px}
.cell{width:346px;height:168px;background:#fff;border:1px solid #E7E2D9;border-radius:16px;
  padding:24px 26px;box-shadow:0 1px 2px rgba(28,25,23,.04)}
.cell .n{font-size:52px;font-weight:800;line-height:1;letter-spacing:-1.5px;display:flex;align-items:baseline;gap:7px}
.cell .n i{font-size:16px;font-style:normal;font-weight:600;color:#8A8178;letter-spacing:0}
.cell .l{font-size:15px;font-weight:700;margin-top:12px}
.cell .s{font-size:12.5px;color:#8A8178;margin-top:5px}
.cell.a .n{color:#C2410C}.cell.t .n{color:#0F766E}
"""

CELLS = [
    ("216", "个", "核心知识点", "小学 95 / 初中 83 / 高中 38 章", ""),
    ("1583", "道", "分级例题", "695 / 262 / 626，带答案与解析", "a"),
    ("196", "条", "跨学段桥", "92 / 94 / 10，按关系分类展示", ""),
    ("90", "套", "互动实验台", "小学 · 初中 · 高中各 30 套", "t"),
    ("696", "张", "配图", "120 / 84 / 492，全内嵌", ""),
    ("205", "条", "术语速查", "1116 关联 / 194 篇", "t"),
    ("435", "行", "公式速查", "391 高中 + 23 小学 + 21 初中", "a"),
    ("4", "个", "权威资源入口", "智慧教育 / 可汗 / GeoGebra / Math is Fun", ""),
    ("16", "个", "数学史故事", "37 位人物 / 90 条出处 / 16 个互动发现现场", "a"),
]

NUM_BODY = """
<div class="pad">
  <div class="head">
    <h2>规模，可以逐项复核</h2>
    <p>数字取自站点源码的实际计数<br>不是估算，也不靠把导读和附录算进来凑</p>
  </div>
  <div class="grid">%s</div>
</div>
""" % "".join(
    '<div class="cell %s"><div class="n">%s<i>%s</i></div><div class="l">%s</div>'
    '<div class="s">%s</div></div>' % (cls, n, unit, label, sub)
    for n, unit, label, sub, cls in CELLS)


PAGES = [
    ("hero", 1600, 600, HERO_CSS, HERO_BODY),
    ("structure", 1600, 850, ST_CSS, ST_BODY),
    ("structure-mobile", 720, 540, ST_M_CSS, ST_M_BODY),
    ("capabilities", 1600, 1060, CAP_CSS, CAP_BODY),
    ("numbers", 1600, 700, NUM_CSS, NUM_BODY),
]


def shoot(name, w, h, css, body):
    html_path = os.path.join(HERE, name + ".html")
    png_path = os.path.join(HERE, name + ".png")
    if not os.path.isfile(CHROME):
        # Linux / macOS 下使用 Playwright，避免依赖 Windows 固定安装路径。
        import shutil
        from playwright.sync_api import sync_playwright
        with sync_playwright() as engine:
            browser = engine.chromium.launch(executable_path=shutil.which("chromium"))
            tab = browser.new_page(viewport={"width": w, "height": h}, device_scale_factor=2)
            tab.set_content(page(w, h, css, body))
            tab.evaluate("document.fonts.ready")
            tab.screenshot(path=png_path)
            browser.close()
        return True
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(page(w, h, css, body))
    cmd = [CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars",
           "--force-device-scale-factor=2", "--window-size=%d,%d" % (w, h), "--no-first-run",
           "--screenshot=" + png_path, "file:///" + html_path.replace("\\", "/")]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
    if not os.path.exists(png_path):
        print("FAIL", name, r.stderr[-800:])
        return False
    print("OK", name, os.path.getsize(png_path) // 1024, "KB")
    return True


def write_manifest():
    """写 assets/gen.manifest.json：把 5 张 PNG 与 gen.py 自身绑定成 sha256。

    build/check_copy.py 会校验：改了 gen.py 没重跑、或 PNG 被单独替换，都对不上。
    清单不含时间戳，同样输入重复生成得到同样内容（确定性）。
    """
    with open(os.path.abspath(__file__), 'rb') as fh:
        gen_sha = hashlib.sha256(fh.read()).hexdigest()
    png = {}
    for _n, _w, _h, _c, _b in PAGES:
        p = os.path.join(HERE, _n + '.png')
        with open(p, 'rb') as fh:
            png[_n + '.png'] = hashlib.sha256(fh.read()).hexdigest()
    out = os.path.join(HERE, 'gen.manifest.json')
    with open(out, 'w', encoding='utf-8', newline='\n') as fh:
        json.dump({'gen_sha256': gen_sha, 'png': png}, fh,
                  ensure_ascii=False, indent=2, sort_keys=True)
        fh.write('\n')
    print('manifest', out)


if __name__ == "__main__":
    # 先删旧图，避免尺寸变化时仍读旧文件
    for _n, _w, _h, _c, _b in PAGES:
        _p = os.path.join(HERE, _n + ".png")
        if os.path.exists(_p):
            os.remove(_p)
    ok = all(shoot(*p) for p in PAGES)
    if ok:
        write_manifest()
    sys.exit(0 if ok else 1)
