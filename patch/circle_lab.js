function drawCircleLab() {
  const n = STATE.cirN, r = 68, half = Math.PI / n;
  const dx = r * Math.sin(half), h = r * Math.cos(half);
  const add = svgHelper('lab-svg');
  document.getElementById('l-cn').textContent = n + ' 份';
  // 同一个半径为 r、圆心角为 2π/n 的扇形，仅做刚体变换。
  const d = `M0 0 L${-dx} ${-h} A${r} ${r} 0 0 1 ${dx} ${-h} Z`;
  function piece(x, y, angle, first) {
    add('path', { d, transform: `translate(${x} ${y}) rotate(${angle})`,
      fill: first ? 'var(--d1)' : 'var(--d3)', stroke: 'var(--surface)', 'stroke-width': 0.7 });
  }
  const open = STATE.cirOpen;
  for (let i = 0; i < n; i++) {
    piece(open ? 115 : 320, 88, (i + 0.5) * 360 / n, i < n / 2);
    if (open) piece(398 + (i - (n-1)/2)*dx, 88 + (i%2 ? -h : h)/2, i%2 ? 180 : 0, i%2 === 0);
  }
  if (open) {
    add('text', { x: 398, y: 164, 'text-anchor': 'middle', fill: 'var(--title)',
      'font-size': 15 }).textContent = '每侧弧长之和 = πr，拼合面积不变';
  }
  document.getElementById('lab-out').textContent = open
    ? `将 ${n} 个扇形交错拼合。份数越多，弧边越接近直线，底趋近 πr，高趋近 r，所以圆面积 S = πr²。`
    : `圆被等分为 ${n} 份，每份圆心角为 ${360/n}°。展开后观察弧边的变化。`;
}
