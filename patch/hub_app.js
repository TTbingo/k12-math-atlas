/* K-12 总控中枢运行时 */
'use strict';

var K12 = __K12__;
var CORPUS = __CORPUS__;
var AUX = __AUX__;
var RES = __RES__;

var SM = {
  p: { name: '小学', file: 'primary.html', cls: 'b-p' },
  j: { name: '初中', file: 'junior.html', cls: 'b-j' },
  s: { name: '高中', file: 'senior.html', cls: 'b-s' }
};
var IM = Object.create(null), TM = Object.create(null);
var UP = Object.create(null), DN = Object.create(null);
K12.threads.forEach(function (t) { TM[t.id] = t; });
K12.items.forEach(function (it) { IM[it.k] = it; });
K12.bridges.forEach(function (b) {
  (DN[b[0]] = DN[b[0]] || []).push({ k: b[1], r: b[2] });
  (UP[b[1]] = UP[b[1]] || []).push({ k: b[0], r: b[2] });
});

function esc(s) {
  return String(s == null ? '' : s)
    .replace(/&/g, '&amp;').replace(/</g, '&lt;')
    .replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}
function el(id) { return document.getElementById(id); }

/* ---------- 主题（与三站共享 k12_math_theme） ---------- */
(function () {
  var saved = null;
  try { saved = localStorage.getItem('k12_math_theme'); } catch (e) {}
  if (saved === 'dark' || saved === 'light') {
    document.documentElement.setAttribute('data-theme', saved);
  }
  function syncBtn() {
    el('theme-btn').textContent =
      document.documentElement.getAttribute('data-theme') === 'dark' ? '切换浅色' : '切换深色';
  }
  syncBtn();
  el('theme-btn').addEventListener('click', function () {
    var cur = document.documentElement.getAttribute('data-theme');
    var next = cur === 'dark' ? 'light' : 'dark';
    document.documentElement.setAttribute('data-theme', next);
    try { localStorage.setItem('k12_math_theme', next); } catch (e) {}
    syncBtn();
  });
})();

/* ---------- 掌握度（白名单口径 94 + 83 + 38 = 215） ---------- */
(function () {
  var set = { p: new Set(), j: new Set(), s: new Set() };
  K12.items.forEach(function (x) { set[x.st].add(x.id); });
  var keys = {
    p: 'math_atlas_complete_prog',
    j: 'junior_math_atlas_prog',
    s: 'senior_math_atlas_progress_v1'
  };
  function count(st) {
    var n = 0;
    try {
      var raw = JSON.parse(localStorage.getItem(keys[st]) || '{}');
      Object.keys(raw).forEach(function (id) {
        if (raw[id] === 'mastered' && set[st].has(id)) n++;
      });
    } catch (e) {}
    return n;
  }
  var total = 0;
  ['p', 'j', 's'].forEach(function (st) {
    var n = count(st), all = set[st].size;
    total += n;
    el('prog-' + st + '-txt').textContent = n + ' / ' + all;
    el('prog-' + st + '-bar').style.width = (all ? Math.round(n / all * 100) : 0) + '%';
  });
  el('total-pill').innerHTML = '已掌握 <b>' + total + '</b> / 215';

  var strip = el('aux-strip');
  AUX.filter(function (a) {
    return ['hs-00', 'hs-01', 'hs-48', 'hs-49'].indexOf(a.id) >= 0;
  }).forEach(function (a) {
    var link = document.createElement('a');
    link.href = 'senior.html#open=' + encodeURIComponent(a.id);
    link.textContent = a.t;
    link.setAttribute('data-stage-link', 'senior.html');
    strip.appendChild(link);
  });
})();

/* ---------- 抽屉 ---------- */
var mask = el('dr-mask'), dr = el('dr-panel');
var lastFocus = null;
function closeDr() {
  mask.classList.remove('is-open');
  dr.classList.remove('is-open');
  if (lastFocus) { try { lastFocus.focus(); } catch (e) {} }
}
mask.addEventListener('click', closeDr);
el('dr-close').addEventListener('click', closeDr);
document.addEventListener('keydown', function (e) {
  if (e.key === 'Escape') closeDr();
});

