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
    '割圆术': '祖冲之', '将军饮马': '动点与最值', '隐圆': '动点与最值',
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
  window.K12QR = { MAP: MAP, pick: pick, matches: matches };
})();
