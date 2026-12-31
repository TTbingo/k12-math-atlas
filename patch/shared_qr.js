/* 共享层：速查的「同义词」映射。
   中枢与三站都注入这一份，避免两边各写一套、改一边忘另一边。
   用法：
     K12QR.MAP['毕达哥拉斯']   → '勾股'
     K12QR.pick('毕达哥拉斯')  → '勾股'（查不到返回空串）
*/
(function () {
  var RAW = {
    '韦达定理': '韦达', '毕达哥拉斯': '勾股', '毕达哥拉斯定理': '勾股',
    '十字相乘': '因式分解', '十字相乘法': '因式分解', '鸡兔': '鸡兔同笼',
    '帕斯卡': '杨辉', '帕斯卡三角': '杨辉', '杨辉三角': '杨辉',
    // 「割圆术」不直接映射到某一个人：刘徽系统阐述，祖冲之继续推进，
    // 数学史页会同时讲两人；保留原词检索，避免把集体积累压成单一名字。
    '将军饮马': '动点与最值', '隐圆': '动点与最值',
    '均值不等式': '基本不等式', '绝对值不等式': '不等式', '二项式': '计数原理',
    '二项式定理': '计数原理', '海伦公式': '解三角形', '极坐标': '圆锥曲线',
    '箱线图': '四分位数', '盒须图': '四分位数', '斜率': '一次函数'
  };
  // 无原型对象：查 'constructor' / 'toString' 之类不会命中原型链（R11）
  var MAP = Object.assign(Object.create(null), RAW);
  function own(s) {
    return Object.prototype.hasOwnProperty.call(MAP, s) ? MAP[s] : '';
  }
  function pick(q) {
    var s = (q || '').trim();
    if (!s) return '';
    return own(s) || own(s.toLowerCase());
  }
  function matches(text, word) {
    if (word === '复数') return /(^|[^重反])复数/.test(text);
    if (word === '方差') return /(^|[^平])方差/.test(text);
    if (word === '标准差') return /标准差(?!倍)/.test(text);
    return text.indexOf(word) >= 0;
  }
  function readProgress(key) {
    var raw = localStorage.getItem(key);
    var value = raw === null ? {} : JSON.parse(raw);
    if (!value || typeof value !== 'object' || Array.isArray(value)) {
      throw new Error('invalid progress');
    }
    return value;
  }
  function keepDrawerFocus(drawer, event) {
    if (event.key !== 'Tab' || !drawer.classList.contains('is-open')) return;
    var controls = Array.from(drawer.querySelectorAll(
      'button:not([disabled]), a[href], input:not([disabled]), summary, [tabindex="0"]'
    )).filter(function (el) { return el.getClientRects().length && !el.hidden; });
    if (!controls.length) return;
    var edge = event.shiftKey ? controls[0] : controls[controls.length - 1];
    if (!drawer.contains(document.activeElement) || document.activeElement === edge) {
      event.preventDefault();
      (event.shiftKey ? controls[controls.length - 1] : controls[0]).focus();
    }
  }
  function pointPassages(points) {
    const template = document.createElement('template');
    return points.map(point => {
      const parts = [
        point.pt, point.s, point.we,
        ...['ep', 'it', 'ws', 'mt', 'inf', 'sc', 'ca'].flatMap(k => point[k] || []),
        ...point.ex.flatMap(e => [e.sc, e.cx, e.q, e.so, e.an]),
        ...point.pf.flatMap(e => [e.w, e.y, e.r]),
        ...point.md.map(e => e.c)
      ];
      const passages = parts.filter(Boolean).map(part => {
        template.innerHTML = typeof part === 'string' ? part : part.sub || '';
        return template.content.textContent.trim();
      }).filter(Boolean);
      return { point, passages };
    });
  }
  function seniorPassages(root) {
    return Array.from(root.querySelectorAll('h1,h2,h3,h4,p,li,td,th,figcaption,blockquote,div'))
      .filter(function (el) {
        return !el.querySelector('h1,h2,h3,h4,p,li,td,th,figcaption,blockquote,div');
      });
  }
  window.K12QR = { MAP: MAP, pick: pick, matches: matches, readProgress: readProgress, keepDrawerFocus: keepDrawerFocus,
    pointPassages: pointPassages, seniorPassages: seniorPassages };
})();
