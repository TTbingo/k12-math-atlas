/* K-12 总控中枢运行时 */
'use strict';

var K12 = __K12__;
var CORPUS = __CORPUS__;
var AUX = __AUX__;
var RES = __RES__;
var QR = __QR__;
var HIST = __HISTORY__;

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
  var rel = b[3] || 'prereq';
  (DN[b[0]] = DN[b[0]] || []).push({ k: b[1], r: b[2], rel: rel });
  (UP[b[1]] = UP[b[1]] || []).push({ k: b[0], r: b[2], rel: rel });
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

var toastTimer = null;
function showToast(msg) {
  var t = el('k12-toast');
  if (!t) return;
  t.textContent = msg;
  t.classList.add('is-on');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(function () { t.classList.remove('is-on'); }, 2400);
}

/* ---------- 掌握度（白名单口径 = 三学段核心篇数之和，支持 JSON 跨端备份/恢复） ---------- */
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
  function renderLearning() {
    var section = el('resume-learning');
    var resume = el('resume-link');
    var review = el('review-list');
    var list = review.querySelector('ul');
    resume.hidden = true;
    try {
      var saved = JSON.parse(localStorage.getItem('k12_last_read') || 'null');
      var item = saved && IM[saved.key];
      if (item) {
        resume.textContent = '继续阅读 · ' + item.t;
        resume.href = SM[item.st].file + '#open=' + encodeURIComponent(item.id) + '&resume=1&from=hub';
        resume.hidden = false;
      }
    } catch (e) {}
    list.replaceChildren();
    stages.forEach(function (st) {
      var progress;
      try { progress = K12QR.readProgress(keys[st]); } catch (e) { return; }
      set[st].forEach(function (id) {
        if (progress[id] !== 'review') return;
        var li = document.createElement('li');
        var link = document.createElement('a');
        link.href = SM[st].file + '#open=' + encodeURIComponent(id) + '&from=hub';
        link.textContent = IM[st + ':' + id].t;
        li.append(link);
        list.append(li);
      });
    });
    review.hidden = !list.children.length;
    review.querySelector('summary').textContent = '需要复习 · ' + list.children.length + ' 篇';
    section.hidden = resume.hidden && review.hidden;
  }
  function renderProgress() {
    var total = 0;
    ['p', 'j', 's'].forEach(function (st) {
      var n = count(st), all = set[st].size;
      total += n;
      el('prog-' + st + '-txt').textContent = n + ' / ' + all;
      el('prog-' + st + '-bar').style.width = (all ? Math.round(n / all * 100) : 0) + '%';
    });
    el('total-pill').innerHTML = '已掌握 <b>' + total + '</b> / __N_ALL__';
    return total;
  }

  var expBtn = el('prog-export-btn');
  var impBtn = el('prog-import-btn');
  var impIn = el('prog-import-input');
  var undoBtn = el('prog-undo-btn');
  var stages = Object.keys(keys);
  var lastRestore = null;
  function snapshot() {
    return stages.map(function (st) { return localStorage.getItem(keys[st]); });
  }
  function writeSnapshot(next, before) {
    var written = [];
    try {
      stages.forEach(function (st, i) {
        if (next[i] === before[i]) return;
        if (next[i] === null) localStorage.removeItem(keys[st]);
        else localStorage.setItem(keys[st], next[i]);
        written.push(i);
      });
    } catch (e) {
      var restored = true;
      written.reverse().forEach(function (i) {
        var key = keys[stages[i]];
        try {
          if (before[i] === null) localStorage.removeItem(key);
          else localStorage.setItem(key, before[i]);
        } catch (error) { restored = false; }
      });
      renderProgress();
      showToast(restored ? '保存失败，原进度未更改' : '恢复未完成，请检查导入前备份');
      return false;
    }
    refreshLearning();
    return true;
  }
  undoBtn.addEventListener('click', function () {
    try {
      var current = snapshot();
      if (!lastRestore || current.some(function (v, i) { return v !== lastRestore.after[i]; })) {
        showToast('进度此后已有修改，无法安全撤回');
        return;
      }
      if (!writeSnapshot(lastRestore.before, current)) return;
      lastRestore = null;
      undoBtn.hidden = true;
      showToast('已撤回本次恢复');
    } catch (e) { showToast('无法读取进度，请检查浏览器存储'); }
  });
  function refreshLearning() { renderProgress(); renderLearning(); }
  refreshLearning();
  window.addEventListener('pageshow', refreshLearning);
  window.addEventListener('storage', refreshLearning);
  if (expBtn) {
    expBtn.addEventListener('click', function () {
      var payload = { version: 1, exportedAt: new Date().toISOString(), progress: {} };
      try {
        stages.forEach(function (st) { payload.progress[st] = K12QR.readProgress(keys[st]); });
      } catch (e) {
        showToast('有进度无法读取，未生成备份');
        return;
      }
      var blob = new Blob([JSON.stringify(payload, null, 2)], { type: 'application/json' });
      var a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = 'k12-math-atlas-progress.json';
      a.click();
      setTimeout(function () { URL.revokeObjectURL(a.href); }, 1000);
      showToast('已导出三学段学习进度');
    });
  }
  if (impBtn && impIn) {
    impBtn.addEventListener('click', function () { impIn.value = ''; impIn.click(); });
    impIn.addEventListener('change', function () {
      var file = impIn.files && impIn.files[0];
      if (!file) return;
      var reader = new FileReader();
      reader.onload = function () {
        try {
          var obj = JSON.parse(String(reader.result || '{}'));
          var prog = obj && obj.progress;
          var isMap = function (v) { return v && typeof v === 'object' && !Array.isArray(v); };
          if (obj.version !== 1 || !isMap(prog) || Object.keys(prog).length !== stages.length)
            throw new Error('invalid');
          // 附录和导读也能标记进度，但不计入核心篇目掌握数。
          var allowedSenior = new Set(AUX.map(function (a) { return a.id; }));
          var size = 0;
          stages.forEach(function (st) {
            if (!isMap(prog[st])) throw new Error('invalid');
            Object.keys(prog[st]).forEach(function (id) {
              if (!set[st].has(id) && !(st === 's' && allowedSenior.has(id))) throw new Error('id');
              if (prog[st][id] !== 'mastered' && prog[st][id] !== 'review') throw new Error('status');
              size++;
            });
          });
          var before;
          try {
            before = snapshot();
            if (before.some(function (v) { return v !== null; })) {
              var added = 0, changed = 0, removed = 0, unreadable = false;
              stages.forEach(function (st, i) {
                var old;
                try { old = K12QR.readProgress(keys[st]); }
                catch (e) { unreadable = true; return; }
                Object.keys(prog[st]).forEach(function (id) {
                  if (!Object.hasOwn(old, id)) added++;
                  else if (old[id] !== prog[st][id]) changed++;
                });
                Object.keys(old).forEach(function (id) {
                  if (!Object.hasOwn(prog[st], id)) removed++;
                });
              });
              var details = unreadable ? '旧记录有无法读取的内容。' :
                '新增 ' + added + ' 条，改变 ' + changed + ' 条，移除 ' + removed + ' 条。';
              if (!confirm('恢复 ' + size + ' 条进度？' + details)) return;
              if (snapshot().some(function (v, i) { return v !== before[i]; })) {
                showToast('进度刚刚更新，请重新导入');
                return;
              }
              localStorage.setItem('k12_progress_before_import', JSON.stringify(
                Object.fromEntries(stages.map(function (st, i) { return [st, before[i]]; }))));
            }
          } catch (e) { showToast('无法读取或备份现有进度，未执行恢复'); return; }
          var after = stages.map(function (st) { return JSON.stringify(prog[st]); });
          if (!writeSnapshot(after, before)) return;
          lastRestore = { before: before, after: after };
          undoBtn.hidden = false;
          showToast('进度已恢复');
        } catch (e) {
          showToast('导入失败：请选择本站点导出的进度 JSON 文件');
        }
      };
      reader.onerror = function () { showToast('无法读取备份文件'); };
      reader.readAsText(file);
    });
  }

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
var snapStack = [], snapCur = '';
function closeDr() {
  if (!dr.classList.contains('is-open')) return;
  mask.classList.remove('is-open');
  dr.classList.remove('is-open');
  if (lastFocus && lastFocus.isConnected) lastFocus.focus();
}
mask.addEventListener('click', closeDr);
el('dr-close').addEventListener('click', closeDr);
document.addEventListener('keydown', function (e) {
  K12QR.keepDrawerFocus(dr, e);
  if (e.key === 'Escape' && !e.isComposing && dr.classList.contains('is-open')) {
    e.preventDefault();
    closeDr();
  }
});

