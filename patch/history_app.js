/* 数学文明史 · 发现手稿运行时。
   内容真相源：build/data/history.json；由 build.build_history() 注入为 HISTORY。
   本页不依赖外部样式、字体、脚本或网络，file:// 打开也能读故事和做实验。 */
'use strict';

var HISTORY = __HISTORY__;
var NODES = __NODES__;

var PEOPLE = Object.create(null), SOURCES = Object.create(null);
HISTORY.people.forEach(function (p) { PEOPLE[p.id] = p; });
HISTORY.sources.forEach(function (s) { SOURCES[s.id] = s; });

var STAGE_FILE = { p: 'primary.html', j: 'junior.html', s: 'senior.html' };
var STAGE_NAME = { p: '小学', j: '初中', s: '高中' };
var GRADE_META = {
  p: { label: '小学版', sub: '先看见画面', purpose: '关注重点：好奇心。先不急着记公式，只问一件事：眼前的图形和数字，藏着什么规律？' },
  j: { label: '初中版', sub: '再看探索方法', purpose: '关注重点：探索方法。把看到的规律写成比例、递推或代数关系，看看它为什么成立。' },
  s: { label: '高中版', sub: '最后看思想演变', purpose: '关注重点：思想演变。用现代记号重述古人的方法，并分清哪些是原始记录、哪些是现代整理。' }
};
var STEPS = [6, 12, 24, 48, 96, 192, 384, 768, 1536, 3072];
var SVG_R = 112;
var MET_KEY = 'k12_history_met_v1';
var PASCAL_ROWS = [
  [1], [1, 1], [1, 2, 1], [1, 3, 3, 1], [1, 4, 6, 4, 1],
  [1, 5, 10, 10, 5, 1], [1, 6, 15, 20, 15, 6, 1]
];

function el(id) { return document.getElementById(id); }
function esc(s) {
  return String(s == null ? '' : s)
    .replace(/&/g, '&amp;').replace(/</g, '&lt;')
    .replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}