function openSnap(key) {
  var it = IM[key];
  if (!it) return;
  var sm = SM[it.st], th = TM[it.th];
  var ups = UP[key] || [], dns = DN[key] || [];
  var html = '<div class="k12-dr-tags">' +
    '<span class="k12-dr-tag is-stage">' + esc(sm.name) + ' · ' + esc(it.v) + '</span>' +
    '<span class="k12-dr-tag">L' + (it.lv + 1) + ' · ' + esc(K12.levels[it.lv]) + '</span>' +
    (th ? '<span class="k12-dr-tag is-axis">' + esc(th.name) + '</span>' : '') +
    (it.lab ? '<span class="k12-dr-tag">含试验台</span>' : '') + '</div>' +
    '<h3 class="k12-dr-title">' + esc(it.t) + '</h3>' +
    '<div class="k12-dr-box"><strong>核心本质</strong>' + esc(it.e || it.s) + '</div>';

  function group(title, arr, isUp) {
    if (!arr.length) return '';
    return '<div class="k12-dr-box"><strong>' + title + '</strong>' +
      arr.map(function (x) {
        var t = IM[x.k];
        if (!t) return '';
        return '<button class="k12-dr-link" type="button" data-snap="' + esc(x.k) + '">' +
          SM[t.st].name + ' · ' + esc(t.t) + '<br><span style="color:var(--mut);font-size:11px">' +
          esc(x.r) + '</span></button>';
      }).join('') + '</div>';
  }
  html += group('向下溯源', ups) + group('向上延伸', dns);

  el('dr-body').innerHTML = html;
  el('dr-body').querySelectorAll('[data-snap]').forEach(function (b) {
    b.addEventListener('click', function () { openSnap(b.getAttribute('data-snap')); });
  });

  el('dr-foot').innerHTML = '<button class="k12-dr-go" type="button">打开「' + sm.name +
    '站」完整正文与试验台 →</button><p class="k12-dr-note">到站后可点底部的返回胶囊回到这里。</p>';
  el('dr-foot').querySelector('.k12-dr-go').addEventListener('click', function () {
    if (/^(blob:|data:|about:)$/.test(location.protocol)) {
      alert('单文件预览模式无法跳转到别站。把四个 html 放在同一目录再打开即可。');
      return;
    }
    location.href = sm.file + '#open=' + encodeURIComponent(it.id);
  });

  lastFocus = document.activeElement;
  mask.classList.add('is-open');
  dr.classList.add('is-open');
  el('dr-close').focus();
}

/* ---------- 搜索（标题 > 概念 > 关键词层） ---------- */
var sIn = el('global-search'), sRes = el('search-results');

function mark(text, q) {
  var low = text.toLowerCase(), ql = q.toLowerCase();
  var i = low.indexOf(ql);
  if (i < 0) return esc(text);
  return esc(text.slice(0, i)) + '<mark>' + esc(text.slice(i, i + q.length)) +
    '</mark>' + esc(text.slice(i + q.length));
}

function snippetAround(text, q) {
  var low = text.toLowerCase(), idx = low.indexOf(q);
  if (idx < 0) return esc(text.slice(0, 60));
  var a = Math.max(0, idx - 16), b = Math.min(text.length, idx + q.length + 30);
  return (a > 0 ? '…' : '') + mark(text.slice(a, b), q) + (b < text.length ? '…' : '');
}

function snippetBySegment(text, q) {
  // 语料是按「 · 」切开的短语串。命中短语本身不长就整段显示，
  // 太长才在段内开窗，避免拼出「圆 的面积」这种切口
  var parts = text.split(' · ');
  var hit = -1;
  for (var i = 0; i < parts.length; i++) {
    if (parts[i].toLowerCase().indexOf(q.toLowerCase()) >= 0) { hit = i; break; }
  }
  if (hit < 0) return esc(text.slice(0, 60));
  var core = parts[hit];
  if (core.length <= 52) {
    var from = Math.max(0, hit - 1), to = Math.min(parts.length, hit + 2);
    return (from > 0 ? '…' : '') + mark(parts.slice(from, to).join(' · '), q) +
      (to < parts.length ? '…' : '');
  }
  return (hit > 0 ? '…' : '') + snippetAround(core, q) +
    (hit + 1 < parts.length ? '…' : '');
}