// 关系类型标签：向上延伸里混着前置、衔接、延伸与类比（审查反馈「区分强弱关系」）
var REL_LABEL = { prereq: '前置', bridge: '衔接', extend: '延伸', analogy: '类比' };
function relBadge(rel) {
  if (!rel) return '';
  return '<span class="k12-rel' + (rel === 'prereq' ? ' is-strong' : '') + '">' +
    esc(REL_LABEL[rel] || rel) + '</span>';
}

function openSnap(key, opts) {
  opts = opts || {};
  var it = IM[key];
  if (!it) return;
  if (opts.back) {
    snapCur = key;
  } else if (opts.push) {
    if (snapCur && snapCur !== key) snapStack.push(snapCur);
    snapCur = key;
  } else {
    snapStack = [];
    snapCur = key;
  }
  el('dr-title').textContent = '知识点快照';
  var sm = SM[it.st], th = TM[it.th];
  var upsAll = UP[key] || [], dns = DN[key] || [];
  var ups = upsAll.filter(function (x) { return x.rel === 'prereq'; });
  var html = (snapStack.length
    ? '<button class="qr-back snap-back" type="button" data-snap-back>‹ 上一个快照</button>' : '') +
    '<div class="k12-dr-tags">' +
    '<span class="k12-dr-tag is-stage">' + esc(sm.name) + ' · ' + esc(it.v) + '</span>' +
    '<span class="k12-dr-tag">L' + (it.lv + 1) + ' · ' + esc(K12.levels[it.lv]) + '</span>' +
    (th ? '<span class="k12-dr-tag is-axis">' + esc(th.name) + '</span>' : '') +
    (it.lab ? '<span class="k12-dr-tag">含实验台</span>' : '') + '</div>' +
    '<h3 class="k12-dr-title">' + esc(it.t) + '</h3>' +
    '<div class="k12-dr-box"><strong>核心本质</strong>' + esc(it.e || it.s) + '</div>';

  function group(title, arr, withRel) {
    if (!arr.length) return '';
    return '<div class="k12-dr-box"><strong>' + title + '</strong>' +
      arr.map(function (x) {
        var t = IM[x.k];
        if (!t) return '';
        return '<button class="k12-dr-link" type="button" data-snap="' + esc(x.k) + '">' +
          (withRel ? relBadge(x.rel) : '') +
          SM[t.st].name + ' · ' + esc(t.t) + '<br><span style="color:var(--mut);font-size:11px">' +
          esc(x.r) + '</span></button>';
      }).join('') + '</div>';
  }
  html += group('向下溯源', ups, false) + group('向上延伸', dns, true);
  if (!ups.length && !dns.length) {
    html += '<div class="k12-dr-box"><strong>跨学段关系</strong>' +
      (upsAll.length
        ? '本篇暂无前置桥；与更低学段的联系较弱（延伸/类比），只在来源篇目的「向上延伸」里显示。'
        : '本篇起点在本学段，暂无跨学段前置记录。') + '</div>';
  }

  el('dr-body').innerHTML = html;
  el('dr-body').scrollTop = 0;
  el('dr-body').querySelectorAll('[data-snap]').forEach(function (b) {
    b.addEventListener('click', function () {
      openSnap(b.getAttribute('data-snap'), { push: true });
    });
  });
  var sb = el('dr-body').querySelector('[data-snap-back]');
  if (sb) sb.addEventListener('click', function () {
    var prev = snapStack.pop();
    if (prev) openSnap(prev, { back: true });
  });

  el('dr-foot').innerHTML = '<button class="k12-dr-go" type="button">查看原文 →</button><p class="k12-dr-note">到站后页面底部会显示「← 返回总览」胶囊，点它回到这里。</p>';
  el('dr-foot').querySelector('.k12-dr-go').addEventListener('click', function () {
    if (/^(blob:|data:|about:)$/.test(location.protocol)) {
      alert('单文件预览模式无法跳转到别站。把四个 html 放在同一目录再打开即可。');
      return;
    }
    location.href = sm.file + '#open=' + encodeURIComponent(it.id) + '&from=hub';
  });

  if (!dr.classList.contains('is-open')) lastFocus = document.activeElement;
  mask.classList.add('is-open');
  dr.classList.add('is-open');
  el('dr-body').scrollTop = 0;
  el('dr-close').focus();
}

