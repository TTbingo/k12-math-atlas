/* K-12 跨学段运行时（注入到三站，唯一区别是 __STAGE__ 占位符）
   约束：
   - 只追加 DOM，不改宿主任何业务逻辑；打开详情走 window.openDetail
   - 快照数据全部内嵌（window.K12），无网络请求，单文件拷到手机也完整可用
   - 视觉 token 见 k12_ui.css（暖石赤陶），不继承宿主配色
*/
(function () {
  'use strict';

  var STAGE = '__STAGE__';
  var SM = {
    p: { name: '小学', file: 'primary.html' },
    j: { name: '初中', file: 'junior.html' },
    s: { name: '高中', file: 'senior.html' }
  };
  // 对外分享一律用 GitHub Pages 基址：workbuddy.host 子页有 sharecode cookie 门禁，
  // 用当前地址拼链接发给别人会 403；file:// 打开时也不能把本地路径发出去。
  var SHARE_BASE = 'https://ttbingo.github.io/k12-math-atlas/';
  var D = window.K12 || {};
  var LEVELS = D.levels || [];
  var LINKS = D.links || {};
  var MIF = D.mif || {};        // { p:{id:{u,t}}, j:{...} } 外部图解（Math is Fun）
  var RES = D.res || null;      // 精选免费学习资源附录（不含核心知识点）
  // 数学文明史：只对已经完成史实核对并上线发现现场的知识点挂入口。
  // 故事正文与互动实验都在 history.html；这里只做教学情境中的自然相遇。
  var HISTORY_HOOKS = __HISTORY_HOOKS__;

  var IM = Object.create(null), TM = Object.create(null);
  var UP = Object.create(null), DN = Object.create(null);
  // 关系类型标签（审查反馈「区分强弱关系」）：向上延伸里混着前置/衔接/延伸/类比
  var REL_LABEL = { prereq: '前置', bridge: '衔接', extend: '延伸', analogy: '类比' };
  function relBadge(rel) {
    if (!rel) return '';
    return '<span class="k12-rel' + (rel === 'prereq' ? ' is-strong' : '') + '">' +
      esc(REL_LABEL[rel] || rel) + '</span>';
  }

  (D.threads || []).forEach(function (t) { TM[t.id] = t; });
  (D.items || []).forEach(function (it) { IM[it.k] = it; });
  (D.bridges || []).forEach(function (b) {
    var a = b[0], c = b[1], r = b[2], rel = b[3] || 'prereq';
    (DN[a] = DN[a] || []).push({ k: c, r: r, rel: rel });
    (UP[c] = UP[c] || []).push({ k: a, r: r, rel: rel });
  });
  Object.keys(UP).forEach(function (k) {
    UP[k].sort(function (x, y) { return (IM[x.k] ? IM[x.k].lv : 9) - (IM[y.k] ? IM[y.k].lv : 9); });
  });
  Object.keys(DN).forEach(function (k) {
    DN[k].sort(function (x, y) { return (IM[y.k] ? IM[y.k].lv : 9) - (IM[x.k] ? IM[x.k].lv : 9); });
  });

  function esc(s) {
    return String(s == null ? '' : s)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;')
      .replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }
  function stageName(st) { return (SM[st] || {}).name || ''; }
  function stageFile(st) { return (SM[st] || {}).file || ''; }
  function lvLabel(n) { return LEVELS[n] || ('第 ' + (n + 1) + ' 级'); }

  /* ================= 0. 主题：与中枢共享一个键，三站切换后互相记得 ================= */
  try {
    var saved = localStorage.getItem('k12_math_theme');
    if ((saved === 'dark' || saved === 'light') &&
        document.documentElement.getAttribute('data-theme') !== saved) {
      document.documentElement.setAttribute('data-theme', saved);
    }
    var themeObs = new MutationObserver(function () {
      var cur = document.documentElement.getAttribute('data-theme');
      if (cur === 'dark' || cur === 'light') {
        try { localStorage.setItem('k12_math_theme', cur); } catch (e) {}
      }
    });
    themeObs.observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
  } catch (e) {}

  /* ================= 1. 顶部学段导航条 ================= */
  var nav = document.createElement('nav');
  nav.className = 'k12-nav';
  nav.setAttribute('aria-label', 'K-12 学段导航');
  var navItems = [
    ['p', '小学 __N_P__'], ['j', '初中 __N_J__'], ['s', '高中 __N_S__']
  ].map(function (x) {
    var st = x[0];
    var cur = st === STAGE;
    return '<a href="' + stageFile(st) + '"' + (cur ? ' aria-current="page"' : '') + '>' + x[1] + '</a>';
  }).join('');
  // 资源附录只挂在小初：高中没有对应的分年级外部题库
  var resBtn = (STAGE !== 's' && RES)
    ? '<button class="k12-nav-res" type="button" id="k12-res-btn">学习资源</button>' : '';
  // 公式与术语速查：149 词 + 391 行，三站与中枢共用同一个独立抽屉
  var qrBtn = '<button class="k12-nav-qr" type="button" id="k12-qr-btn" ' +
    'aria-haspopup="dialog" title="公式与术语速查">∑ 速查</button>';
  nav.innerHTML = '<div class="k12-nav-in">' +
    '<span class="k12-nav-brand">K-12 数学</span>' + navItems + qrBtn + resBtn +
    '<a class="k12-nav-hub" href="index.html">总览 __N_ALL__</a>' +
    '</div>';
  document.body.insertBefore(nav, document.body.firstChild);

  /* ================= 2. 抽屉骨架 ================= */
  var mask = document.createElement('div');
  mask.className = 'k12-mask';
  var drawer = document.createElement('aside');
  drawer.className = 'k12-drawer';
  drawer.setAttribute('role', 'dialog');
  drawer.setAttribute('aria-modal', 'true');
  drawer.setAttribute('aria-labelledby', 'k12-dr-title');
  drawer.innerHTML =
    '<div class="k12-dr-head"><strong id="k12-dr-title">跨学段快照</strong>' +
    '<button class="k12-dr-x" type="button" aria-label="关闭">×</button></div>' +
    '<div class="k12-dr-body"></div>' +
    '<div class="k12-dr-foot"></div>';
  document.body.appendChild(mask);
  document.body.appendChild(drawer);

  var drBody = drawer.querySelector('.k12-dr-body');
  var drFoot = drawer.querySelector('.k12-dr-foot');
  var lastFocus = null;

  function openDrawer(key, reason, dirLabel) {
    var it = IM[key];
    if (!it) return false;
    drawer.querySelector('#k12-dr-title').textContent = '跨学段快照';
    var th = TM[it.th];
    var stName = stageName(it.st);
    var tags = '<span class="k12-dr-tag is-stage">' + esc(stName) + ' · ' + esc(it.v) + '</span>' +
      '<span class="k12-dr-tag">L' + (it.lv + 1) + ' · ' + esc(lvLabel(it.lv)) + '</span>' +
      (th ? '<span class="k12-dr-tag is-axis">' + esc(th.name) + '</span>' : '') +
      (it.lab ? '<span class="k12-dr-tag">含实验台</span>' : '');

    var html = '<div class="k12-dr-tags">' + tags + '</div>' +
      '<h3 class="k12-dr-title">' + esc(it.t) + '</h3>';
    if (reason) {
      html += '<div class="k12-dr-box is-rel"><strong>' + esc(dirLabel || '衔接逻辑') + '</strong>' +
        esc(reason) + '</div>';
    }
    html += '<div class="k12-dr-box"><strong>核心本质</strong>' + esc(it.e || it.s) + '</div>';
    if (th) {
      html += '<div class="k12-dr-box"><strong>' + esc(th.name) + ' · 第 ' + (it.lv + 1) + ' 级</strong>' +
        '<span class="k12-dr-step">' + esc(th.steps[it.lv] || '') + '</span></div>';
    }
    drBody.innerHTML = html;

    var same = it.st === STAGE;
    var fileOk = same || !!LINKS[it.st];
    var goTxt = fileOk ? '查看原文 →' : '「' + stName + '站」未包含在本包中';
    var note = same ? '站内切换，不离开当前文件。'
      : (fileOk ? '三份文件放在同一目录即可直达；到站后底部会留一个返回按钮。'
        : '快照内容完整可读；需要正文时请把' + stName + '站文件放进同一目录。');

    drFoot.innerHTML = '<button class="k12-dr-go" type="button"' + (fileOk ? '' : ' disabled') + '>' +
      goTxt + '</button><p class="k12-dr-note">' + note + '</p>';

    var go = drFoot.querySelector('.k12-dr-go');
    if (fileOk) {
      go.addEventListener('click', function () {
        if (same) { closeDrawer(); openPoint(it.id); return; }
        location.href = stageFile(it.st) + '#open=' + encodeURIComponent(it.id) +
          '&from=' + encodeURIComponent(STAGE + ':' + currentId());
      });
    }

    lastFocus = document.activeElement;
    mask.classList.add('is-open');
    drawer.classList.add('is-open');
    drawer.querySelector('.k12-dr-x').focus();
    return true;
  }

  function closeDrawer() {
    mask.classList.remove('is-open');
    drawer.classList.remove('is-open');
    if (lastFocus && lastFocus.focus) { try { lastFocus.focus(); } catch (e) {} }
  }
  mask.addEventListener('click', closeDrawer);
  drawer.querySelector('.k12-dr-x').addEventListener('click', closeDrawer);
  document.addEventListener('keydown', function (e) {
    K12QR.keepDrawerFocus(drawer, e);
    if (e.key === 'Escape' && !e.isComposing && !e.defaultPrevented && drawer.classList.contains('is-open')) {
      e.preventDefault();
      closeDrawer();
    }
  });

  /* 资源附录：复用同一个抽屉，内容换成外部免费资源清单 */
  function openAppendix() {
    if (!RES || !RES.cards) return;
    drawer.querySelector('#k12-dr-title').textContent = '精选免费学习资源附录';
    var html = (RES.cards || []).map(function (c) {
      var links = c.linksByStage ? (c.linksByStage[STAGE] || []) : (c.links || []);
      if (!links.length) return '';
      return '<div class="k12-res-card">' +
        '<h4>' + esc(c.icon || '') + ' ' + esc(c.title) + '</h4>' +
        '<p>' + esc(c.desc) + '</p>' +
        '<div class="k12-res-links">' + links.map(function (a) {
          return '<a class="k12-res-a" href="' + esc(a.u) + '" target="_blank" rel="noopener noreferrer">' +
            esc(a.t) + ' ↗</a>';
        }).join('') + '</div></div>';
    }).join('');
    drBody.innerHTML = html;
    drFoot.innerHTML = '<p class="k12-dr-note">' + esc(RES.note || '') + '</p>';
    lastFocus = document.activeElement;
    mask.classList.add('is-open');
    drawer.classList.add('is-open');
    drawer.querySelector('.k12-dr-x').focus();
  }
  var resBtnEl = document.getElementById('k12-res-btn');
  if (resBtnEl) resBtnEl.addEventListener('click', openAppendix);

  /* ================= 2b. 公式与术语速查 =================
     独立的第三个入口，仍复用上面同一个抽屉骨架：只替换 dr-body/dr-foot 内容。
     - 数据 D.qr 来自 build/data/quickref.json（205 术语 + 435 公式，含小初 103 条）
     - 高中术语释义来自数据自带的 defn/use（205/205 已补全），不再回查 IM[k].s/e；
       小初条目同样用数据自带 defn/use
     - 27 条分学段术语带 defn_by：先显示本站学段那一档，其余学段折叠成
       「查看其他学段如何定义」；5 条超纲词带 tag 徽章，提示不是本学段考点
     - 关联篇目按 core 排序后折叠：首屏 min(core, 4) 张，其余进 .qr-more；
       关联总数不变（terms.json 的全站检索召回没动）
     - 默认展示全量手册（205 术语 / 435 公式），与高中「打开就是完整手册」一致；
       「本学段」是可选筛子，点一下才收窄，不是默认。
     - 正文 DOM 一行不动；跳转沿用 openPoint / 跨文件锚点
  */
  var QR = D.qr || { terms: [], formulas: [] };
  var qrState = { tab: 't', q: '', view: 'list', detail: '', scope: 'all' };
  function qrVisible(x) {
    return qrState.scope === 'all' || (x.st || ['s']).indexOf(STAGE) >= 0;
  }

  /* 按表内 nodes/a 反查：每篇关联了哪些「用户表」公式/术语（src==='pj'）。
     只收表内条目——高中术语的 a 里也有 p:/j: 落点，但不属这张表，不挂。 */
  var REF = Object.create(null);
  (QR.terms || []).forEach(function (t, i) {
    if (t.src !== 'pj') return;
    (t.a || []).forEach(function (k) {
      (REF[k] || (REF[k] = { terms: [], formulas: [] })).terms.push(i);
    });
  });
  (QR.formulas || []).forEach(function (f, i) {
    if (f.src !== 'pj') return;
    (f.nodes || []).forEach(function (k) {
      (REF[k] || (REF[k] = { terms: [], formulas: [] })).formulas.push(i);
    });
  });
  function qrScopeCount(list) {
    return list.filter(function (x) {
      return (x.st || ['s']).indexOf(STAGE) >= 0;
    }).length;
  }

  function chTitle(h) {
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
    var f = x.f;
    var label = f.name ? esc(f.name) + ' · ' : '';
    var c = f.c.length > 32 ? f.c.slice(0, 32) + '…' : f.c;
    return '<button class="qr-row" type="button" data-qr="f" data-i="' + x.i + '">' +
      '<span class="qr-row-f">' + label + f.f + '</span>' +
      '<span class="qr-row-c">' + esc(c) + '</span></button>';
  }
  function qrList() {
    var q = qrState.q.trim().toLowerCase();
    // 同义词（毕达哥拉斯→勾股、韦达定理→韦达）来自 shared_qr.js，与中枢同一份
    var alt = (window.K12QR ? K12QR.pick(qrState.q) : '').toLowerCase();
    function hit(s) {
      s = (s || '').toLowerCase();
      return !q || K12QR.matches(s, q) || (!!alt && K12QR.matches(s, alt));
    }
    var syn = alt ? '（已按同义词「' + esc(alt) + '」匹配）' : '';
    var nT = qrState.scope === 'all' ? QR.terms.length : qrScopeCount(QR.terms);
    var nF = qrState.scope === 'all' ? QR.formulas.length : qrScopeCount(QR.formulas);
    var tabs = '<div class="qr-tabs">' +
      '<button type="button" class="qr-tab' + (qrState.tab === 't' ? ' is-on' : '') + '" data-tab="t">术语 ' + nT + '</button>' +
      '<button type="button" class="qr-tab' + (qrState.tab === 'f' ? ' is-on' : '') + '" data-tab="f">公式 ' + nF + '</button></div>' +
      '<div class="qr-scope">' +
      '<button type="button" class="qr-scope-b' + (qrState.scope === 'all' ? ' is-on' : '') + '" data-scope="all">全部学段（完整手册）</button>' +
      '<button type="button" class="qr-scope-b' + (qrState.scope === 'stage' ? ' is-on' : '') + '" data-scope="stage">只看本学段</button>' +
      '</div>';
    if (qrState.tab === 't') {
      var ts = QR.terms.map(function (t, i) { return { t: t, i: i }; }).filter(function (x) {
        if (!qrVisible(x.t)) return false;
        return hit(x.t.w) || hit(x.t.en) || hit(x.t.defn) || hit(x.t.use) ||
          ['p', 'j', 's'].some(function (k) {
            return x.t.defn_by && hit(x.t.defn_by[k]);
          });
      });
      return tabs + '<div class="qr-hint">' +
        (q ? '命中 ' + ts.length + ' 条术语' + syn : '输入术语、英文名或释义关键词，点一条看释义与关联篇目') + '</div>' +
        (ts.length ? ts.map(qrTermRow).join('') : '<p class="k12-empty">没有匹配的术语</p>');
    }
    var fs = QR.formulas.map(function (f, i) { return { f: f, i: i }; }).filter(function (x) {
      if (!qrVisible(x.f)) return false;
      return hit(x.f.c) || hit(x.f.name) || hit(x.f.f.replace(/<[^>]+>/g, ''));
    });
    return tabs + '<div class="qr-hint">' +
      (q ? '命中 ' + fs.length + ' 行公式' + syn : '输入公式或条件关键词，点一条看完整公式与出处') + '</div>' +
      (fs.length ? fs.map(qrFormRow).join('') : '<p class="k12-empty">没有匹配的公式</p>');
  }
  function qrArt(k) {
    var it = IM[k];
    if (!it) return '';
    return '<button class="qr-art" type="button" data-go="' + esc(k) + '">' +
      '<span class="qr-art-tag">' + esc(stageName(it.st)) + '</span>' +
      '<strong>' + esc(it.t) + '</strong>' +
      '<small>' + esc(it.s || it.e || '') + '</small></button>';
  }
  function qrTermDetail(t) {
    var meta = '';
    if (t.tag) meta += '<div class="qr-tag">' + esc(t.tag) + '</div>';
    if (t.src === 'pj') meta += '<div class="qr-meta">学段 <b>' + esc(stageName(t.st[0])) +
      '</b> · ' + esc(t.d || '') + '</div>';
    else if (t.cat) meta += '<div class="qr-meta">分类 <b>' + esc(t.cat) + '</b></div>';
    if (t.en) meta += '<div class="qr-meta">英文名 <b>' + esc(t.en) + '</b></div>';
    if (t.h) meta += '<div class="qr-meta">首次定义 <b>' + esc(chTitle(t.h)) +
      (t.p ? ' · ' + esc(t.p) + ' 节' : '') + '</b></div>';
    // 先给本站学段自己的说法（没有分义档时回落到 defn），其余学段折叠在下面
    var curK = (t.defn_by && t.defn_by[STAGE]) ? STAGE : '';
    var curDef = (curK && t.defn_by[curK]) || t.defn;
    var defn = curDef
      ? '<div class="qr-box"><strong>' + (curK ? '是什么（' + esc(stageName(curK)) + '）' : '是什么') +
        '</strong>' + esc(curDef) + '</div>'
      : '';
    var evo = '';
    if (t.defn_by) {
      var ord = ['p', 'j', 's'], ci = ord.indexOf(STAGE);
      var steps = ord.filter(function (k) { return k !== STAGE && t.defn_by[k]; }).map(function (k) {
        var lbl = ord.indexOf(k) > ci ? '↗ ' + stageName(k) + '进阶' : '↙ ' + stageName(k) + '起点';
        return '<div class="qr-step"><span class="qr-step-b qr-b-' + k + '">' + esc(lbl) +
          '</span><span>' + esc(t.defn_by[k]) + '</span></div>';
      }).join('');
      if (steps) evo = '<details class="qr-evo"><summary>查看其他学段如何定义「' +
        esc(t.w) + '」</summary>' + steps + '</details>';
    }
    var use = t.use ? '<div class="qr-box"><strong>通俗理解 / 怎么用</strong>' + esc(t.use) + '</div>' : '';
    // 关联篇目降噪：与中枢同口径，core 决定首屏展开几张，其余进折叠区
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
      : (from ? qrArt(from.k) : '<p class="k12-empty">出处：' + esc(chTitle(f.h)) + '</p>');
    var head = f.src === 'pj'
      ? '<h3 class="k12-dr-title">' + esc(f.name || '') + '</h3>' +
        '<div class="qr-meta">学段 <b>' + esc(stageName(f.st[0])) + '</b> · ' + esc(f.d || '') + '</div>'
      : '';
    return '<button class="qr-back" type="button" data-act="back">← 返回公式列表</button>' +
      head + '<div class="qr-formula">' + f.f + '</div>' +
      '<div class="qr-box"><strong>什么时候用</strong>' + esc(f.c) + '</div>' + arts;
  }
  /* 详情页「本篇公式与术语」卡：只列用户表里 nodes/a 指向本篇的条目，
     和速查抽屉同一套数据、同一套渲染函数。点条目就地展开释义/公式详情。*/
  function buildRefCards(it) {
    var r = REF[it.k];
    if (!r || (!r.terms.length && !r.formulas.length)) return null;
    var card = document.createElement('section');
    card.className = 'k12-band k12-refs';
    card.id = 'k12-refs';
    card.setAttribute('data-for', it.k);
    var head = '<div class="k12-band-head"><h3 class="k12-band-title">本篇公式与术语 · 速查手册</h3>' +
      '<span class="k12-axis">术语 ' + r.terms.length + ' · 公式 ' + r.formulas.length + '</span></div>';
    var rows = '';
    r.terms.forEach(function (i) {
      var t = QR.terms[i];
      rows += '<div class="k12-ref-item"><button class="k12-ref-h" type="button" data-qr="t" data-i="' + i + '">' +
        '<span class="k12-ref-tag">术语</span><strong>' + esc(t.w) + '</strong><span class="k12-ref-go">展开 ›</span></button>' +
        '<div class="k12-ref-body"></div></div>';
    });
    r.formulas.forEach(function (i) {
      var f = QR.formulas[i];
      rows += '<div class="k12-ref-item"><button class="k12-ref-h" type="button" data-qr="f" data-i="' + i + '">' +
        '<span class="k12-ref-tag t-f">公式</span><strong>' + esc(f.name || f.f) + '</strong><span class="k12-ref-go">展开 ›</span></button>' +
        '<div class="k12-ref-body"></div></div>';
    });
    card.innerHTML = head + '<div class="k12-ref-list">' + rows + '</div>';
    card.addEventListener('click', function (e) {
      var h = e.target.closest('.k12-ref-h');
      if (!h) return;
      var body = h.nextElementSibling;
      var on = body.classList.toggle('is-open');
      h.setAttribute('aria-expanded', on ? 'true' : 'false');
      if (!on) { body.innerHTML = ''; return; }
      var isT = h.getAttribute('data-qr') === 't';
      var x = isT ? QR.terms[+h.getAttribute('data-i')] : QR.formulas[+h.getAttribute('data-i')];
      // 去掉详情里的返回按钮（就地展开不需要），保留释义/公式与关联篇目跳转
      body.innerHTML = (isT ? qrTermDetail(x) : qrFormDetail(x))
        .replace(/<button class="qr-back"[^>]*>[\s\S]*?<\/button>/, '');
    });
    return card;
  }

  var qrBound = false;
  function qrShell() {
    drBody.innerHTML = '<input id="qr-search" class="qr-search" type="search" ' +
      'placeholder="搜术语 / 公式 / 条件" autocomplete="off" aria-label="搜索公式与术语">' +
      '<div class="qr-content"></div>';
    var qs = drBody.querySelector('#qr-search');
    qs.value = qrState.q;
    var qComposing = false;
    function applyQ() {
      qrState.q = qs.value;
      qrState.view = 'list';
      drBody.querySelector('.qr-content').innerHTML = qrList();
    }
    // 中文输入法组合态不触发搜索（审查 M2），等上屏后再筛
    qs.addEventListener('compositionstart', function () { qComposing = true; });
    qs.addEventListener('compositionend', function () { qComposing = false; applyQ(); });
    qs.addEventListener('input', function (e) {
      if (qComposing || e.isComposing) return;
      applyQ();
    });
    if (qrBound) return;
    qrBound = true;
    drBody.addEventListener('click', function (e) {
      var tab = e.target.closest('.qr-tab');
      if (tab) {
        qrState.tab = tab.getAttribute('data-tab');
        qrState.view = 'list';
        drBody.querySelector('.qr-content').innerHTML = qrList();
        return;
      }
      var scope = e.target.closest('.qr-scope-b');
      if (scope) {
        qrState.scope = scope.getAttribute('data-scope');
        qrState.view = 'list';
        drBody.querySelector('.qr-content').innerHTML = qrList();
        return;
      }
      var row = e.target.closest('.qr-row');
      if (row) {
        var i = +row.getAttribute('data-i');
        qrState.detail = row.getAttribute('data-qr') === 't'
          ? qrTermDetail(QR.terms[i]) : qrFormDetail(QR.formulas[i]);
        qrState.view = 'detail';
        drBody.querySelector('#qr-search').style.display = 'none';
        drBody.querySelector('.qr-content').innerHTML = qrState.detail;
        drBody.scrollTop = 0;
        return;
      }
      if (e.target.closest('[data-act="back"]')) {
        qrState.view = 'list';
        drBody.querySelector('#qr-search').style.display = '';
        drBody.querySelector('.qr-content').innerHTML = qrList();
        return;
      }
      var go = e.target.closest('[data-go]');
      if (go) {
        var it = IM[go.getAttribute('data-go')];
        if (!it) return;
        closeDrawer();
        if (it.st === STAGE) { openPoint(it.id); }
        else if (LINKS[it.st]) {
          location.href = stageFile(it.st) + '#open=' + encodeURIComponent(it.id) +
            '&from=' + encodeURIComponent(STAGE + ':qr');
        } else {
          location.href = stageFile(it.st) + '#open=' + encodeURIComponent(it.id);
        }
      }
    });
  }
  function openQuickRef() {
    drawer.querySelector('#k12-dr-title').textContent = '公式与术语速查';
    qrState.view = 'list';
    qrShell();
    drBody.querySelector('.qr-content').innerHTML = qrList();
    drFoot.innerHTML = '<p class="k12-dr-note">共 ' + QR.terms.length + ' 条术语 · ' +
      QR.formulas.length + ' 行公式 · 默认完整手册，可切「只看本学段」</p>';
    lastFocus = document.activeElement;
    mask.classList.add('is-open');
    drawer.classList.add('is-open');
    drBody.querySelector('#qr-search').focus();
  }
  var qrBtnEl = document.getElementById('k12-qr-btn');
  if (qrBtnEl) qrBtnEl.addEventListener('click', openQuickRef);

  /* ================= 2.5 侧栏局部知识图谱：分工标注 + 去写死文案 + 补全文 title
     只改宿主已渲染的 DOM，不碰源文件；幂等，每次详情渲染后重挂。*/
  function patchLocalGraph() {
    var side = document.getElementById('detail-side');
    if (!side) return;
    // 定位「局部知识图谱（1 跳）」那张卡
    var heads = side.querySelectorAll('.side-h');
    var box = null, head = null;
    for (var i = 0; i < heads.length; i++) {
      if (/局部知识图谱/.test(heads[i].textContent)) { head = heads[i]; box = heads[i].parentNode; break; }
    }
    if (!box) return;

    // (1) 分工标注：本站内相邻 —— 只加一次
    if (!box.querySelector('.k12-local-scope')) {
      var note = document.createElement('p');
      note.className = 'k12-local-scope';
      note.innerHTML = '本栏只列<b>本站内</b>的相邻知识；跨学段的来龙去脉见页面顶部的「12 年纵贯坐标」。';
      head.insertAdjacentElement('afterend', note);
    }

    // (2) 去掉写死的空态文案，改成中性提示（真落点顶部坐标卡已列）
    var replaced = 0;
    Array.prototype.forEach.call(box.querySelectorAll('.muted-xs'), function (sp) {
      var tx = (sp.textContent || '').trim();
      if (tx === '延伸至初中' || tx === '衔接高中数学') {
        sp.textContent = '本站内暂无更靠后的相邻知识';
        sp.setAttribute('title', '跨学段的延伸落点见页面顶部「12 年纵贯坐标」。');
        replaced++;
      }
    });

    // (3) 被 slice 到 10 字的 chip 补 title 全文（原文 x.t.slice(0,10) 我们不改源码）
    Array.prototype.forEach.call(box.querySelectorAll('.chain-chip[data-open]'), function (b) {
      var id = b.getAttribute('data-open');
      var full = IM[STAGE + ':' + id];
      if (full && full.t) {
        b.setAttribute('title', full.t);
        b.setAttribute('aria-label', full.t);
      }
    });
  }

  /* ================= 3. 详情页内的坐标卡 ================= */
  function currentId() {
    try {
      if (typeof STATE !== 'undefined' && STATE && (STATE.detailId || STATE.selectedId)) {
        return STATE.detailId || STATE.selectedId;
      }
    } catch (e) {}
    return '';
  }

  function openPoint(id) {
    if (typeof window.openDetail === 'function') {
      try { window.openDetail(id); } catch (e) {}
    }
  }

  function peakTarget(it, dns) {
    // 同轴比当前更高、且不在既有桥里的最高落点（通常是高中必修/选必）
    var best = null;
    (D.items || []).forEach(function (x) {
      if (x.th !== it.th || x.lv <= it.lv) return;
      if (!best || x.lv > best.lv) best = x;
    });
    if (!best) return null;
    for (var i = 0; i < dns.length; i++) if (dns[i].k === best.k) return null;
    return best;
  }

  /* ---------- 教师三件事：全屏演示 / 复制链接 / 打印 ---------- */
  var toastEl = document.createElement('div');
  toastEl.className = 'k12-toast';
  toastEl.setAttribute('role', 'status');
  toastEl.setAttribute('aria-live', 'polite');
  document.body.appendChild(toastEl);
  var toastTimer = null;
  function k12Toast(msg, undo) {
    toastEl.textContent = msg;
    if (undo) {
      var button = document.createElement('button');
      button.type = 'button';
      button.textContent = '撤销';
      button.addEventListener('click', undo, { once: true });
      toastEl.append(' ', button);
    }
    toastEl.classList.add('is-on');
    if (toastTimer) clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { toastEl.classList.remove('is-on'); }, undo ? 6000 : 2400);
  }
  if (STAGE === 's') window.k12ProgressToast = k12Toast;
  function printLesson() {
    var origin = document.activeElement;
    var current = typeof window.print === 'function';
    if (!current || window.matchMedia('(pointer: coarse), (max-width: 760px)').matches) {
      drawer.querySelector('#k12-dr-title').textContent = '打印讲义';
      drBody.innerHTML = '<p>如果没有弹出打印窗口，请在浏览器菜单里选择「打印」。</p>' +
        '<ul><li>iPhone 或 iPad 的 Safari：点分享按钮，向下找「打印」。</li>' +
        '<li>Android 的 Chrome：点右上角菜单 → 分享 → 打印。</li></ul>' +
        '<p>在微信等应用内打开时，可用右上角菜单在系统浏览器中打开，再按上面的步骤操作。</p>';
      drFoot.replaceChildren();
      lastFocus = origin;
      mask.classList.add('is-open');
      drawer.classList.add('is-open');
      drawer.querySelector('.k12-dr-x').focus();
    }
    if (current) {
      try { window.print(); } catch (error) { k12Toast('请在浏览器菜单里选择「打印」'); }
    }
  }
  window.k12PrintLesson = printLesson;

  function copyText(s) {
    if (navigator.clipboard && window.isSecureContext) {
      return navigator.clipboard.writeText(s);
    }
    return new Promise(function (res, rej) {
      var ta = document.createElement('textarea');
      ta.value = s;
      ta.style.cssText = 'position:fixed;top:0;left:0;opacity:0';
      document.body.appendChild(ta);
      ta.select();
      var ok = false;
      try { ok = document.execCommand('copy'); } catch (e) { ok = false; }
      ta.remove();
      ok ? res() : rej(new Error('copy failed'));
    });
  }
  function projOn() { return document.body.classList.contains('k12-proj'); }
  function toggleProj() {
    if (document.fullscreenElement) {
      document.exitFullscreen();
      return;
    }
    document.body.classList.add('k12-proj');
    var el = document.documentElement;
    if (el.requestFullscreen) {
      el.requestFullscreen().catch(function () { /* 允许只进投影态不真全屏 */ });
    }
    k12Toast('已进入投影模式，按 Esc 退出');
  }
  document.addEventListener('fullscreenchange', function () {
    if (!document.fullscreenElement && projOn()) {
      document.body.classList.remove('k12-proj');
    }
  });
  document.addEventListener('keydown', function (e) {
    if (e.key !== 'Escape' || e.defaultPrevented) return;
    if (!projOn() && !document.fullscreenElement) return;
    document.body.classList.remove('k12-proj');
    if (document.fullscreenElement) {
      document.exitFullscreen().catch(function () {});
    }
  });

  function shareOf(it) {
    var page = stageFile(it.st);
    return SHARE_BASE + page + '#open=' + encodeURIComponent(it.id);
  }

  function buildCard(it) {
    var th = TM[it.th];
    var allUps = UP[it.k] || [];
    // "向下溯源"只展示 rel=prereq 的前置/衔接；延伸、类比、工具迁移只在来源页的"向上延伸"里出现
    var ups = allUps.filter(function (x) { return x.rel === 'prereq'; });
    var dns = DN[it.k] || [];
    var reasonOf = Object.create(null);
    ups.concat(dns).forEach(function (x) { reasonOf[x.k] = x.r; });

    var cells = LEVELS.map(function (name, i) {
      var cls = i === it.lv ? ' is-now' : (i < it.lv ? ' is-past' : '');
      return '<div class="k12-band-cell' + cls + '">' +
        '<em>' + (i === it.lv ? '当前 · L' + (i + 1) : 'L' + (i + 1)) + '</em>' +
        '<span>' + esc(name) + '</span></div>';
    }).join('');

    function chip(x, stName, withRel) {
      var t = IM[x.k];
      if (!t) return '';
      var tagCls = t.st === 'j' ? ' t-j' : '';
      return '<button class="k12-chip" type="button" data-k="' + esc(x.k) + '" ' +
        'title="点开看『' + esc(t.t) + '』的完整精讲">' +
        '<span class="k12-chip-tag' + tagCls + '">' + esc(stName(t.st)) + '</span>' +
        '<span class="k12-chip-body"><strong>' + esc(t.t) + '</strong>' +
        '<small>' + (withRel ? relBadge(x.rel) : '') + esc(t.v) + (x.r ? ' ｜ ' + esc(x.r) : '') + '</small></span>' +
        '<span class="k12-chip-go" aria-hidden="true">›</span></button>';
    }

    var body = '';
    if (ups.length) {
      body += '<div class="k12-cross-sec"><h4 class="k12-cross-h">向下溯源 · 它从哪里长出来</h4>' +
        ups.map(function (x) { return chip(x, stageName); }).join('') + '</div>';
    }
    if (dns.length) {
      body += '<div class="k12-cross-sec"><h4 class="k12-cross-h">向上延伸 · 它往哪里去</h4>' +
        dns.map(function (x) { return chip(x, stageName, true); }).join('') + '</div>';
    }
    if (!ups.length && !dns.length) {
      if (allUps.length) {
        body += '<p class="k12-empty">本篇暂无前置桥；与更低学段的联系较弱（延伸/类比），只在来源篇目的「向上延伸」里显示。</p>';
      } else {
        // 零入边（连弱入边都没有）：不写「联系较弱」，也不断言「独立专题」，
        // 只陈述「起点在本学段、暂无记录」，避免把没收录说成没有联系
        body += '<p class="k12-empty">' + (it.st === 's' ? '本章' : '本篇') +
          '起点在本学段，暂无跨学段前置记录。</p>';
      }
    }
    var peak = peakTarget(it, dns);
    if (peak) {
      body += '<button class="k12-peak" type="button" data-k="' + esc(peak.k) + '">' +
        '<em>本轴最高落点</em><span>' + esc(stageName(peak.st)) + ' · L' + (peak.lv + 1) +
        ' · ' + esc(peak.t) + '</span><span aria-hidden="true">›</span></button>';
    }
    var mif = (MIF[STAGE] || {})[it.id];
    var external = '';
    if (mif) {
      external = '<div class="k12-ext"><span class="k12-ext-h">拓展图解与测验</span>' +
        '<a class="k12-ext-a" href="' + esc(mif.u) + '" target="_blank" rel="noopener noreferrer">' +
        'Math is Fun · ' + esc(mif.t) + ' ↗<span class="k12-ext-tag">英文图解</span></a>' +
        '<small class="k12-ext-tip">英文站点，可用浏览器菜单翻译</small></div>';
    }

    // 只有存在可点条目时才讲分工，避免空专题页出现"点条目"的空话
    var scopeNote = body.indexOf('k12-chip') >= 0
      ? '<p class="k12-band-note">本栏是<b>跨学段的来龙去脉</b>：上方六格只标位置；下面每条都<b>可以点开</b>看完整精讲，并跳到对应学段。</p>'
      : '';

    var card = document.createElement('section');
    card.className = 'k12-band';
    card.id = 'k12-band';
    card.setAttribute('data-for', it.k);
    var hh = HISTORY_HOOKS[it.k];
    var historyHint = hh
      ? '<div class="k12-history-hint"><span class="k12-history-kicker">数学文明史 · 发现手稿</span>' +
        '<strong>' + esc(hh.title) + '</strong><p>' + esc(hh.text) + '</p>' +
        '<a href="history.html#story=' + encodeURIComponent(hh.story) + '&grade=' + encodeURIComponent(hh.grade) + '">' +
        esc(hh.cta) + '</a></div>'
      : '';
    card.innerHTML =
      '<div class="k12-band-head">' +
      '<h3 class="k12-band-title">12 年纵贯坐标 · 第 <b>' + (it.lv + 1) + '</b> / 6 级</h3>' +
      (th ? '<span class="k12-axis"><i></i>' + esc(th.name) + '</span>' : '') +
      '<div class="k12-tools">' +
      '<button class="k12-tool" type="button" data-tool="fs" title="全屏演示，按 Esc 退出">⛶ 全屏</button>' +
      '<button class="k12-tool" type="button" data-tool="link" title="复制这一篇的直达链接">🔗 链接</button>' +
      '<button class="k12-tool" type="button" data-tool="print" title="打印这一篇当讲义">🖨 打印</button>' +
      '</div>' +
      '</div>' +
      external + '<div class="k12-band-grid">' + cells + '</div>' +
      scopeNote +
      '<div class="k12-cross">' + body + '</div>' + historyHint;

    card.querySelectorAll('[data-k]').forEach(function (b) {
      b.addEventListener('click', function () {
        var k = b.getAttribute('data-k');
        var isPeak = b.className.indexOf('k12-peak') >= 0;
        openDrawer(k, reasonOf[k] || (isPeak ? '沿本轴一路走到最高一级' : ''),
          isPeak ? '本轴最高落点' : '');
      });
    });
    card.querySelectorAll('[data-tool]').forEach(function (b) {
      b.addEventListener('click', function () {
        var tool = b.getAttribute('data-tool');
        if (tool === 'fs') {
          toggleProj();
        } else if (tool === 'link') {
          var url = shareOf(it);
          copyText(url).then(function () {
            k12Toast('链接已复制，可直接发到班级群');
          }, function () {
            k12Toast('复制没成功，请手动复制：' + url);
          });
        } else if (tool === 'print') {
          printLesson();
        }
      });
    });
    return card;
  }

  function targetHost() {
    if (STAGE === 's') {
      // 高中详情是 article 结构：返回条 / h1 / badges / lab / #detail-body / #detail-pn
      // 卡片放到 article 最前，让坐标先于标题出现（与小学初中一致）
      var art = document.querySelector('#detail-view article');
      if (art && art.firstElementChild) return { host: art, before: art.firstElementChild };
      var dv = document.getElementById('detail-view');
      return dv ? { host: dv, before: dv.firstElementChild } : null;
    }
    var dm = document.getElementById('detail-main');
    if (!dm) return null;
    // 卡片固定在详情正文最上方：插在容器第一个子节点之前，
    // 不依赖站内的 .pager 结构（三站并不一致）
    return { host: dm, before: dm.firstElementChild };
  }

  var renderTimer = null;
  function scheduleRender(id) {
    if (renderTimer) clearTimeout(renderTimer);
    renderTimer = setTimeout(function () {
      patchLocalGraph();          // 侧栏：分工标注 / 去写死文案 / 补 title（幂等）
      render(id || currentId());
    }, 50);
  }

  function rememberReading() {
    var id = openedId();
    if (!id || !IM[STAGE + ':' + id]) return;
    try {
      localStorage.setItem('k12_last_read', JSON.stringify({
        key: STAGE + ':' + id, y: Math.round(window.scrollY)
      }));
    } catch (e) {}
  }
  window.addEventListener('pagehide', rememberReading);

  function render(id) {
    if (!id) return;
    var it = IM[STAGE + ':' + id];
    var old = document.getElementById('k12-band');
    if (!it) { if (old) old.remove(); return; }
    if (old && old.getAttribute('data-for') === it.k) return;

    var loc = targetHost();
    if (!loc) return;
    if (old) old.remove();
    var oldRefs = document.getElementById('k12-refs');
    if (oldRefs) oldRefs.remove();
    var card = buildCard(it);
    if (loc.before && loc.before.parentNode === loc.host) {
      loc.host.insertBefore(card, loc.before);
    } else {
      loc.host.appendChild(card);
    }
    var refCard = buildRefCards(it);
    if (refCard) {
      // 紧跟坐标卡之后；refCard 里的关联篇目跳转复用统一处理
      loc.host.insertBefore(refCard, card.nextSibling);
    }
    renderBack();
    if (window.K12Render3D) { try { window.K12Render3D(it.k); } catch (e) {} }
  }

  // 详情卡里「展开后关联篇目」的跳转：与抽屉 [data-go] 共用一套逻辑
  function refGo(k) {
    var it = IM[k];
    if (!it) return;
    if (it.st === STAGE) { openPoint(it.id); }
    else if (LINKS[it.st]) {
      location.href = stageFile(it.st) + '#open=' + encodeURIComponent(it.id) +
        '&from=' + encodeURIComponent(STAGE + ':qr');
    } else {
      location.href = stageFile(it.st) + '#open=' + encodeURIComponent(it.id);
    }
  }
  document.addEventListener('click', function (e) {
    var go = e.target.closest('#k12-refs [data-go]');
    if (go) refGo(go.getAttribute('data-go'));
  });

  /* ================= 4. 接管 openDetail ================= */
  (function hookOpen() {
    if (typeof window.openDetail !== 'function') return;
    var orig = window.openDetail;
    window.openDetail = function (id) {
      var ret = orig.apply(this, arguments);
      scheduleRender(id);
      setTimeout(function () { scheduleRender(id); }, 120);
      return ret;
    };
  })();

  /* ================= 5. #open=<id>&from=<stage>:<id> ================= */
  var back = document.createElement('button');
  back.className = 'k12-back';
  back.type = 'button';
  document.body.appendChild(back);

  var backTarget = null;
  var backHub = false;
  function returnTo(file, fallback) {
    var expected = new URL(file, location.href);
    var nav = window.navigation;
    var previous = nav && nav.currentEntry && nav.entries()[nav.currentEntry.index - 1];
    var source = previous ? previous.url : document.referrer;
    var ref = source && new URL(source);
    var samePage = ref && (ref.pathname === expected.pathname ||
      (file === 'index.html' && ref.pathname === expected.pathname.slice(0, -file.length)));
    if (samePage && ref.origin === expected.origin && history.length > 1) {
      history.back();
    } else {
      location.href = fallback;
    }
  }
  function renderBack() {
    if (backHub) {
      back.textContent = '← 返回总览';
      back.classList.add('is-on');
      back.onclick = function () { returnTo('index.html', 'index.html'); };
      return;
    }
    if (!backTarget) { back.classList.remove('is-on'); return; }
    var fi = IM[backTarget];
    if (!fi) return;
    back.textContent = '← 返回 ' + stageName(fi.st) + ' · ' + fi.t;
    back.classList.add('is-on');
    back.onclick = function () {
      if (fi.st === STAGE) { openPoint(fi.id); return; }
      var file = stageFile(fi.st);
      returnTo(file, file + '#open=' + encodeURIComponent(fi.id));
    };
  }

  function readHash() {
    var raw = (location.hash || '').replace(/^#/, '');
    if (raw.indexOf('open=') < 0) {
      var saved = history.state && history.state.atlasReturn;
      backHub = saved === 'hub';
      backTarget = saved && IM[saved] ? saved : null;
      renderBack();
      return;
    }
    var p = new URLSearchParams(raw);
    var id = p.get('open');
    var from = p.get('from');
    var resume = p.has('resume');
    var find = p.get('find');
    if (id && id.indexOf(':') >= 0) id = id.split(':').pop();
    if (from === 'hub') { backHub = true; backTarget = null; }
    else if (from && IM[from]) { backTarget = from; backHub = false; }
    else { backTarget = null; backHub = false; }
    try { history.replaceState(Object.assign({}, history.state, { atlasReturn: from }), ''); } catch (e) {}
    if (id) {
      // 高中站在 load 早期可能还没建好 CH_BY_ID，单次调用会静默失败；
      // 这里按 5 个时间点重试，直到 STATE.detailId 真的变成目标篇目
      var delays = [0, 150, 350, 700, 1200, 2000];
      ensureOpen(id, 0, delays, resume, find);
    }
    renderBack();
  }

  function ensureOpen(id, i, delays, resume, find) {
    if (openedId() === id) {
      scheduleRender(id);
      if (resume) {
        try {
          var saved = JSON.parse(localStorage.getItem('k12_last_read') || 'null');
          if (saved && saved.key === STAGE + ':' + id && Number.isFinite(saved.y))
            window.scrollTo(0, saved.y);
        } catch (e) {}
      }
      return;
    }
    // 小学/初中站的 openDetail 会把 #open=... 改写成 #point/<id> 并新增一条历史记录，
    // 导致「返回总览」/浏览器后退要点两次（实测复验）。先用 replaceState 把当前条目
    // 换成目标路由，openDetail 看到 hash 已相同就不会再 push；高中站不改 hash，无需处理。
    if (STAGE !== 's' && location.hash.indexOf('open=') >= 0) {
      try { history.replaceState(history.state, '', '#point/' + id); } catch (e) {}
    }
    if (find && typeof window.openDetail === 'function') {
      if (STAGE === 's') window.openDetail(id, null, find);
      else {
        window.openDetail(id);
        locateStageMatch(id, find);
      }
      return;
    }
    openPoint(id);
    if (i + 1 < delays.length) {
      setTimeout(function () { ensureOpen(id, i + 1, delays, resume, find); }, delays[i + 1]);
    }
  }

  // 高中站的 STATE.selectedId 在列表视图下也会指向第一篇，
  // 不能拿它判断"详情已打开"，必须看 detail-view 是否激活
  function openedId() {
    try {
      if (typeof STATE === 'undefined' || !STATE) return '';
      if (STAGE === 's') {
        var dv = document.getElementById('detail-view');
        if (!dv || !dv.classList.contains('active')) return '';
        return STATE.detailId || '';
      }
      // 小初宿主的 STATE.detailId 初始值是「二次函数」篇（不是空串）；
      // 只看 detailId 会把首页误判成已打开该篇，让 #open=m1-03-05-quadratic-function
      // 永远不执行 openDetail。必须同时确认详情视图真的处于 active。
      var dvp = document.getElementById('view-detail');
      if (!dvp || !dvp.classList.contains('active')) return '';
      return STATE.detailId || '';
    } catch (e) { return ''; }
  }
  window.addEventListener('hashchange', readHash);

  /* ================= 6. 首次进入与兜底 ================= */
  setTimeout(function () { readHash(); }, 80);
  [300, 900, 2000].forEach(function (ms) {
    setTimeout(function () {
      var id = currentId();
      if (id) scheduleRender(id);
    }, ms);
  });

  // 宿主重建详情 DOM 时补回（只在 id 变化或卡片被移除时动作）
  var mo = new MutationObserver(function () {
    var id = currentId();
    if (!id) return;
    var old = document.getElementById('k12-band');
    if (!old || old.getAttribute('data-for') !== STAGE + ':' + id) scheduleRender(id);
  });
  setTimeout(function () {
    var host = STAGE === 's' ? document.getElementById('detail-view') : document.getElementById('detail-main');
    if (host) mo.observe(host, { childList: true, subtree: false });
  }, 400);

  // 站内导航条的沙箱兜底：blob/data 协议下无法跨文件
  nav.querySelectorAll('a').forEach(function (a) {
    a.addEventListener('click', function (e) {
      var proto = location.protocol;
      if (proto === 'blob:' || proto === 'data:' || proto === 'about:') {
        e.preventDefault();
        alert('当前是单文件预览，没法跳到别的学段文件。\n把 primary / junior / senior 三个 html 和 index.html 放在同一目录再打开，就能互相跳转。');
      }
    });
  });
})();