function format2(x) { return Number(x).toFixed(2); }
function format9(x) { return Number(x).toFixed(9); }
function storyById(id) {
  for (var i = 0; i < HISTORY.stories.length; i++) if (HISTORY.stories[i].id === id) return HISTORY.stories[i];
  return null;
}
function parseHash() {
  try { return new URLSearchParams((location.hash || '').replace(/^#/, '')); }
  catch (e) { return new URLSearchParams(''); }
}

/* ---------- 主题：沿用中枢同一个键 ---------- */
(function () {
  var saved = null;
  try { saved = localStorage.getItem('k12_math_theme'); } catch (e) {}
  if (saved === 'dark' || saved === 'light') document.documentElement.setAttribute('data-theme', saved);
  function sync() {
    el('theme-btn').textContent = document.documentElement.getAttribute('data-theme') === 'dark' ? '切换浅色' : '切换深色';
  }
  sync();
  el('theme-btn').addEventListener('click', function () {
    var next = document.documentElement.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
    document.documentElement.setAttribute('data-theme', next);
    try { localStorage.setItem('k12_math_theme', next); } catch (e) {}
    sync();
  });
})();

var toastTimer = null;
function toast(msg) {
  var t = el('hist-toast');
  if (!t) return;
  t.textContent = msg;
  t.classList.add('is-on');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(function () { t.classList.remove('is-on'); }, 2200);
}

var hash0 = parseHash();
var state = {
  story: storyById(hash0.get('story')) ? hash0.get('story') : HISTORY.stories[0].id,
  grade: GRADE_META[hash0.get('grade')] ? hash0.get('grade') : 'p',
  sides: 6,
  island: { d: 8, a: 4, b: 6, h: 2 },
  triangle: { revealed: false, mode: 'add', active: null, inputs: {} },
  prize: { target: 3, a: 2, b: 1, sim: null },
  tangent: { x: 0.8, h: 1 },
  nightingale: { month: 9, mode: 'rose' },
  zero: { num: 205, drop: false },
  algebra: { step: 0 },
  sphere: { n: 8 },
  coords: { mode: 'point', x: 2, y: 3 },
  met: []
};
var STORY = storyById(state.story);
(function loadMet() {
  try {
    var raw = JSON.parse(localStorage.getItem(MET_KEY) || '[]');
    if (Array.isArray(raw)) state.met = raw.filter(function (id) {
      return typeof id === 'string' && Object.prototype.hasOwnProperty.call(PEOPLE, id);
    });
  } catch (e) { state.met = []; }
})();

/* ---------- 封面与手稿书架 ---------- */
function heroArtHtml(id) {
  if (id === 'island') {
    return '<svg viewBox="0 0 320 320" focusable="false">' +
      '<rect x="12" y="12" width="296" height="296" rx="26" fill="none" class="hist-art-frame"/>' +
      '<path d="M26 246 Q59 237 92 246 T158 246 T224 246 T294 246" class="hist-art-sea"/>' +
      '<polygon points="214,246 267,82 304,246" class="hist-art-hill"/>' +
      '<polygon points="267,82 252,131 267,122 282,130" class="hist-art-snow"/>' +
      '<line x1="58" y1="246" x2="58" y2="218" class="hist-art-pole"/>' +
      '<line x1="106" y1="246" x2="106" y2="218" class="hist-art-pole"/>' +
      '<line x1="38" y1="246" x2="267" y2="82" class="hist-art-sight"/>' +
      '<line x1="82" y1="246" x2="267" y2="82" class="hist-art-sight is-two"/>' +
      '<circle cx="38" cy="246" r="3.5" class="hist-art-dot"/>' +
      '<circle cx="82" cy="246" r="3.5" class="hist-art-dot"/>' +
      '<circle cx="58" cy="218" r="2.5" class="hist-art-dot-red"/>' +
      '<circle cx="106" cy="218" r="2.5" class="hist-art-dot-red"/>' +
      '<text x="70" y="207" class="hist-art-tag">两表</text>' +
      '<text x="242" y="66" class="hist-art-caption">山高？</text>' +
      '<text x="278" y="281" text-anchor="end" class="hist-art-caption">距离？</text>' +
      '</svg>';
  }
  if (id === 'triangle') {
    var rows = ['1', '1 1', '1 2 1', '1 3 3 1', '1 4 6 4 1', '1 5 10 10 5 1'];
    var t = '<svg viewBox="0 0 320 320" focusable="false">' +
      '<rect x="12" y="12" width="296" height="296" rx="26" fill="none" class="hist-art-frame"/>' +
      '<circle cx="160" cy="160" r="126" fill="none" class="hist-art-circle-faint"/>' +
      '<line x1="160" y1="44" x2="78" y2="258" class="hist-art-tri-edge"/><line x1="160" y1="44" x2="242" y2="258" class="hist-art-tri-edge"/>';
    rows.forEach(function (row, i) {
      var y = 76 + i * 32;
      t += '<text x="160" y="' + y + '" text-anchor="middle" class="hist-art-num">' + row + '</text>';
    });
    t += '<text x="37" y="294" class="hist-art-caption">加法</text><text x="238" y="294" class="hist-art-caption">组合</text></svg>';
    return t;
  }
  if (id === 'prize') {
    return '<svg viewBox="0 0 320 320" focusable="false">' +
      '<rect x="12" y="12" width="296" height="296" rx="26" fill="none" class="hist-art-frame"/>' +
      '<circle cx="160" cy="172" r="92" fill="none" stroke="currentColor" stroke-width="1.6" opacity=".55"/>' +
      '<circle cx="160" cy="172" r="65" fill="none" stroke="#235C69" stroke-width="1.6"/>' +
      '<path d="M160 80 A92 92 0 0 1 252 172 L160 172 Z" fill="#A53F2B" opacity=".22"/>' +
      '<path d="M160 80 A92 92 0 0 1 252 172 L160 172 Z" fill="none" stroke="#A53F2B" stroke-width="1.8"/>' +
      '<path d="M160 80 L160 172" stroke="currentColor" stroke-width="1.4"/>' +
      '<circle cx="160" cy="172" r="3.5" fill="currentColor"/>' +
      '<text x="204" y="132" text-anchor="middle" class="hist-art-num">3/4</text>' +
      '<text x="118" y="216" text-anchor="middle" class="hist-art-num">1/4</text>' +
      '<text x="36" y="42" class="hist-art-caption">48 : 16</text>' +
      '<text x="216" y="290" class="hist-art-caption">公平</text></svg>';
  }
  if (id === 'tangent') {
    return '<svg viewBox="0 0 320 320" focusable="false">' +
      '<rect x="12" y="12" width="296" height="296" rx="26" fill="none" class="hist-art-frame"/>' +
      '<path d="M42 262 Q160 240 278 62" fill="none" stroke="currentColor" stroke-width="2"/>' +
      '<line x1="154" y1="176" x2="284" y2="118" stroke="#A53F2B" stroke-width="2"/>' +
      '<line x1="42" y1="262" x2="278" y2="262" stroke="currentColor" stroke-width="1" opacity=".5"/>' +
      '<circle cx="160" cy="176" r="4" fill="#235C69"/>' +
      '<circle cx="222" cy="147" r="3.5" fill="#A53F2B"/>' +
      '<text x="128" y="164" class="hist-art-caption">P</text>' +
      '<text x="232" y="140" class="hist-art-caption">Q</text>' +
      '<text x="40" y="42" class="hist-art-caption">割线 → 切线</text>' +
      '<text x="208" y="292" class="hist-art-caption">2x+h → 2x</text></svg>';
  }
  if (id === 'nightingale') {
    var arcs = ['', '', ''];
    var cols = ['#235C69', '#A53F2B', '#3F3F46'];
    var radii = [36, 58, 78, 62, 44, 32, 28, 24, 20, 18, 16, 14];
    for (var k = 0; k < 12; k++) {
      var a0 = -Math.PI / 2 + k * Math.PI / 6 + 0.02;
      var a1 = a0 + Math.PI / 6 - 0.04;
      var rr = radii[k];
      var p0 = (160 + rr * Math.cos(a0)).toFixed(1) + ',' + (160 + rr * Math.sin(a0)).toFixed(1);
      var p1 = (160 + rr * Math.cos(a1)).toFixed(1) + ',' + (160 + rr * Math.sin(a1)).toFixed(1);
      var c = cols[k % 3];
      arcs[k % 3] += '<path d="M160 160 L' + p0 + ' A' + rr + ' ' + rr + ' 0 0 1 ' + p1 + ' Z" fill="' + c + '" opacity="' + (k === 2 ? '.95' : '.68') + '"/>';
    }
    return '<svg viewBox="0 0 320 320" focusable="false">' +
      '<rect x="12" y="12" width="296" height="296" rx="26" fill="none" class="hist-art-frame"/>' +
      '<circle cx="160" cy="160" r="104" fill="none" stroke="currentColor" stroke-width="1" opacity=".35"/>' +
      arcs.join('') +
      '<circle cx="160" cy="160" r="3.5" fill="currentColor"/>' +
      '<text x="34" y="42" class="hist-art-caption">蓝 · 疫病</text>' +
      '<text x="204" y="294" class="hist-art-caption">玫瑰图</text></svg>';
  }
  if (id === 'zero') {
    return '<svg viewBox="0 0 320 320" focusable="false">' +
      '<rect x="12" y="12" width="296" height="296" rx="26" fill="none" class="hist-art-frame"/>' +
      '<text x="34" y="44" class="hist-art-caption">位值 · 空位</text>' +
      '<text x="84" y="98" text-anchor="middle" class="hist-art-caption">百</text>' +
      '<text x="160" y="98" text-anchor="middle" class="hist-art-caption">十</text>' +
      '<text x="236" y="98" text-anchor="middle" class="hist-art-caption">个</text>' +
      '<line x1="44" y1="112" x2="276" y2="112" stroke="currentColor" stroke-width="1.2" opacity=".55"/>' +
      '<text x="84" y="186" text-anchor="middle" class="hist-art-num">2</text>' +
      '<text x="160" y="186" text-anchor="middle" class="hist-art-num" fill="#A53F2B">0</text>' +
      '<text x="236" y="186" text-anchor="middle" class="hist-art-num">5</text>' +
      '<rect x="126" y="126" width="68" height="78" rx="12" fill="none" stroke="#A53F2B" stroke-width="1.8" stroke-dasharray="5 4"/>' +
      '<text x="160" y="266" text-anchor="middle" class="hist-art-num">205</text>' +
      '<text x="46" y="292" class="hist-art-caption">擦掉 0 → 25</text></svg>';
  }
  if (id === 'algebra') {
    return '<svg viewBox="0 0 320 320" focusable="false">' +
      '<rect x="12" y="12" width="296" height="296" rx="26" fill="none" class="hist-art-frame"/>' +
      '<line x1="160" y1="70" x2="160" y2="246" stroke="currentColor" stroke-width="2.2"/>' +
      '<line x1="76" y1="92" x2="244" y2="92" stroke="currentColor" stroke-width="2.2"/>' +
      '<path d="M76 92 L50 148 M76 92 L102 148" fill="none" stroke="currentColor" stroke-width="1.4"/>' +
      '<path d="M46 148 Q76 170 106 148" fill="none" stroke="#235C69" stroke-width="2"/>' +
      '<path d="M244 92 L218 148 M244 92 L270 148" fill="none" stroke="currentColor" stroke-width="1.4"/>' +
      '<path d="M214 148 Q244 170 274 148" fill="none" stroke="#A53F2B" stroke-width="2"/>' +
      '<text x="76" y="140" text-anchor="middle" class="hist-art-num">x</text>' +
      '<text x="244" y="140" text-anchor="middle" class="hist-art-num">39</text>' +
      '<path d="M112 242 L208 242 L188 264 L132 264 Z" fill="none" stroke="currentColor" stroke-width="1.6"/>' +
      '<text x="160" y="64" text-anchor="middle" class="hist-art-caption">还原 · 对消</text>' +
      '<text x="46" y="294" class="hist-art-caption">方程</text>' +
      '<text x="208" y="294" class="hist-art-caption">消元</text></svg>';
  }
  if (id === 'sphere') {
    return '<svg viewBox="0 0 320 320" focusable="false">' +
      '<rect x="12" y="12" width="296" height="296" rx="26" fill="none" class="hist-art-frame"/>' +
      '<ellipse cx="160" cy="96" rx="70" ry="22" fill="none" stroke="currentColor" stroke-width="1.8"/>' +
      '<path d="M90 96 L90 230 M230 96 L230 230" stroke="currentColor" stroke-width="1.8"/>' +
      '<ellipse cx="160" cy="230" rx="70" ry="22" fill="none" stroke="currentColor" stroke-width="1.8"/>' +
      '<circle cx="160" cy="163" r="68" fill="#235C69" opacity=".14"/>' +
      '<circle cx="160" cy="163" r="68" fill="none" stroke="#235C69" stroke-width="2"/>' +
      '<line x1="92" y1="142" x2="228" y2="142" stroke="#A53F2B" stroke-width="1.2" stroke-dasharray="4 4"/>' +
      '<line x1="92" y1="184" x2="228" y2="184" stroke="#A53F2B" stroke-width="1.2" stroke-dasharray="4 4"/>' +
      '<line x1="160" y1="163" x2="216" y2="163" stroke="#A53F2B" stroke-width="1.4"/>' +
      '<text x="176" y="156" class="hist-art-caption">r</text>' +
      '<text x="36" y="44" class="hist-art-caption">球 : 圆柱 = 2 : 3</text>' +
      '<text x="212" y="294" class="hist-art-caption">切片</text></svg>';
  }
  if (id === 'coords') {
    var grid = '';
    for (var gi = 0; gi <= 6; gi++) {
      var gp = 52 + gi * 36;
      grid += '<line x1="' + gp + '" y1="52" x2="' + gp + '" y2="268" stroke="currentColor" stroke-width=".7" opacity=".22"/>' +
        '<line x1="52" y1="' + gp + '" x2="268" y2="' + gp + '" stroke="currentColor" stroke-width=".7" opacity=".22"/>';
    }
    return '<svg viewBox="0 0 320 320" focusable="false">' +
      '<rect x="12" y="12" width="296" height="296" rx="26" fill="none" class="hist-art-frame"/>' + grid +
      '<line x1="40" y1="268" x2="280" y2="268" stroke="currentColor" stroke-width="1.8"/>' +
      '<line x1="52" y1="40" x2="52" y2="284" stroke="currentColor" stroke-width="1.8"/>' +
      '<line x1="76" y1="286" x2="244" y2="70" stroke="#A53F2B" stroke-width="2"/>' +
      '<line x1="112" y1="268" x2="112" y2="178" stroke="#235C69" stroke-width="1" stroke-dasharray="3 3"/>' +
      '<line x1="52" y1="178" x2="112" y2="178" stroke="#235C69" stroke-width="1" stroke-dasharray="3 3"/>' +
      '<circle cx="112" cy="178" r="5" fill="#235C69"/>' +
      '<text x="120" y="196" class="hist-art-caption">(x, y)</text>' +
      '<text x="258" y="290" class="hist-art-caption">x</text>' +
      '<text x="36" y="52" class="hist-art-caption">y</text>' +
      '<text x="36" y="292" class="hist-art-caption">位置 → 关系</text></svg>';
  }
  return '<svg viewBox="0 0 320 320" focusable="false">' +
    '<rect x="12" y="12" width="296" height="296" rx="26" fill="none" class="hist-art-frame"/>' +
    '<circle cx="160" cy="160" r="108" fill="none" stroke="currentColor" stroke-width="2"/>' +
    '<polygon points="160,52 254,106 254,214 160,268 66,214 66,106" fill="none" stroke="#A53F2B" stroke-width="2"/>' +
    '<polygon points="160,32 181,52 238,52 262,76 286,106 266,129 288,160 266,191 286,214 262,244 238,269 208,286 160,288 112,286 82,269 58,244 34,214 54,191 32,160 54,129 34,106 58,76 82,52 112,32 139,52" fill="none" stroke="#235C69" stroke-width="1.4" opacity=".85"/>' +
    '<line x1="160" y1="160" x2="268" y2="160" stroke="currentColor" stroke-width="1" stroke-dasharray="4 4" opacity=".8"/>' +
    '<circle cx="160" cy="160" r="4" fill="currentColor"/>' +
    '<text x="200" y="152" class="hist-art-text">r</text>' +
    '<text x="46" y="42" class="hist-art-caption">π</text>' +
    '<text x="220" y="294" class="hist-art-caption">直 · 曲</text></svg>';
}

function renderHero() {
  document.title = STORY.title + ' · 数学文明史 · K-12 数学图谱';
  el('hero-no').textContent = STORY.no;
  el('hero-title').textContent = STORY.title;
  el('hero-sub').textContent = STORY.subtitle;
  el('hero-hook').textContent = STORY.hook;
  el('hero-art').innerHTML = heroArtHtml(STORY.id);
  el('hero-tags').innerHTML = STORY.tags.map(function (t) {
    return '<span>' + esc(t) + '</span>';
  }).join('') + '<span>' + esc(STORY.era) + '</span>';
}

function renderStoryNav() {
  var box = el('story-nav');
  box.innerHTML = HISTORY.stories.map(function (s) {
    var ui = s.ui || { glyph: '稿' };
    var on = s.id === state.story;
    return '<button type="button" class="hist-story-card' + (on ? ' is-on' : '') +
      '" data-story="' + esc(s.id) + '" aria-pressed="' + (on ? 'true' : 'false') + '">' +
      '<span class="hist-story-glyph" aria-hidden="true">' + esc(ui.glyph) + '</span>' +
      '<span class="hist-story-copy"><em>' + esc(s.no) + '</em><strong>' + esc(s.title) + '</strong><small>' +
      esc(s.tags.join(' · ')) + '</small></span></button>';
  }).join('');
  box.querySelectorAll('[data-story]').forEach(function (b) {
    b.addEventListener('click', function () { selectStory(b.getAttribute('data-story'), true); });
  });
}

function selectStory(id, updateUrl) {
  if (!storyById(id)) return;
  state.story = id;
  STORY = storyById(id);
  if (updateUrl) {
    try { history.pushState(null, '', '#story=' + id + '&grade=' + state.grade); } catch (e) {}
  }
  renderHero();
  renderStoryNav();
  renderGradeTabs();
  renderGrade();
  renderLabSection();
  renderTimelineAndQuestion();
  renderPeople();
  renderSources();
  if (updateUrl) {
    try { el('story').scrollIntoView({ behavior: 'smooth', block: 'start' }); } catch (e) { el('story').scrollIntoView(); }
  }
}

/* ---------- 分段阅读 ---------- */
function renderGradeTabs() {
  var tabs = el('grade-tabs');
  tabs.innerHTML = ['p', 'j', 's'].map(function (g) {
    var m = GRADE_META[g], on = g === state.grade;
    return '<button type="button" role="tab" class="hist-grade-tab' + (on ? ' is-on' : '') +
      '" id="grade-tab-' + g + '" data-grade="' + g + '" aria-selected="' + (on ? 'true' : 'false') +
      '" aria-controls="grade-text"><strong>' + m.label + '</strong><span>' + m.sub + '</span></button>';
  }).join('');
  tabs.querySelectorAll('[data-grade]').forEach(function (b) {
    b.addEventListener('click', function () {
      var g = b.getAttribute('data-grade');
      if (!GRADE_META[g] || g === state.grade) return;
      state.grade = g;
      try { history.replaceState(null, '', '#story=' + state.story + '&grade=' + g); } catch (e) {}
      renderGradeTabs(); renderGrade(); renderLabExplain();
      if (STORY.id === 'triangle') renderTriangleSide();
    });
  });
}

function renderGrade() {
  var g = state.grade, m = GRADE_META[g];
  var box = el('grade-text');
  box.setAttribute('aria-labelledby', 'grade-tab-' + g);
  box.innerHTML = (STORY.grades[g] || []).map(function (p) {
    return '<p>' + esc(p) + '</p>';
  }).join('');
  el('grade-purpose').innerHTML = '<span class="hist-kicker">' + esc(m.label) + '</span><p>' + esc(m.purpose) + '</p>';
}

function renderLabExplain() {
  var box = el('lab-explain');
  if (!box) return;
  box.innerHTML = (STORY.ui && STORY.ui.labExplain && STORY.ui.labExplain[state.grade]) || '';
}

/* ---------- 关联知识节点 / 时间轴 / 留给你的问题 ---------- */
function renderRelated() {
  var box = el('related-nodes');
  if (!box) return;
  var nodes = STORY.nodes.filter(function (k) { return !!NODES[k]; });
  box.innerHTML = '<span class="hist-related-title">把故事接回知识图谱</span>' + nodes.map(function (k) {
    var it = NODES[k];
    return '<a class="hist-node-link" href="' + STAGE_FILE[it.st] + '#open=' + encodeURIComponent(it.id) + '">' +
      '<em>' + STAGE_NAME[it.st] + ' · ' + esc(it.v) + '</em><strong>' + esc(it.t) + '</strong><span>打开原课 →</span></a>';
  }).join('');
}

function renderTimelineAndQuestion() {
  var ui = STORY.ui || {};
  el('timeline-kicker').textContent = ui.timelineKicker || '跨越时间的细线';
  el('timeline-title').textContent = ui.timelineTitle || '同一个问题，走了很久';
  el('timeline-sub').textContent = ui.timelineSub || '';
  el('question-label').textContent = ui.questionLabel || '留给你的问题';
  el('question-text').textContent = ui.questionText || '';
  el('question-small').textContent = ui.questionSmall || '';
  var box = el('timeline');
  box.innerHTML = (STORY.timeline || []).map(function (t, i) {
    return '<article class="hist-time-item">' +
      '<span class="hist-time-index">' + String(i + 1).padStart(2, '0') + '</span>' +
      '<span class="hist-time-when">' + esc(t.when) + '</span>' +
      '<span class="hist-time-place">' + esc(t.place) + ' · ' + esc(t.who) + '</span>' +
      '<h3>' + esc(t.title) + '</h3><p>' + esc(t.text) + '</p>' +
      (t.source && SOURCES[t.source] ? '<a class="hist-time-source" href="#source=' + esc(t.source) + '">看这条的出处 →</a>' : '') +
      '</article>';
  }).join('');
}

/* ---------- 实验一：同时割圆 ---------- */
function polyPoints(n, radius, start, cx) {
  var pts = [];
  var center = cx == null ? 160 : cx;
  for (var k = 0; k < n; k++) {
    var a = start + k * 2 * Math.PI / n;
    pts.push((center + radius * Math.cos(a)).toFixed(2) + ',' + (160 + radius * Math.sin(a)).toFixed(2));
  }
  return pts.join(' ');
}
function bounds(n) { return { low: n * Math.sin(Math.PI / n), high: n * Math.tan(Math.PI / n) }; }

function circleLabHtml() {
  return '<div class="hist-label-row"><span class="hist-prov is-adapt">情境改编</span><span>现代教学互动实验 · 不是历史界面的复原</span></div>' +
    '<div class="hist-sec-head"><div><span class="hist-kicker">先动手，再下结论</span><h2 id="lab-title">发现现场：同时割圆</h2></div><p>同一条边数滑块，同时带动左右的阿基米德与刘徽。拖动它，看两边怎样一步步靠近同一个数。</p></div>' +
    '<div class="hist-lab-grid">' +
      '<article class="hist-stage-card"><header class="hist-stage-head"><div><span class="hist-stage-civ">古希腊 · 叙拉古</span><h3>阿基米德</h3></div><span class="hist-method-tag">内外夹逼</span></header>' +
        '<div class="hist-svg-box"><svg id="hist-svg-arch" viewBox="0 0 320 320" role="img" aria-labelledby="arch-svg-title arch-svg-desc"><title id="arch-svg-title">阿基米德割圆模拟</title><desc id="arch-svg-desc"></desc><circle class="hist-circle" cx="160" cy="160" r="112"></circle><polygon id="arch-outer" class="hist-poly-outer" points=""></polygon><polygon id="arch-inner" class="hist-poly-inner" points=""></polygon><circle class="hist-center-dot" cx="160" cy="160" r="3.5"></circle></svg></div>' +
        '<div class="hist-readout"><div><span>边数 n</span><b id="arch-n">6</b></div><div><span>内接周长 / 直径</span><b id="arch-low">3.000000000</b></div><div><span>外切周长 / 直径</span><b id="arch-high">3.464101615</b></div></div>' +
        '<p class="hist-bound-line"><span id="arch-low-2"></span> &lt; π &lt; <span id="arch-high-2"></span></p>' +
        '<p class="hist-stage-caption">圆里的正多边形从里面量，圆外的正多边形从外面量，圆被夹在两者之间。</p></article>' +
      '<article class="hist-stage-card is-liu"><header class="hist-stage-head"><div><span class="hist-stage-civ">中国 · 三国魏</span><h3>刘徽</h3></div><span class="hist-method-tag">内接细分</span></header>' +
        '<div class="hist-svg-box"><svg id="hist-svg-liu" viewBox="0 0 320 320" role="img" aria-labelledby="liu-svg-title liu-svg-desc"><title id="liu-svg-title">刘徽割圆模拟</title><desc id="liu-svg-desc"></desc><circle class="hist-circle" cx="160" cy="160" r="112"></circle><polygon id="liu-inner" class="hist-poly-inner" points=""></polygon><circle class="hist-center-dot" cx="160" cy="160" r="3.5"></circle></svg></div>' +
        '<div class="hist-readout"><div><span>边数 n</span><b id="liu-n">6</b></div><div><span>内接周长 / 直径</span><b id="liu-low">3.000000000</b></div><div><span>与 π 的距离</span><b id="liu-gap">0.141592654</b></div></div>' +
        '<p class="hist-bound-line"><span id="liu-low-2"></span> &lt; π</p>' +
        '<p class="hist-stage-caption">刘徽从圆内接正六边形出发，不断把边数加倍；割得越细，留下的圆边外部分越少。</p></article>' +
    '</div>' +
    '<div class="hist-controls"><label class="hist-slider-label" for="side-range">调整边数 <span>6 → 3072</span></label><input id="side-range" type="range" min="0" max="9" step="1" value="0" aria-label="调整正多边形边数"><div class="hist-steps" id="side-steps" role="group" aria-label="快捷边数"></div></div>' +
    '<div class="hist-result-band" aria-live="polite"><span class="hist-result-label">此刻的夹逼带宽度</span><strong id="gap-band">0.464101615</strong><span class="hist-result-note" id="gap-note"></span></div>' +
    '<div class="hist-quiz" id="hist-quiz"><p><strong>先猜一猜：</strong>边数从 6 增加到 12，圆内接正多边形的周长（直径固定为 1）会怎样变化？</p><div class="hist-quiz-btns"><button type="button" data-answer="grow">变大</button><button type="button" data-answer="shrink">变小</button><button type="button" data-answer="same">不变</button></div><p class="hist-quiz-feedback" id="quiz-feedback" aria-live="polite"></p></div>' +
    '<div class="hist-explain" id="lab-explain"></div>' +
    '<p class="hist-lab-footnote">说明：图中的内接、外切数值由现代浏览器按直径 1 算出，用来比较两条逼近路径；它不是阿基米德或刘徽的原始计算记录。阿基米德在《圆的度量》中给出的有理数界是 223/71 &lt; π &lt; 22/7。</p>';
}

function renderCircleLab() {
  var n = state.sides;
  var archInner = el('arch-inner'), archOuter = el('arch-outer'), liuInner = el('liu-inner');
  if (!archInner) return;
  var innerPts = polyPoints(n, SVG_R, -Math.PI / 2);
  archInner.setAttribute('points', innerPts);
  archOuter.setAttribute('points', polyPoints(n, SVG_R / Math.cos(Math.PI / n), -Math.PI / 2 - Math.PI / n));
  liuInner.setAttribute('points', innerPts);
  archInner.setAttribute('data-sides', n);
  archOuter.setAttribute('data-sides', n);
  liuInner.setAttribute('data-sides', n);
  var b = bounds(n), gap = b.high - b.low;
  el('arch-n').textContent = n;
  el('liu-n').textContent = n;
  el('arch-low').textContent = el('arch-low-2').textContent = format9(b.low);
  el('arch-high').textContent = el('arch-high-2').textContent = format9(b.high);
  el('liu-low').textContent = el('liu-low-2').textContent = format9(b.low);
  el('liu-gap').textContent = format9(Math.PI - b.low);
  el('gap-band').textContent = format9(gap);
  el('arch-svg-desc').textContent = '直径 1 的圆；圆内接正 ' + n + ' 边形和圆外切正 ' + n + ' 边形，圆被夹在两者之间。';
  el('liu-svg-desc').textContent = '直径 1 的圆；圆内接正 ' + n + ' 边形，边数越多越贴近圆周。';
  el('gap-note').textContent = n >= 3072 ? '已经夹得很窄了：π ≈ 3.141592654，正好躺在这条带子里。' : (n >= 96 ? '边数还在加倍，带子继续变窄，但它始终包含 π。' : '边数还少，带子比较宽；继续把边数加倍试试。');
  var range = el('side-range');
  range.value = String(STEPS.indexOf(n));
  range.setAttribute('aria-valuetext', '正 ' + n + ' 边形');
  document.querySelectorAll('#side-steps [data-n]').forEach(function (btn) {
    var on = +btn.getAttribute('data-n') === n;
    btn.classList.toggle('is-on', on);
    btn.setAttribute('aria-pressed', on ? 'true' : 'false');
  });
}
function setSides(n) {
  if (STEPS.indexOf(n) < 0 || n === state.sides) return;
  state.sides = n;
  renderCircleLab();
}
function initCircleControls() {
  var stepsBox = el('side-steps');
  stepsBox.innerHTML = STEPS.map(function (n) {
    return '<button type="button" data-n="' + n + '" aria-pressed="false">' + n + '</button>';
  }).join('');
  stepsBox.querySelectorAll('[data-n]').forEach(function (b) {
    b.addEventListener('click', function () { setSides(+b.getAttribute('data-n')); });
  });
  el('side-range').addEventListener('input', function (e) {
    setSides(STEPS[Math.max(0, Math.min(STEPS.length - 1, +e.target.value))]);
  });
  el('hist-quiz').querySelectorAll('[data-answer]').forEach(function (b) {
    b.addEventListener('click', function () {
      var a = b.getAttribute('data-answer'), ok = a === 'grow';
      el('hist-quiz').querySelectorAll('[data-answer]').forEach(function (x) {
        x.classList.toggle('is-correct', x === b && ok);
        x.classList.toggle('is-wrong', x === b && !ok);
      });
      el('quiz-feedback').textContent = ok
        ? '猜对了。内接正 n 边形的周长是 n·sin(π/n)：6 边形正好是 3，12 边形约为 3.1058，确实变大了。它从下面一点点靠近 π。'
        : '再想一想：把正六边形每条边所对的弧平分，会多出一个顶点向外顶，周长会变小吗？可以先拖动滑块，比较 6 与 12 的“内接周长 / 直径”。';
    });
  });
}

/* ---------- 实验二：海岛测量台 ---------- */
function islandLabHtml() {
  return '<div class="hist-label-row"><span class="hist-prov is-adapt">情境改编</span><span>现代课堂尺度 · 不是《海岛算经》原始单位与器材的复原</span></div>' +
    '<div class="hist-sec-head"><div><span class="hist-kicker">两根标杆，两次后退</span><h2 id="lab-title">发现现场：海岛测量台</h2></div><p>把远处山顶当作目标，在平坦岸边立两根等高标尺。拖动滑块改变表距与两次后退距离，观察两条视线何时会在前方山顶相遇。</p></div>' +
    '<div class="hist-lab-grid island-layout">' +
      '<article class="hist-stage-card island-board"><header class="hist-stage-head"><div><span class="hist-stage-civ">侧视示意图 · 非按真实比例</span><h3>岸边测望</h3></div><span class="hist-method-tag">重差</span></header>' +
        '<div class="island-svg-box"><svg id="island-svg" viewBox="0 0 680 300" role="img" aria-labelledby="island-svg-title island-svg-desc"><title id="island-svg-title">海岛测量示意图</title><desc id="island-svg-desc"></desc><g id="island-scene"></g></svg></div></article>' +
      '<aside class="hist-stage-card island-panel"><header class="hist-stage-head"><div><span class="hist-stage-civ">读数与变量</span><h3>把差量放大</h3></div><span class="hist-method-tag">D 与 H</span></header>' +
        '<div class="hist-readout"><div><span>前表到山 D</span><b id="island-D">16.00 米</b></div><div><span>山高 H</span><b id="island-H">10.00 米</b></div><div><span>后退距离差 b − a</span><b id="island-diff">2 米</b></div></div>' +
        '<p class="hist-bound-line" id="island-formula"></p></aside>' +
    '</div>' +
    '<div class="hist-controls island-controls">' +
      '<label class="hist-slider-row" for="island-d"><span>两表间距 d</span><b id="island-d-val">8 米</b></label><input id="island-d" type="range" min="4" max="12" step="1" value="8">' +
      '<label class="hist-slider-row" for="island-a"><span>前表后退 a</span><b id="island-a-val">4 米</b></label><input id="island-a" type="range" min="1" max="8" step="1" value="4">' +
      '<label class="hist-slider-row" for="island-b"><span>后表后退 b</span><b id="island-b-val">6 米</b></label><input id="island-b" type="range" min="1" max="10" step="1" value="6">' +
      '<p class="hist-slider-note">两根表高都固定为 2 米。令后表比前表多退一些（b &gt; a），再观察山顶位置。</p>' +
    '</div>' +
    '<div class="hist-result-band" aria-live="polite"><span class="hist-result-label">测量结果</span><strong id="island-result-main">前表到山 16.00 米 · 山高 10.00 米</strong><span class="hist-result-note" id="island-result-note"></span></div>' +
    '<div class="hist-explain" id="lab-explain"></div>' +
    '<p class="hist-lab-footnote">说明：现代课堂模拟取等高标杆 h=2 米，把地面视为水平直线、观察者眼睛贴地，忽略地球曲率、大气折射和测量误差。历史原题用「表高 3 丈、两表相距 1000 步、后退 123 步与 127 步」，页面的米制数据是为理解重差公式而缩放的。</p>';
}

function renderIslandScene() {
  var s = state.island;
  var d = s.d, a = s.a, b = s.b, h = s.h;
  var valid = b > a;
  var D = valid ? a * d / (b - a) : 0;
  var H = valid ? h + h * d / (b - a) : 0;
  var W = 680, groundY = 248, topY = 24, left = 30, right = 650;
  var span = valid ? (D + d + b) : (d * 2.4 + b);
  var worldMin = -(d + b) - span * 0.08;
  var worldMax = (valid ? D : d * 2.4) + span * 0.16;
  function sx(x) { return left + (x - worldMin) / (worldMax - worldMin) * (right - left); }
  var worldYMax = valid ? H : Math.max(h * (worldMax + a) / a, h * (worldMax + d + b) / b) * 1.08;
  function sy(y) { return groundY - y / worldYMax * (groundY - topY); }
  var shore = sx(0);
  var parts = [];
  parts.push('<rect class="island-sea" x="' + shore.toFixed(1) + '" y="' + (groundY - 4) + '" width="' + (W - shore).toFixed(1) + '" height="8" rx="3"></rect>');
  parts.push('<path class="island-wave" d="M' + (shore + 14).toFixed(1) + ' ' + (groundY + 22) + ' q12 -6 24 0 t24 0 t24 0 t24 0 t24 0 t24 0"></path>');
  parts.push('<line class="island-ground" x1="16" y1="' + groundY + '" x2="' + shore.toFixed(1) + '" y2="' + groundY + '"></line>');
  var bx = valid ? sx(D) : null, by = valid ? sy(H) : null;
  if (valid) {
    var half = Math.min(76, Math.max(36, (right - bx + 10)));
    parts.push('<polygon class="island-hill" points="' + (bx - half).toFixed(1) + ',' + groundY + ' ' + bx.toFixed(1) + ',' + by.toFixed(1) + ' ' + (bx + half).toFixed(1) + ',' + groundY + '"></polygon>');
    parts.push('<polygon class="island-snow" points="' + bx.toFixed(1) + ',' + by.toFixed(1) + ' ' + (bx - 14).toFixed(1) + ',' + (by + (groundY - by) * 0.19).toFixed(1) + ' ' + bx.toFixed(1) + ',' + (by + (groundY - by) * 0.15).toFixed(1) + ' ' + (bx + 14).toFixed(1) + ',' + (by + (groundY - by) * 0.19).toFixed(1) + '"></polygon>');
    parts.push('<line class="island-sight" x1="' + sx(-a).toFixed(1) + '" y1="' + groundY + '" x2="' + bx.toFixed(1) + '" y2="' + by.toFixed(1) + '"></line>');
    parts.push('<line class="island-sight is-two" x1="' + sx(-d - b).toFixed(1) + '" y1="' + groundY + '" x2="' + bx.toFixed(1) + '" y2="' + by.toFixed(1) + '"></line>');
    parts.push('<text class="island-label is-strong" x="' + bx.toFixed(1) + '" y="' + Math.max(16, by - 9).toFixed(1) + '" text-anchor="middle">山顶 S</text>');
  } else {
    var yX = sy(h * (worldMax + a) / a);
    var yY = sy(h * (worldMax + d + b) / b);
    parts.push('<line class="island-sight is-warn" x1="' + sx(-a).toFixed(1) + '" y1="' + groundY + '" x2="' + right.toFixed(1) + '" y2="' + yX.toFixed(1) + '"></line>');
    parts.push('<line class="island-sight is-two is-warn" x1="' + sx(-d - b).toFixed(1) + '" y1="' + groundY + '" x2="' + right.toFixed(1) + '" y2="' + yY.toFixed(1) + '"></line>');
    parts.push('<text class="island-label is-warn" x="' + (right - 24).toFixed(1) + '" y="34" text-anchor="end">两条视线在岸前不会相遇</text>');
  }
  var p1x = sx(0), p2x = sx(-d), poleTop = sy(h);
  parts.push('<line class="island-pole" x1="' + p1x.toFixed(1) + '" y1="' + groundY + '" x2="' + p1x.toFixed(1) + '" y2="' + poleTop.toFixed(1) + '"></line>');
  parts.push('<line class="island-pole" x1="' + p2x.toFixed(1) + '" y1="' + groundY + '" x2="' + p2x.toFixed(1) + '" y2="' + poleTop.toFixed(1) + '"></line>');
  parts.push('<circle class="island-pole-dot" cx="' + p1x.toFixed(1) + '" cy="' + poleTop.toFixed(1) + '" r="3"></circle>');
  parts.push('<circle class="island-pole-dot" cx="' + p2x.toFixed(1) + '" cy="' + poleTop.toFixed(1) + '" r="3"></circle>');
  parts.push('<text class="island-label" x="' + p2x.toFixed(1) + '" y="' + Math.max(18, poleTop - 10).toFixed(1) + '" text-anchor="middle">后表</text>');
  parts.push('<text class="island-label" x="' + p1x.toFixed(1) + '" y="' + Math.max(18, poleTop - 10).toFixed(1) + '" text-anchor="middle">前表</text>');
  var xX = sx(-a), xY = sx(-d - b);
  parts.push('<circle class="island-person" cx="' + xX.toFixed(1) + '" cy="' + groundY + '" r="4"></circle>');
  parts.push('<circle class="island-person" cx="' + xY.toFixed(1) + '" cy="' + groundY + '" r="4"></circle>');
  parts.push('<text class="island-label" x="' + xX.toFixed(1) + '" y="' + (groundY + 22) + '" text-anchor="middle">甲</text>');
  parts.push('<text class="island-label" x="' + xY.toFixed(1) + '" y="' + (groundY + 22) + '" text-anchor="middle">乙</text>');
  el('island-scene').innerHTML = parts.join('');
}

function renderIslandLab() {
  var s = state.island;
  if (!el('island-svg')) return;
  ['d', 'a', 'b'].forEach(function (k) {
    el('island-' + k).value = String(s[k]);
    el('island-' + k + '-val').textContent = s[k] + ' 米';
  });
  var valid = s.b > s.a;
  var diff = s.b - s.a;
  el('island-diff').textContent = diff + ' 米';
  if (valid) {
    var D = s.a * s.d / diff, H = s.h + s.h * s.d / diff;
    el('island-D').textContent = format2(D) + ' 米';
    el('island-H').textContent = format2(H) + ' 米';
    el('island-formula').textContent = 'D = a·d/(b−a) = ' + s.a + '×' + s.d + ' / (' + s.b + '−' + s.a + ') = ' + format2(D) + ' 米；H = h + h·d/(b−a) = 2 + 2×' + s.d + ' / ' + diff + ' = ' + format2(H) + ' 米';
    el('island-result-main').textContent = '前表到山 ' + format2(D) + ' 米 · 山高 ' + format2(H) + ' 米';
    el('island-result-note').textContent = '后表比前表多退 ' + diff + ' 米。两条视线分别穿过前表顶端与后表顶端，最后在山顶相遇。';
    el('island-svg-desc').textContent = '岸上有前后两根等高标杆，甲乙分别站在它们后面；两条视线分别穿过表顶并在右侧山顶相交。';
  } else {
    el('island-D').textContent = '—';
    el('island-H').textContent = '—';
    el('island-formula').textContent = 'b − a = ' + s.b + ' − ' + s.a + ' = ' + diff + '。需要 b > a，让后表多退一些；否则两条视线在表的前方不会相交。';
    el('island-result-main').textContent = '两条视线不相交';
    el('island-result-note').textContent = '把后表后退的距离 b 调大，直到它比前表后退距离 a 更远。';
    el('island-svg-desc').textContent = '后表与前表后退距离不满足 b 大于 a，两条视线在右前方不交于一点。';
  }
  renderIslandScene();
}

function initIslandControls() {
  ['d', 'a', 'b'].forEach(function (k) {
    el('island-' + k).addEventListener('input', function (e) {
      state.island[k] = +e.target.value;
      renderIslandLab();
    });
  });
}

/* ---------- 实验三：让数字三角形长出来 ---------- */
function triangleLabHtml() {
  return '<div class="hist-label-row"><span class="hist-prov is-adapt">情境改编</span><span>现代互动实验 · 数字由浏览器按加法规则实时计算</span></div>' +
    '<div class="hist-sec-head"><div><span class="hist-kicker">先填数字，再找规律</span><h2 id="lab-title">发现现场：让数字三角形长出来</h2></div><p>先补上最后一行两个问号，再点任意一个数字，看看它由哪两个数相加得到。然后切换观察角度，找出行和、组合数、二项式展开的秘密。</p></div>' +
    '<div class="hist-triangle-layout">' +
      '<div class="hist-triangle-board"><div id="triangle-grid" class="hist-triangle-grid" role="group" aria-label="数字三角形"></div><p id="triangle-hint" class="hist-triangle-hint" aria-live="polite">先补出两个空：每个空都等于上一行肩上两个数的和。</p></div>' +
      '<aside class="hist-triangle-side"><div class="hist-triangle-modes" role="group" aria-label="换一个观察角度"><button type="button" data-tmode="add" class="is-on">看加法</button><button type="button" data-tmode="sum">看行和</button><button type="button" data-tmode="combo">看组合与展开</button></div><div class="hist-explain" id="triangle-explain"></div>' +
        '<div class="hist-quiz hist-triangle-quiz" id="triangle-quiz"><p id="tri-quiz-q"><strong>动手填一填：</strong>第 6 行（从上往下数）是 1、5、？、？、5、1。两个空分别该填什么？</p><div class="hist-quiz-btns"><button type="button" id="tri-check">检查并长出下一行</button><button type="button" id="tri-reset">重新来</button></div><p class="hist-quiz-feedback" id="triangle-feedback" aria-live="polite"></p></div>' +
      '</aside>' +
    '</div>' +
    '<div class="hist-explain" id="lab-explain"></div>' +
    '<p class="hist-lab-footnote">说明：数字三角形按“上一行相邻两数相加”的规则由现代网页生成。中国传统的数表用算筹或文字排布，记法与今天的数字、C(n,k) 和幂记号不同；本实验用现代形式帮助观察规律。</p>';
}

function triangleSideHtml(mode) {
  var g = state.grade;
  if (mode === 'sum') {
    if (g === 'p') return '<strong>行和秘密</strong><p>把每一行的数加起来：1、2、4、8、16、32……每一行都是上一行的 2 倍。第 n 行（从第 0 行开始数）的和是 2ⁿ。</p>';
    return '<strong>行和与子集</strong><p>令 a=b=1，二项式展开 (a+b)ⁿ 的系数和就是 Σ C(n,k)=2ⁿ。也可以看成一个 n 元集合共有 2ⁿ 个子集：按选 k 个元素分类，每类有 C(n,k) 个。</p>';
  }
  if (mode === 'combo') {
    if (g === 'p') return '<strong>选东西的秘密</strong><p>从 5 个不同物品里选 0、1、2、3、4、5 个，选法数依次是 1、5、10、10、5、1——正好是第 5 行！这张表还在帮我们数“有多少种选法”。</p>';
    if (g === 'j') return '<strong>组合数与二项式</strong><p>第 n 行第 k 个数 C(n,k) 是从 n 个不同对象里选 k 个的方法数；它也是 (a+b)ⁿ 展开式中 aⁿ⁻ᵏbᵏ 的系数。例如第 5 行 1、5、10、10、5、1 就是 (a+b)⁵ 的系数。</p>';
    return '<strong>同一系数的三种身份</strong><p>C(n,k) 同时是二项式系数、组合数和网格最短路径数；恒等式 Σ C(n,k)=2ⁿ 可令 (1+x)ⁿ 中 x=1 得到。数字三角形把代数和计数缝在了一起。</p>';
  }
  if (g === 'p') return '<strong>加法秘密</strong><p>点一个中间的数，看它肩上两个数。每个数都等于上一行相邻两数的和，所以只要会加法，就能从一行一直写出下一行。</p>';
  if (g === 'j') return '<strong>递推关系</strong><p>每个数由上一行相邻两数相加得到，所以如果上一行是 n−1，下一行就是 n；用现代记号就是 C(n,k)=C(n−1,k−1)+C(n−1,k)。</p>';
  return '<strong>递推的代数来源</strong><p>点一个数看它的两个“肩膀”。从 (1+x)ⁿ=(1+x)ⁿ⁻¹(1+x) 比较 xᵏ 的系数，立即得到 C(n,k)=C(n−1,k−1)+C(n−1,k)；边界 C(n,0)=C(n,n)=1。</p>';
}

function rowCellsHtml(r, revealed) {
  var row = PASCAL_ROWS[r];
  var cells = [];
  for (var k = 0; k < row.length; k++) {
    var masked = !revealed && r === 5 && (k === 2 || k === 3);
    if (masked) {
      var saved = state.triangle.inputs[r + ':' + k] || '';
      cells.push('<input type="number" inputmode="numeric" class="hist-tri-input" data-tri-input data-r="' + r + '" data-k="' + k + '" aria-label="第 6 行第 ' + (k + 1) + ' 个数" value="' + esc(saved) + '" placeholder="?">');
    } else {
      var val = row[k];
      cells.push('<button type="button" class="hist-tri-cell" data-r="' + r + '" data-k="' + k + '" data-value="' + val + '" data-combo="C(' + r + ',' + k + ')" aria-label="第 ' + (r + 1) + ' 行第 ' + (k + 1) + ' 个数：' + val + '"><span>' + val + '</span></button>');
    }
  }
  return '<div class="hist-tri-row" id="tri-row-' + r + '" data-row="' + r + '">' + cells.join('') + '</div>';
}

function renderTriangleGrid() {
  var grid = el('triangle-grid');
  if (!grid) return;
  var maxRow = state.triangle.revealed ? 6 : 5;
  var html = '';
  for (var r = 0; r <= maxRow; r++) html += rowCellsHtml(r, state.triangle.revealed);
  grid.innerHTML = html;
  grid.classList.toggle('is-sum', state.triangle.mode === 'sum');
  grid.classList.toggle('is-combo', state.triangle.mode === 'combo');
  if (state.triangle.revealed) {
    el('triangle-hint').textContent = '填对了！第 7 行出来了：1、6、15、20、15、6、1。点任意一个数，看它肩上的两个数。';
    if (el('tri-quiz-q')) el('tri-quiz-q').innerHTML = '<strong>已经填对：</strong>两个空都是 10，下一行 1、6、15、20、15、6、1 长出来了！';
    if (el('tri-check')) el('tri-check').hidden = true;
  } else {
    if (el('tri-quiz-q')) el('tri-quiz-q').innerHTML = '<strong>动手填一填：</strong>第 6 行（从上往下数）是 1、5、？、？、5、1。两个空分别该填什么？';
    if (el('tri-check')) el('tri-check').hidden = false;
  }
}

function renderTriangleSide() {
  var wrap = document.querySelector('.hist-triangle-modes');
  if (!wrap) return;
  wrap.querySelectorAll('[data-tmode]').forEach(function (b) {
    b.classList.toggle('is-on', b.getAttribute('data-tmode') === state.triangle.mode);
  });
  var exp = el('triangle-explain');
  if (exp) exp.innerHTML = triangleSideHtml(state.triangle.mode);
}

function applyTriangleHighlights() {
  var grid = el('triangle-grid');
  if (!grid) return;
  grid.querySelectorAll('.is-active, .is-parent').forEach(function (x) { x.classList.remove('is-active', 'is-parent'); });
  var act = state.triangle.active;
  if (!act || state.triangle.mode !== 'add') return;
  grid.querySelectorAll('[data-r="' + act.r + '"][data-k="' + act.k + '"]').forEach(function (x) { x.classList.add('is-active'); });
  if (act.r > 0) {
    [[act.r - 1, act.k - 1], [act.r - 1, act.k]].forEach(function (p) {
      grid.querySelectorAll('[data-r="' + p[0] + '"][data-k="' + p[1] + '"]').forEach(function (x) { x.classList.add('is-parent'); });
    });
  }
}

function renderTriangleLab() {
  if (!el('triangle-grid')) return;
  renderTriangleGrid();
  renderTriangleSide();
  applyTriangleHighlights();
  renderLabExplain();
}

function triangleHintFor(r, k, val) {
  if (r === 0) return '第一行只有一个数 1，它是一切的起点。';
  if (k === 0 || k === r) return '每一行最左端和最右端都是 1，它们只有一个“肩膀”。';
  var left = PASCAL_ROWS[r - 1][k - 1], right = PASCAL_ROWS[r - 1][k];
  return '第 ' + (r + 1) + ' 行第 ' + (k + 1) + ' 个数是 ' + val + '，它等于肩上的 ' + left + ' + ' + right + '。';
}

function initTriangleControls() {
  var grid = el('triangle-grid');
  grid.addEventListener('input', function (e) {
    var inp = e.target.closest('[data-tri-input]');
    if (inp) state.triangle.inputs[inp.getAttribute('data-r') + ':' + inp.getAttribute('data-k')] = inp.value;
  });
  grid.addEventListener('click', function (e) {
    var cell = e.target.closest('[data-r][data-k]');
    if (!cell || cell.tagName === 'INPUT') return;
    var r = +cell.getAttribute('data-r'), k = +cell.getAttribute('data-k'), val = cell.getAttribute('data-value');
    state.triangle.mode = 'add';
    state.triangle.active = { r: r, k: k };
    renderTriangleSide();
    applyTriangleHighlights();
    el('triangle-hint').textContent = triangleHintFor(r, k, val);
  });
  document.querySelectorAll('.hist-triangle-modes [data-tmode]').forEach(function (b) {
    b.addEventListener('click', function () {
      state.triangle.mode = b.getAttribute('data-tmode');
      if (state.triangle.mode !== 'add') state.triangle.active = null;
      renderTriangleSide();
      renderTriangleGrid();
      applyTriangleHighlights();
    });
  });
  el('tri-check').addEventListener('click', function () {
    var inputs = Array.prototype.slice.call(document.querySelectorAll('[data-tri-input]'));
    var vals = inputs.map(function (x) { return x.value.trim(); });
    if (vals.some(function (v) { return !/^[0-9]+$/.test(v); })) {
      el('triangle-feedback').textContent = '先把两个空都填上整数，再检查。';
      return;
    }
    if (+vals[0] === 10 && +vals[1] === 10) {
      state.triangle.revealed = true;
      state.triangle.active = null;
      state.triangle.mode = 'add';
      state.triangle.inputs = {};
      renderTriangleGrid(); renderTriangleSide(); applyTriangleHighlights();
      el('triangle-feedback').textContent = '填对了！4+6=10，6+4=10。再看下一行：10+10=20，三角形又长高了一行。';
    } else {
      inputs.forEach(function (x) { x.classList.toggle('is-wrong', +x.value !== 10); });
      el('triangle-feedback').textContent = '再想一想：左边空位肩上是 4 和 6，右边空位肩上是 6 和 4。分别把它们相加，会得到什么？';
    }
  });
  el('tri-reset').addEventListener('click', function () {
    state.triangle.revealed = false;
    state.triangle.active = null;
    state.triangle.mode = 'add';
    state.triangle.inputs = {};
    renderTriangleGrid(); renderTriangleSide(); applyTriangleHighlights();
    el('triangle-feedback').textContent = '';
  });
  renderTriangleSide();
  applyTriangleHighlights();
}

/* ---------- 实验五：把割线推成切线 ---------- */
function tangentLabHtml() {
  return '<div class="hist-label-row"><span class="hist-prov is-adapt">情境改编</span><span>现代互动实验 · 坐标、函数与极限记号均为今日教学表达</span></div>' +
    '<div class="hist-sec-head"><div><span class="hist-kicker">把第二个点挪近</span><h2 id="lab-title">发现现场：把割线推成切线</h2></div><p>在 y=x² 上固定 P，拖动 Q 与 P 的水平距离 h，看割线绕着 P 转动，斜率 2x+h 怎样一步步贴近切线斜率 2x。</p></div>' +
    '<div class="hist-controls tangent-controls">' +
      '<label class="hist-slider-row" for="tan-x">切点横坐标 x <b id="tan-x-val">0.8</b></label><input id="tan-x" type="range" min="-1.5" max="1.5" step="0.1" value="0.8">' +
      '<label class="hist-slider-row" for="tan-h">水平步长 h <b id="tan-h-val">1.00</b></label><input id="tan-h" type="range" min="0.01" max="1" step="0.01" value="1">' +
      '<div class="hist-steps" id="tan-steps" role="group" aria-label="快捷步长"><button type="button" data-h="1">1</button><button type="button" data-h="0.5">0.5</button><button type="button" data-h="0.2">0.2</button><button type="button" data-h="0.1">0.1</button><button type="button" data-h="0.01">0.01</button><button type="button" data-x="0">x=0 切线水平</button></div>' +
    '</div>' +
    '<div class="hist-lab-grid tangent-layout">' +
      '<article class="hist-stage-card"><header class="hist-stage-head"><div><span class="hist-stage-civ">现代坐标 · y = x²</span><h3>割线与切线</h3></div><span class="hist-method-tag">h → 0</span></header>' +
        '<div class="tangent-svg-box"><svg id="tan-svg" viewBox="0 0 520 310" role="img" aria-labelledby="tan-svg-title tan-svg-desc"><title id="tan-svg-title">抛物线割线逼近切线示意</title><desc id="tan-svg-desc"></desc><g id="tan-scene"></g></svg></div>' +
        '<p class="hist-stage-caption">赤陶色是割线 PQ，深青色虚线是过 P 的切线；h 越小，两条线越难分辨。</p></article>' +
      '<aside class="hist-stage-card"><header class="hist-stage-head"><div><span class="hist-stage-civ">读数与差的消去</span><h3>2x+h 离 2x 有多远</h3></div><span class="hist-method-tag">斜率</span></header>' +
        '<div class="hist-readout"><div><span>割线斜率</span><b id="tan-sec">2.60</b></div><div><span>切线斜率 2x</span><b id="tan-tan">1.60</b></div><div><span>相差 h</span><b id="tan-gap">1.00</b></div></div>' +
        '<p class="hist-bound-line" id="tan-formula"></p>' +
        '<p class="hist-stage-caption" id="tan-fermat"></p></aside>' +
    '</div>' +
    '<div class="hist-result-band" aria-live="polite"><span class="hist-result-label">当 h 越来越小</span><strong id="tan-result-main">割线斜率 2.60 → 切线斜率 1.60</strong><span class="hist-result-note" id="tan-result-note"></span></div>' +
    '<div class="hist-explain" id="lab-explain"></div>' +
    '<p class="hist-lab-footnote">说明：费马约 1636 年的手稿用几何与「拟等法」处理具体曲线，没有使用 y=x² 的函数记号或 h→0 的极限语言；本实验借最简单的抛物线把这一步可视化，不代表历史界面的复原。滑块支持方向键微调，Shift+方向键可加速。</p>';
}
function tanPt(x, y) {
  return { x: 260 + x * 90, y: 268 - y * 46 };
}
function renderTangentLab() {
  if (!el('tan-scene')) return;
  var x = state.tangent.x, h = state.tangent.h;
  var px = x, py = x * x, qx = x + h, qy = qx * qx;
  var sec = 2 * x + h, tan = 2 * x;
  var P = tanPt(px, py), Q = tanPt(qx, qy);
  el('tan-x-val').textContent = x.toFixed(1);
  el('tan-h-val').textContent = h.toFixed(2);
  el('tan-x').value = String(x);
  el('tan-h').value = String(h);
  el('tan-x').setAttribute('aria-valuetext', '切点横坐标 ' + x.toFixed(1));
  el('tan-h').setAttribute('aria-valuetext', '水平步长 ' + h.toFixed(2));
  var parts = [];
  parts.push('<line x1="20" y1="268" x2="500" y2="268" class="tan-axis"/>');
  parts.push('<line x1="260" y1="16" x2="260" y2="298" class="tan-axis"/>');
  var curve = [];
  for (var i = -26; i <= 26; i++) {
    var cx = i / 12, pt = tanPt(cx, cx * cx);
    curve.push((i === -26 ? 'M' : 'L') + pt.x.toFixed(1) + ' ' + pt.y.toFixed(1));
  }
  parts.push('<path d="' + curve.join(' ') + '" class="tan-curve"/>');
  // 割线：从 x-1.4 到 x+1.6 按割线斜率延展
  function lineY(xx) { return py + sec * (xx - px); }
  var l1 = tanPt(px - 1.6, lineY(px - 1.6)), l2 = tanPt(px + 1.8, lineY(px + 1.8));
  parts.push('<line x1="' + l1.x.toFixed(1) + '" y1="' + l1.y.toFixed(1) +
             '" x2="' + l2.x.toFixed(1) + '" y2="' + l2.y.toFixed(1) +
             '" class="tan-sec"/>');
  function tangentY(xx) { return py + tan * (xx - px); }
  var t1 = tanPt(px - 1.6, tangentY(px - 1.6)), t2 = tanPt(px + 1.8, tangentY(px + 1.8));
  parts.push('<line x1="' + t1.x.toFixed(1) + '" y1="' + t1.y.toFixed(1) +
             '" x2="' + t2.x.toFixed(1) + '" y2="' + t2.y.toFixed(1) +
             '" class="tan-tan"/>');
  // 水平与竖直增量直角三角形
  parts.push('<line x1="' + P.x.toFixed(1) + '" y1="' + P.y.toFixed(1) + '" x2="' + Q.x.toFixed(1) +
             '" y2="' + P.y.toFixed(1) + '" class="tan-leg"/>');
  parts.push('<line x1="' + Q.x.toFixed(1) + '" y1="' + P.y.toFixed(1) + '" x2="' + Q.x.toFixed(1) +
             '" y2="' + Q.y.toFixed(1) + '" class="tan-leg"/>');
  parts.push('<circle cx="' + P.x.toFixed(1) + '" cy="' + P.y.toFixed(1) + '" r="5" class="tan-p"/>');
  parts.push('<circle cx="' + Q.x.toFixed(1) + '" cy="' + Q.y.toFixed(1) + '" r="4.5" class="tan-q"/>');
  parts.push('<text x="' + (P.x - 16).toFixed(1) + '" y="' + (P.y - 10).toFixed(1) + '" class="tan-label">P</text>');
  parts.push('<text x="' + (Q.x + 8).toFixed(1) + '" y="' + (Q.y - 7).toFixed(1) + '" class="tan-label is-q">Q</text>');
  parts.push('<text x="470" y="286" class="tan-label">x</text>');
  parts.push('<text x="268" y="24" class="tan-label">y</text>');
  el('tan-scene').innerHTML = parts.join('');
  el('tan-svg-desc').textContent = '抛物线 y=x² 上 P 点横坐标 ' + x.toFixed(1) +
    '，Q 点在右侧距离 h=' + h.toFixed(2) + '；割线斜率 ' + sec.toFixed(2) +
    '，切线斜率 ' + tan.toFixed(2) + '，两者相差 ' + h.toFixed(2) + '。';
  el('tan-sec').textContent = sec.toFixed(2);
  el('tan-tan').textContent = tan.toFixed(2);
  el('tan-gap').textContent = h.toFixed(2);
  el('tan-formula').textContent = '((x+h)²−x²)/h = 2x+h = ' + sec.toFixed(2) +
    '；舍去 h 得 2x = ' + tan.toFixed(2);
  el('tan-fermat').textContent = '费马「拟等法」：先约去 h，再舍去剩下的 h；今天的极限说法是 h→0 时 |2x+h−2x| = h 可以任意小。';
  el('tan-result-main').textContent = '割线斜率 ' + sec.toFixed(2) + ' → 切线斜率 ' + tan.toFixed(2);
  el('tan-result-note').textContent = Math.abs(tan) < 1e-9
    ? '此时切线斜率为 0，切线变成水平线——y=x² 的最低点就在这里；找极值用的正是这一步。'
    : '把 h 缩到 ' + (h / 10).toFixed(3) + '，斜率差也会缩到同样大小；切线斜率始终不变。';
}
function initTangentControls() {
  el('tan-x').addEventListener('input', function (e) {
    state.tangent.x = +e.target.value;
    renderTangentLab();
  });
  el('tan-h').addEventListener('input', function (e) {
    state.tangent.h = +e.target.value;
    renderTangentLab();
  });
  el('tan-steps').addEventListener('click', function (e) {
    var xb = e.target.closest('[data-x]');
    if (xb) {
      state.tangent.x = +xb.getAttribute('data-x');
      renderTangentLab();
      return;
    }
    var btn = e.target.closest('[data-h]');
    if (!btn) return;
    state.tangent.h = +btn.getAttribute('data-h');
    renderTangentLab();
  });
  renderTangentLab();
}

/* ---------- 实验四：公平分奖金 ---------- */
function prizeLabHtml() {
  return '<div class="hist-label-row"><span class="hist-prov is-adapt">情境改编</span><span>现代互动实验 · 双方每局胜率各 1/2、各局独立</span></div>' +
    '<div class="hist-sec-head"><div><span class="hist-kicker">先猜，再算</span><h2 id="lab-title">发现现场：公平分奖金</h2></div><p>选一个「先赢几局」和当前比分，用费马的列路径与帕斯卡的递推各算一遍，看 64 枚金币该怎样分。</p></div>' +
    '<div class="hist-controls prize-controls">' +
      '<label class="hist-slider-row" for="prize-target">先赢几局 <b id="prize-target-val">3 局</b></label><input id="prize-target" type="range" min="2" max="4" step="1" value="3">' +
      '<label class="hist-slider-row" for="prize-a">甲已赢 <b id="prize-a-val">2 局</b></label><input id="prize-a" type="range" min="0" max="3" step="1" value="2">' +
      '<label class="hist-slider-row" for="prize-b">乙已赢 <b id="prize-b-val">1 局</b></label><input id="prize-b" type="range" min="0" max="3" step="1" value="1">' +
      '<div class="hist-steps" id="prize-presets" role="group" aria-label="比分样例"><button type="button" data-score="3,2,1">1654 原例 2:1</button><button type="button" data-score="3,2,0">2:0</button><button type="button" data-score="3,1,1">1:1</button><button type="button" data-score="3,1,0">1:0</button><button type="button" id="prize-sim">模拟 200 场</button></div>' +
    '</div>' +
    '<div class="hist-lab-grid prize-layout">' +
      '<article class="hist-stage-card"><header class="hist-stage-head"><div><span class="hist-stage-civ">费马 · 数等可能结局</span><h3>把余下比赛全部假想打完</h3></div><span class="hist-method-tag">枚举</span></header>' +
        '<div class="prize-paths" id="prize-paths" aria-live="polite"></div>' +
        '<p class="hist-stage-caption" id="prize-fermat-note"></p>' +
        '<p class="hist-stage-caption" id="prize-sim-out" aria-live="polite"></p></article>' +
      '<aside class="hist-stage-card"><header class="hist-stage-head"><div><span class="hist-stage-civ">帕斯卡 · 只问下一局</span><h3>一步一步往前推</h3></div><span class="hist-method-tag">递推</span></header>' +
        '<div class="hist-readout"><div><span>甲应得</span><b id="prize-A">48 枚</b></div><div><span>乙应得</span><b id="prize-B">16 枚</b></div><div><span>甲获胜比例</span><b id="prize-ratio">3/4</b></div></div>' +
        '<p class="hist-bound-line" id="prize-formula"></p>' +
        '<p class="hist-stage-caption" id="prize-pascal-note"></p></aside>' +
    '</div>' +
    '<div class="hist-result-band" aria-live="polite"><span class="hist-result-label">公平分配</span><strong id="prize-result-main">甲 48 枚 · 乙 16 枚</strong><span class="hist-result-note" id="prize-result-note"></span></div>' +
    '<div class="hist-explain" id="lab-explain"></div>' +
    '<p class="hist-lab-footnote">说明：本实验假设每局双方胜率各为 1/2 且相互独立，总奖金 64 枚。费马思路中把余下比赛全部假想打完，是为了把不同长度的对局补成等可能序列；真实比赛在某人先达目标局数时即结束。史料原文用 pistoles 作筹码单位，这里改用「枚」。</p>';
}

function gcd2(a, b) { return b ? gcd2(b, a % b) : a; }
// [甲胜的完整序列数, 乙胜的完整序列数]，序列长度固定为 2t-1-a-b
function prizeWays(a, b, t) {
  var rem = 2 * t - 1 - a - b;
  if (a >= t) return [Math.pow(2, rem), 0];
  if (b >= t) return [0, Math.pow(2, rem)];
  var x = prizeWays(a + 1, b, t), y = prizeWays(a, b + 1, t);
  return [x[0] + y[0], x[1] + y[1]];
}
function prizeShare(a, b, t) {
  var w = prizeWays(a, b, t), total = w[0] + w[1];
  var g = gcd2(w[0], total);
  return { wa: w[0], wb: w[1], total: total,
           num: w[0] / g, den: total / g,
           shareA: 64 * w[0] / total, shareB: 64 * w[1] / total };
}
function prizePaths(a, b, t) {
  var len = 2 * t - 1 - a - b, total = Math.pow(2, len), out = [];
  for (var mask = 0; mask < total; mask++) {
    var x = a, y = b, seq = '', winA = null;
    for (var k = 0; k < len; k++) {
      var aWins = 1 - ((mask >> (len - 1 - k)) & 1);
      if (aWins) { x++; seq += '甲'; } else { y++; seq += '乙'; }
      if (winA === null) {
        if (x >= t) winA = true;
        else if (y >= t) winA = false;
      }
    }
    out.push({ seq: seq, winA: winA });
  }
  return out;
}
function prizeSimulate(a, b, t, n) {
  var wins = 0;
  for (var i = 0; i < n; i++) {
    var x = a, y = b;
    while (x < t && y < t) { if (Math.random() < 0.5) x++; else y++; }
    if (x >= t) wins++;
  }
  return wins;
}
function renderPrizeLab() {
  if (!el('prize-paths')) return;
  var s = state.prize, t = s.target, a = Math.min(s.a, t - 1), b = Math.min(s.b, t - 1);
  var sh = prizeShare(a, b, t), paths = prizePaths(a, b, t);
  el('prize-target-val').textContent = t + ' 局';
  el('prize-a-val').textContent = a + ' 局';
  el('prize-b-val').textContent = b + ' 局';
  el('prize-target').value = String(t);
  el('prize-a').value = String(a);
  el('prize-b').value = String(b);
  el('prize-target').setAttribute('aria-valuetext', '先赢 ' + t + ' 局');
  el('prize-a').setAttribute('aria-valuetext', '甲已赢 ' + a + ' 局');
  el('prize-b').setAttribute('aria-valuetext', '乙已赢 ' + b + ' 局');
  var shown = paths.slice(0, 32).map(function (p) {
    return '<span class="prize-path ' + (p.winA ? 'is-a' : 'is-b') + '">' + esc(p.seq) + '</span>';
  }).join('');
  el('prize-paths').innerHTML = '<div class="prize-path-list">' + shown + '</div>' +
    (paths.length > 32 ? '<p class="prize-more">共 ' + paths.length + ' 种等可能结局，这里显示前 32 种；甲赢 ' + sh.wa + ' 种，乙赢 ' + sh.wb + ' 种。</p>' : '');
  el('prize-fermat-note').textContent = '余下 ' + paths[0].seq.length + ' 局全部假想打完，共 ' + sh.total +
    ' 种等可能结局：甲先达标 ' + sh.wa + ' 种，乙先达标 ' + sh.wb + ' 种。';
  var sim = s.sim;
  el('prize-sim-out').textContent = sim
    ? '模拟 ' + sim.n + ' 场：甲胜 ' + sim.wins + ' 次（' + (100 * sim.wins / sim.n).toFixed(1) + '%），理论比例 ' +
      (100 * sh.num / sh.den).toFixed(1) + '%。重复次数越多，频率越靠近理论值。'
    : '点「模拟 200 场」：每一场都从当前比分开始逐局掷硬币，看甲获胜的频率落在哪里。';
  el('prize-A').textContent = sh.shareA + ' 枚';
  el('prize-B').textContent = sh.shareB + ' 枚';
  el('prize-ratio').textContent = sh.num + '/' + sh.den;
  el('prize-formula').textContent = '甲 = 64 × ' + sh.wa + '/' + sh.total + ' = ' + sh.shareA +
    ' 枚；乙 = 64 × ' + sh.wb + '/' + sh.total + ' = ' + sh.shareB + ' 枚';
  var sa = prizeShare(a + 1, b, t), sb = prizeShare(a, b + 1, t);
  el('prize-pascal-note').textContent = '下一局甲赢 → 比分 ' + (a + 1) + ':' + b + '，甲得 ' + sa.shareA +
    ' 枚；乙赢 → ' + a + ':' + (b + 1) + '，甲得 ' + sb.shareA + ' 枚。当前甲 = (' +
    sa.shareA + ' + ' + sb.shareA + ') ÷ 2 = ' + sh.shareA + ' 枚。';
  el('prize-result-main').textContent = '甲 ' + sh.shareA + ' 枚 · 乙 ' + sh.shareB + ' 枚';
  el('prize-result-note').textContent = (a + b === 0)
    ? '比分 0:0，尚未开赛，64 枚平分；公平要看余下所有可能。'
    : '按已赢局数 ' + a + ':' + b + ' 硬分是 ' +
      (64 * a / (a + b)).toFixed(1) + ':' + (64 * b / (a + b)).toFixed(1) +
      '，但公平要看余下所有可能；本实验默认两局胜率相同。';
}
function initPrizeControls() {
  ['target', 'a', 'b'].forEach(function (k) {
    el('prize-' + k).addEventListener('input', function (e) {
      state.prize[k] = +e.target.value;
      state.prize.sim = null;
      renderPrizeLab();
    });
  });
  el('prize-presets').addEventListener('click', function (e) {
    var btn = e.target.closest('[data-score]');
    if (!btn) return;
    var p = btn.getAttribute('data-score').split(',').map(Number);
    state.prize = { target: p[0], a: p[1], b: p[2], sim: null };
    renderPrizeLab();
  });
  el('prize-sim').addEventListener('click', function () {
    var s = state.prize, t = s.target, a = Math.min(s.a, t - 1), b = Math.min(s.b, t - 1);
    s.sim = { n: 200, wins: prizeSimulate(a, b, t, 200) };
    renderPrizeLab();
  });
  renderPrizeLab();
}

/* ---------- 实验六：把死亡数据画出来 ---------- */
function ngRate(d, army) { return 12 * 1000 * d / army; }
function ngSectorPath(cx, cy, a0, a1, r0, r1) {
  var p = function (r, a) { return (cx + r * Math.cos(a)).toFixed(1) + ',' + (cy + r * Math.sin(a)).toFixed(1); };
  return '<path d="M' + p(r1, a0) + ' A' + r1.toFixed(1) + ' ' + r1.toFixed(1) + ' 0 0 1 ' + p(r1, a1) +
    ' L' + p(r0, a1) + ' A' + r0.toFixed(1) + ' ' + r0.toFixed(1) + ' 0 0 0 ' + p(r0, a0) + ' Z"';
}
function nightingaleLabHtml() {
  var rows = STORY.data || [];
  var opts = rows.map(function (r, i) {
    return '<option value="' + i + '">' + esc(r[0]) + '</option>';
  }).join('');
  return '<div class="hist-label-row"><span class="hist-prov is-adapt">情境改编</span><span>现代互动实验 · 采用 HistData 整理的 24 个月英军逐月数据</span></div>' +
    '<div class="hist-sec-head"><div><span class="hist-kicker">同一份数据，三种画法</span><h2 id="lab-title">发现现场：把死亡数据画出来</h2></div><p>按月挑选一个月份，切换玫瑰图、条形图与折线图。数据没有变，但最先被看见的问题会变。</p></div>' +
    '<div class="ng-modes" id="ng-modes" role="group" aria-label="选择图形"><button type="button" data-ngmode="rose" class="is-on">看玫瑰图（率）</button><button type="button" data-ngmode="bar">看条形图（人数）</button><button type="button" data-ngmode="line">看折线图（趋势）</button></div>' +
    '<div class="hist-controls ng-controls">' +
      '<label class="hist-slider-row" for="ng-month">选择月份 <b id="ng-month-val">1855-01</b></label><input id="ng-month" type="range" min="0" max="' + (rows.length - 1) + '" step="1" value="' + state.nightingale.month + '">' +
      '<div class="hist-steps" id="ng-presets" role="group" aria-label="关键月份"><button type="button" data-ngm="9">1855-01 峰值</button><button type="button" data-ngm="11">1855-03 委员会</button><button type="button" data-ngm="23">1856-03 末尾</button></div>' +
    '</div>' +
    '<div class="hist-lab-grid ng-layout">' +
      '<article class="hist-stage-card"><header class="hist-stage-head"><div><span class="hist-stage-civ">1854-04 — 1856-03 · 24 个月</span><h3 id="ng-chart-title">两幅玫瑰图 · 每扇 30°</h3></div><span class="hist-method-tag" id="ng-chart-tag">面积 ∝ 年化率</span></header>' +
        '<div class="ng-svg-box"><svg id="ng-svg" viewBox="0 0 720 320" role="img" aria-labelledby="ng-svg-title ng-svg-desc"><title id="ng-svg-title">南丁格尔克里米亚战争死亡数据三种画法</title><desc id="ng-svg-desc"></desc><g id="ng-scene"></g></svg></div>' +
        '<p class="ng-legend"><span><i class="ng-dot is-dis"></i>蓝 · 可预防疫病</span><span><i class="ng-dot is-wou"></i>红 · 战伤</span><span><i class="ng-dot is-oth"></i>黑 · 其他死因</span></p>' +
      '</article>' +
      '<aside class="hist-stage-card"><header class="hist-stage-head"><div><span class="hist-stage-civ">读数与年化口径</span><h3 id="ng-month-title">1855 年 1 月</h3></div><span class="hist-method-tag">每千人</span></header>' +
        '<div class="hist-readout"><div><span>月平均兵力</span><b id="ng-army">32393 人</b></div><div><span>三类死亡合计</span><b id="ng-total">3168 人</b></div><div><span>传染病年化率</span><b id="ng-drate">1022.8‰</b></div></div>' +
        '<p class="hist-bound-line" id="ng-formula"></p>' +
        '<p class="hist-stage-caption" id="ng-note"></p></aside>' +
    '</div>' +
    '<div class="hist-result-band" aria-live="polite"><span class="hist-result-label">这一格说了什么</span><strong id="ng-result-main">传染病 2761 人 · 战伤 83 人 · 其他 324 人</strong><span class="hist-result-note" id="ng-result-note"></span></div>' +
    '<div class="hist-explain" id="lab-explain"></div>' +
    '<p class="hist-lab-footnote">说明：数据取自 HistData 整理的 24 个月英军死亡底表（Pearson &amp; Short, 2007），年化每千人死亡率 = 12×1000×D÷S，保留 1 位小数。玫瑰图按「半径平方 ∝ 率」使扇区面积与率成比例，这是现代面积编码规范；后人对原图实际以半径还是面积编码存在争议。1855 年 3 月军方派出卫生与补给委员会早于玫瑰图公开传播，不能把死亡率下降单独归于床旁护理或某一个人。</p>';
}
function renderNightingaleLab() {
  if (!el('ng-scene')) return;
  var rows = STORY.data || [], st = state.nightingale;
  var idx = Math.max(0, Math.min(rows.length - 1, st.month));
  var cur = rows[idx], mode = st.mode;
  var dr = ngRate(cur[2], cur[1]), wr = ngRate(cur[3], cur[1]), or = ngRate(cur[4], cur[1]);
  el('ng-month-val').textContent = cur[0];
  el('ng-month').value = String(idx);
  el('ng-month').setAttribute('aria-valuetext', cur[0] + '，传染病死亡 ' + cur[2] + ' 人');
  el('ng-month-title').textContent = cur[0].replace('-', ' 年 ') + ' 月';
  el('ng-army').textContent = cur[1].toLocaleString('zh-CN') + ' 人';
  el('ng-total').textContent = (cur[2] + cur[3] + cur[4]).toLocaleString('zh-CN') + ' 人';
  el('ng-drate').textContent = dr.toFixed(1) + '‰';
  el('ng-formula').textContent = '12×1000×' + cur[2] + '÷' + cur[1] + ' = ' + dr.toFixed(1) +
    '‰；战伤 ' + wr.toFixed(1) + '‰，其他 ' + or.toFixed(1) + '‰';
  el('ng-note').textContent = '同年化率把每月兵力差异折算到同一把尺上；1855 年 1 月传染病率是战伤率的 ' +
    (wr > 0 ? (dr / wr).toFixed(0) : '—') + ' 倍。';
  el('ng-result-main').textContent = '传染病 ' + cur[2] + ' 人 · 战伤 ' + cur[3] + ' 人 · 其他 ' + cur[4] + ' 人';
  el('ng-result-note').textContent = '合计 ' + (cur[2] + cur[3] + cur[4]) + ' 人；高亮的扇区 / 柱 / 点就是 ' + cur[0] + '。';

  var parts = [], maxRate = 0, maxCnt = 0;
  rows.forEach(function (r) {
    maxRate = Math.max(maxRate, ngRate(r[2], r[1]) + ngRate(r[3], r[1]) + ngRate(r[4], r[1]));
    maxCnt = Math.max(maxCnt, r[2] + r[3] + r[4]);
  });
  if (mode === 'rose') {
    el('ng-chart-title').textContent = '两幅玫瑰图 · 每扇 30°';
    el('ng-chart-tag').textContent = '面积 ∝ 年化率';
    var maxR = 118;
    [0, 12].forEach(function (offset, panel) {
      var cx = panel === 0 ? 175 : 525, cy = 152;
      parts.push('<circle cx="' + cx + '" cy="' + cy + '" r="' + maxR + '" fill="none" class="ng-grid"/>');
      parts.push('<circle cx="' + cx + '" cy="' + cy + '" r="' + (maxR / 2).toFixed(1) + '" fill="none" class="ng-grid"/>');
      parts.push('<text x="' + cx + '" y="300" text-anchor="middle" class="ng-panel-label">' +
        (panel === 0 ? '1854-04 — 1855-03' : '1855-04 — 1856-03') + '</text>');
      for (var k = 0; k < 12; k++) {
        var ri = offset + k, r = rows[ri];
        var a0 = -Math.PI / 2 + k * Math.PI / 6 + 0.015, a1 = a0 + Math.PI / 6 - 0.03;
        var d0 = ngRate(r[2], r[1]), d1 = d0 + ngRate(r[3], r[1]), d2 = d1 + ngRate(r[4], r[1]);
        var rad = function (v) { return Math.sqrt(v / maxRate) * maxR; };
        var r0 = 0, r1 = rad(d0), r2 = rad(d1), r3 = rad(d2);
        parts.push('<g class="ng-sector' + (ri === idx ? ' is-on' : '') + '">');
        parts.push(ngSectorPath(cx, cy, a0, a1, r0, r1) + ' class="ng-dis"/>');
        if (r2 > r1) parts.push(ngSectorPath(cx, cy, a0, a1, r1, r2) + ' class="ng-wou"/>');
        if (r3 > r2) parts.push(ngSectorPath(cx, cy, a0, a1, r2, r3) + ' class="ng-oth"/>');
        if (ri === idx) {
          parts.push('<path d="M' + cx + ' ' + cy + ' L' +
            (cx + (maxR + 7) * Math.cos(a0)).toFixed(1) + ' ' + (cy + (maxR + 7) * Math.sin(a0)).toFixed(1) +
            ' A' + (maxR + 7) + ' ' + (maxR + 7) + ' 0 0 1 ' +
            (cx + (maxR + 7) * Math.cos(a1)).toFixed(1) + ' ' + (cy + (maxR + 7) * Math.sin(a1)).toFixed(1) +
            ' Z" class="ng-focus"/>');
        }
        parts.push('</g>');
      }
    });
  } else if (mode === 'bar') {
    el('ng-chart-title').textContent = '24 个月死亡人数 · 堆叠条形图';
    el('ng-chart-tag').textContent = '高度 ∝ 人数';
    var x0 = 42, base = 268, bw = 25, gap = 3;
    parts.push('<line x1="36" y1="' + base + '" x2="704" y2="' + base + '" class="ng-axis"/>');
    rows.forEach(function (r, i) {
      var x = x0 + i * (bw + gap), y = base;
      var h = 190 * r[4] / maxCnt, h2 = 190 * r[3] / maxCnt, h3 = 190 * r[2] / maxCnt;
      // 从下到上：其他 / 战伤 / 疾病
      parts.push('<rect x="' + x + '" y="' + (y - h).toFixed(1) + '" width="' + bw + '" height="' + h.toFixed(1) + '" class="ng-oth"/>'); y -= h;
      parts.push('<rect x="' + x + '" y="' + (y - h2).toFixed(1) + '" width="' + bw + '" height="' + h2.toFixed(1) + '" class="ng-wou"/>'); y -= h2;
      parts.push('<rect x="' + x + '" y="' + (y - h3).toFixed(1) + '" width="' + bw + '" height="' + h3.toFixed(1) + '" class="ng-dis"/>');
      if (i === idx) parts.push('<rect x="' + (x - 2) + '" y="34" width="' + (bw + 4) + '" height="' + (base - 34) + '" class="ng-focus-bar"/>');
      if (i % 3 === 0) parts.push('<text x="' + (x + bw / 2) + '" y="288" text-anchor="middle" class="ng-axis-label">' + esc(r[0].slice(2)) + '</text>');
    });
    parts.push('<text x="42" y="22" class="ng-axis-label">每柱 = 当月三类死亡总人数（最高 ' + maxCnt + ' 人）</text>');
  } else {
    el('ng-chart-title').textContent = '24 个月年化死亡率 · 折线图';
    el('ng-chart-tag').textContent = '高度 ∝ 每千人年化率';
    var lx = 46, ly = 268, lw = 650, lh = 214;
    parts.push('<line x1="' + lx + '" y1="' + ly + '" x2="' + (lx + lw) + '" y2="' + ly + '" class="ng-axis"/>');
    parts.push('<line x1="' + lx + '" y1="24" x2="' + lx + '" y2="' + ly + '" class="ng-axis"/>');
    var linePath = function (col) {
      return rows.map(function (r, i) {
        var rate = ngRate(col, r[1]);
        var px = lx + i * lw / (rows.length - 1), py = ly - rate / maxRate * lh;
        return (i === 0 ? 'M' : 'L') + px.toFixed(1) + ' ' + py.toFixed(1);
      }).join(' ');
    };
    parts.push('<path d="' + linePath(2) + '" class="ng-line is-dis"/>');
    parts.push('<path d="' + linePath(3) + '" class="ng-line is-wou"/>');
    parts.push('<path d="' + linePath(4) + '" class="ng-line is-oth"/>');
    var px = lx + idx * lw / (rows.length - 1), py = ly - dr / maxRate * lh;
    parts.push('<line x1="' + px.toFixed(1) + '" y1="24" x2="' + px.toFixed(1) + '" y2="' + ly + '" class="ng-focus-line"/>');
    parts.push('<circle cx="' + px.toFixed(1) + '" cy="' + py.toFixed(1) + '" r="5" class="ng-dot-mark"/>');
    rows.forEach(function (r, i) {
      if (i % 3 === 0) parts.push('<text x="' + (lx + i * lw / (rows.length - 1)).toFixed(1) + '" y="288" text-anchor="middle" class="ng-axis-label">' + esc(r[0].slice(2)) + '</text>');
    });
    parts.push('<text x="46" y="20" class="ng-axis-label">年化每千人死亡率（最高 ' + maxRate.toFixed(0) + '‰）</text>');
  }
  el('ng-scene').innerHTML = parts.join('');
  el('ng-svg-desc').textContent = cur[0] + '：平均兵力 ' + cur[1] + ' 人，传染病死亡 ' + cur[2] +
    ' 人（年化 ' + dr.toFixed(1) + '‰），战伤 ' + cur[3] + ' 人，其他 ' + cur[4] + ' 人。';
}
function initNightingaleControls() {
  el('ng-month').addEventListener('input', function (e) {
    state.nightingale.month = +e.target.value;
    renderNightingaleLab();
  });
  el('ng-presets').addEventListener('click', function (e) {
    var b = e.target.closest('[data-ngm]');
    if (!b) return;
    state.nightingale.month = +b.getAttribute('data-ngm');
    renderNightingaleLab();
  });
  el('ng-modes').addEventListener('click', function (e) {
    var b = e.target.closest('[data-ngmode]');
    if (!b) return;
    state.nightingale.mode = b.getAttribute('data-ngmode');
    el('ng-modes').querySelectorAll('[data-ngmode]').forEach(function (x) {
      x.classList.toggle('is-on', x === b);
      x.setAttribute('aria-pressed', x === b ? 'true' : 'false');
    });
    renderNightingaleLab();
  });
  renderNightingaleLab();
}

/* ---------- 实验七：给空位留个座位 ---------- */
var ZERO_PLACES = {
  3: ['百', '十', '个'],
  4: ['千', '百', '十', '个'],
  5: ['万', '千', '百', '十', '个']
};
function zeroLabHtml() {
  return '<div class="hist-label-row"><span class="hist-prov is-adapt">情境改编</span><span>现代互动实验 · 用今天的数位表演示占位，不是古印度记数符号的复原</span></div>' +
    '<div class="hist-sec-head"><div><span class="hist-kicker">先看空位，再看数</span><h2 id="lab-title">发现现场：给空位留个座位</h2></div><p>选一个数，看看每个数字站在哪一位；再点「抽掉 0」，观察剩下的数字怎样一起向右降位。</p></div>' +
    '<div class="hist-controls zero-controls">' +
      '<div class="hist-steps" id="zero-presets" role="group" aria-label="选择数字"><button type="button" data-zpreset="205">205</button><button type="button" data-zpreset="3005">3005</button><button type="button" data-zpreset="10203">10203</button></div>' +
      '<button type="button" class="zero-drop-btn" id="zero-drop" aria-pressed="false">抽掉 0</button>' +
    '</div>' +
    '<div class="zero-board" id="zero-board" role="group" aria-label="数位表"></div>' +
    '<div class="hist-readout zero-readout"><div><span>按位算出的数</span><b id="zero-value"></b></div><div><span>和原数比</span><b id="zero-diff"></b></div></div>' +
    '<div class="zero-formula-row"><span class="hist-result-label">按位展开</span><strong id="zero-formula"></strong></div>' +
    '<div class="hist-result-band" aria-live="polite"><span class="hist-result-label">现在的数</span><strong id="zero-result-main"></strong><span class="hist-result-note" id="zero-result-note"></span></div>' +
    '<div class="hist-explain" id="lab-explain"></div>' +
    '<p class="hist-lab-footnote">说明：实验中的数位名称（百、千、万）和算式采用今天的十进制写法；古印度的占位记号与 0 的写法经历了长期演变，不能把今天的「0」直接当成婆罗摩笈多笔下的原样。</p>';
}
function renderZeroLab() {
  if (!el('zero-board')) return;
  var s = state.zero, digits = String(s.num).split(''), len = digits.length;
  var kept = s.drop ? digits.filter(function (d) { return d !== '0'; }) : digits.slice();
  if (!kept.length) kept = ['0'];
  var slots = new Array(len).fill(null);
  var start = len - kept.length;
  for (var i = 0; i < kept.length; i++) slots[start + i] = kept[i];
  var names = ZERO_PLACES[len] || ZERO_PLACES[5];
  var cols = slots.map(function (d, idx) {
    var empty = d === null, unit = Math.pow(10, len - 1 - idx);
    var cls = 'zero-col' + (empty ? ' is-empty' : '') + (d === '0' ? ' is-zero' : '');
    return '<div class="' + cls + '"><span class="zero-place">' + names[idx] + '位</span>' +
      '<span class="zero-digit">' + (empty ? '·' : esc(d)) + '</span>' +
      '<span class="zero-unit">' + (empty ? '空位' : '×' + unit) + '</span></div>';
  }).join('');
  el('zero-board').innerHTML = cols;
  var terms = [], value = 0;
  slots.forEach(function (d, idx) {
    if (d === null) return;
    var unit = Math.pow(10, len - 1 - idx);
    value += (+d) * unit;
    terms.push(d + '×' + unit);
  });
  var formula = terms.join(' + ') + ' = ' + value;
  var orig = +s.num;
  el('zero-formula').textContent = formula;
  el('zero-value').textContent = String(value);
  el('zero-diff').textContent = value === orig ? '不变' : '少了 ' + (orig - value);
  el('zero-drop').textContent = s.drop ? '把 0 放回空位' : '抽掉 0';
  el('zero-drop').setAttribute('aria-pressed', s.drop ? 'true' : 'false');
  el('zero-result-main').textContent = s.drop ? '抽掉 0：' + orig + ' → ' + value : '原数：' + orig + ' = ' + formula;
  el('zero-result-note').textContent = s.drop
    ? '0 占的位置空了，剩下的数字整体向右落到更低的数位，数就变小了；所以占位的 0 不能省。'
    : '0 站在空位上说：「这一位什么都没有，但位置我先占着。」';
  document.querySelectorAll('#zero-presets [data-zpreset]').forEach(function (b) {
    var on = (+b.getAttribute('data-zpreset') === s.num) && !s.drop;
    b.classList.toggle('is-on', on);
    b.setAttribute('aria-pressed', on ? 'true' : 'false');
  });
}
function initZeroControls() {
  el('zero-presets').addEventListener('click', function (e) {
    var b = e.target.closest('[data-zpreset]');
    if (!b) return;
    state.zero = { num: +b.getAttribute('data-zpreset'), drop: false };
    renderZeroLab();
  });
  el('zero-drop').addEventListener('click', function () {
    state.zero.drop = !state.zero.drop;
    renderZeroLab();
  });
  renderZeroLab();
}

/* ---------- 实验八：把方程排成一行行 ---------- */
var ALG_STEPS = [
  { rows: [[3, 2, 1, 39], [2, 3, 1, 34], [1, 2, 3, 26]],
    title: '把三个条件排成三行',
    note: '每一行是一种搭配：前三格是上禾、中禾、下禾的束数，最后一格是总斗数。现在还不知道三种禾各一束出多少。' },
  { rows: [[3, 2, 1, 39], [0, 5, 1, 24], [0, 4, 8, 39]],
    title: '第一步：消去第一列',
    note: '第 2 行 ×3 − 第 1 行 ×2，得 5 中禾 + 1 下禾 = 24；第 3 行 ×3 − 第 1 行，得 4 中禾 + 8 下禾 = 39。上禾被消掉了。' },
  { rows: [[3, 2, 1, 39], [0, 5, 1, 24], [0, 0, 36, 99]],
    title: '第二步：消去第二列',
    note: '第 3 行 ×5 − 第 2 行 ×4，得 36 下禾 = 99，所以下禾 = 99/36 = 2.75 斗。三行已经化成三角形。' },
  { rows: [[3, 2, 1, 39], [0, 5, 1, 24], [0, 0, 36, 99]], solved: true,
    title: '第三步：从下往上回代',
    note: '下禾 = 2.75 斗；中禾 = (24 − 2.75) ÷ 5 = 4.25 斗；上禾 = (39 − 2×4.25 − 2.75) ÷ 3 = 9.25 斗。三种禾都问出来了。' }
];
function algebraLabHtml() {
  return '<div class="hist-label-row"><span class="hist-prov is-adapt">情境改编</span><span>现代互动实验 · 用矩阵记号重排《九章算术》的「直除」，原题用算筹竖排</span></div>' +
    '<div class="hist-sec-head"><div><span class="hist-kicker">一行一行，把未知数消掉</span><h2 id="lab-title">发现现场：把方程排成一行行</h2></div><p>三道「上禾、中禾、下禾」的条件排成三行。点「下一步」，看每一行怎样乘一乘、减一减，把未知数逐个消掉。</p></div>' +
    '<div class="hist-lab-grid alg-layout">' +
      '<article class="hist-stage-card"><header class="hist-stage-head"><div><span class="hist-stage-civ">《九章算术》卷八 · 方程</span><h3 id="alg-title">把三个条件排成三行</h3></div><span class="hist-method-tag" id="alg-tag">原题</span></header>' +
        '<div class="alg-matrix-wrap"><table class="alg-matrix" id="alg-matrix"><caption class="alg-caption">每行：上禾 / 中禾 / 下禾 / 合计（斗）</caption><thead><tr><th>行</th><th>上禾</th><th>中禾</th><th>下禾</th><th>合计</th></tr></thead><tbody id="alg-body"></tbody></table></div>' +
        '<p class="hist-stage-caption" id="alg-note"></p></article>' +
      '<aside class="hist-stage-card"><header class="hist-stage-head"><div><span class="hist-stage-civ">读数与回代</span><h3>每种禾一束出多少</h3></div><span class="hist-method-tag">回代</span></header>' +
        '<div class="hist-readout alg-readout"><div><span>上禾一束</span><b id="alg-high">—</b></div><div><span>中禾一束</span><b id="alg-mid">—</b></div><div><span>下禾一束</span><b id="alg-low">—</b></div></div>' +
        '<p class="hist-bound-line" id="alg-formula"></p>' +
        '<div class="alg-actions"><button type="button" class="hist-btn hist-btn-primary" id="alg-next">下一步：消去第一列</button><button type="button" class="hist-btn" id="alg-reset">重新开始</button><span class="alg-step" id="alg-step">第 1 / 4 步</span></div></aside>' +
    '</div>' +
    '<div class="hist-result-band" aria-live="polite"><span class="hist-result-label">现在走到哪</span><strong id="alg-result-main"></strong><span class="hist-result-note" id="alg-result-note"></span></div>' +
    '<div class="hist-explain" id="lab-explain"></div>' +
    '<p class="hist-lab-footnote">说明：表格用现代的横排与阿拉伯数字呈现，原题以算筹竖排；「直除」的交叉相乘与相减，与今天的加减消元法是同一套思路。刘徽注强调「举率相减」，相减出现负数时用正负术处理。</p>';
}
function renderAlgebraLab() {
  if (!el('alg-body')) return;
  var idx = Math.max(0, Math.min(ALG_STEPS.length - 1, state.algebra.step));
  var step = ALG_STEPS[idx], rows = step.rows;
  el('alg-body').innerHTML = rows.map(function (row, r) {
    return '<tr>' + '<th scope="row">' + (r + 1) + '</th>' + row.map(function (v, c) {
      var cls = 'alg-cell' + (c < 3 && v === 0 ? ' is-zero' : '') + (step.solved && c === 3 ? ' is-solved' : '');
      return '<td class="' + cls + '">' + v + '</td>';
    }).join('') + '</tr>';
  }).join('');
  el('alg-title').textContent = step.title;
  el('alg-note').textContent = step.note;
  el('alg-tag').textContent = step.solved ? '完成' : (idx === 0 ? '原题' : '消元');
  el('alg-step').textContent = '第 ' + (idx + 1) + ' / ' + ALG_STEPS.length + ' 步';
  el('alg-result-main').textContent = step.title;
  el('alg-result-note').textContent = step.solved ? '三行变三角形，再从下往上回代；每一步都不改变方程组的解。' : step.note;
  if (step.solved) {
    el('alg-high').textContent = '9.25 斗';
    el('alg-mid').textContent = '4.25 斗';
    el('alg-low').textContent = '2.75 斗';
    el('alg-formula').textContent = '上禾 9¼ 斗、中禾 4¼ 斗、下禾 2¾ 斗；即 9.25、4.25、2.75 斗';
  } else {
    el('alg-high').textContent = '—';
    el('alg-mid').textContent = '—';
    el('alg-low').textContent = '—';
    el('alg-formula').textContent = idx === 0 ? '三个未知数，需要三个独立条件。' : (idx === 1 ? '第 2、3 行的第一格已经变成 0。' : '第 3 行只剩下禾与合计：36 下禾 = 99。');
  }
  var next = el('alg-next');
  next.disabled = step.solved;
  next.textContent = step.solved ? '已经完成' : (idx === 0 ? '下一步：消去第一列' : (idx === 1 ? '下一步：消去第二列' : '下一步：回代求解'));
}
function initAlgebraControls() {
  el('alg-next').addEventListener('click', function () {
    if (state.algebra.step < ALG_STEPS.length - 1) {
      state.algebra.step++;
      renderAlgebraLab();
    }
  });
  el('alg-reset').addEventListener('click', function () {
    state.algebra.step = 0;
    renderAlgebraLab();
  });
  renderAlgebraLab();
}

/* ---------- 实验九：把球切成薄片 ---------- */
var SPHERE_NS = [4, 8, 16, 32, 64];
function sphereApprox(n) {
  var h = 2 / n, sum = 0;
  for (var i = 0; i < n; i++) {
    var y = -1 + (i + 0.5) * h;
    sum += (1 - y * y) * h;
  }
  return Math.PI * sum;
}
function sphereLabHtml() {
  return '<div class="hist-label-row"><span class="hist-prov is-adapt">情境改编</span><span>现代互动实验 · 取半径 1，用等高薄圆柱的中点法逼近球体积</span></div>' +
    '<div class="hist-sec-head"><div><span class="hist-kicker">越切越薄，越摞越像</span><h2 id="lab-title">发现现场：把球切成薄片</h2></div><p>把半径 1 的球水平切成 n 层，每层用一个薄圆柱代替。拖动层数，看薄片摞成的形状怎样靠近球，体积和怎样靠近 4/3π。</p></div>' +
    '<div class="hist-controls sphere-controls">' +
      '<label class="hist-slider-row" for="sphere-range">切片层数 <b id="sphere-n-val">8 层</b></label><input id="sphere-range" type="range" min="0" max="4" step="1" value="1">' +
      '<div class="hist-steps" id="sphere-steps" role="group" aria-label="快捷层数"><button type="button" data-sn="4">4</button><button type="button" data-sn="8">8</button><button type="button" data-sn="16">16</button><button type="button" data-sn="32">32</button><button type="button" data-sn="64">64</button></div>' +
    '</div>' +
    '<div class="hist-lab-grid sphere-layout">' +
      '<article class="hist-stage-card"><header class="hist-stage-head"><div><span class="hist-stage-civ">半径 r = 1 的球</span><h3>薄圆柱摞成的近似</h3></div><span class="hist-method-tag" id="sphere-tag">n = 8</span></header>' +
        '<div class="sphere-svg-box"><svg id="sphere-svg" viewBox="0 0 420 310" role="img" aria-labelledby="sphere-svg-title sphere-svg-desc"><title id="sphere-svg-title">球切成薄圆柱示意</title><desc id="sphere-svg-desc"></desc><g id="sphere-scene"></g></svg></div>' +
        '<p class="hist-stage-caption">虚线圆是真正的球面轮廓；彩色薄片的侧面是圆柱，层数少时能看到圆柱的椭圆顶面。层数越多，边缘越贴近虚线。</p></article>' +
      '<aside class="hist-stage-card"><header class="hist-stage-head"><div><span class="hist-stage-civ">近似值与真值</span><h3>差了多少</h3></div><span class="hist-method-tag">中点法</span></header>' +
        '<div class="hist-readout"><div><span>切片层数 n</span><b id="sphere-n">8</b></div><div><span>薄片体积和</span><b id="sphere-approx">—</b></div><div><span>真值 4/3π</span><b id="sphere-true">4.18879</b></div></div>' +
        '<p class="hist-bound-line" id="sphere-formula"></p>' +
        '<p class="hist-stage-caption" id="sphere-error"></p></aside>' +
    '</div>' +
    '<div class="hist-result-band" aria-live="polite"><span class="hist-result-label">现在有多接近</span><strong id="sphere-result-main"></strong><span class="hist-result-note" id="sphere-result-note"></span></div>' +
    '<div class="hist-explain" id="lab-explain"></div>' +
    '<p class="hist-lab-footnote">说明：球半径取 1，每层厚度都是 2/n，截面半径取该层中点高度处的 √(1−y²)。这是现代的黎曼和（中点法），既不是阿基米德或祖暅的原算法，也不是卡瓦列里的不可分量；它用来展示「越切越细，和趋近定积分」。</p>';
}
function renderSphereLab() {
  if (!el('sphere-scene')) return;
  var n = state.sphere.n, cx = 210, cy = 150, R = 100;
  var parts = [];
  var h = 2 / n, withCaps = n <= 16;
  for (var i = 0; i < n; i++) {
    var yMid = -1 + (i + 0.5) * h;
    var rad = Math.sqrt(Math.max(0, 1 - yMid * yMid)) * R;
    var yc = cy - yMid * R;
    var hh = (1 / n) * R;
    var ry = Math.max(1.5, rad * 0.22);
    var tone = i % 2 === 0 ? 'is-a' : 'is-b';
    parts.push('<rect x="' + (cx - rad).toFixed(1) + '" y="' + (yc - hh).toFixed(1) +
      '" width="' + (2 * rad).toFixed(1) + '" height="' + (2 * hh).toFixed(1) +
      '" class="sphere-slice ' + tone + '"/>');
    if (withCaps) {
      parts.push('<ellipse cx="' + cx + '" cy="' + (yc + hh).toFixed(1) + '" rx="' + rad.toFixed(1) +
        '" ry="' + ry.toFixed(1) + '" class="sphere-cap ' + tone + '"/>');
      parts.push('<ellipse cx="' + cx + '" cy="' + (yc - hh).toFixed(1) + '" rx="' + rad.toFixed(1) +
        '" ry="' + ry.toFixed(1) + '" class="sphere-cap ' + tone + '"/>');
    }
  }
  parts.push('<circle cx="' + cx + '" cy="' + cy + '" r="' + R + '" class="sphere-ghost"/>');
  parts.push('<text x="' + (cx + R + 6) + '" y="' + (cy + 4) + '" class="sphere-label">r = 1</text>');
  parts.push('<text x="34" y="294" class="sphere-label">每层厚度 2/n</text>');
  el('sphere-scene').innerHTML = parts.join('');
  var approx = sphereApprox(n), truth = 4 * Math.PI / 3;
  var err = (approx - truth) / truth * 100;
  var idx = SPHERE_NS.indexOf(n);
  el('sphere-n').textContent = String(n);
  el('sphere-n-val').textContent = n + ' 层';
  el('sphere-tag').textContent = 'n = ' + n;
  el('sphere-approx').textContent = approx.toFixed(5);
  el('sphere-true').textContent = truth.toFixed(5);
  el('sphere-error').textContent = '相对误差 ' + (err >= 0 ? '+' : '') + err.toFixed(2) + '%：' +
    (Math.abs(err) < 0.2 ? '已经非常接近真值，但每层仍是直边圆柱。' : '薄片还粗，近似值偏大；继续增加层数。');
  el('sphere-formula').textContent = 'Σ π(1−yᵢ²)·(2/n)，yᵢ 取第 i 层中点高度；n = ' + n;
  el('sphere-result-main').textContent = 'n = ' + n + '：' + approx.toFixed(5) + '（真值 ' + truth.toFixed(5) + '）';
  el('sphere-result-note').textContent = '这是 n 层薄圆柱的体积和；n → ∞ 时，它趋近 ∫₋₁¹ π(1−y²)dy = 4/3π。';
  el('sphere-svg-desc').textContent = '半径 1 的球被水平切成 ' + n + ' 层薄圆柱；虚线为真实球面轮廓，薄片体积和约为 ' + approx.toFixed(3) + '，真值 4/3π 约为 4.189。';
  var range = el('sphere-range');
  range.value = String(Math.max(0, idx));
  range.setAttribute('aria-valuetext', n + ' 层');
  document.querySelectorAll('#sphere-steps [data-sn]').forEach(function (b) {
    var on = +b.getAttribute('data-sn') === n;
    b.classList.toggle('is-on', on);
    b.setAttribute('aria-pressed', on ? 'true' : 'false');
  });
}
function initSphereControls() {
  el('sphere-steps').addEventListener('click', function (e) {
    var b = e.target.closest('[data-sn]');
    if (!b) return;
    state.sphere.n = +b.getAttribute('data-sn');
    renderSphereLab();
  });
  el('sphere-range').addEventListener('input', function (e) {
    state.sphere.n = SPHERE_NS[Math.max(0, Math.min(SPHERE_NS.length - 1, +e.target.value))];
    renderSphereLab();
  });
  renderSphereLab();
}

/* ---------- 实验十：两个数，定位与关系 ---------- */
var COORD_MODES = { point: '定位 (x, y)', linear: '一次函数 y = 2x + 1', inverse: '反比例函数 y = 4/x' };
function coordXValues(mode) {
  var out = [], v;
  if (mode === 'linear') {
    for (v = -2.5; v <= 2.0001; v += 0.5) out.push(Math.round(v * 10) / 10);
    return out;
  }
  if (mode === 'inverse') return [-4, -3, -2, -1, 1, 2, 3, 4];
  for (v = -4; v <= 4.0001; v += 0.5) out.push(Math.round(v * 10) / 10);
  return out;
}
function coordYFor(mode, x, y) {
  if (mode === 'linear') return 2 * x + 1;
  if (mode === 'inverse') return 4 / x;
  return y;
}
function coordFmt(v) {
  var n = Math.round(v * 10) / 10;
  return (Math.abs(n - Math.round(n)) < 1e-9) ? String(Math.round(n)) : n.toFixed(1);
}
function coordMap(x, y) {
  return { x: 210 + x * 34, y: 180 - y * 25 };
}
function coordQuadrant(x, y) {
  if (x === 0 && y === 0) return '原点';
  if (x === 0) return y > 0 ? 'y 轴正半轴' : 'y 轴负半轴';
  if (y === 0) return x > 0 ? 'x 轴正半轴' : 'x 轴负半轴';
  if (x > 0 && y > 0) return '第一象限';
  if (x < 0 && y > 0) return '第二象限';
  if (x < 0 && y < 0) return '第三象限';
  return '第四象限';
}
function coordsLabHtml() {
  return '<div class="hist-label-row"><span class="hist-prov is-adapt">情境改编</span><span>现代互动实验 · 使用今天的直角坐标系、网格与函数记号</span></div>' +
    '<div class="hist-sec-head"><div><span class="hist-kicker">两个数，能说清什么</span><h2 id="lab-title">发现现场：两个数，定位与关系</h2></div><p>先自由移动点 (x, y) 看它落在哪个象限；再切到一次函数与反比例函数，看同一个 x 怎样唯一确定 y。</p></div>' +
    '<div class="coord-modes" id="coord-modes" role="group" aria-label="选择模式"><button type="button" data-cmode="point" class="is-on">定位 (x, y)</button><button type="button" data-cmode="linear">一次函数 y = 2x + 1</button><button type="button" data-cmode="inverse">反比例函数 y = 4/x</button></div>' +
    '<div class="hist-controls coord-controls">' +
      '<label class="hist-slider-row" for="coord-x">横坐标 x <b id="coord-x-val">2</b></label><input id="coord-x" type="range" min="0" max="16" step="1" value="12">' +
      '<label class="hist-slider-row" for="coord-y" id="coord-y-row">纵坐标 y <b id="coord-y-val">3</b></label><input id="coord-y" type="range" min="-4" max="4" step="0.5" value="3">' +
    '</div>' +
    '<div class="hist-lab-grid coord-layout">' +
      '<article class="hist-stage-card"><header class="hist-stage-head"><div><span class="hist-stage-civ">平面直角坐标系 · 网格每格 1 个单位</span><h3 id="coord-chart-title">点 P 在哪里</h3></div><span class="hist-method-tag" id="coord-tag">定位</span></header>' +
        '<div class="coord-svg-box"><svg id="coord-svg" viewBox="0 0 420 360" role="img" aria-labelledby="coord-svg-title coord-svg-desc"><title id="coord-svg-title">坐标平面与函数图象</title><desc id="coord-svg-desc"></desc><defs><clipPath id="coord-clip"><rect x="40" y="30" width="340" height="300"/></clipPath></defs><g id="coord-scene"></g></svg></div></article>' +
      '<aside class="hist-stage-card"><header class="hist-stage-head"><div><span class="hist-stage-civ">读数与关系式</span><h3 id="coord-pair">(2, 3)</h3></div><span class="hist-method-tag" id="coord-quad">第一象限</span></header>' +
        '<div class="hist-readout"><div><span>横坐标 x</span><b id="coord-x-out">2</b></div><div><span>纵坐标 y</span><b id="coord-y-out">3</b></div></div>' +
        '<p class="hist-bound-line" id="coord-formula"></p>' +
        '<p class="hist-stage-caption" id="coord-note"></p></aside>' +
    '</div>' +
    '<div class="hist-result-band" aria-live="polite"><span class="hist-result-label">这一刻</span><strong id="coord-result-main"></strong><span class="hist-result-note" id="coord-result-note"></span></div>' +
    '<div class="hist-explain" id="lab-explain"></div>' +
    '<p class="hist-lab-footnote">说明：本实验使用今天的直角坐标系与函数记号。托勒密《地理学》用的是球面上的经纬度；笛卡尔 1637 年《几何学》的坐标写法也与今天不完全相同。网格与曲线是教学简化，不代表历史原图。</p>';
}
function renderCoordsLab() {
  if (!el('coord-scene')) return;
  var st = state.coords, mode = st.mode, xs = coordXValues(mode);
  if (xs.indexOf(st.x) < 0) {
    st.x = mode === 'linear' ? 1 : (mode === 'inverse' ? 2 : (st.x === 0 ? 2 : st.x));
    if (xs.indexOf(st.x) < 0) st.x = xs[0];
  }
  var x = st.x, y = coordYFor(mode, x, st.y);
  var parts = [];
  var gx, gy;
  for (gx = -4; gx <= 4; gx++) {
    if (!gx) continue;
    var X = coordMap(gx, 0).x;
    parts.push('<line x1="' + X + '" y1="30" x2="' + X + '" y2="330" class="coord-grid"/>');
    parts.push('<text x="' + X + '" y="346" text-anchor="middle" class="coord-tick">' + gx + '</text>');
  }
  for (gy = -5; gy <= 5; gy++) {
    if (!gy) continue;
    var Y = coordMap(0, gy).y;
    parts.push('<line x1="40" y1="' + Y + '" x2="380" y2="' + Y + '" class="coord-grid"/>');
    parts.push('<text x="30" y="' + (Y + 3.5) + '" text-anchor="end" class="coord-tick">' + gy + '</text>');
  }
  parts.push('<line x1="34" y1="180" x2="390" y2="180" class="coord-axis"/>');
  parts.push('<line x1="210" y1="24" x2="210" y2="338" class="coord-axis"/>');
  parts.push('<text x="388" y="174" text-anchor="end" class="coord-axis-label">x</text>');
  parts.push('<text x="218" y="34" class="coord-axis-label">y</text>');
  parts.push('<text x="202" y="174" text-anchor="end" class="coord-origin">O</text>');
  if (mode === 'linear') {
    var a = coordMap(-2.5, -4), b = coordMap(2, 5);
    parts.push('<line x1="' + a.x.toFixed(1) + '" y1="' + a.y.toFixed(1) + '" x2="' + b.x.toFixed(1) + '" y2="' + b.y.toFixed(1) + '" class="coord-line"/>');
    parts.push('<text x="' + (b.x - 72).toFixed(1) + '" y="' + (b.y + 22).toFixed(1) + '" class="coord-fn-label">y = 2x + 1</text>');
  } else if (mode === 'inverse') {
    [1, -1].forEach(function (sgn) {
      var d = [];
      for (var i = 0; i <= 80; i++) {
        var xx = sgn * (0.8 + i * (4 - 0.8) / 80);
        var yy = 4 / xx;
        if (Math.abs(yy) > 6.4) continue;
        var pt = coordMap(xx, yy);
        d.push((d.length ? 'L' : 'M') + pt.x.toFixed(1) + ' ' + pt.y.toFixed(1));
      }
      parts.push('<path d="' + d.join(' ') + '" class="coord-curve" clip-path="url(#coord-clip)"/>');
    });
    parts.push('<text x="274" y="72" class="coord-fn-label">y = 4/x</text>');
  }
  var P = coordMap(x, y);
  parts.push('<line x1="' + P.x.toFixed(1) + '" y1="' + P.y.toFixed(1) + '" x2="' + P.x.toFixed(1) + '" y2="180" class="coord-guide"/>');
  parts.push('<line x1="' + P.x.toFixed(1) + '" y1="' + P.y.toFixed(1) + '" x2="210" y2="' + P.y.toFixed(1) + '" class="coord-guide"/>');
  parts.push('<circle cx="' + P.x.toFixed(1) + '" cy="' + P.y.toFixed(1) + '" r="5.5" class="coord-point"/>');
  var lx = P.x + 10, ly = P.y - 10;
  if (lx > 350) lx = P.x - 78;
  if (ly < 42) ly = P.y + 20;
  parts.push('<text x="' + lx.toFixed(1) + '" y="' + ly.toFixed(1) + '" class="coord-point-label">P(' + coordFmt(x) + ', ' + coordFmt(y) + ')</text>');
  el('coord-scene').innerHTML = parts.join('');

  el('coord-x-out').textContent = coordFmt(x);
  el('coord-y-out').textContent = coordFmt(y);
  el('coord-pair').textContent = '(' + coordFmt(x) + ', ' + coordFmt(y) + ')';
  el('coord-x-val').textContent = coordFmt(x);
  el('coord-y-val').textContent = coordFmt(st.y);
  var xr = el('coord-x'), yr = el('coord-y');
  xr.max = String(xs.length - 1);
  xr.value = String(xs.indexOf(x));
  xr.setAttribute('aria-valuetext', '横坐标 x 等于 ' + coordFmt(x));
  yr.value = String(st.y);
  el('coord-y-row').hidden = mode !== 'point';
  yr.hidden = mode !== 'point';

  var title, tag, quad, formula, note, main, resNote, desc;
  if (mode === 'point') {
    title = '点 P 在哪里';
    tag = '定位';
    quad = coordQuadrant(x, y);
    formula = 'x = ' + coordFmt(x) + '，y = ' + coordFmt(y) + '；先横后纵，写作 (' + coordFmt(x) + ', ' + coordFmt(y) + ')';
    note = '从原点出发，沿 x 轴走 ' + coordFmt(x) + ' 个单位，再沿 y 轴方向走 ' + coordFmt(y) + ' 个单位，就到 P。';
    main = '点 P(' + coordFmt(x) + ', ' + coordFmt(y) + ') 在' + quad;
    resNote = '两个数各管一个方向：横坐标定左右，纵坐标定上下。';
    desc = '平面直角坐标系中，点 P 的坐标是 (' + coordFmt(x) + ', ' + coordFmt(y) + ')，位于' + quad + '。';
  } else if (mode === 'linear') {
    title = '一次函数 y = 2x + 1';
    tag = '一次函数';
    quad = '直线上的点';
    formula = 'y = 2×' + coordFmt(x) + ' + 1 = ' + coordFmt(y);
    note = 'k=2 表示 x 每增加 1，y 增加 2；b=1 表示直线与 y 轴交于 (0, 1)。';
    main = 'x = ' + coordFmt(x) + ' 时，y = ' + coordFmt(y);
    resNote = '每给一个 x，y 都唯一确定；把所有这样的点连起来，就是一条直线。';
    desc = '一次函数 y=2x+1 的图象是一条直线；当前 x=' + coordFmt(x) + '，对应 y=' + coordFmt(y) + '。';
  } else {
    title = '反比例函数 y = 4/x';
    tag = '反比例';
    quad = '双曲线上的点';
    formula = 'y = 4 ÷ ' + coordFmt(x) + ' = ' + coordFmt(y) + '；x×y = 4';
    note = 'x 不能为 0；x 与 y 的乘积恒为 4，所以点 (x, y) 与两坐标轴围成的矩形面积总是 4。';
    main = 'x = ' + coordFmt(x) + ' 时，y = ' + coordFmt(y);
    resNote = 'x 为正时图象在第一象限，x 为负时在第三象限；两支曲线关于原点对称。';
    desc = '反比例函数 y=4/x 的图象是两支双曲线；当前 x=' + coordFmt(x) + '，对应 y=' + coordFmt(y) + '。';
  }
  el('coord-chart-title').textContent = title;
  el('coord-tag').textContent = tag;
  el('coord-quad').textContent = quad;
  el('coord-formula').textContent = formula;
  el('coord-note').textContent = note;
  el('coord-result-main').textContent = main;
  el('coord-result-note').textContent = resNote;
  el('coord-svg-desc').textContent = desc;
  document.querySelectorAll('#coord-modes [data-cmode]').forEach(function (b) {
    var on = b.getAttribute('data-cmode') === mode;
    b.classList.toggle('is-on', on);
    b.setAttribute('aria-pressed', on ? 'true' : 'false');
  });
}
function initCoordsControls() {
  el('coord-modes').addEventListener('click', function (e) {
    var b = e.target.closest('[data-cmode]');
    if (!b) return;
    var mode = b.getAttribute('data-cmode');
    if (!COORD_MODES[mode]) return;
    state.coords.mode = mode;
    var xs = coordXValues(mode);
    if (xs.indexOf(state.coords.x) < 0) state.coords.x = mode === 'linear' ? 1 : 2;
    renderCoordsLab();
  });
  el('coord-x').addEventListener('input', function (e) {
    var xs = coordXValues(state.coords.mode);
    state.coords.x = xs[Math.max(0, Math.min(xs.length - 1, +e.target.value))];
    renderCoordsLab();
  });
  el('coord-y').addEventListener('input', function (e) {
    state.coords.y = +e.target.value;
    renderCoordsLab();
  });
  renderCoordsLab();
}

/* ---------- 实验室调度 ---------- */
function renderLabSection() {
  var root = el('lab-root');
  if (!root) return;
  var body = '';
  if (STORY.id === 'circle') body = circleLabHtml();
  else if (STORY.id === 'island') body = islandLabHtml();
  else if (STORY.id === 'triangle') body = triangleLabHtml();
  else if (STORY.id === 'prize') body = prizeLabHtml();
  else if (STORY.id === 'tangent') body = tangentLabHtml();
  else if (STORY.id === 'nightingale') body = nightingaleLabHtml();
  else if (STORY.id === 'zero') body = zeroLabHtml();
  else if (STORY.id === 'algebra') body = algebraLabHtml();
  else if (STORY.id === 'sphere') body = sphereLabHtml();
  else if (STORY.id === 'coords') body = coordsLabHtml();
  root.innerHTML = body + '<div class="hist-related" id="related-nodes"></div>';
  if (STORY.id === 'circle') { initCircleControls(); renderCircleLab(); }
  else if (STORY.id === 'island') { initIslandControls(); renderIslandLab(); }
  else if (STORY.id === 'triangle') { initTriangleControls(); renderTriangleLab(); }
  else if (STORY.id === 'prize') initPrizeControls();
  else if (STORY.id === 'tangent') initTangentControls();
  else if (STORY.id === 'nightingale') initNightingaleControls();
  else if (STORY.id === 'zero') initZeroControls();
  else if (STORY.id === 'algebra') initAlgebraControls();
  else if (STORY.id === 'sphere') initSphereControls();
  else if (STORY.id === 'coords') initCoordsControls();
  renderRelated();
  renderLabExplain();
}

/* ---------- 数学家小传 + 本地遇见记录 ---------- */
function isMet(id) { return state.met.indexOf(id) >= 0; }
function saveMet() { try { localStorage.setItem(MET_KEY, JSON.stringify(state.met)); } catch (e) {} }
function syncMetUI() {
  el('met-count').textContent = String(state.met.length);
  el('met-total').textContent = String(HISTORY.people.length);
  document.querySelectorAll('[data-met]').forEach(function (b) {
    var id = b.getAttribute('data-met'), on = isMet(id);
    b.setAttribute('aria-pressed', on ? 'true' : 'false');
    b.textContent = on ? '已遇见 ✓' : '标记为已遇见';
    var card = b.closest('.hist-person-card');
    if (card) card.classList.toggle('is-met', on);
  });
}
function orderedPeople() {
  var rel = STORY.people || [];
  return HISTORY.people.slice().sort(function (a, b) {
    return (rel.indexOf(b.id) >= 0 ? 1 : 0) - (rel.indexOf(a.id) >= 0 ? 1 : 0);
  });
}
function renderPeople() {
  var target = parseHash().get('person');
  var rel = STORY.people || [];
  el('hist-people').innerHTML = orderedPeople().map(function (p) {
    var open = (p.id === 'liu-hui' && (state.story === 'circle' || state.story === 'island')) || p.id === target;
    var inStory = rel.indexOf(p.id) >= 0;
    var sourceLinks = (p.sources || []).map(function (sid) {
      var s = SOURCES[sid];
      return s ? '<a href="#source=' + esc(sid) + '">' + esc(s.title) + '</a>' : '';
    }).join('');
    return '<article class="hist-person-card' + (isMet(p.id) ? ' is-met' : '') + '" id="person-' + esc(p.id) + '" data-person="' + esc(p.id) + '">' +
      '<div class="hist-person-head"><div class="hist-emblem" aria-hidden="true"><span>' + esc(p.emblem) + '</span></div>' +
        '<div class="hist-person-basic"><div class="hist-person-meta"><span>' + esc(p.era) + '</span><span>' + esc(p.place) + '</span>' + (inStory ? '<span class="hist-in-story">本故事出场</span>' : '') + '</div>' +
          '<h3>' + esc(p.name) + '</h3><p class="hist-role">' + esc(p.role) + '</p><p class="hist-summary">' + esc(p.summary) + '</p>' +
          '<div class="hist-person-actions"><button type="button" class="hist-met-btn" data-met="' + esc(p.id) + '" aria-pressed="' + (isMet(p.id) ? 'true' : 'false') + '">' + (isMet(p.id) ? '已遇见 ✓' : '标记为已遇见') + '</button><span class="hist-emblem-note">现代教学徽记，不是历史画像</span></div></div></div>' +
      '<details class="hist-bio"' + (open ? ' open' : '') + '><summary><span>读小传</span><em>一个人 · 一道题 · 一个世界</em></summary>' +
        '<div class="hist-bio-body"><div class="hist-bio-text">' + p.bio.map(function (x) { return '<p>' + esc(x) + '</p>'; }).join('') + '</div>' +
          '<aside class="hist-bio-side"><div><span>他关心的问题</span><p>' + esc(p.question) + '</p></div><div><span>后来打开的世界</span><p>' + esc(p.world) + '</p></div><div class="hist-bio-sources"><span>故事出处</span>' + sourceLinks + '</div></aside></div>' +
      '</details></article>';
  }).join('');
  el('hist-people').querySelectorAll('[data-met]').forEach(function (b) {
    b.addEventListener('click', function () {
      var id = b.getAttribute('data-met');
      if (!PEOPLE[id]) return;
      var idx = state.met.indexOf(id);
      if (idx >= 0) { state.met.splice(idx, 1); toast('已取消标记：' + PEOPLE[id].name); }
      else { state.met.push(id); toast('已遇见 ' + PEOPLE[id].name + '，浏览器会在本地记住'); }
      saveMet(); syncMetUI();
    });
  });
  syncMetUI();
}

/* ---------- 故事出处 ---------- */
var KIND_CLASS = { '史料记载': 'record', '学术研究': 'study', '传说轶事': 'legend', '情境改编': 'adapt' };
function orderedSources() {
  var rel = STORY.sources || [];
  return HISTORY.sources.slice().sort(function (a, b) {
    return (rel.indexOf(b.id) >= 0 ? 1 : 0) - (rel.indexOf(a.id) >= 0 ? 1 : 0);
  });
}
function renderSources() {
  el('source-legend').innerHTML = HISTORY.labels.map(function (l) {
    return '<div class="hist-legend-item"><span class="hist-prov is-' + esc(l.id) + '">' + esc(l.name) + '</span><p>' + esc(l.desc) + '</p></div>';
  }).join('');
  var rel = STORY.sources || [];
  el('hist-sources').innerHTML = orderedSources().map(function (s) {
    var cls = KIND_CLASS[s.kind] || 'study';
    var current = rel.indexOf(s.id) >= 0;
    return '<article class="hist-source-card' + (current ? ' is-current-story' : '') + '" id="source-' + esc(s.id) + '"><details class="hist-source-details"><summary><span class="hist-prov is-' + esc(cls) + '">' + esc(s.kind) + '</span><span class="hist-source-title">' + esc(s.title) + '</span>' + (current ? '<span class="hist-source-current">本手稿引用</span>' : '') + '<span class="hist-source-more">查看出处与说明</span></summary>' +
      '<div class="hist-source-body"><p class="hist-citation">' + esc(s.citation) + '</p>' + (s.url ? '<a class="hist-source-url" href="' + esc(s.url) + '" target="_blank" rel="noopener noreferrer">打开原始页面 ↗</a>' : '') + (s.quote ? '<blockquote class="hist-quote"><span>原文摘录</span>' + esc(s.quote) + '</blockquote>' : '') + '<ul>' + (s.notes || []).map(function (n) { return '<li>' + esc(n) + '</li>'; }).join('') + '</ul></div></details></article>';
  }).join('');
}

/* ---------- Hash 深链：从搜索直达故事、人物或出处 ---------- */
var flashTimer = null;
function flashNode(node) {
  if (!node) return;
  document.querySelectorAll('.is-flash').forEach(function (x) { x.classList.remove('is-flash'); });
  node.classList.add('is-flash');
  clearTimeout(flashTimer);
  flashTimer = setTimeout(function () { node.classList.remove('is-flash'); }, 1800);
  try { node.scrollIntoView({ behavior: 'smooth', block: 'center' }); } catch (e) { node.scrollIntoView(); }
}
function applyHashTarget() {
  var p = parseHash();
  var person = p.get('person'), source = p.get('source');
  if (person && el('person-' + person)) {
    var card = el('person-' + person);
    var det = card.querySelector('details');
    if (det) det.open = true;
    flashNode(card);
  } else if (source && el('source-' + source)) {
    var card2 = el('source-' + source);
    var det2 = card2.querySelector('details');
    if (det2) det2.open = true;
    flashNode(card2);
  }
}

function handleHashChange() {
  var raw = (location.hash || '').replace(/^#/, '');
  // 页内锚点（#reader / #hist-lab 等）不带参数，只做滚动定位；
  // 点它会触发 popstate，不能按「无参数 → 回到 01」处理（否则手机端点「开始阅读」会跳回手稿 01）。
  if (raw && raw.indexOf('=') < 0) { applyHashTarget(); return; }
  var p = parseHash();
  // 书架切换用 pushState，学段切换用 replaceState；回到无参数的初始条目时回默认手稿。
  var plain = !p.get('story') && !p.get('person') && !p.get('source');
  var sid = plain ? HISTORY.stories[0].id : p.get('story');
  var g = plain ? 'p' : p.get('grade');
  if (sid && storyById(sid) && sid !== state.story) selectStory(sid, false);
  if (g && GRADE_META[g] && g !== state.grade) {
    state.grade = g;
    renderGradeTabs(); renderGrade(); renderLabExplain();
    if (STORY.id === 'triangle') renderTriangleSide();
  }
  applyHashTarget();
}

/* ---------- 启动 ---------- */
renderHero();
renderStoryNav();
renderGradeTabs();
renderGrade();
renderLabSection();
renderTimelineAndQuestion();
renderPeople();
renderSources();
window.addEventListener('popstate', handleHashChange);
window.addEventListener('hashchange', function () {
  if (location.hash.indexOf('=') >= 0) handleHashChange();
});
setTimeout(applyHashTarget, 60);