/* ---------- 公式与术语速查（复用上面同一个抽屉，只替换 body/foot） ----------
   数据 QR 来自 build/data/quickref.json（205 术语 + 435 公式，含小初 103 条）；
   中枢默认看全部，可按 p/j/s 过滤；每条术语自带 defn/use（205/205 已补全），
   按学段分义的 27 条另带 defn_by：选中某学段时先给本学段说法，
   其余折叠成「其他学段怎么说」，5 条超纲词带 tag 徽章。
   关联篇目按 core（标题 / 关键词 / 首次定义章命中数）排过序：首屏只展开
   min(core, 4) 张，其余进 .qr-more 折叠；关联一条没删，只是不再铺满。
   点开不再需要回查篇目正文；正文 DOM 不动。 */
var qrState = { tab: 't', q: '', view: 'list', detail: '', scope: 'all' };
function qrVisible(x) {
  return qrState.scope === 'all' || (x.st || ['s']).indexOf(qrState.scope) >= 0;
}
function qrScopeCount(list, st) {
  return list.filter(function (x) { return (x.st || ['s']).indexOf(st) >= 0; }).length;
}
function qrChTitle(h) {
  var it = IM['s:' + h];
  return it ? it.t : h;
}
function qrTermRow(x) {
  var t = x.t;
  return '<button class="qr-row" type="button" data-qr="t" data-i="' + x.i + '">' +
    '<span class="qr-row-w">' + esc(t.w) + '</span>' +
    (t.en ? '<span class="qr-row-en">' + esc(t.en) + '</span>' : '') +
    '<span class="qr-row-n">' + (t.a || []).length + ' 篇 ›</span></button>';
}
function qrFormRow(x) {
  var f = x.f, c = f.c.length > 32 ? f.c.slice(0, 32) + '…' : f.c;
  var label = f.name ? esc(f.name) + ' · ' : '';
  return '<button class="qr-row" type="button" data-qr="f" data-i="' + x.i + '">' +
    '<span class="qr-row-f">' + label + f.f + '</span>' +
    '<span class="qr-row-c">' + esc(c) + '</span></button>';
}
function qrList() {
  var q = qrState.q.trim().toLowerCase();
  var sc = qrState.scope;
  var nT = sc === 'all' ? QR.terms.length : qrScopeCount(QR.terms, sc);
  var nF = sc === 'all' ? QR.formulas.length : qrScopeCount(QR.formulas, sc);
  var opts = [['all', '全部'], ['p', '小学'], ['j', '初中'], ['s', '高中']];
  var scopeBar = '<div class="qr-scope">' + opts.map(function (o) {
    return '<button type="button" class="qr-scope-b' + (sc === o[0] ? ' is-on' : '') +
      '" data-scope="' + o[0] + '">' + o[1] + '</button>';
  }).join('') + '</div>';
  var tabs = '<div class="qr-tabs">' +
    '<button type="button" class="qr-tab' + (qrState.tab === 't' ? ' is-on' : '') + '" data-tab="t">术语 ' + nT + '</button>' +
    '<button type="button" class="qr-tab' + (qrState.tab === 'f' ? ' is-on' : '') + '" data-tab="f">公式 ' + nF + '</button></div>' +
    scopeBar;
  if (qrState.tab === 't') {
    var ts = QR.terms.map(function (t, i) { return { t: t, i: i }; }).filter(function (x) {
      if (!qrVisible(x.t)) return false;
      return !q || K12QR.matches(x.t.w.toLowerCase(), q) ||
        K12QR.matches((x.t.en || '').toLowerCase(), q) ||
        K12QR.matches((x.t.defn || '').toLowerCase(), q) ||
        K12QR.matches((x.t.use || '').toLowerCase(), q) ||
        K12QR.matches(qrStageBlob(x.t), q);
    });
    return tabs + '<div class="qr-hint">' +
      (q ? '命中 ' + ts.length + ' 条术语' : '输入术语、英文名或释义关键词，点一条看释义与关联篇目') + '</div>' +
      (ts.length ? ts.map(qrTermRow).join('') : '<p class="k12-empty">没有匹配的术语</p>');
  }
  var fs = QR.formulas.map(function (f, i) { return { f: f, i: i }; }).filter(function (x) {
    if (!qrVisible(x.f)) return false;
    return !q || K12QR.matches(x.f.c.toLowerCase(), q) ||
      K12QR.matches((x.f.name || '').toLowerCase(), q) ||
      K12QR.matches(x.f.f.replace(/<[^>]+>/g, '').toLowerCase(), q);
  });
  return tabs + '<div class="qr-hint">' +
    (q ? '命中 ' + fs.length + ' 行公式' : '输入公式或条件关键词，点一条看完整公式与出处') + '</div>' +
    (fs.length ? fs.map(qrFormRow).join('') : '<p class="k12-empty">没有匹配的公式</p>');
}
function qrArt(k) {
  var it = IM[k];
  if (!it) return '';
  return '<button class="qr-art" type="button" data-go="' + esc(k) + '">' +
    '<span class="qr-art-tag">' + esc(SM[it.st].name) + '</span>' +
    '<strong>' + esc(it.t) + '</strong>' +
    '<small>' + esc(it.s || it.e || '') + '</small></button>';
}
var STN = { p: '小学', j: '初中', s: '高中' };
// 分义档也进搜索：搜「邻边」应当能找到「余弦」，不能只搜得到标题词
function qrStageBlob(t) {
  if (!t.defn_by) return '';
  return ['p', 'j', 's'].map(function (k) { return t.defn_by[k] || ''; })
    .join(' ').toLowerCase();
}
function qrTermDetail(t) {
  var meta = '';
  if (t.tag) meta += '<div class="qr-tag">' + esc(t.tag) + '</div>';
  if (t.src === 'pj') meta += '<div class="qr-meta">学段 <b>' + esc(STN[t.st[0]] || '') +
    '</b> · ' + esc(t.d || '') + '</div>';
  else if (t.cat) meta += '<div class="qr-meta">分类 <b>' + esc(t.cat) + '</b></div>';
  if (t.en) meta += '<div class="qr-meta">英文名 <b>' + esc(t.en) + '</b></div>';
  if (t.h) meta += '<div class="qr-meta">首次定义 <b>' + esc(qrChTitle(t.h)) +
    (t.p ? ' · ' + esc(t.p) + ' 节' : '') + '</b></div>';
  // 学段分义：选中「小学/初中/高中」时先给本学段说法，其余折叠；「全部」给全貌 + 三档演化
  var stage = qrState.scope;
  var curK = (stage !== 'all' && t.defn_by && t.defn_by[stage]) ? stage : '';
  var curDef = (curK && t.defn_by[curK]) || t.defn;
  var defn = curDef
    ? '<div class="qr-box"><strong>' + (curK ? '是什么（' + esc(STN[curK]) + '）' : '是什么') +
      '</strong>' + esc(curDef) + '</div>'
    : '';
  var evo = '';
  if (t.defn_by) {
    var ord = ['p', 'j', 's'], ci = ord.indexOf(curK);
    var steps = ord.filter(function (k) { return k !== curK && t.defn_by[k]; }).map(function (k) {
      var lbl = curK
        ? (ord.indexOf(k) > ci ? '↗ ' + STN[k] + '进阶' : '↙ ' + STN[k] + '起点')
        : STN[k];
      return '<div class="qr-step"><span class="qr-step-b qr-b-' + k + '">' + esc(lbl) +
        '</span><span>' + esc(t.defn_by[k]) + '</span></div>';
    }).join('');
    if (steps) evo = '<details class="qr-evo"><summary>同一个词，其他学段怎么说「' +
      esc(t.w) + '」</summary>' + steps + '</details>';
  }
  var use = t.use ? '<div class="qr-box"><strong>通俗理解 / 怎么用</strong>' + esc(t.use) + '</div>' : '';
  // 关联篇目降噪：core 是「首次定义章 / 标题 / 关键词命中」的篇目数，首屏只展开
  // min(core, 4) 张，其余（含仅正文顺带提及）收进折叠区。关联一条没删，只是不再铺满。
  var arts = t.a || [];
  var core = t.core || 0;
  var showN = core > 0 ? Math.min(core, 4) : Math.min(arts.length, 4);
  var extra = arts.slice(showN);
  var hintText = core > 0
    ? '核心相关 ' + core + ' 篇，共 ' + arts.length + ' 篇关联；点一篇直达原文'
    : '共 ' + arts.length + ' 篇，均只在正文顺带提及；点一篇直达原文';
  var note = curDef
    ? '<div class="qr-hint">' + hintText + '</div>'
    : '<div class="qr-hint">释义取自下列篇目的「核心本质」（作者手写），' + hintText + '</div>';
  var more = extra.length
    ? '<details class="qr-more"><summary>展开其余 ' + extra.length + ' 篇</summary>' +
      extra.map(qrArt).join('') + '</details>'
    : '';
  return '<button class="qr-back" type="button" data-act="back">← 返回术语列表</button>' +
    '<h3 class="k12-dr-title">' + esc(t.w) + '</h3>' + meta + defn + evo + use + note +
    arts.slice(0, showN).map(qrArt).join('') + more;
}
function qrFormDetail(f) {
  var from = IM['s:' + f.h];
  var arts = f.nodes
    ? '<div class="qr-hint">' + f.nodes.length + ' 篇关联；点一篇直达原文</div>' +
      f.nodes.map(qrArt).join('')
    : (from ? qrArt(from.k) : '<p class="k12-empty">出处：' + esc(qrChTitle(f.h)) + '</p>');
  var head = f.src === 'pj'
    ? '<h3 class="k12-dr-title">' + esc(f.name || '') + '</h3>' +
      '<div class="qr-meta">学段 <b>' + esc(STN[f.st[0]] || '') + '</b> · ' + esc(f.d || '') + '</div>'
    : '';
  return '<button class="qr-back" type="button" data-act="back">← 返回公式列表</button>' +
    head + '<div class="qr-formula">' + f.f + '</div>' +
    '<div class="qr-box"><strong>什么时候用</strong>' + esc(f.c) + '</div>' + arts;
}
el('dr-body').addEventListener('click', function (e) {
  var tab = e.target.closest('.qr-tab');
  if (tab) {
    qrState.tab = tab.getAttribute('data-tab');
    qrState.view = 'list';
    el('dr-body').querySelector('.qr-content').innerHTML = qrList();
    return;
  }
  var scope = e.target.closest('.qr-scope-b');
  if (scope) {
    qrState.scope = scope.getAttribute('data-scope');
    qrState.view = 'list';
    el('dr-body').querySelector('.qr-content').innerHTML = qrList();
    return;
  }
  var row = e.target.closest('.qr-row');
  if (row) {
    var i = +row.getAttribute('data-i');
    qrState.detail = row.getAttribute('data-qr') === 't'
      ? qrTermDetail(QR.terms[i]) : qrFormDetail(QR.formulas[i]);
    qrState.view = 'detail';
    el('dr-qsearch').style.display = 'none';
    el('dr-body').querySelector('.qr-content').innerHTML = qrState.detail;
    el('dr-body').scrollTop = 0;
    return;
  }
  if (e.target.closest('[data-act="back"]')) {
    qrState.view = 'list';
    el('dr-qsearch').style.display = '';
    el('dr-body').querySelector('.qr-content').innerHTML = qrList();
    return;
  }
  var go = e.target.closest('[data-go]');
  if (go) {
    var it = IM[go.getAttribute('data-go')];
    if (!it) return;
    closeDr();
    location.href = SM[it.st].file + '#open=' + encodeURIComponent(it.id) +
      '&from=hub';
  }
});
function openQuickRef() {
  el('dr-title').textContent = '公式与术语速查';
  snapStack = []; snapCur = '';
  qrState.view = 'list';
  el('dr-body').innerHTML = '<input id="dr-qsearch" class="qr-search" type="search" ' +
    'placeholder="搜术语 / 公式 / 条件" autocomplete="off" aria-label="搜索公式与术语">' +
    '<div class="qr-content"></div>';
  el('dr-body').querySelector('.qr-content').innerHTML = qrList();
  var qs = el('dr-qsearch'), qComposing = false;
  qs.value = qrState.q;
  function applyQ() {
    qrState.q = qs.value;
    qrState.view = 'list';
    el('dr-body').querySelector('.qr-content').innerHTML = qrList();
  }
  qs.addEventListener('compositionstart', function () { qComposing = true; });
  qs.addEventListener('compositionend', function () { qComposing = false; applyQ(); });
  qs.addEventListener('input', function (e) {
    if (qComposing || e.isComposing) return;
    applyQ();
  });
  el('dr-foot').innerHTML = '<p class="k12-dr-note">共 ' + QR.terms.length + ' 条术语 · ' +
    QR.formulas.length + ' 行公式 · 默认全部，可按学段筛选</p>';
  if (!dr.classList.contains('is-open')) lastFocus = document.activeElement;
  mask.classList.add('is-open');
  dr.classList.add('is-open');
  el('dr-qsearch').focus();
}
var qrBtn = el('qr-btn');
if (qrBtn) qrBtn.addEventListener('click', openQuickRef);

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
    if (K12QR.matches(parts[i].toLowerCase(), q.toLowerCase())) { hit = i; break; }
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