// 放大当前图形的快照，保留原实验的控件、事件和坐标系。
(function () {
  var selector = '.lab-canvas svg, .lab-stage canvas, figure[data-svg] img.svg-img';
  var dialog = document.createElement('dialog');
  dialog.className = 'k12-viewer';
  dialog.setAttribute('aria-label', '实验图形放大查看');
  dialog.innerHTML = '<div class="k12-viewer-tools"><button type="button" data-action="out" aria-label="缩小">−</button>' +
    '<button type="button" data-action="fit" title="恢复适合屏幕的大小">100%</button>' +
    '<button type="button" data-action="in" aria-label="放大">＋</button>' +
    '<button type="button" data-action="close">关闭</button></div>' +
    '<div class="k12-viewport" tabindex="0" aria-label="放大后可滚动查看"></div><p></p>';
  document.body.appendChild(dialog);
  var view = dialog.querySelector('.k12-viewport'), scale = 1;
  function resize(value) {
    var x = (view.scrollLeft + view.clientWidth / 2) / scale;
    var y = (view.scrollTop + view.clientHeight / 2) / scale;
    scale = Math.min(4, Math.max(1, value));
    view.firstChild.style.width = (100 * scale) + '%';
    view.scrollLeft = x * scale - view.clientWidth / 2;
    view.scrollTop = y * scale - view.clientHeight / 2;
    dialog.querySelector('[data-action="fit"]').textContent = (100 * scale) + '%';
    dialog.querySelector('[data-action="out"]').disabled = scale === 1;
    dialog.querySelector('[data-action="in"]').disabled = scale === 4;
  }
  dialog.addEventListener('click', function (e) {
    var op = e.target.dataset.action;
    if (op === 'close' || e.target === dialog) dialog.close();
    else if (op) resize(op === 'fit' ? 1 : scale + (op === 'in' ? 0.5 : -0.5));
  });
  dialog.addEventListener('close', function () { view.replaceChildren(); });
  function attach(chart) {
    var box = chart.closest('.lab-canvas, .lab-stage, figure[data-svg]');
    if (!box || box.previousElementSibling?.classList.contains('k12-enlarge')) return;
    var button = document.createElement('button');
    button.type = 'button';
    button.className = 'k12-enlarge';
    button.textContent = '放大图形';
    button.onclick = function () {
      var source = box.querySelector('svg, canvas, img.svg-img');
      if (!source) return;
      var copy = source.cloneNode(true);
      copy.removeAttribute('id');
      if (source.tagName === 'CANVAS') copy.getContext('2d').drawImage(source, 0, 0);
      copy.style.cssText = 'display:block;height:auto;max-width:none;width:100%';
      view.replaceChildren(copy);
      var lab = box.closest('.lab-w-body, .lab-wrap') || box.parentNode;
      dialog.querySelector('p').textContent = source.alt || lab.querySelector('.lab-readout')?.textContent || '';
      dialog.showModal();
      scale = 1;
      resize(1);
    };
    box.before(button);
  }
  document.querySelectorAll(selector).forEach(attach);
  new MutationObserver(function (records) {
    records.forEach(function (record) {
      record.addedNodes.forEach(function (node) {
        if (node.nodeType !== 1 || node.ownerSVGElement || dialog.contains(node)) return;
        if (node.matches(selector)) attach(node);
        else node.querySelectorAll(selector).forEach(attach);
      });
    });
  }).observe(document.body, {childList: true, subtree: true});
})();
