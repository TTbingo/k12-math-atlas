"""在构建时修正冻结宿主。换基线时若锚点有变，停止构建并要求复核。"""
from pathlib import Path


def apply_host_fixes(html, stage):
    def replace(old, new):
        nonlocal html
        if html.count(old) != 1:
            raise ValueError(f'{stage} 宿主补丁锚点不唯一或不存在：{old[:60]}')
        html = html.replace(old, new)

    key = {
        'p': 'math_atlas_complete_prog',
        'j': 'junior_math_atlas_prog',
        's': 'senior_math_atlas_progress_v1',
    }[stage]
    # Apply one change to the latest saved map. An old tab must not overwrite
    # work on other chapters, and a failed write must not change the UI state.
    mutation = """    let next;
    try {
      next = K12QR.readProgress('__KEY__');
      if (UNDO_CHECK) return;
      if (REMOVE) delete next[id]; else next[id] = st;
      localStorage.setItem('__KEY__', JSON.stringify(next));
    } catch (e) {
      NOTIFY('未能保存进度。请检查浏览器存储或恢复有效备份。');
      return;
    }
    STATE.progress = next;""".replace('__KEY__', key)
    if stage in ('p', 'j'):
        replace("""  const prev = STATE.progress[id] || '';
  if (prev === st) return;
  if (!st) delete STATE.progress[id]; else STATE.progress[id] = st;
  saveProgress(); updateStats();""", """  let prev;
""" + mutation.replace('if (UNDO_CHECK) return;', """prev = next[id] || '';
      if (prev === st || (expected !== undefined && prev !== expected)) return;""")
            .replace('REMOVE', '!st').replace('NOTIFY', 'showToast') + """
  updateStats();""")
        replace('function setNodeState(id, st, isUndo = false)',
                'function setNodeState(id, st, isUndo = false, expected)')
        replace('setNodeState(id, prev, true)', 'setNodeState(id, prev, true, st)')
        replace("if (s && typeof s === 'object') STATE.progress = s;",
                "if (s && typeof s === 'object' && !Array.isArray(s)) STATE.progress = s;")
        replace("function saveProgress() { try { localStorage.setItem('" + key +
                "', JSON.stringify(STATE.progress)); } catch (e) {} }", "")
    else:
        replace("progress: JSON.parse(localStorage.getItem(STORAGE_KEY) || '{}')",
                "progress: (() => { try { return K12QR.readProgress(STORAGE_KEY); } catch (e) { return {}; } })()")
        replace("""function saveProgress() {
  try { localStorage.setItem(STORAGE_KEY, JSON.stringify(STATE.progress)); } catch (e) {}
  updateProgressUI();
}

""", '')
        replace("""function setStatus(id, st) {
  if (st === 'none') delete STATE.progress[id];
  else STATE.progress[id] = st;
  saveProgress();""", """function setStatus(id, st, expected) {
  let prev;
""" + mutation.replace('if (UNDO_CHECK) return;', """prev = next[id] || 'none';
      if (prev === st || (expected !== undefined && prev !== expected)) return;""")
            .replace('REMOVE', "st === 'none'").replace('NOTIFY', 'window.k12ProgressToast') + """
  updateProgressUI();
  const label = { mastered: '已标记为掌握', review: '已标记为需要复习', none: '已取消标记' }[st];
  window.k12ProgressToast(label,
    expected === undefined ? () => setStatus(id, prev, st) : null);""")
        replace("""  const mastered = Object.values(STATE.progress).filter(v => v === 'mastered').length;
  document.getElementById('prog-cnt').textContent = mastered + '/' + CHAPTERS.length;""",
                """  const core = window.K12.items.filter(item => item.st === 's');
  const mastered = core.filter(item => STATE.progress[item.id] === 'mastered').length;
  document.getElementById('prog-cnt').textContent = mastered + '/' + core.length;""")
        replace('id="prog-cnt">0/50', 'id="prog-cnt">0/__N_S__')
        replace('  const savedTheme = localStorage.getItem(THEME_KEY);',
                '  let savedTheme; try { savedTheme = localStorage.getItem(THEME_KEY); } catch (e) {}')
        replace('    localStorage.setItem(THEME_KEY, next);',
                '    try { localStorage.setItem(THEME_KEY, next); } catch (e) {}')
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
        start = html.index('function runSearch()')
        end = html.index("document.addEventListener('DOMContentLoaded'", start)
        replace(html[start:end], (Path(__file__).resolve().parents[1] / 'patch' /
                                  'stage_search.js').read_text(encoding='utf8') + '\n')
        replace("  document.getElementById('export-prog-btn').addEventListener('click', () => {",
                "  document.getElementById('export-prog-btn').addEventListener('click', () => {\n"
                "    let saved; try { saved = K12QR.readProgress('" + key + "'); }\n"
                "    catch (e) { showToast('无法读取进度，未生成备份'); return; }")
        replace('exported: new Date().toISOString(), progress: STATE.progress',
                'exported: new Date().toISOString(), progress: saved')
        replace('return blob.includes(q);', 'return K12QR.matches(blob, q);')
        replace('<button class="mini-btn" id="import-prog-btn"',
                '<details class="k12-backup"><summary>进度备份</summary><button class="mini-btn" id="import-prog-btn"')
        replace('💾 导出</button>', '💾 导出</button></details>')
        replace("document.getElementById('print-card-btn').addEventListener('click', () => window.print());",
                "document.getElementById('print-card-btn').addEventListener('click', () => window.k12PrintLesson());")
    if stage == 's':
        start = html.index('function initSearch()')
        end = html.index('// ==================== BOOTSTRAP', start)
        replace(html[start:end], (Path(__file__).resolve().parents[1] / 'patch' /
                                  'senior_search.js').read_text(encoding='utf8') + '\n')
        replace('async function openDetail(id, targetSec)',
                'async function openDetail(id, targetSec, query)')
        replace('    if (targetSec) {', """    if (query) {
      const match = K12QR.seniorPassages(bodyEl).find(p =>
        K12QR.matches(p.textContent.toLowerCase(), query));
      if (match) {
        match.classList.add('k12-search-hit');
        requestAnimationFrame(() => {
          if (STATE.detailId === id) scrollToHeading(match, false);
        });
      }
    }
    if (targetSec) {""")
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
    # Keep open tabs in sync without rebuilding the current article or lab.
    refresh = """updateProgressUI();
    if (STATE.detailId) renderDetailStateBtns();
    else { renderAtlasSVG(); renderSwimlane(); renderInspector(); renderModulesTab(); }""" if stage == 's' else """updateStats();
    if (STATE.view === 'detail' && STATE.detailId) {
      renderDetailSide();
      renderMobileStateBar();
    } else {
      renderAtlasSVG(); renderSwimlane(); renderInspector();
      if (STATE.homeTab === 'grade') renderVolGrid();
      if (STATE.homeTab === 'domain') renderDomainList();
    }"""
    replace("document.addEventListener('DOMContentLoaded', () => {",
            """function syncSavedProgress(event) {
  const key = '__KEY__';
  if (event.type === 'storage' && (event.storageArea !== localStorage ||
      (event.key !== key && event.key !== null))) return;
  let saved;
  try { saved = K12QR.readProgress(key); } catch (e) { return; }
  if (JSON.stringify(saved) === JSON.stringify(STATE.progress)) return;
  STATE.progress = saved;
  __REFRESH__
}
window.addEventListener('storage', syncSavedProgress);
window.addEventListener('pageshow', syncSavedProgress);
document.addEventListener('DOMContentLoaded', () => {"""
            .replace('__KEY__', key).replace('__REFRESH__', refresh))

    return html