// 同义词表来自 patch/shared_qr.js，与三站共用一份，改一处四端生效。
// 只用自有键查表：'constructor' / 'toString' 等原型链键不能被当成同义词（R11）
var SYNONYMS = (window.K12QR && window.K12QR.MAP) || Object.create(null);
var activeSrIdx = -1;

function synonymOf(q) {
  var s = String(q == null ? '' : q);
  var k = '';
  if (Object.prototype.hasOwnProperty.call(SYNONYMS, s)) k = s;
  else if (Object.prototype.hasOwnProperty.call(SYNONYMS, s.toLowerCase())) k = s.toLowerCase();
  return (k && SYNONYMS[k]) ? SYNONYMS[k] : s;
}

// 搜索索引：标题/概念/关键词的小写形式进页算一次，输入时不再对全库逐篇重算（R11）
var coreArticles = new Map(QR.terms.map(function (t) {
  return [t.w.toLowerCase(), new Set(t.a.slice(0, t.core))];
}));
var SIDX = K12.items.map(function (it) {
  var t = (it.t || '').toLowerCase();
  var meta = (it.v + ' ' + it.s + ' ' + it.e).toLowerCase();
  var corpus = (CORPUS[it.k] || '').toLowerCase();
  return { it: it, t: t, meta: meta, corpus: corpus, both: t + ' ' + meta + ' ' + corpus };
});
var AUXIDX = AUX.map(function (a) {
  return { a: a, low: (a.t + ' ' + (a.v || '') + ' ' + (a.q || '')).toLowerCase() };
});
function setSrOpen(open) {
  sRes.classList.toggle('is-on', !!open);
  sIn.setAttribute('aria-expanded', open ? 'true' : 'false');
  if (!open) activeSrIdx = -1;
}