function runSearch(q) {
  var ql = q.toLowerCase();
  var hits = [];
  K12.items.forEach(function (it) {
    var t = it.t.toLowerCase();
    var meta = (it.v + ' ' + it.s + ' ' + it.e).toLowerCase();
    var corpus = (CORPUS[it.k] || '').toLowerCase();
    var score = 0, snip = '', kind = '';
    if (t.indexOf(ql) >= 0) {
      score = 30; kind = '标题';
      snip = esc(it.s.slice(0, 64));
    } else if (meta.indexOf(ql) >= 0) {
      score = 20; kind = '概念';
      snip = snippetAround(it.s + ' ' + it.e, ql);
    } else if (corpus.indexOf(ql) >= 0) {
      score = 10; kind = '关键词';
      snip = snippetBySegment(CORPUS[it.k] || '', ql);
    }
    if (score) hits.push({ it: it, score: score, snip: snip, kind: kind });
  });
  hits.sort(function (a, b) { return b.score - a.score || a.it.lv - b.it.lv; });

  if (!q) { sRes.classList.remove('is-on'); sRes.innerHTML = ''; return; }

  // 导读 / 公式速查 / 术语表不属于 215 知识点，但用户会搜这些词
  var auxHits = AUX.filter(function (a) {
    return (a.t + ' ' + (a.v || '') + ' ' + (a.q || '')).toLowerCase().indexOf(ql) >= 0;
  }).slice(0, 4);

  if (!hits.length && !auxHits.length) {
    sRes.innerHTML = '<div class="sr-head"><span>「' + esc(q) +
      '」在 215 篇的标题、本质、关键词里都没命中。冷门例题原文请进对应学段站用站内搜索。</span></div>';
    sRes.classList.add('is-on');
    return;
  }
  var top = hits.slice(0, 30);
  var auxHtml = auxHits.map(function (a) {
    return '<a class="sr-item" href="senior.html#open=' + encodeURIComponent(a.id) +
      '" data-stage-link="senior.html"><span><span class="sr-t">' + esc(a.t) + '</span>' +
      '<span class="sr-s">高中附录与导读 · 点开直接看速查内容</span></span>' +
      '<span class="sr-badge b-s">速查</span></a>';
  }).join('');

  sRes.innerHTML = '<div class="sr-head"><span>命中 ' + (hits.length + auxHits.length) +
    ' 条</span><span>标题 › 概念 › 关键词，按此优先级排序</span></div>' + top.map(function (h) {
      var sm = SM[h.it.st];
      return '<button class="sr-item" type="button" data-snap="' + esc(h.it.k) + '">' +
        '<span><span class="sr-t">' + esc(h.it.t) + (h.it.lab ? ' 🧪' : '') + '</span>' +
        '<span class="sr-s">' + h.snip + '</span></span>' +
        '<span class="sr-badge ' + sm.cls + '">' + sm.name + ' · ' + esc(h.it.v) + '</span>' +
        '</button>';
    }).join('') + auxHtml;
  sRes.querySelectorAll('[data-snap]').forEach(function (b) {
    b.addEventListener('click', function () { openSnap(b.getAttribute('data-snap')); });
  });
  sRes.classList.add('is-on');
}

var searchTimer = null;
sIn.addEventListener('input', function () {
  clearTimeout(searchTimer);
  var v = sIn.value.trim();
  searchTimer = setTimeout(function () { runSearch(v); }, 90);
});
sIn.addEventListener('keydown', function (e) {
  if (e.key === 'Escape') { sIn.value = ''; runSearch(''); sIn.blur(); }
});
document.addEventListener('click', function (e) {
  if (!e.target.closest('.search')) sRes.classList.remove('is-on');
});

