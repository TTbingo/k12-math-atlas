"""在构建时修正冻结宿主。换基线时若锚点有变，停止构建并要求复核。"""
from pathlib import Path


def apply_host_fixes(html, stage):
    def replace(old, new):
        nonlocal html
        if html.count(old) != 1:
            raise ValueError(f'{stage} 宿主补丁锚点不唯一或不存在：{old[:60]}')
        html = html.replace(old, new)

    if stage == 'p':
        replace('  const segs = Math.max(1, Math.round(L / g));', '''  if (L % g !== 0) {
    document.getElementById('l-trl').textContent = L + ' 米';
    document.getElementById('l-trg').textContent = g + ' 米';
    svgHelper('lab-svg')('text', { x: 320, y: 100, 'text-anchor': 'middle',
      fill: 'var(--title)', 'font-size': 22 }).textContent =
      L + ' 米 = ' + Math.floor(L / g) + ' × ' + g + ' 米 + ' + (L % g) + ' 米';
    document.getElementById('lab-out').textContent =
      '总长不能按当前间距等分，请调整总长或间距后再计算棵数。';
    return;
  }
  const segs = L / g;''')
    if stage == 'j':
        replace("'无（平行于 x 轴）'", "b === 0 ? '有无穷多个（与 x 轴重合）' : '无（平行于 x 轴）'")
        replace("""  let d = '';
  for (let x = -9; x <= 9; x += 0.1) {
    const y = a*x*x + b*x + c, sx = ox + x*sc, sy = oy - y*sc;
    if (sy >= 6 && sy <= 214) d += (d ? ' L' : 'M') + sx.toFixed(1) + ',' + sy.toFixed(1);
  }
  if (d) add('path',""", """  // 在 [-r,r] 上用精确二次贝塞尔曲线表示抛物线，由 SVG 视口裁切。
  // 两端切线交于 (0, c-a*r²)，即控制点。r=9 覆盖所有可选参数的可见曲线。
  const r = 9;
  const point = x => (ox + x*sc) + ',' + (oy - (a*x*x + b*x + c)*sc);
  const d = 'M' + point(-r) + ' Q' + ox + ',' + (oy - (c-a*r*r)*sc) + ' ' + point(r);
  add('path',""")
    if stage in ('p', 'j'):
        app, key = {
            'p': ('primary-math-atlas-complete', 'math_atlas_complete_prog'),
            'j': ('junior-math-atlas-complete', 'junior_math_atlas_prog'),
        }[stage]
        replace("""        const p = obj.progress && typeof obj.progress === 'object' ? obj.progress : obj;
        const clean = {};
        Object.entries(p).forEach(([k, v]) => { if (PMAP[k] && (v === 'mastered' || v === 'review')) clean[k] = v; });
        STATE.progress = clean; saveProgress(); updateStats();""", """        const wrapped = Object.hasOwn(obj, 'progress');
        const clean = wrapped ? obj.progress : obj;
        if ((wrapped && obj.app !== '__APP__') || !clean || typeof clean !== 'object' ||
            Array.isArray(clean) || (!wrapped && !Object.keys(clean).length) ||
            Object.entries(clean).some(([id, status]) => !Object.hasOwn(PMAP, id) ||
              !['mastered', 'review'].includes(status))) throw new Error('invalid');
        const key = '__KEY__';
        try {
          const old = localStorage.getItem(key);
          if (old !== null) {
            if (!confirm('将用 ' + Object.keys(clean).length + ' 条记录覆盖本学段现有进度，继续吗？')) {
              impInput.value = '';
              return;
            }
            localStorage.setItem(key + '_before_import', old);
          }
          localStorage.setItem(key, JSON.stringify(clean));
        } catch (err) {
          showToast('无法保存，原进度未更改');
          impInput.value = '';
          return;
        }
        STATE.progress = clean; updateStats();""".replace('__APP__', app).replace('__KEY__', key))
    if stage == 'p':
        start = html.index('function drawCircleLab()')
        end = html.index('function drawSolidLab()', start)
        replace(html[start:end], (Path(__file__).resolve().parents[1] / 'patch' / 'circle_lab.js').read_text(encoding='utf8'))
        replace('长=πr，宽=r', '底趋近 πr，高趋近 r')
        html = html.replace('✂️ 展开拼成长方形', '✂️ 展开交错拼合')
    if stage == 'j':
        replace('ox = 320, oy = 115, sc = 22;', 'ox = 320, oy = 115, sc = 11.5;')
        replace('let t = 0.35; t <= 11; t += 0.15', 'let t = 0.25; t <= 26; t += 0.03125')
        replace('P(${px.toFixed(1)}, ${py.toFixed(2)})', 'P(${px.toFixed(2)}, ${py.toFixed(2)})')
        replace('反比例函数 y = ${k}/x：矩形面积', '反比例函数 y = ${k}/x（每格 1 单位，P 的坐标保留两位小数）：矩形面积')
        replace('STATE.qA = +e.target.value || 0.5;', 'STATE.qA = +e.target.value;')
        replace("  add('line', { x1: ox + h*sc, y1: 12,", """  if (a === 0) {
    add('line', { x1: 16, x2: 624, y1: oy-k*sc, y2: oy-k*sc, stroke: 'var(--m1)', 'stroke-width': 3 });
    document.getElementById('lab-out').textContent =
      'a = 0，函数退化为常函数 y = ' + k + '，图像是水平直线，没有抛物线的顶点。';
    return;
  }
  add('line', { x1: ox + h*sc, y1: 12,""")
    if stage in ('p', 'j'):
        replace('return hay.includes(q) || hay.includes(raw);',
                'return K12QR.matches(hay, q) || K12QR.matches(hay, raw);')
        replace('return blob.includes(q);', 'return K12QR.matches(blob, q);')
        replace('<button class="mini-btn" id="import-prog-btn"',
                '<details class="k12-backup"><summary>进度备份</summary><button class="mini-btn" id="import-prog-btn"')
        replace('💾 导出</button>', '💾 导出</button></details>')
    if stage == 's':
        replace('c.search.toLowerCase().includes(q)', 'K12QR.matches(c.search.toLowerCase(), q)')
        replace('全书篇章</span>', '篇章（含导读及附录）</span>')
        replace('31,394</b><span>精排公式', '__HS_ROWS__</b><span>附录公式行数')
        replace('    // Hydrate all SVG figures', """    // 附录 A 与速查共用同一套条件，源表和速查均按章节、行序生成。
    if (id === 'hs-48') {
      const updated = new Set(__UPDATED_IDS__);
      const formulas = window.K12.qr.formulas.filter(row => row.h);
      const rows = Array.from(bodyEl.querySelectorAll('table tr')).filter(tr => tr.cells.length === 3 && tr.cells[0].tagName === 'TD');
      if (rows.length === formulas.length) rows.forEach((tr, i) => {
        if (updated.has(formulas[i].id)) tr.cells[1].textContent = formulas[i].c;
      });
    }
    // Hydrate all SVG figures""")
    return html