function runSearch(q) {
  var rawQ = (q || '').trim();
  if (!rawQ) { setSrOpen(false); sRes.innerHTML = ''; return; }
  // 同义词只增加召回，不替换原词（审查 H2）：原词与同义词一起搜，取更高命中级别，
  // 摘要高亮用实际命中的那个词；否则「斜率」只搜「一次函数」会丢掉高中导数等篇目
  var terms = [rawQ.toLowerCase()];
  var syn = synonymOf(rawQ);
  if (syn && syn.toLowerCase() !== terms[0]) terms.push(syn.toLowerCase());
  var hits = [];
  SIDX.forEach(function (r) {
    var it = r.it, best = null, hitQ = '';
    for (var i = 0; i < terms.length; i++) {
      var ql = terms[i], m = null;
      if (K12QR.matches(r.t, ql)) m = { score: 30, kind: '标题' };
      else if (coreArticles.get(ql)?.has(it.k)) m = { score: 25, kind: '核心篇目' };
      else if (K12QR.matches(r.meta, ql)) m = { score: 20, kind: '概念' };
      else if (K12QR.matches(r.corpus, ql)) m = { score: 10, kind: '关键词' };
      if (m && i > 0) m.score -= 6;
      if (m && (!best || m.score > best.score)) { best = m; hitQ = ql; }
    }
    if (!best) return;
    var snip;
    if (best.kind === '标题' || best.kind === '核心篇目') snip = esc(it.s);
    else if (best.kind === '概念') snip = snippetAround(it.s + ' ' + it.e, hitQ);
    else snip = snippetBySegment(CORPUS[it.k] || '', hitQ);
    hits.push({ it: it, score: best.score, snip: snip, kind: best.kind });
  });
  // 长句兜底：整句没命中时，按空格与口语虚词拆出≥2字实词做多词匹配；
  // 词去重、最多取 8 个，避免长句拆出几十个词把全库反复扫（R11）
  if (!hits.length) {
    var seen = Object.create(null), words = [];
    rawQ.split(/[\s]+|怎么|如何|什么|的|和|与/).forEach(function (w) {
      if (w.length < 2 || seen[w] || words.length >= 8) return;
      seen[w] = 1;
      words.push(w);
    });
    var found = Object.create(null);
    words.forEach(function (w) {
      var wl = w.toLowerCase();
      SIDX.forEach(function (r) {
        if (!K12QR.matches(r.both, wl)) return;
        var k = r.it.k;
        if (!found[k]) {
          found[k] = { it: r.it, score: 0, kind: '拆词', snip: snippetAround(r.it.s + ' ' + r.it.e, wl) };
          hits.push(found[k]);
        }
        found[k].score++;
      });
    });
  }

  hits.sort(function (a, b) { return b.score - a.score || a.it.lv - b.it.lv; });

  // 导读 / 公式速查 / 术语表不属于核心知识点，但用户会搜这些词
  var auxHits = AUXIDX.filter(function (x) {
    return terms.some(function (t) { return K12QR.matches(x.low, t); });
  }).slice(0, 4).map(function (x) { return x.a; });

  // 数学文明史：人物、故事、史料与古籍名同样进中枢搜索
  var histHits = HIST.filter(function (x) {
    var low = (x.title + ' ' + x.sub + ' ' + x.text).toLowerCase();
    return terms.some(function (t) { return K12QR.matches(low, t); });
  }).slice(0, 8);

  if (!hits.length && !auxHits.length && !histHits.length) {
    sRes.innerHTML = '<div class="sr-head"><span>「' + esc(q) +
      '」在知识点、数学文明史里都没命中。试试搜更短的核心词，如『平移』『函数』『刘徽』；冷门例题原文请进对应学段站用站内搜索。</span></div>';
    activeSrIdx = -1; setSrOpen(true);
    return;
  }
  srState = { hits: hits, aux: auxHits, hist: histHits, query: q, all: false };
  renderSearchResults();
  activeSrIdx = -1; setSrOpen(true);
}