/* ---------- 7 轴 × 6 级 ---------- */
var activeThread = K12.threads[0].id;
function renderThreads() {
  var tabs = el('thread-tabs');
  tabs.innerHTML = K12.threads.map(function (t) {
    return '<button class="th-tab' + (t.id === activeThread ? ' is-on' : '') +
      '" type="button" data-th="' + t.id + '">' + t.icon + ' ' + esc(t.name) + '</button>';
  }).join('');
  tabs.querySelectorAll('[data-th]').forEach(function (b) {
    b.addEventListener('click', function () {
      activeThread = b.getAttribute('data-th');
      renderThreads();
    });
  });

  var th = TM[activeThread];
  var cls = ['b-p', 'b-p', 'b-j', 'b-j', 'b-s', 'b-s'];
  var panel = el('thread-panel');
  panel.innerHTML = '<p class="panel-desc"><b>' + th.icon + ' ' + esc(th.name) + '：</b>' +
    esc(th.desc) + '</p><div class="lv-grid">' +
    K12.levels.map(function (name, i) {
      var list = K12.items.filter(function (x) { return x.th === activeThread && x.lv === i; });
      return '<div class="lv-col"><div class="lv-col-h">' +
        '<span class="sc-badge ' + cls[i] + '">L' + (i + 1) + ' ' + esc(name) + '</span>' +
        '<span class="lv-count">' + list.length + '</span></div>' +
        '<div class="lv-step">' + esc(th.steps[i]) + '</div>' +
        '<div class="lv-list">' + (list.length ? list.map(function (it) {
          return '<button class="node" type="button" data-snap="' + esc(it.k) + '">' +
            '<span class="node-t">' + esc(it.t) + (it.lab ? ' 🧪' : '') + '</span>' +
            '<span class="node-v">' + esc(it.v) + '</span></button>';
        }).join('') : '<div class="lv-empty">本级无独立篇目</div>') + '</div></div>';
    }).join('') + '</div>';
  panel.querySelectorAll('[data-snap]').forEach(function (b) {
    b.addEventListener('click', function () { openSnap(b.getAttribute('data-snap')); });
  });
}
renderThreads();

/* ---------- 精选免费学习资源附录（不计入分母） ---------- */
(function renderResources() {
  if (!RES || !RES.cards) return;
  if (RES.title) el('res-h').textContent = '📚 ' + RES.title;
  if (RES.sub) el('res-sub').textContent = RES.sub;
  // 中枢是全学段目录：可汗学院把小初年级合在一起列，总入口只留一个
  function hubLinks(c) {
    if (!c.linksByStage) return c.links || [];
    var out = (c.linksByStage.p || []).slice();
    (c.linksByStage.j || []).forEach(function (a) {
      if (!out.some(function (x) { return x.u === a.u; })) out.push(a);
    });
    return out;
  }
  el('res-grid').innerHTML = RES.cards.map(function (c) {
    var links = hubLinks(c);
    if (!links.length) return '';
    return '<div class="res-card">' +
      '<h3>' + esc(c.icon || '') + ' ' + esc(c.title) + '</h3>' +
      '<p>' + esc(c.desc) + '</p>' +
      '<div class="res-links">' + links.map(function (a) {
        return '<a class="res-pill" href="' + esc(a.u) + '" target="_blank" rel="noopener noreferrer">' +
          esc(a.t) + ' ↗</a>';
      }).join('') + '</div></div>';
  }).join('');
})();

/* ---------- 沙箱下拦截跨文件跳转 ---------- */
document.querySelectorAll('[data-stage-link]').forEach(function (a) {
  a.addEventListener('click', function (e) {
    if (/^(blob:|data:|about:)$/.test(location.protocol)) {
      e.preventDefault();
      alert('单文件预览模式：把四个 html 放在同一目录再打开就能互相跳转。');
    }
  });
});