// 搜索结果渲染（审查 M2）：宽词命中常超过 30 条，先显示前 30 条并给出
// 「显示全部」，否则同学分里学段靠后的篇目（多为高中）永远被截掉
var SR_LIMIT = 30;
var srState = { hits: [], aux: [], hist: [], query: '', all: false };
function stageSearchLinks(q) {
  return '<details class="sr-deeper"><summary>搜索学段正文和例题</summary>' +
    ['p', 'j', 's'].map(function (st) {
      return '<a class="sr-item" href="' + SM[st].file + '?q=' +
        encodeURIComponent(q) + '">在' + SM[st].name + '正文中搜索</a>';
    }).join('') + '</details>';
}
var bodySources = new Map();
function readStageBody(stage) {
  if (bodySources.has(stage)) return bodySources.get(stage);
  var task = (async function () {
    var response = await fetch(SM[stage].file, { signal: AbortSignal.timeout(15000) });
    if (!response.ok) throw new Error('chapter file unavailable');
    var html = await response.text();
    if (stage !== 's') {
      var points = html.match(/^const POINTS = (\[.*\]);\r?$/m);
      if (!points) throw new Error('chapter data unavailable');
      return K12QR.pointPassages(JSON.parse(points[1])).map(function (entry) {
        return { id: entry.point.id, passages: entry.passages };
      });
    }
    var packed = html.match(/const BODIES_GZ_B64 = "([\w+/=]+)"/);
    if (!packed) throw new Error('chapter text unavailable');
    var bytes = Uint8Array.from(atob(packed[1]), function (c) { return c.charCodeAt(0); });
    var stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'));
    var bodies = await new Response(stream).json();
    var template = document.createElement('template');
    return Object.entries(bodies).map(function (entry) {
      template.innerHTML = entry[1];
      return { id: entry[0], passages: K12QR.seniorPassages(template.content).map(function (p) {
        return p.textContent.trim();
      }).filter(Boolean) };
    });
  })().catch(function (error) {
    bodySources.delete(stage);
    throw error;
  });
  bodySources.set(stage, task);
  return task;
}

async function showBodyResults(region, q) {
  if (location.protocol === 'file:' || !/^https?:$/.test(location.protocol)) {
    region.innerHTML = stageSearchLinks(q);
    return;
  }
  region.textContent = '正在搜索三学段正文和例题…';
  var word = q.toLowerCase();
  var alias = K12QR.pick(word);
  var stages = ['p', 'j', 's'];
  var result = await Promise.allSettled(stages.map(readStageBody));
  if (!region.isConnected || sIn.value.trim() !== q) return;
  var bodyHits = [];
  var missing = [];
  result.forEach(function (stageResult, i) {
    var stage = stages[i];
    if (stageResult.status === 'rejected') { missing.push(stage); return; }
    stageResult.value.forEach(function (entry) {
      var item = IM[stage + ':' + entry.id] || (stage === 's' && AUX.find(function (a) { return a.id === entry.id; }));
      if (!item) return;
      var match = function (term) {
        return term && entry.passages.find(function (text) { return K12QR.matches(text.toLowerCase(), term); });
      };
      var exact = match(word);
      var text = exact || match(alias);
      if (text) bodyHits.push({ id: entry.id, stage: stage, title: item.t, text: text, term: exact ? word : alias });
    });
  });
  bodyHits.sort(function (a, b) { return Number(b.term === word) - Number(a.term === word); });
  function render(limit) {
    region.innerHTML = '<div class="sr-head"><span>' +
      (bodyHits.length ? '正文命中 ' + bodyHits.length + ' 篇' : '已检索的正文未找到匹配') +
      '</span></div>' +
      bodyHits.slice(0, limit).map(function (hit) {
        var stage = SM[hit.stage];
        return '<a class="sr-item" href="' + stage.file + '#open=' + encodeURIComponent(hit.id) +
          '&amp;from=hub&amp;find=' + encodeURIComponent(hit.term) +
          '"><span><span class="sr-t">' + esc(hit.title) + '</span><span class="sr-s">' +
          snippetAround(hit.text, hit.term) + '</span></span><span class="sr-badge ' + stage.cls +
          '">' + stage.name + ' · 原文</span></a>';
      }).join('');
    if (bodyHits.length > limit) {
      var more = document.createElement('button');
      more.type = 'button';
      more.className = 'sr-more';
      more.textContent = '显示全部 ' + bodyHits.length + ' 篇正文';
      more.onclick = function () { render(bodyHits.length); region.querySelectorAll('a')[limit]?.focus(); };
      region.append(more);
    }
    if (missing.length) {
      var note = document.createElement('div');
      note.className = 'sr-head';
      note.textContent = missing.map(function (stage) { return SM[stage].name; }).join('、') +
        '正文暂时无法读取，可以进入学段继续搜索。';
      region.append(note);
      region.insertAdjacentHTML('beforeend', stageSearchLinks(q));
    }
  }
  render(8);
}
function renderSearchResults() {
  var hits = srState.hits, auxHits = srState.aux, histHits = srState.hist || [], q = srState.query;
  var strong = hits.filter(function (h) { return h.score > 10; }).length;
  var limit = Math.min(SR_LIMIT, strong || SR_LIMIT);
  var top = srState.all ? hits : hits.slice(0, limit);
  var moreHtml = (!srState.all && hits.length > limit)
    ? '<button class="sr-more" type="button" id="sr-more">显示全部 ' + hits.length +
      ' 条（已显示前 ' + limit + ' 条）</button>'
    : '';
  var auxHtml = auxHits.map(function (a) {
    return '<a class="sr-item" href="senior.html#open=' + encodeURIComponent(a.id) +
      '" data-stage-link="senior.html"><span><span class="sr-t">' + esc(a.t) + '</span>' +
      '<span class="sr-s">高中附录与导读 · 点开直接看速查内容</span></span>' +
      '<span class="sr-badge b-s">速查</span></a>';
  }).join('');
  var histHtml = histHits.map(function (x) {
    return '<a class="sr-item" href="' + esc(x.href) + '" data-history-link>' +
      '<span><span class="sr-t">' + esc(x.title) + '</span>' +
      '<span class="sr-s">' + esc(x.sub) + '</span></span>' +
      '<span class="sr-badge b-h">数学史 · ' + esc(x.kind) + '</span></a>';
  }).join('');

  var bodyRegion = '<section class="sr-body" aria-label="正文搜索结果"></section>';
  var existingBody = sRes.querySelector('.sr-body');
  sRes.innerHTML = (!strong ? bodyRegion : '') + '<div class="sr-head"><span>命中 ' + (hits.length + auxHits.length + histHits.length) +
    ' 条</span><span>知识点按标题 › 核心 › 概念 › 关键词排序；故事、人物与史料来自数学文明史</span></div>' + top.map(function (h) {
      var sm = SM[h.it.st];
      // 结果行直接给关联数（审查反馈）：前置只计 prereq，延伸计全部出边
      var nUp = (UP[h.it.k] || []).filter(function (x) { return x.rel === 'prereq'; }).length;
      var nDn = (DN[h.it.k] || []).length;
      var relLine = (nUp || nDn)
        ? '<span class="sr-rel">前置 ' + nUp + ' · 延伸 ' + nDn + '</span>' : '';
      return '<button class="sr-item" type="button" data-snap="' + esc(h.it.k) + '">' +
        '<span><span class="sr-t">' + esc(h.it.t) + (h.it.lab ? ' 🧪' : '') + '</span>' +
        '<span class="sr-s">' + h.snip + '</span>' + relLine + '</span>' +
        '<span class="sr-badge ' + sm.cls + '">' + sm.name + ' · ' + esc(h.it.v) + '</span>' +
        '</button>';
    }).join('') + histHtml + auxHtml + moreHtml + (strong ? bodyRegion : '');
  var region = sRes.querySelector('.sr-body');
  if (existingBody && existingBody.dataset.ready === q) region.replaceWith(existingBody);
  else showBodyResults(region, q).then(function () { region.dataset.ready = q; });
  sRes.querySelectorAll('[data-snap]').forEach(function (b) {
    b.addEventListener('click', function () { openSnap(b.getAttribute('data-snap')); });
  });
  sRes.querySelectorAll('[data-history-link]').forEach(function (a) {
    a.addEventListener('click', function (e) {
      if (/^(blob:|data:|about:)$/.test(location.protocol)) {
        e.preventDefault();
        alert('单文件预览模式无法跳转到数学文明史页：把 history.html 和 index.html 放在同一目录即可。');
      }
    });
  });
  var more = el('sr-more');
  if (more) more.addEventListener('click', function () {
    srState.all = true;
    renderSearchResults();
  });
}

var searchTimer = null, searchComposing = false;
// 中文输入法组合态不触发搜索（审查 M2）：拼音未上屏时 input 会抖动，
// 等 compositionend 再把最终文本送去搜
sIn.addEventListener('compositionstart', function () { searchComposing = true; });
sIn.addEventListener('compositionend', function () {
  searchComposing = false;
  clearTimeout(searchTimer);
  var v = sIn.value.trim();
  searchTimer = setTimeout(function () { runSearch(v); syncHash(); }, 90);
});
sIn.addEventListener('input', function (e) {
  if (searchComposing || e.isComposing) return;
  clearTimeout(searchTimer);
  var v = sIn.value.trim();
  searchTimer = setTimeout(function () { runSearch(v); syncHash(); }, 90);
});
sIn.addEventListener('keydown', function (e) {
  var rows = sRes.querySelectorAll('.sr-item:not(.sr-deeper a), .sr-deeper[open] .sr-item');
  if (e.key === 'Escape' && !e.isComposing && sRes.classList.contains('is-on')) {
    e.preventDefault(); setSrOpen(false); return;
  }
  if (!sRes.classList.contains('is-on')) {
    if (e.key === 'Enter' && !e.isComposing && sIn.value.trim()) runSearch(sIn.value.trim());
    return;
  }
  if (!rows.length || e.isComposing) return;
  if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
    e.preventDefault();
    activeSrIdx = e.key === 'ArrowDown'
      ? (activeSrIdx + 1) % rows.length
      : (activeSrIdx - 1 + rows.length) % rows.length;
    rows.forEach(function (r, idx) { r.classList.toggle('is-active', idx === activeSrIdx); });
    rows[activeSrIdx].scrollIntoView({ block: 'nearest' });
  } else if (e.key === 'Enter' && activeSrIdx >= 0 && rows[activeSrIdx]) {
    e.preventDefault();
    rows[activeSrIdx].click();
  }
});
// 焦点回到搜索框时恢复上次结果（看完快照关抽屉、或点回输入框继续比较），
// 手机端同时把搜索框滚到视口顶部，避免结果被键盘遮住（审查反馈）
sIn.addEventListener('focus', function () {
  var v = sIn.value.trim();
  if (v && !sRes.classList.contains('is-on')) {
    if (srState.query === v && (srState.hits.length || srState.aux.length || srState.hist.length)) {
      renderSearchResults();
      setSrOpen(true);
    } else {
      runSearch(v);
    }
    if (window.matchMedia && window.matchMedia('(max-width: 640px)').matches) {
      try { sIn.scrollIntoView({ block: 'start' }); } catch (e) {}
    }
  }
});
// 点抽屉本身 / 遮罩 / 被重渲染移除的「显示全部」按钮都不算「点在搜索框外」：
// 按钮在重新渲染时已脱离 DOM，isConnected=false 直接放行（审查反馈三处断链之一）
document.addEventListener('click', function (e) {
  if (!e.target.isConnected) return;
  if (!e.target.closest('.search, .k12-drawer, .k12-mask')) setSrOpen(false);
});

/* ---------- 7 轴 × 6 级 + URL Hash 状态同步 ---------- */
var activeThread = K12.threads[0].id;
function syncHash() {
  try {
    var p = new URLSearchParams();
    if (activeThread && activeThread !== K12.threads[0].id) p.set('axis', activeThread);
    var qv = sIn.value.trim();
    if (qv) p.set('q', qv);
    var h = p.toString();
    history.replaceState(history.state, '', h ? '#' + h : location.pathname + location.search);
  } catch (e) {}
}
function readHash() {
  try {
    var raw = (location.hash || '').replace(/^#/, '');
    if (!raw) return;
    var p = new URLSearchParams(raw);
    var ax = p.get('axis');
    if (ax && TM[ax]) {
      activeThread = ax;
      // 7×6 主线默认折叠；带 #axis= 的直达链接进来时自动展开，否则看不到目标轴
      var fold = el('thread-fold');
      if (fold && fold.tagName === 'DETAILS') fold.open = true;
    }
    var qv = p.get('q');
    if (qv != null && qv !== sIn.value) {
      sIn.value = qv;
      runSearch(qv);
    }
  } catch (e) {}
}
function renderThreads() {
  var tabs = el('thread-tabs');
  tabs.innerHTML = K12.threads.map(function (t) {
    var on = t.id === activeThread;
    return '<button class="th-tab' + (on ? ' is-on' : '') +
      '" type="button" role="tab" aria-selected="' + (on ? 'true' : 'false') +
      '" data-th="' + t.id + '">' + t.icon + ' ' + esc(t.name) + '</button>';
  }).join('');
  tabs.querySelectorAll('[data-th]').forEach(function (b) {
    b.addEventListener('click', function () {
      activeThread = b.getAttribute('data-th');
      renderThreads();
      syncHash();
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
readHash();
renderThreads();
window.addEventListener('hashchange', function () { readHash(); renderThreads(); });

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

/* ---------- 按课本找：年级 + 册次直达 ----------
   册次字段 v 有两种写法：单元册（七上）与双册（二下 / 四上），
   这里统一解析成 {年级, 上/下}，不改动 k12.json 一个字节。 */
(function () {
  var gWrap = el('gf-grades'), tWrap = el('gf-terms'), listEl = el('gf-list');
  if (!gWrap || !listEl) return;
  var CN = { '一': 1, '二': 2, '三': 3, '四': 4, '五': 5, '六': 6, '七': 7, '八': 8, '九': 9 };
  var GLABEL = ['', '一年级', '二年级', '三年级', '四年级', '五年级', '六年级', '七年级', '八年级', '九年级'];

  function toks(it) {
    if (!it.v) return [];
    return String(it.v).split('/').map(function (s) {
      s = s.trim();
      var m = /^([一二三四五六七八九])([上下])/.exec(s);
      return m ? { g: CN[m[1]], t: m[2], label: s } : null;
    }).filter(Boolean);
  }
  var pool = [];
  K12.items.forEach(function (it) {
    var ts = toks(it);
    if (ts.length) pool.push({ it: it, ts: ts });
  });

  var state = { g: 0, t: '' };

  var modules = new Map();
  K12.items.filter(function (it) { return it.st === 's'; }).forEach(function (it) {
    var module = it.v.split(' · ')[0];
    if (!modules.has(module)) modules.set(module, []);
    modules.get(module).push(it);
  });

  function renderGrades() {
    var html = '<button type="button" class="gf-b' + (state.g ? '' : ' is-on') +
      '" data-g="0">全部年级</button>';
    for (var g = 1; g <= 9; g++) {
      html += '<button type="button" class="gf-b' + (state.g === g ? ' is-on' : '') +
        '" data-g="' + g + '">' + GLABEL[g] + '</button>';
    }
    html += '<button type="button" class="gf-b' + (state.g === 10 ? ' is-on' : '') +
      '" data-g="10">高中</button>';
    gWrap.innerHTML = html;
    gWrap.querySelectorAll('[data-g]').forEach(function (b) {
      b.setAttribute('aria-pressed', +b.dataset.g === state.g);
    });
    gWrap.querySelectorAll('.gf-b').forEach(function (b) {
      b.addEventListener('click', function () {
        var grade = +b.getAttribute('data-g');
        if ((grade === 10) !== (state.g === 10)) state.t = '';
        state.g = grade;
        renderGrades(); renderTerms(); renderList();
        gWrap.querySelector('[data-g="' + state.g + '"]').focus({ preventScroll: true });
      });
    });
  }

  function renderTerms() {
    tWrap.hidden = !state.g;
    var opts = state.g === 10
      ? [['', '全部模块']].concat(Array.from(modules.keys(), function (m) { return [m, m]; }))
      : [['', '上下册都看'], ['上', '上册'], ['下', '下册']];
    tWrap.innerHTML = opts.map(function (o) {
      return '<button type="button" class="gf-b is-sub' + (state.t === o[0] ? ' is-on' : '') +
        '" data-t="' + esc(o[0]) + '" aria-pressed="' + (state.t === o[0]) + '">' +
        esc(o[1]) + '</button>';
    }).join('');
    tWrap.querySelectorAll('.gf-b').forEach(function (b) {
      b.addEventListener('click', function () {
        state.t = b.getAttribute('data-t');
        renderTerms(); renderList();
        Array.from(tWrap.querySelectorAll('[data-t]')).find(function (item) {
          return item.dataset.t === state.t;
        }).focus({ preventScroll: true });
      });
    });
  }

  function renderList() {
    if (!state.g) {
      listEl.innerHTML = '<p class="gf-hint">选一个年级，就能看到这一册里有哪些章节。</p>';
      return;
    }
    var hits = state.g === 10
      ? (state.t ? modules.get(state.t) || [] : Array.from(modules.values()).flat())
        .map(function (it) { return { it: it, ts: [{ label: it.v }] }; })
      : pool.filter(function (x) {
      return x.ts.some(function (tk) {
        return tk.g === state.g && (!state.t || tk.t === state.t);
      });
    });
    if (!hits.length) {
      listEl.innerHTML = '<p class="gf-hint">这个年级' +
        (state.t ? '的' + (state.t === '上' ? '上册' : '下册') : '') +
        '没有单列的章节，换个册次看看。</p>';
      return;
    }
    listEl.innerHTML = hits.map(function (x) {
      var it = x.it;
      var lab = x.ts.map(function (tk) { return tk.label; }).join('、');
      // 与搜索结果一致：先开快照看上下游，正文入口留在抽屉底部（审查反馈）
      return '<button class="gf-item" type="button" data-snap="' + esc(it.k) + '">' +
        esc(it.t) + '<em>' + esc(SM[it.st].name) + ' · ' + esc(lab) + '</em></button>';
    }).join('');
    listEl.querySelectorAll('[data-snap]').forEach(function (b) {
      b.addEventListener('click', function () {
        openSnap(b.getAttribute('data-snap'));
      });
    });
  }

  var saved = history.state && history.state.hub;
  if (saved) {
    state.g = saved.g;
    state.t = saved.t;
    el('thread-fold').open = saved.thread;
    if (saved.all && el('sr-more')) el('sr-more').click();
  }
  window.addEventListener('pagehide', function () {
    try {
      history.replaceState({ hub: { g: state.g, t: state.t, thread: el('thread-fold').open,
        all: srState.all, snap: dr.classList.contains('is-open') ? snapCur : '',
        stack: snapStack, focus: lastFocus && lastFocus.dataset.snap } }, '');
    } catch (e) {}
  });
  renderGrades(); renderTerms(); renderList();
  if (saved && saved.snap && IM[saved.snap]) {
    var trigger = Array.from(document.querySelectorAll('[data-snap]')).find(function (button) {
      return button.dataset.snap === saved.focus && button.getClientRects().length;
    });
    if (trigger) trigger.focus({ preventScroll: true });
    snapStack = saved.stack || [];
    openSnap(saved.snap, { back: true });
  }
})();
