/* K-12 空间结构 3D 观察卡片（小学长方体/圆柱/观察物体 · 初中三视图 · 高中空间位置）
   约束：
   - 只追加 DOM，不改宿主业务代码；模型配置来自 window.K12.models
   - Three.js 子集以 gzip+base64 内嵌，点开卡片后才解压执行，首屏零解析
   - WebGL2 不可用、解压失败或上下文丢失时降级为原 SVG 配图，不报错
*/
(function () {
  'use strict';

  var MODELS = (window.K12 && window.K12.models) || {};
  var THREE = null, loadPromise = null, active = null;

  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function hasWebGL2() {
    try {
      var c = document.createElement('canvas');
      var gl = c.getContext('webgl2');
      if (!gl) return false;
      var lose = gl.getExtension('WEBGL_lose_context');
      if (lose) lose.loseContext();
      return true;
    } catch (e) { return false; }
  }
  function dark() {
    return document.documentElement.getAttribute('data-theme') === 'dark';
  }

  function loadThree() {
    if (THREE) return Promise.resolve(THREE);
    if (loadPromise) return loadPromise;
    var el = document.getElementById('k12-three-b64');
    if (!el || !el.textContent.trim()) {
      return Promise.reject(new Error('缺少离线 Three.js 资产'));
    }
    loadPromise = (async function () {
      var bin = atob(el.textContent.trim());
      var bytes = new Uint8Array(bin.length);
      for (var i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
      var ds = new DecompressionStream('gzip');
      var text = await new Response(new Blob([bytes]).stream().pipeThrough(ds)).text();
      (0, eval)(text);
      if (!window.__K12THREE) throw new Error('Three.js 初始化失败');
      THREE = window.__K12THREE;
      return THREE;
    })();
    return loadPromise;
  }

  function disposeActive() {
    if (!active) return;
    if (active.raf) cancelAnimationFrame(active.raf);
    if (active.tween) cancelAnimationFrame(active.tween);
    if (active.ro) active.ro.disconnect();
    if (active.controls) active.controls.dispose();
    if (active.scene) {
      active.scene.traverse(function (o) {
        if (o.geometry) o.geometry.dispose();
        if (o.material) {
          if (Array.isArray(o.material)) o.material.forEach(function (m) { m.dispose(); });
          else o.material.dispose();
        }
      });
    }
    if (active.renderer) {
      active.renderer.dispose();
      if (active.renderer.domElement && active.renderer.domElement.parentNode) {
        active.renderer.domElement.parentNode.removeChild(active.renderer.domElement);
      }
    }
    active = null;
  }

  // 正方体 ABCD-A₁B₁C₁D₁（y 轴竖直），与第 19 章 2D 实验台顶点命名一致
  var CUBE = {
    A: [-1, -1, -1], B: [1, -1, -1], C: [1, -1, 1], D: [-1, -1, 1],
    A1: [-1, 1, -1], B1: [1, 1, -1], C1: [1, 1, 1], D1: [-1, 1, 1]
  };
  var CUBE_EDGES = [['A','B'],['B','C'],['C','D'],['D','A'],
    ['A1','B1'],['B1','C1'],['C1','D1'],['D1','A1'],
    ['A','A1'],['B','B1'],['C','C1'],['D','D1']];

  function pal() {
    return dark()
      ? { edge: 0x94a3b8, rose: 0xfb7185, blue: 0x60a5fa, teal: 0x2dd4bf, amber: 0xfbbf24, face: 0x8a5a3c }
      : { edge: 0x64748b, rose: 0xe11d48, blue: 0x2563eb, teal: 0x0f766e, amber: 0xd97706, face: 0xe8c3a4 };
  }
  // 用细圆柱画高亮线段：WebGL 的 LineBasicMaterial.linewidth 在多数浏览器恒为 1
  function rod(a, b, color, radius) {
    var dx = b[0] - a[0], dy = b[1] - a[1], dz = b[2] - a[2];
    var len = Math.sqrt(dx * dx + dy * dy + dz * dz);
    var geo = new THREE.CylinderGeometry(radius, radius, len, 12);
    geo.rotateX(Math.PI / 2);
    var m = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color: color, roughness: 0.5 }));
    m.position.set((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2);
    m.lookAt(b[0], b[1], b[2]);
    return m;
  }
  function arrow(a, b, color, radius) {
    var g = new THREE.Group();
    g.add(rod(a, b, color, radius || 0.035));
    var dx = b[0] - a[0], dy = b[1] - a[1], dz = b[2] - a[2];
    var len = Math.hypot(dx, dy, dz);
    if (len < 0.15) return g;
    var hl = Math.min(0.3, len * 0.22), hr = (radius || 0.035) * 3.2;
    var geo = new THREE.CylinderGeometry(0, hr, hl, 12);
    geo.rotateX(Math.PI / 2);
    var tip = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color: color, roughness: 0.5 }));
    tip.position.set(b[0] - dx / len * hl / 2, b[1] - dy / len * hl / 2, b[2] - dz / len * hl / 2);
    tip.lookAt(b[0] + dx, b[1] + dy, b[2] + dz);
    g.add(tip);
    return g;
  }
  function quad(pts, color, opacity) {
    var v = [];
    pts.forEach(function (p) { v.push(p[0], p[1], p[2]); });
    var g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(v, 3));
    g.setIndex([0, 1, 2, 0, 2, 3]);
    return new THREE.Mesh(g, new THREE.MeshStandardMaterial({
      color: color, transparent: true, opacity: opacity,
      side: THREE.DoubleSide, depthWrite: false, roughness: 0.8
    }));
  }
  function cubeFrame(c, translucent) {
    var g = new THREE.Group();
    if (translucent) {
      var box = new THREE.BoxGeometry(2, 2, 2);
      g.add(new THREE.Mesh(box, new THREE.MeshStandardMaterial({
        color: c.face, transparent: true, opacity: 0.16,
        side: THREE.DoubleSide, depthWrite: false, roughness: 0.7
      })));
    }
    var pts = [];
    CUBE_EDGES.forEach(function (e) {
      var a = CUBE[e[0]], b = CUBE[e[1]];
      pts.push(a[0], a[1], a[2], b[0], b[1], b[2]);
    });
    var eg = new THREE.BufferGeometry();
    eg.setAttribute('position', new THREE.Float32BufferAttribute(pts, 3));
    g.add(new THREE.LineSegments(eg, new THREE.LineBasicMaterial({ color: c.edge })));
    return g;
  }
  // 任意凸多边形的半透明填充（三角扇），用于截面与截交曲线
  function polyMesh(pts, color, opacity) {
    var v = [], idx = [];
    pts.forEach(function (p) { v.push(p[0], p[1], p[2]); });
    for (var i = 1; i < pts.length - 1; i++) idx.push(0, i, i + 1);
    var g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(v, 3));
    g.setIndex(idx);
    return new THREE.Mesh(g, new THREE.MeshStandardMaterial({
      color: color, transparent: true, opacity: opacity,
      side: THREE.DoubleSide, depthWrite: false, roughness: 0.7
    }));
  }
  function pathLines(pts, color, closed) {
    var v = [], n = closed ? pts.length : pts.length - 1;
    for (var i = 0; i < n; i++) {
      var a = pts[i], b = pts[(i + 1) % pts.length];
      v.push(a[0], a[1], a[2], b[0], b[1], b[2]);
    }
    var g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(v, 3));
    return new THREE.LineSegments(g, new THREE.LineBasicMaterial({ color: color }));
  }
  function dot(p, color, size) {
    var m = new THREE.Mesh(new THREE.SphereGeometry(size || 0.075, 12, 8),
      new THREE.MeshStandardMaterial({ color: color, roughness: 0.45 }));
    m.position.set(p[0], p[1], p[2]);
    return m;
  }
  function shell(r, color, opacity) {
    return new THREE.Mesh(new THREE.SphereGeometry(r, 32, 20), new THREE.MeshStandardMaterial({
      color: color, transparent: true, opacity: opacity,
      side: THREE.DoubleSide, depthWrite: false, roughness: 0.5
    }));
  }
  // 平面 n·x = d 截多面体棱集，返回按平面内极角排序的截面顶点与面积
  function sectionPoly(verts, edges, n, d, u, v) {
    var hits = [], i;
    for (i = 0; i < edges.length; i++) {
      var a = verts[edges[i][0]], b = verts[edges[i][1]];
      var fa = n[0] * a[0] + n[1] * a[1] + n[2] * a[2] - d;
      var fb = n[0] * b[0] + n[1] * b[1] + n[2] * b[2] - d;
      if (fa * fb > 0 || Math.abs(fa - fb) < 1e-8) continue;
      var t = fa / (fa - fb);
      if (t < -1e-6 || t > 1 + 1e-6) continue;
      var p = [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
      var dup = false;
      hits.forEach(function (q) {
        if (Math.hypot(q[0] - p[0], q[1] - p[1], q[2] - p[2]) < 1e-5) dup = true;
      });
      if (!dup) hits.push(p);
    }
    if (hits.length < 3) return { pts: [], area: 0 };
    var ctr = [0, 0, 0];
    hits.forEach(function (p) { ctr[0] += p[0] / hits.length; ctr[1] += p[1] / hits.length; ctr[2] += p[2] / hits.length; });
    hits.sort(function (p, q) {
      var ap = Math.atan2((p[0] - ctr[0]) * v[0] + (p[1] - ctr[1]) * v[1] + (p[2] - ctr[2]) * v[2],
        (p[0] - ctr[0]) * u[0] + (p[1] - ctr[1]) * u[1] + (p[2] - ctr[2]) * u[2]);
      var aq = Math.atan2((q[0] - ctr[0]) * v[0] + (q[1] - ctr[1]) * v[1] + (q[2] - ctr[2]) * v[2],
        (q[0] - ctr[0]) * u[0] + (q[1] - ctr[1]) * u[1] + (q[2] - ctr[2]) * u[2]);
      return ap - aq;
    });
    var cross = [0, 0, 0], j;
    for (i = 0; i < hits.length; i++) {
      var p1 = hits[i], p2 = hits[(i + 1) % hits.length];
      cross[0] += p1[1] * p2[2] - p1[2] * p2[1];
      cross[1] += p1[2] * p2[0] - p1[0] * p2[2];
      cross[2] += p1[0] * p2[1] - p1[1] * p2[0];
    }
    return { pts: hits, area: 0.5 * Math.hypot(cross[0], cross[1], cross[2]), ctr: ctr };
  }
  function planePatch(ctr, u, v, color, size) {
    var s = size || 2.4;
    var q = [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(function (ab) {
      var a = ab[0] * s, b = ab[1] * s;
      return [ctr[0] + u[0] * a + v[0] * b, ctr[1] + u[1] * a + v[1] * b, ctr[2] + u[2] * a + v[2] * b];
    });
    return polyMesh(q, color, 0.14);
  }

  // 3×3 高度网格：r=0 为前排（+z，正对观察者），c=0 为左列（-x），与教材第一角投影一致
  function cloneGrid(g) { return g.map(function (r) { return r.slice(); }); }
  function gridStats(g) {
    var total = 0, top = 0, cMin = 3, cMax = -1, rMin = 3, rMax = -1;
    for (var r = 0; r < 3; r++) for (var c = 0; c < 3; c++) {
      var h = g[r][c] || 0;
      total += h;
      if (h > 0) {
        top++;
        if (c < cMin) cMin = c;
        if (c > cMax) cMax = c;
        if (r < rMin) rMin = r;
        if (r > rMax) rMax = r;
      }
    }
    if (cMax < 0) return { total: 0, top: 0, front: [], left: [], cols: 0, rows: 0 };
    var front = [], left = [];
    // 第一角投影：左视图从左到右 = 后→前；俯视图从上到下 = 后→前
    for (var c2 = cMin; c2 <= cMax; c2++) {
      var mf = 0;
      for (var r2 = rMin; r2 <= rMax; r2++) if ((g[r2][c2] || 0) > mf) mf = g[r2][c2];
      front.push(mf);
    }
    for (var r3 = rMax; r3 >= rMin; r3--) {
      var ml = 0;
      for (var c3 = cMin; c3 <= cMax; c3++) if ((g[r3][c3] || 0) > ml) ml = g[r3][c3];
      left.push(ml);
    }
    return { total: total, top: top, front: front, left: left,
      cols: cMax - cMin + 1, rows: rMax - rMin + 1, cMin: cMin, rMin: rMin };
  }
  function buildBlocks(g, showHidden) {
    var c = pal(), grp = new THREE.Group();
    var darkMode = dark();
    var base = 0x93c5fd;
    var line = darkMode ? 0x38bdf8 : 0x1d4ed8;
    var hid = darkMode ? 0xfb7185 : 0xf43f5e;
    var hidLine = darkMode ? 0xfda4af : 0xbe123c;
    // 地面 3×3 定位网格
    var gpts = [], i;
    for (i = 0; i <= 3; i++) {
      var t = i - 1.5;
      gpts.push(-1.5, 0.002, t, 1.5, 0.002, t);
      gpts.push(t, 0.002, -1.5, t, 0.002, 1.5);
    }
    var gg = new THREE.BufferGeometry();
    gg.setAttribute('position', new THREE.Float32BufferAttribute(gpts, 3));
    grp.add(new THREE.LineSegments(gg, new THREE.LineBasicMaterial({
      color: darkMode ? 0x64748b : 0x94a3b8, transparent: true, opacity: 0.5
    })));
    for (var r = 0; r < 3; r++) for (var col = 0; col < 3; col++) {
      var h = g[r][col] || 0;
      for (var k = 0; k < h; k++) {
        var occluded = false;
        for (var rr = 0; rr < r; rr++) if ((g[rr][col] || 0) > k) { occluded = true; break; }
        var useHid = showHidden && occluded;
        var box = new THREE.BoxGeometry(0.96, 0.96, 0.96);
        var mesh = new THREE.Mesh(box, new THREE.MeshStandardMaterial({
          color: useHid ? hid : base, transparent: true, opacity: useHid ? 0.95 : 0.9,
          roughness: 0.62, side: THREE.DoubleSide
        }));
        mesh.position.set(col - 1, k + 0.5, 1 - r);
        grp.add(mesh);
        var edge = new THREE.LineSegments(new THREE.EdgesGeometry(box),
          new THREE.LineBasicMaterial({ color: useHid ? hidLine : line }));
        edge.position.copy(mesh.position);
        grp.add(edge);
      }
    }
    return grp;
  }
  function projSvg(g, view) {
    var s = gridStats(g), cell = 22;
    var maxH = 0, s2 = s.front.concat(s.left);
    for (var z = 0; z < s2.length; z++) if (s2[z] > maxH) maxH = s2[z];
    var maxRow = Math.max(s.cols, s.rows, maxH, 1);
    if (maxRow > 3) cell = Math.floor(66 / maxRow);
    var panels = [
      { id: 'front', x: 6, label: '主视图（从前面看）', n: s.front.join('+') || '0',
        cols: s.cols, rows: maxH },
      { id: 'top', x: 114, label: '俯视图（从上面看）', n: String(s.top),
        cols: s.cols, rows: s.rows },
      { id: 'left', x: 222, label: '左视图（从左面看）', n: s.left.join('+') || '0',
        cols: s.rows, rows: maxH }
    ];
    var fill = { front: '#10B981', top: '#3B82F6', left: '#F59E0B' };
    var stroke = { front: '#047857', top: '#1D4ED8', left: '#B45309' };
    var out = '<svg viewBox="0 0 326 132" style="width:100%;height:auto;display:block" aria-label="三视图投影面板">';
    panels.forEach(function (pn) {
      var on = view === pn.id;
      out += '<rect x="' + (pn.x - 2) + '" y="2" width="100" height="126" rx="8" fill="var(--k12-soft)"' +
        ' stroke="' + (on ? 'var(--k12-accent)' : 'var(--k12-line)') + '" stroke-width="' + (on ? 2 : 1) + '"/>';
      out += '<text x="' + (pn.x + 48) + '" y="14" text-anchor="middle" font-size="10" font-weight="700" fill="var(--k12-ink)">' +
        pn.label + '</text>';
      var x0 = pn.x + (100 - pn.cols * cell) / 2;
      var y0 = 28 + (66 - pn.rows * cell) / 2;
      for (var a = 0; a < pn.cols; a++) for (var b = 0; b < pn.rows; b++) {
        var show = false;
        if (pn.id === 'front') show = b < s.front[a];
        else if (pn.id === 'top') show = (g[s.rMin + (pn.rows - 1 - b)][s.cMin + a] || 0) > 0;
        else show = b < s.left[a];
        var px = x0 + a * cell, py = y0 + (pn.rows - 1 - b) * cell;
        if (show) {
          out += '<rect x="' + px + '" y="' + py + '" width="' + (cell - 2) +
            '" height="' + (cell - 2) + '" rx="3" fill="' + fill[pn.id] +
            '" stroke="' + stroke[pn.id] + '" stroke-width="1"/>';
          if (pn.id === 'top') {
            var hv = g[s.rMin + (pn.rows - 1 - b)][s.cMin + a] || 0;
            if (hv > 1) out += '<text x="' + (px + (cell - 2) / 2) + '" y="' +
              (py + cell * 0.72) + '" text-anchor="middle" font-size="' +
              Math.max(9, cell * 0.5) + '" font-weight="800" fill="#fff">' + hv + '</text>';
          }
        }
        else out += '<rect x="' + px + '" y="' + py + '" width="' + (cell - 2) +
          '" height="' + (cell - 2) + '" rx="3" fill="none" stroke="var(--k12-line)" stroke-dasharray="2 2"/>';
      }
      out += '<text x="' + (pn.x + 48) + '" y="121" text-anchor="middle" font-size="10" fill="var(--k12-sub)">' +
        (pn.id === 'top' ? '占 ' : '共 ') + pn.n + ' 格</text>';
    });
    out += '<text x="' + (222 + 48) + '" y="26" text-anchor="middle" font-size="9" fill="var(--k12-mut)">← 后　前 →</text>';
    out += '<text x="' + (114 + 48) + '" y="26" text-anchor="middle" font-size="9" fill="var(--k12-mut)">上为后 · 下为前</text>';
    return out + '</svg>';
  }

  // 正方体 11 种展开图的 5 类代表 + 2 类非法折法，与初中 cubenet 实验台口径一致
  var NETS = [
    { name: '1-4-1 型 ①', cells: [[0,1],[1,0],[1,1],[1,2],[1,3],[2,1]], opp: [[0,5],[1,3],[2,4]], valid: true },
    { name: '1-4-1 型 ②', cells: [[0,0],[1,0],[1,1],[1,2],[1,3],[2,2]], opp: [[0,5],[1,3],[2,4]], valid: true },
    { name: '2-3-1 型',   cells: [[0,0],[0,1],[1,1],[1,2],[1,3],[2,2]], opp: [[0,3],[1,5],[2,4]], valid: true },
    { name: '2-2-2 阶梯', cells: [[0,0],[0,1],[1,1],[1,2],[2,2],[2,3]], opp: [[0,3],[1,4],[2,5]], valid: true },
    { name: '3-3 型',     cells: [[0,0],[0,1],[0,2],[1,2],[1,3],[1,4]], opp: [[0,2],[1,4],[3,5]], valid: true },
    { name: '✗ 田字型',   cells: [[0,0],[0,1],[1,0],[1,1],[2,1],[3,1]], opp: [], valid: false },
    { name: '✗ 凹字型',   cells: [[0,0],[0,2],[1,0],[1,1],[1,2],[2,0]], opp: [], valid: false }
  ];
  var FACE_LABELS = ['A', 'B', 'C', 'D', 'E', 'F'];
  function rotV(v, k, a) {
    var ca = Math.cos(a), sa = Math.sin(a);
    var cx = k[1] * v[2] - k[2] * v[1], cy = k[2] * v[0] - k[0] * v[2], cz = k[0] * v[1] - k[1] * v[0];
    var dot = k[0] * v[0] + k[1] * v[1] + k[2] * v[2];
    return [v[0] * ca + cx * sa + k[0] * dot * (1 - ca),
      v[1] * ca + cy * sa + k[1] * dot * (1 - ca),
      v[2] * ca + cz * sa + k[2] * dot * (1 - ca)];
  }
  // 计算所有面在折叠角 θ 下的中心（相对根面中心），用于居中与非法折法重叠检测
  function netCenters(cells, theta) {
    var pos = {}, i;
    cells.forEach(function (c, i) { pos[c[0] + ',' + c[1]] = i; });
    var dirs = [[1,0],[-1,0],[0,1],[0,-1]];
    var centers = [null, null, null, null, null, null];
    var seen = {};
    function dfs(i, O, u, w) {
      seen[i] = true; centers[i] = O;
      dirs.forEach(function (d) {
        var j = pos[(cells[i][0] + d[0]) + ',' + (cells[i][1] + d[1])];
        if (j == null || seen[j]) return;
        // 偏移要在父面局部基 u/w 下表示，不能写死世界坐标轴
        var off = [(d[1] * u[0] + d[0] * w[0]) * 0.5,
          (d[1] * u[1] + d[0] * w[1]) * 0.5,
          (d[1] * u[2] + d[0] * w[2]) * 0.5];
        var H = [O[0] + off[0], O[1] + off[1], O[2] + off[2]];
        var axis = d[1] ? w : u;
        var ang = d[1] === 1 ? theta : d[1] === -1 ? -theta : d[0] === 1 ? -theta : theta;
        var r = rotV(off, axis, ang);
        dfs(j, [H[0] + r[0], H[1] + r[1], H[2] + r[2]],
          rotV(u, axis, ang), rotV(w, axis, ang));
      });
    }
    dfs(0, [0, 0, 0], [1, 0, 0], [0, 0, 1]);
    return centers;
  }
  function netCollisions(cells) {
    var c = netCenters(cells, Math.PI / 2), bad = [], i, j;
    for (i = 0; i < 6; i++) for (j = i + 1; j < 6; j++) {
      var dx = c[i][0] - c[j][0], dy = c[i][1] - c[j][1], dz = c[i][2] - c[j][2];
      if (Math.sqrt(dx * dx + dy * dy + dz * dz) < 0.35) bad.push(i, j);
    }
    return { bad: bad, centers: c };
  }
  function colorNetFaces(obj, net, sel, coll, t) {
    var opp = -1;
    (net.opp || []).forEach(function (pr) {
      if (pr[0] === sel) opp = pr[1];
      if (pr[1] === sel) opp = pr[0];
    });
    var dk = dark();
    (obj.userData.faces || []).forEach(function (f) {
      var hit = t > 0.65 && coll.indexOf(f.i) >= 0;
      var hex = hit ? (dk ? 0xfb7185 : 0xe11d48)
        : f.i === sel ? 0x2563eb
          : f.i === opp ? 0xea580c
            : (dk ? 0x8a5a3c : 0xe8c3a4);
      f.mesh.material.color.setHex(hex);
      var badNet = coll.length > 0 && t > 0.65;
      f.mesh.material.opacity = badNet ? (hit ? 0.95 : 0.28) : 0.94;
      f.edge.material.color.setHex(hit ? (dk ? 0xfda4af : 0xbe123c)
        : (dk ? 0x94a3b8 : 0x64748b));
    });
  }
  function buildNetFold(p) {
    var idx = active ? (active.presetIdx || 0) : 0;
    var net = NETS[idx];
    var cells = net.cells, dk = dark();
    var pos = {}, i;
    cells.forEach(function (c, i) { pos[c[0] + ',' + c[1]] = i; });
    var dirs = [[1,0],[-1,0],[0,1],[0,-1]];
    var root = new THREE.Group(), folds = [], faces = [], seen = {};
    var col = netCollisions(cells);
    var c0 = cells[0][0], r0 = cells[0][1];
    var sc = cells.reduce(function (a, c) { return a + c[1]; }, 0) / 6;
    var sr = cells.reduce(function (a, c) { return a + c[0]; }, 0) / 6;
    var cubeC = col.centers.reduce(function (a, c) {
      return [a[0] + c[0] / 6, a[1] + c[1] / 6, a[2] + c[2] / 6];
    }, [0, 0, 0]);

    function attach(i, parentGroup, spec) {
      seen[i] = true;
      var g = new THREE.Group();
      var box = new THREE.BoxGeometry(0.98, 0.03, 0.98);
      var mesh = new THREE.Mesh(box, new THREE.MeshStandardMaterial({
        color: dk ? 0x8a5a3c : 0xe8c3a4, transparent: true, opacity: 0.94,
        roughness: 0.65, side: THREE.DoubleSide
      }));
      var edge = new THREE.LineSegments(new THREE.EdgesGeometry(box),
        new THREE.LineBasicMaterial({ color: dk ? 0x94a3b8 : 0x64748b }));
      g.add(mesh); g.add(edge);
      faces.push({ i: i, mesh: mesh, edge: edge });
      if (!spec) { root.add(g); }
      else {
        var hinge = new THREE.Group();
        hinge.position.set(spec.hx, 0, spec.hz);
        parentGroup.add(hinge);
        g.position.set(spec.ox, 0, spec.oz);
        hinge.add(g);
        folds.push({ hinge: hinge, axis: spec.axis, sign: spec.sign });
      }
      dirs.forEach(function (d) {
        var j = pos[(cells[i][0] + d[0]) + ',' + (cells[i][1] + d[1])];
        if (j == null || seen[j]) return;
        var sp = d[1] === 1 ? { hx: 0.5, hz: 0, ox: 0.5, oz: 0, axis: 'z', sign: 1 }
          : d[1] === -1 ? { hx: -0.5, hz: 0, ox: -0.5, oz: 0, axis: 'z', sign: -1 }
            : d[0] === 1 ? { hx: 0, hz: 0.5, ox: 0, oz: 0.5, axis: 'x', sign: -1 }
              : { hx: 0, hz: -0.5, ox: 0, oz: -0.5, axis: 'x', sign: 1 };
        attach(j, g, sp);
      });
    }
    attach(0, root, null);
    var t = Math.max(0, Math.min(1, (p.fold || 0) / 100));
    root.userData.faces = faces;
    root.userData.coll = col.bad;
    root.userData.net = net;
    root.userData.setFold = function (t2) {
      var th = t2 * Math.PI / 2;
      folds.forEach(function (f) { f.hinge.rotation[f.axis] = f.sign * th; });
      var ax = -(sc - c0), az = -(sr - r0);
      root.position.set(
        ax + (-cubeC[0] - ax) * t2,
        -cubeC[1] * t2,
        az + (-cubeC[2] - az) * t2
      );
      colorNetFaces(root, net, active ? active.selFace : 0, col.bad, t2);
      if (active && active.renderer) active.renderer.render(active.scene, active.camera);
    };
    root.userData.setFold(t);
    return root;
  }

  var DEFS = {
    cuboid: {
      name: '长方体',
      params: [
        { k: 'a', label: '长 a', min: 1, max: 6, step: 1, val: 4 },
        { k: 'b', label: '宽 b', min: 1, max: 6, step: 1, val: 3 },
        { k: 'h', label: '高 h', min: 1, max: 6, step: 1, val: 2 }
      ],
      read: function (p) {
        var a = p.a, b = p.b, h = p.h;
        return '表面积 S = 2(' + a + '×' + b + ' + ' + b + '×' + h + ' + ' + a + '×' + h + ') = <b>' +
          (2 * (a * b + b * h + a * h)) + '</b>　｜　体积 V = ' + a + '×' + b + '×' + h + ' = <b>' +
          (a * b * h) + '</b>';
      },
      build: function (p) {
        var g = new THREE.Group();
        var box = new THREE.BoxGeometry(p.a, p.h, p.b);
        var fill = new THREE.Mesh(box, new THREE.MeshStandardMaterial({
          color: dark() ? 0x8a5a3c : 0xe8c3a4, transparent: true, opacity: 0.9,
          roughness: 0.65, metalness: 0.02, side: THREE.DoubleSide
        }));
        g.add(fill);
        g.add(new THREE.LineSegments(new THREE.EdgesGeometry(box),
          new THREE.LineBasicMaterial({ color: dark() ? 0xea7a4a : 0xc2410c })));
        // 整数尺寸时显示单位小正方体分格，呼应「体积单位」与「棱长分组」
        if (p.a <= 6 && p.b <= 6 && p.h <= 6) {
          var pts = [], x, y, z;
          for (x = 1; x < p.a; x++) {
            pts.push(x - p.a / 2, -p.h / 2, -p.b / 2, x - p.a / 2, p.h / 2, -p.b / 2);
            pts.push(x - p.a / 2, p.h / 2, -p.b / 2, x - p.a / 2, p.h / 2, p.b / 2);
          }
          for (z = 1; z < p.b; z++) {
            pts.push(-p.a / 2, -p.h / 2, z - p.b / 2, p.a / 2, -p.h / 2, z - p.b / 2);
            pts.push(-p.a / 2, p.h / 2, z - p.b / 2, p.a / 2, p.h / 2, z - p.b / 2);
          }
          for (y = 1; y < p.h; y++) {
            pts.push(-p.a / 2, y - p.h / 2, -p.b / 2, p.a / 2, y - p.h / 2, -p.b / 2);
            pts.push(-p.a / 2, y - p.h / 2, p.b / 2, p.a / 2, y - p.h / 2, p.b / 2);
          }
          var ug = new THREE.BufferGeometry();
          ug.setAttribute('position', new THREE.Float32BufferAttribute(pts, 3));
          g.add(new THREE.LineSegments(ug, new THREE.LineBasicMaterial({
            color: dark() ? 0x2dd4bf : 0x0f766e, transparent: true, opacity: 0.55
          })));
        }
        return g;
      }
    },
    cylinder: {
      name: '圆柱',
      params: [
        { k: 'r', label: '底面半径 r', min: 1, max: 4, step: 0.5, val: 2 },
        { k: 'h', label: '高 h', min: 1, max: 6, step: 0.5, val: 4 }
      ],
      read: function (p) {
        var r = p.r, h = p.h;
        return '侧面积 S<sub>侧</sub> = 2πrh = <b>' + (2 * r * h) + 'π</b>　｜　' +
          '表面积 S = 2πr² + 2πrh = <b>' + (2 * r * r + 2 * r * h) + 'π</b>　｜　' +
          '体积 V = πr²h = <b>' + (r * r * h) + 'π</b>';
      },
      build: function (p) {
        var g = new THREE.Group();
        var cyl = new THREE.CylinderGeometry(p.r, p.r, p.h, 40);
        g.add(new THREE.Mesh(cyl, new THREE.MeshStandardMaterial({
          color: dark() ? 0x2a6e66 : 0x9fd4cd, transparent: true, opacity: 0.88,
          roughness: 0.6, metalness: 0.02, side: THREE.DoubleSide
        })));
        g.add(new THREE.LineSegments(new THREE.EdgesGeometry(cyl, 25),
          new THREE.LineBasicMaterial({ color: dark() ? 0x2dd4bf : 0x0f766e })));
        // 轴线：高 h
        var ag = new THREE.BufferGeometry();
        ag.setAttribute('position', new THREE.Float32BufferAttribute(
          [0, -p.h / 2, 0, 0, p.h / 2, 0], 3));
        g.add(new THREE.LineSegments(ag, new THREE.LineBasicMaterial({
          color: dark() ? 0xea7a4a : 0xc2410c, transparent: true, opacity: 0.75
        })));
        return g;
      }
    },
    blockviews: {
      name: '组合体观察',
      ortho: true,
      params: [],
      viewLabels: ['从前面看', '从左面看', '从上面看', '自由观察', '复位'],
      presets: [
        { name: '图 1 · 藏着 1 块', g: [[1, 1, 1], [0, 1, 0], [0, 0, 0]] },
        { name: '后排叠高', g: [[1, 1, 1], [0, 2, 0], [0, 0, 0]] },
        { name: '阶梯 L 型', g: [[2, 1, 0], [1, 1, 0], [1, 0, 0]] }
      ],
      read: function (p, g) {
        var s = gridStats(g), hidden = 0;
        for (var r = 1; r < 3; r++) for (var c = 0; c < 3; c++)
          for (var k = 0; k < (g[r][c] || 0); k++)
            if ((g[0][c] || 0) > k || (g[r - 1][c] || 0) > k) hidden++;
        var sum = function (a) { return a.reduce(function (x, y) { return x + y; }, 0); };
        return '共 <b>' + s.total + '</b> 块小正方体：从前面看 <b>' +
          sum(s.front) + '</b> 格、从上面看 <b>' + s.top +
          '</b> 格、从左面看 <b>' + sum(s.left) +
          '</b> 格。玫红块是从前面被挡住的 <b>' + hidden +
          '</b> 块——转个角度才能看见它，所以「看到的方格数 ≠ 方块数」。';
      },
      build: function (p, g) { return buildBlocks(g, active ? active.showHidden !== false : true); }
    },
    orthoviews: {
      name: '三视图正交投影',
      ortho: true,
      params: [],
      viewLabels: ['主视图', '左视图', '俯视图', '自由观察', '复位'],
      presets: [
        { name: '图 1 · 2×2 阶梯', g: [[1, 1, 0], [2, 1, 0], [0, 0, 0]] },
        { name: '阶梯 L 型', g: [[2, 1, 0], [1, 1, 0], [1, 0, 0]] },
        { name: '金字塔台', g: [[1, 1, 1], [1, 3, 1], [1, 1, 1]] },
        { name: '双塔桥型', g: [[3, 1, 2], [0, 1, 0], [2, 0, 1]] }
      ],
      read: function (p, g) {
        var s = gridStats(g);
        return '共 <b>' + s.total + '</b> 块：主视图各列 [' + s.front.join(',') +
          ']、左视图各行（后→前）[' + s.left.join(',') + ']、俯视图占 <b>' + s.top +
          '</b> 格。点「主视图 / 左视图 / 俯视图」会切到<b>正交投影</b>，面平行投影面时保形不变；' +
          '三律回检：<b>主俯长对正、主左高平齐、俯左宽相等</b>。';
      },
      build: function (p, g) { return buildBlocks(g, active ? active.showHidden !== false : true); }
    },
    netfold: {
      name: '展开图折合',
      ortho: false,
      faceSelect: true,
      params: [
        { k: 'fold', label: '折叠进度（0% 摊平 → 100% 成正方体）', min: 0, max: 100, step: 1, val: 0 }
      ],
      presets: NETS.map(function (n) { return { name: n.name }; }),
      read: function (p) {
        var net = NETS[active ? (active.presetIdx || 0) : 0];
        var sel = active ? active.selFace : 0;
        var coll = netCollisions(net.cells).bad;
        var deg = Math.round((p.fold || 0) * 0.9);
        if (!net.valid) {
          var names = [];
          coll.forEach(function (i) { if (names.indexOf(FACE_LABELS[i]) < 0) names.push(FACE_LABELS[i]); });
          return '<b>⚠️ ' + esc(net.name) + '</b> 含「田」或「凹」结构：折叠 <b>' + (p.fold || 0) +
            '%</b>（每处 ' + deg + '°）时，面 <b>' + names.join('、') +
            '</b> 会重叠（红框标出），不能折成正方体。';
        }
        var opp = -1;
        net.opp.forEach(function (pr) { if (pr[0] === sel) opp = pr[1]; if (pr[1] === sel) opp = pr[0]; });
        return '<b>' + esc(net.name) + '</b>：折叠 <b>' + (p.fold || 0) + '%</b>（每处折角 ' + deg +
          '°）。选中面 <b>' + FACE_LABELS[sel] + '</b>，它的相对面是 <b>' + FACE_LABELS[opp] +
          '</b>；6 个面两两相对，折到 100% 正好围成正方体。口诀：同行隔一、跨行找 Z 字两端，田字凹字不能折。';
      },
      build: function (p) { return buildNetFold(p); }
    },
    skew: {
      name: '异面直线',
      spatial: true,
      params: [],
      read: function () {
        return '<b>异面直线 AD₁ 与 B₁C</b>：方向 (0,1,1) 与 (0,-1,1) 点积为 0，所成角 <b>90°</b>。' +
          '绿线 MN 是公垂线（M、N 分别为 AD₁、B₁C 中点，长 2）——转动视角才能看出两线不在同一平面。';
      },
      build: function () {
        var c = pal(), g = cubeFrame(c, active && active.display === 'solid');
        g.add(rod(CUBE.A, CUBE.D1, c.rose, 0.045));
        g.add(rod(CUBE.B1, CUBE.C, c.blue, 0.045));
        var M = [-1, 0, 0], N = [1, 0, 0];
        g.add(rod(M, N, c.teal, 0.038));
        [M, N].forEach(function (p) {
          var dot = new THREE.Mesh(new THREE.BoxGeometry(0.14, 0.14, 0.14),
            new THREE.MeshStandardMaterial({ color: c.teal, roughness: 0.5 }));
          dot.position.set(p[0], p[1], p[2]);
          g.add(dot);
        });
        return g;
      }
    },
    perp: {
      name: '线面垂直',
      spatial: true,
      params: [],
      read: function () {
        return '<b>线面垂直判定</b>：红线 AA₁ 垂直于底面内两条相交绿线 AB、AD，' +
          '故 <b>AA₁ ⊥ 底面 ABCD</b>，从而垂直于底面内任意直线；垂足为 A。';
      },
      build: function () {
        var c = pal(), g = cubeFrame(c, active && active.display === 'solid');
        g.add(quad([CUBE.A, CUBE.B, CUBE.C, CUBE.D], c.blue, 0.22));
        g.add(rod(CUBE.A, CUBE.A1, c.rose, 0.05));
        g.add(rod(CUBE.A, CUBE.B, c.teal, 0.03));
        g.add(rod(CUBE.A, CUBE.D, c.teal, 0.03));
        return g;
      }
    },
    dihed: {
      name: '二面角',
      spatial: true,
      params: [],
      read: function () {
        return '<b>二面角的平面角</b>：在棱 AB 上取 A，于两半平面内分别作 AD⊥AB、AD₁⊥AB，' +
          '橙色两线的夹角 <b>∠D₁AD = 45°</b> 即该二面角的大小。';
      },
      build: function () {
        var c = pal(), g = cubeFrame(c, active && active.display === 'solid');
        g.add(quad([CUBE.A, CUBE.B, CUBE.C, CUBE.D], c.blue, 0.15));
        g.add(quad([CUBE.A, CUBE.B, CUBE.C1, CUBE.D1], c.rose, 0.22));
        g.add(rod(CUBE.A, CUBE.B, c.amber, 0.045));
        g.add(rod(CUBE.A, CUBE.D, c.amber, 0.035));
        g.add(rod(CUBE.A, CUBE.D1, c.amber, 0.035));
        return g;
      }
    },
    circumsphere: {
      name: '外接球与内切球',
      spatial: true,
      params: [],
      presets: [
        { name: '正方体外接球' },
        { name: '正方体内切球' },
        { name: '正四面体外接球' }
      ],
      read: function () {
        var idx = active ? (active.presetIdx || 0) : 0;
        if (idx === 1) {
          return '<b>正方体内切球</b>：球心 O 仍是体对角线中点（到六个面等距），切点是各面中心，' +
            '半径 r = <b>a/2 = 1</b>（这里 a = 2）。球心到面的距离 = 半径，就是「切」的判定。';
        }
        if (idx === 2) {
          return '<b>正四面体外接球（补形法）</b>：把正四面体补成棱长 2 的正方体，' +
            '四个顶点交错落在正方体顶点上，球心 O 仍是体对角线中点，R = <b>√3</b>；' +
            '棱长 2√2 时 R = √6/4 · a，内切球半径 r = √3/3。球心到四个顶点等距。';
        }
        return '<b>正方体外接球</b>：球心 O = <b>体对角线中点</b>（到 8 个顶点等距），' +
          'R = 半条体对角线 = <b>√3/2 · a = √3</b>（这里 a = 2）。' +
          '找外接球球心的关键：先找对称中心，再用轴截面直角三角形求半径。';
      },
      build: function () {
        var c = pal(), g = cubeFrame(c, true), idx = active ? (active.presetIdx || 0) : 0;
        var wire = active && active.display === 'wire';
        var R = idx === 1 ? 1 : Math.sqrt(3);
        g.add(shell(R, idx === 1 ? c.teal : c.blue, wire ? 0.12 : 0.26));
        // 三个大圆勾出球的轮廓，线框模式下更清楚
        var pts = [], N = 48, k;
        if (wire) {
          for (k = 0; k < N; k++) {
            var a0 = k * Math.PI * 2 / N, a1 = (k + 1) * Math.PI * 2 / N;
            pts.push(R * Math.cos(a0), R * Math.sin(a0), 0, R * Math.cos(a1), R * Math.sin(a1), 0);
            pts.push(R * Math.cos(a0), 0, R * Math.sin(a0), R * Math.cos(a1), 0, R * Math.sin(a1));
            pts.push(0, R * Math.cos(a0), R * Math.sin(a0), 0, R * Math.cos(a1), R * Math.sin(a1));
          }
          var eg = new THREE.BufferGeometry();
          eg.setAttribute('position', new THREE.Float32BufferAttribute(pts, 3));
          g.add(new THREE.LineSegments(eg, new THREE.LineBasicMaterial({
            color: idx === 1 ? c.teal : c.blue, transparent: true, opacity: 0.75
          })));
        }
        g.add(dot([0, 0, 0], c.rose, 0.11));
        if (idx === 1) {
          // 内切球：从球心到六个面中心画半径
          [[1,0,0],[-1,0,0],[0,1,0],[0,-1,0],[0,0,1],[0,0,-1]].forEach(function (d) {
            g.add(rod([0, 0, 0], d, c.rose, 0.025));
            g.add(dot(d, c.amber, 0.07));
          });
        } else if (idx === 2) {
          // 正四面体：正方体的四个交错顶点 A、B₁、C、D₁
          var ts = [CUBE.A, CUBE.B1, CUBE.C, CUBE.D1];
          var te = [[0,1],[0,2],[0,3],[1,2],[1,3],[2,3]];
          te.forEach(function (e) { g.add(rod(ts[e[0]], ts[e[1]], c.amber, 0.04)); });
          ts.forEach(function (p) {
            g.add(rod([0, 0, 0], p, c.rose, 0.025));
            g.add(dot(p, c.rose, 0.09));
          });
        } else {
          g.add(rod(CUBE.A, CUBE.C1, c.rose, 0.03));
          g.add(dot(CUBE.A, c.rose, 0.08));
          g.add(dot(CUBE.C1, c.rose, 0.08));
        }
        return g;
      }
    },
    section: {
      name: '截平面与截面',
      spatial: true,
      params: [
        { k: 'pos', label: '截平面位置 d', min: -1.6, max: 1.6, step: 0.1, val: 0.2 },
        { k: 'tilt', label: '截平面倾角 θ（0° 水平 → 90° 竖直）', min: 0, max: 90, step: 5, val: 30 }
      ],
      presets: [
        { name: '正方体' },
        { name: '正四面体' }
      ],
      read: function (p) {
        var idx = active ? (active.presetIdx || 0) : 0;
        var pl = secPlane(p), geo = secGeom(idx);
        var s = sectionPoly(geo.verts, geo.edges, pl.n, pl.d, pl.u, pl.v);
        var names = ['', '', '', '三角形', '四边形', '五边形', '六边形'];
        var shape = names[s.pts.length] || (s.pts.length + ' 边形');
        return '用平面 n·x = d 去截' + (idx ? '正四面体' : '正方体') +
          '（d = <b>' + (p.pos || 0).toFixed(1) + '</b>，倾角 <b>' + (p.tilt || 0) +
          '°</b>）：截面是 <b>' + (s.pts.length ? shape : '空（平面未与立体相交）') +
          '</b>' + (s.area ? '，面积约 <b>' + s.area.toFixed(2) + '</b>' : '') +
          '。拖动位置与倾角，观察截面边数如何从 3 变到 6——截平面每多切过一条棱，截面就多一条边。';
      },
      build: function (p) {
        var c = pal(), idx = active ? (active.presetIdx || 0) : 0;
        var pl = secPlane(p), geo = secGeom(idx), g = new THREE.Group();
        if (idx === 0) {
          g.add(cubeFrame(c, active && active.display === 'solid'));
        } else {
          geo.faces.forEach(function (f) {
            g.add(polyMesh(f.map(function (i) { return geo.verts[i]; }), c.face, 0.16));
          });
          geo.edges.forEach(function (e) { g.add(rod(geo.verts[e[0]], geo.verts[e[1]], c.edge, 0.024)); });
        }
        var s = sectionPoly(geo.verts, geo.edges, pl.n, pl.d, pl.u, pl.v);
        var ctr = s.ctr || [0, 0, 0];
        g.add(planePatch(ctr, pl.u, pl.v, c.blue, 2.2));
        if (s.pts.length >= 3) {
          g.add(polyMesh(s.pts, c.rose, 0.6));
          g.add(pathLines(s.pts, c.amber, true));
          s.pts.forEach(function (pt) { g.add(dot(pt, c.amber, 0.07)); });
        }
        return g;
      }
    },
    sectorcone: {
      name: '扇形卷圆锥',
      distOf: function (p) { return p.l * 1.8 + 1; },
      params: [
        { k: 'roll', label: '卷合进度（0% 扇形 → 100% 圆锥）', min: 0, max: 100, step: 5, val: 0 },
        { k: 'r', label: '底面半径 r', min: 1, max: 3, step: 0.5, val: 2 },
        { k: 'l', label: '母线 l（扇形半径）', min: 3.5, max: 6, step: 0.5, val: 4 }
      ],
      read: function (p) {
        var r = Math.min(p.r, p.l - 0.5), l = p.l;
        var h = Math.sqrt(l * l - r * r), deg = 360 * r / l;
        var t = (p.roll || 0) / 100;
        return '展开扇形圆心角 θ = 360r/l = <b>' + deg.toFixed(0) + '°</b>，半径是母线 <b>l = ' + l +
          '</b>（不是底面半径 r），弧长 = 2πr = <b>' + (2 * r) + 'π</b> = 底面周长。' +
          '高 h = √(l²−r²) ≈ <b>' + h.toFixed(2) + '</b>，侧面积 πrl = <b>' + (r * l) + 'π</b>。' +
          (t >= 1 ? ' 卷到 100%：玫红弧边正好围成底面圆，两条橙色半径边缝合成一条母线。'
            : ' 拖动卷合进度，看玫红弧边怎样一点一点闭合成底面圆。');
      },
      build: function (p) {
        var r = Math.min(p.r, p.l - 0.5), l = p.l;
        return sectorConeMesh(l, r, (p.roll || 0) / 100);
      }
    },
    conevs: {
      name: '柱锥 1/3 体积',
      distOf: function (p) { return Math.max(p.r * 2, p.h) * 2.1 + 1; },
      params: [
        { k: 'r', label: '底面半径 r', min: 1, max: 3, step: 0.5, val: 2 },
        { k: 'h', label: '高 h', min: 2, max: 6, step: 1, val: 4 },
        { k: 'scoop', label: '舀了几勺圆锥（0 → 3 勺装满圆柱）', min: 0, max: 3, step: 0.5, val: 1 }
      ],
      read: function (p) {
        var r = p.r, h = p.h, s = p.scoop || 0, V = r * r * h;
        return '等底等高：V<sub>柱</sub> = πr²h = <b>' + V + 'π</b>，V<sub>锥</sub> = ⅓πr²h = <b>' +
          (V / 3).toFixed(2).replace(/\.00$/, '') + 'π</b>。现舀 <b>' + s +
          '</b> 勺（每勺 1 个圆锥）倒入圆柱：已装 <b>' + (s / 3).toFixed(2).replace(/\.00$/, '') +
          '</b> 个圆柱，液面高 <b>' + (h * s / 3).toFixed(2).replace(/\.00$/, '') +
          '</b>；<b>3 勺 = 1 个圆柱</b>（锥 : 柱 = 1 : 3）。';
      },
      build: function (p) {
        var c = pal(), r = p.r, h = p.h, s = p.scoop || 0, g = new THREE.Group();
        var cyl = new THREE.CylinderGeometry(r, r, h, 40);
        g.add(new THREE.Mesh(cyl, new THREE.MeshStandardMaterial({
          color: c.blue, transparent: true, opacity: 0.12,
          side: THREE.DoubleSide, depthWrite: false
        })));
        g.add(new THREE.LineSegments(new THREE.EdgesGeometry(cyl, 25),
          new THREE.LineBasicMaterial({ color: c.blue, transparent: true, opacity: 0.7 })));
        // 等底等高圆锥：顶点在圆柱上底中心，底面与圆柱下底重合
        var cone = new THREE.CylinderGeometry(0, r, h, 40);
        g.add(new THREE.Mesh(cone, new THREE.MeshStandardMaterial({
          color: c.amber, transparent: true, opacity: 0.24,
          side: THREE.DoubleSide, depthWrite: false
        })));
        g.add(new THREE.LineSegments(new THREE.EdgesGeometry(cone, 25),
          new THREE.LineBasicMaterial({ color: c.amber, transparent: true, opacity: 0.85 })));
        g.add(rod([0, h / 2, 0], [0, -h / 2, 0], c.rose, 0.025));
        // 舀入圆柱的液面：每勺体积 = ⅓πr²h，对应高 h/3
        if (s > 0) {
          var lh = Math.min(h, h * s / 3);
          var water = new THREE.Mesh(new THREE.CylinderGeometry(r * 0.985, r * 0.985, lh, 40),
            new THREE.MeshStandardMaterial({
              color: c.teal, transparent: true, opacity: 0.55,
              side: THREE.DoubleSide, depthWrite: false
            }));
          water.position.set(0, -h / 2 + lh / 2, 0);
          g.add(water);
          var arr = [];
          for (var i = 0; i < 32; i++) {
            var a0 = i * Math.PI * 2 / 32, a1 = (i + 1) * Math.PI * 2 / 32;
            arr.push(r * Math.cos(a0), -h / 2 + lh, r * Math.sin(a0),
              r * Math.cos(a1), -h / 2 + lh, r * Math.sin(a1));
          }
          var rg = new THREE.BufferGeometry();
          rg.setAttribute('position', new THREE.Float32BufferAttribute(arr, 3));
          g.add(new THREE.LineSegments(rg, new THREE.LineBasicMaterial({ color: c.teal })));
        }
        return g;
      }
    },
    vecbasis: {
      name: '空间直角坐标系',
      distOf: function () { return 8.5; },
      params: [
        { k: 'k', label: '向量倍数 k', min: 0.5, max: 2, step: 0.5, val: 1 }
      ],
      presets: [
        { name: '正交基底与坐标' },
        { name: '不共面三向量' },
        { name: '数量积与夹角' }
      ],
      read: function (p) {
        var idx = active ? (active.presetIdx || 0) : 0, k = p.k || 1;
        if (idx === 2) {
          var a = [2 * k, k, 0], b = [k, 0, 2 * k];
          var dotab = a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
          var na = Math.hypot(a[0], a[1], a[2]), nb = Math.hypot(b[0], b[1], b[2]);
          var deg = Math.acos(Math.max(-1, Math.min(1, dotab / (na * nb)))) * 180 / Math.PI;
          return 'a = (' + a.join(', ') + ')，b = (' + b.join(', ') + ')：' +
            'a·b = <b>' + dotab.toFixed(2) + '</b>，|a| = ' + na.toFixed(2) +
            '，|b| = ' + nb.toFixed(2) + '，夹角 ⟨a,b⟩ ≈ <b>' + deg.toFixed(1) +
            '°</b>。数量积为 0 即两向量垂直——这是判断线线垂直的代数入口。';
        }
        if (idx === 1) {
          var aa = [2 * k, 0, 0], bb = [0, 2 * k, 0], cc = [k, 0, 2 * k];
          var pp = [aa[0] + bb[0] + cc[0], aa[1] + bb[1] + cc[1], aa[2] + bb[2] + cc[2]];
          return 'a = (' + aa.join(',') + ')、b = (' + bb.join(',') + ')、c = (' + cc.join(',') +
            ') 三向量<b>不共面</b>，可作空间一组基底；p = a + b + c = (' + pp.join(',') +
            ')。三个不共面向量能唯一表示空间任一向量，系数就是沿三条「斜轴」走的步数。';
        }
        var q = [2 * k, k, 2 * k];
        return '右手系 O-xyz：x 轴（红）、y 轴（绿）、z 轴（蓝）两两垂直。' +
          '点 P = (' + q.join(', ') + ')，向量 OP = 终点坐标 − 起点坐标；' +
          '|OP| = √(x²+y²+z²) ≈ <b>' + Math.hypot(q[0], q[1], q[2]).toFixed(2) +
          '</b>。建系时务必选三条两两垂直的棱，写错一个分量后面全错。';
      },
      build: function (p) {
        var c = pal(), k = p.k || 1, idx = active ? (active.presetIdx || 0) : 0, g = new THREE.Group();
        var O = [0, 0, 0];
        // 教材坐标 (x,y,z) → 场景世界坐标 [x,z,y]，使 z 轴竖直向上、y 轴指向左下
        function W(v) { return [v[0], v[2], v[1]]; }
        function addV(a, b) { return [a[0] + b[0], a[1] + b[1], a[2] + b[2]]; }
        g.add(arrow(O, W([3.2, 0, 0]), c.rose, 0.03));
        g.add(arrow(O, W([0, 3.2, 0]), c.teal, 0.03));
        g.add(arrow(O, W([0, 0, 3.2]), c.blue, 0.03));
        g.add(dot(O, c.amber, 0.09));
        var gp = [], i;
        for (i = 1; i <= 3; i++) {
          gp.push(i, 0, 0, i, 0, 3);
          gp.push(0, 0, i, 3, 0, i);
        }
        var gg = new THREE.BufferGeometry();
        gg.setAttribute('position', new THREE.Float32BufferAttribute(gp, 3));
        g.add(new THREE.LineSegments(gg, new THREE.LineBasicMaterial({
          color: dark() ? 0x64748b : 0x94a3b8, transparent: true, opacity: 0.35
        })));
        if (idx === 2) {
          var a = W([2 * k, k, 0]), b = W([k, 0, 2 * k]);
          g.add(arrow(O, a, c.rose, 0.05));
          g.add(arrow(O, b, c.blue, 0.05));
          g.add(dot(a, c.rose, 0.08)); g.add(dot(b, c.blue, 0.08));
        } else if (idx === 1) {
          var v1 = [2 * k, 0, 0], v2 = [0, 2 * k, 0], v3 = [k, 0, 2 * k];
          var p1 = W(v1), p2 = W(addV(v1, v2)), p3 = W(addV(addV(v1, v2), v3));
          g.add(arrow(O, p1, c.rose, 0.045));
          g.add(arrow(p1, p2, c.teal, 0.045));
          g.add(arrow(p2, p3, c.blue, 0.045));
          g.add(arrow(O, p3, c.amber, 0.038));
          g.add(dot(p3, c.amber, 0.1));
        } else {
          var P = W([2 * k, k, 2 * k]);
          var q1 = W([2 * k, 0, 0]), q2 = W([2 * k, k, 0]);
          g.add(arrow(O, P, c.amber, 0.05));
          g.add(rod(O, q1, c.rose, 0.022));
          g.add(rod(q1, q2, c.teal, 0.022));
          g.add(rod(q2, P, c.blue, 0.022));
          g.add(dot(P, c.amber, 0.11));
        }
        return g;
      }
    },
    vecapp: {
      name: '法向量·线面角·距离',
      distOf: function () { return 6.6; },
      params: [
        { k: 'h', label: '正方体高 h', min: 1, max: 3, step: 0.5, val: 2 }
      ],
      presets: [
        { name: '线面角（用 sin）' },
        { name: '点到平面距离' },
        { name: '求平面法向量' }
      ],
      read: function (p) {
        var h = p.h || 2, idx = active ? (active.presetIdx || 0) : 0;
        var deg = Math.asin(h / Math.sqrt(h * h + 4)) * 180 / Math.PI;
        if (idx === 1) {
          return '以 A 为原点，AD、AB、AA₁ 为 x、y、z 轴（右手系）：D₁ = (2, 0, ' + h +
            ')，底面法向量 n = (0, 0, 1)，d = |AD₁·n| / |n| = <b>' + h +
            '</b> = 正方体高。D₁ 的投影是 D，垂线段 DD₁ 与法向量平行。';
        }
        if (idx === 2) {
          return '平面 ABD₁ 内 AB = (0, 2, 0)、AD₁ = (2, 0, ' + h +
            ')：设法向量 n = (x, y, z)，由 n·AB = 0、n·AD₁ = 0 解得 n ∝ <b>(' + h +
            ', 0, −2)</b>。绿箭头即法向量，垂直于面内任意直线——检验：n·AB = 0，n·AD₁ = <b>0</b>。';
        }
        return '以 A 为原点，AD、AB、AA₁ 为 x、y、z 轴（右手系）：AD₁ 的方向向量 u = (2, 0, ' +
          h + ')，底面法向量 n = (0, 0, 1)：sin θ = |u·n| / (|u||n|) = ' + h + ' / √(' +
          (h * h + 4) + ') ≈ <b>' + (h / Math.sqrt(h * h + 4)).toFixed(3) +
          '</b>，线面角 θ ≈ <b>' + deg.toFixed(1) +
          '°</b>。注意线面角用 <b>sin</b>（不是 cos），θ ∈ [0°, 90°]。';
      },
      build: function (p) {
        var c = pal(), h = p.h || 2, idx = active ? (active.presetIdx || 0) : 0, g = new THREE.Group();
        var A = [-1, -1, -1], B = [1, -1, -1], D = [-1, -1, 1];
        var A1 = [-1, -1 + h, -1], B1 = [1, -1 + h, -1], C1 = [1, -1 + h, 1], D1 = [-1, -1 + h, 1];
        var vs = [A, B, [1, -1, 1], D, A1, B1, C1, D1];
        var es = [[0,1],[1,2],[2,3],[3,0],[4,5],[5,6],[6,7],[7,4],[0,4],[1,5],[2,6],[3,7]];
        var pts = [];
        es.forEach(function (e) { pts.push(vs[e[0]][0], vs[e[0]][1], vs[e[0]][2], vs[e[1]][0], vs[e[1]][1], vs[e[1]][2]); });
        var eg = new THREE.BufferGeometry();
        eg.setAttribute('position', new THREE.Float32BufferAttribute(pts, 3));
        g.add(new THREE.LineSegments(eg, new THREE.LineBasicMaterial({ color: c.edge })));
        g.add(quad([A, B, vs[2], D], c.blue, 0.18));
        if (idx === 2) g.add(quad([A, B, D1], c.rose, 0.2));
        // 法向量（绿）：底面 n=(0,1,0)，或平面 ABD₁ 的 n∝(0,-2,h)
        var n = idx === 2 ? [0, -2, h] : [0, 1, 0];
        var nl = Math.hypot(n[0], n[1], n[2]);
        var nStart = idx === 2 ? A : [0, -1, 0];
        var nEnd = idx === 2
          ? [A[0] + n[0] / nl * 1.9, A[1] + n[1] / nl * 1.9, A[2] + n[2] / nl * 1.9]
          : [0, -1 + 1.9, 0];
        g.add(arrow(nStart, nEnd, c.teal, 0.045));
        // 方向向量 AD₁（玫红）与底面投影 AD（橙）
        g.add(arrow(A, D1, c.rose, 0.045));
        g.add(rod(A, D, c.amber, 0.03));
        if (idx === 1) g.add(rod(D, D1, c.teal, 0.042));
        g.add(dot(D1, c.rose, 0.09));
        if (idx === 0 || idx === 1) {
          var th = Math.atan2(h, 2), arc = [], N = 20, rr = 0.65;
          for (var i = 0; i <= N; i++) {
            var a = th * i / N;
            arc.push([A[0], A[1] + rr * Math.sin(a), A[2] + rr * Math.cos(a)]);
          }
          g.add(pathLines(arc, c.amber, false));
        }
        return g;
      }
    },
    conicslice: {
      name: '平面截双圆锥',
      distOf: function () { return 10.5; },
      params: [
        { k: 'gamma', label: '截平面与圆锥轴的夹角 γ（α=35°）', min: 10, max: 90, step: 5, val: 55 }
      ],
      read: function (p) {
        var g = p.gamma || 55, a = 35;
        var kind = g === 90 ? '圆' : g > a ? '椭圆' : g === a ? '抛物线' : '双曲线';
        var extra = g === 90 ? '（e = 0，椭圆的特例）'
          : g > a ? '（0 < e < 1；γ 越接近 α 越扁，e 越大）'
            : g === a ? '（e = 1；恰好平行于一条母线）'
              : '（e > 1；γ 越小开口越大）';
        return '圆锥半顶角 α = <b>35°</b>，截平面与轴夹角 γ = <b>' + g +
          '°</b>：当 γ > α 得椭圆、γ = α 得抛物线、γ < α 得双曲线，' +
          '所以这次截面是 <b>' + kind + '</b>' + extra +
          '。三种圆锥曲线不是三套无关的定义，而是同一圆锥被不同角度平面切出的截线。';
      },
      build: function (p) {
        var c = pal(), g = new THREE.Group(), alpha = 35 * Math.PI / 180;
        var ta = Math.tan(alpha), H = 2.8, R = H * ta;
        var col = dark() ? 0x64748b : 0x94a3b8;
        // 双圆锥：上下共顶点
        [1, -1].forEach(function (sgn) {
          var cg = new THREE.CylinderGeometry(0, R, H, 40);
          var m = new THREE.Mesh(cg, new THREE.MeshStandardMaterial({
            color: dark() ? 0x475569 : 0xcbd5e1, transparent: true, opacity: 0.22,
            side: THREE.DoubleSide, depthWrite: false
          }));
          m.position.set(0, sgn * H / 2, 0);
          g.add(m);
          g.add(new THREE.LineSegments(new THREE.EdgesGeometry(cg, 25),
            new THREE.LineBasicMaterial({ color: col, transparent: true, opacity: 0.5 })));
        });
        var gamma = (p.gamma || 55) * Math.PI / 180, y0 = -1.7;
        var k = 1 / Math.tan(gamma), A = 1 - k * k * ta * ta;
        var B = -2 * y0 * k * ta * ta, C = y0 * y0 * ta * ta;
        var curveColor = Math.abs(A) < 0.02 ? c.amber : A > 0 ? c.teal : c.rose;
        var segs = conicPoints(A, B, C, k, y0);
        // 截平面片：以曲线中心为中心
        var ctr = [0, y0, 0];
        if (segs.length && segs[0].length) {
          var sm = segs[0][Math.floor(segs[0].length / 2)];
          ctr = [sm[0], sm[1], sm[2]];
        }
        var u = [1 / Math.hypot(1, k), k / Math.hypot(1, k), 0], v = [0, 0, 1];
        g.add(planePatch(ctr, u, v, c.blue, 3.4));
        segs.forEach(function (seg) {
          if (seg.length < 2) return;
          g.add(pathLines(seg, curveColor, false));
          for (var i = 0; i < seg.length - 1; i += 3) g.add(rod(seg[i], seg[i + 1], curveColor, 0.032));
        });
        return g;
      }
    }
  };
  // 解 A·X² + B·X + Z² = C，Y = y0 + k·X；返回若干段三维截线
  function conicPoints(A, B, C, k, y0) {
    var segs = [], lim = 3.2, i, t;
    function pushPts(arr) {
      var seg = [];
      arr.forEach(function (xz) {
        var X = xz[0], Z = xz[1], Y = y0 + k * X;
        if (Math.abs(X) > lim || Math.abs(Y) > lim || Math.abs(Z) > lim) {
          if (seg.length > 1) segs.push(seg);
          seg = [];
        } else seg.push([X, Y, Z]);
      });
      if (seg.length > 1) segs.push(seg);
    }
    if (Math.abs(A) < 0.02) {
      if (Math.abs(B) < 1e-6) return segs;
      var par = [];
      for (i = -160; i <= 160; i++) {
        var z = i * lim / 160;
        par.push([(C - z * z) / B, z]);
      }
      pushPts(par);
    } else if (A > 0) {
      var xc = -B / (2 * A), r2 = C + B * B / (4 * A);
      if (r2 <= 0) return segs;
      var ax = Math.sqrt(r2 / A), az = Math.sqrt(r2), ell = [];
      for (i = 0; i <= 160; i++) {
        t = i * Math.PI * 2 / 160;
        ell.push([xc + ax * Math.cos(t), az * Math.sin(t)]);
      }
      pushPts(ell);
    } else {
      var D = -A, xh = B / (2 * D), S = B * B / (4 * D) - C;
      if (S > 0) {
        [-1, 1].forEach(function (sgn) {
          var br = [];
          for (i = -160; i <= 160; i++) {
            var z2 = i * lim / 160;
            br.push([xh + sgn * Math.sqrt((S + z2 * z2) / D), z2]);
          }
          pushPts(br);
        });
      } else if (S < 0) {
        [-1, 1].forEach(function (sgn) {
          var br2 = [];
          for (i = 0; i <= 160; i++) {
            var x2 = xh + Math.sqrt(-S / D) + i * lim / 160;
            br2.push([x2, sgn * Math.sqrt(D * (x2 - xh) * (x2 - xh) + S)]);
          }
          pushPts(br2);
        });
      }
    }
    return segs;
  }
  // 截平面法向带固定方位角 35°，使正方体截面能出现 3～6 边形
  function secPlane(p) {
    var th = (p.tilt || 0) * Math.PI / 180, ph = 35 * Math.PI / 180;
    return {
      n: [Math.sin(th) * Math.cos(ph), Math.cos(th), Math.sin(th) * Math.sin(ph)],
      u: [-Math.sin(ph), 0, Math.cos(ph)],
      v: [Math.cos(th) * Math.cos(ph), -Math.sin(th), Math.cos(th) * Math.sin(ph)],
      d: p.pos || 0
    };
  }
  function secGeom(idx) {
    if (idx === 1) {
      // 正方体四个交错顶点构成棱长 2√2 的正四面体
      var ts = [CUBE.A, CUBE.B1, CUBE.C, CUBE.D1];
      return { verts: ts, edges: [[0,1],[0,2],[0,3],[1,2],[1,3],[2,3]],
        faces: [[0,1,2],[0,1,3],[0,2,3],[1,2,3]] };
    }
    var vs = [CUBE.A, CUBE.B, CUBE.C, CUBE.D, CUBE.A1, CUBE.B1, CUBE.C1, CUBE.D1];
    var es = [];
    CUBE_EDGES.forEach(function (e) {
      var map = { A:0, B:1, C:2, D:3, A1:4, B1:5, C1:6, D1:7 };
      es.push([map[e[0]], map[e[1]]]);
    });
    return { verts: vs, edges: es, faces: [] };
  }

  // 扇形连续卷合成圆锥：ρ∈[0,l]，φ∈[-θ/2,θ/2]，θ=2πr/l
  function sectorConeMesh(l, r, t) {
    var g = new THREE.Group(), c = pal();
    var M = 8, N = 40, th = 2 * Math.PI * r / l, h = Math.sqrt(l * l - r * r);
    function pt(rho, phi) {
      var psi = phi * l / r;
      var f = [rho * Math.sin(phi), 0, -rho * Math.cos(phi)];
      var k = [(rho * r / l) * Math.sin(psi), -rho * h / l, -(rho * r / l) * Math.cos(psi)];
      return [f[0] + (k[0] - f[0]) * t, f[1] + (k[1] - f[1]) * t, f[2] + (k[2] - f[2]) * t];
    }
    var v = [], idx = [], i, j;
    for (i = 0; i <= M; i++) for (j = 0; j <= N; j++) {
      var q = pt(i * l / M, -th / 2 + j * th / N);
      v.push(q[0], q[1], q[2]);
    }
    for (i = 0; i < M; i++) for (j = 0; j < N; j++) {
      var a = i * (N + 1) + j, b = a + 1, d = a + N + 1, e = d + 1;
      idx.push(a, b, d, b, e, d);
    }
    var geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.Float32BufferAttribute(v, 3));
    geo.setIndex(idx);
    g.add(new THREE.Mesh(geo, new THREE.MeshStandardMaterial({
      color: dark() ? 0x8a5a3c : 0xe8c3a4, transparent: true, opacity: 0.88,
      roughness: 0.65, side: THREE.DoubleSide, depthWrite: false
    })));
    // 母线骨架
    var ribs = [];
    for (j = 0; j <= N; j += 4) {
      var p0 = pt(0, -th / 2 + j * th / N), p1 = pt(l, -th / 2 + j * th / N);
      ribs.push(p0[0], p0[1], p0[2], p1[0], p1[1], p1[2]);
    }
    var rg = new THREE.BufferGeometry();
    rg.setAttribute('position', new THREE.Float32BufferAttribute(ribs, 3));
    g.add(new THREE.LineSegments(rg, new THREE.LineBasicMaterial({
      color: dark() ? 0x94a3b8 : 0x64748b, transparent: true, opacity: 0.65
    })));
    // 弧边 = 底面圆周（玫红）：卷合后长度不变，正好围成底面圆
    var arc = [];
    for (j = 0; j < 24; j++) {
      var a0 = pt(l, -th / 2 + j * th / 24), a1 = pt(l, -th / 2 + (j + 1) * th / 24);
      g.add(rod(a0, a1, c.rose, 0.032));
    }
    // 两条半径边（橙）：卷合后重合为一条母线
    var eL = pt(l, -th / 2), eR = pt(l, th / 2), S = [0, 0, 0];
    g.add(rod(S, eL, c.amber, 0.036));
    g.add(rod(S, eR, c.amber, 0.036));
    g.add(dot(S, c.amber, 0.09));
    if (t > 0.75) {
      var disc = new THREE.Mesh(new THREE.CylinderGeometry(r, r, 0.02, 40),
        new THREE.MeshStandardMaterial({
          color: c.blue, transparent: true, opacity: (t - 0.75) * 1.6,
          side: THREE.DoubleSide, depthWrite: false
        }));
      disc.position.set(0, -h, 0);
      g.add(disc);
    }
    return g;
  }

  function fitCameras() {
    if (!active) return;
    var asp = active.w / active.h;
    active.persp.aspect = asp;
    active.persp.updateProjectionMatrix();
    var s = active.orthoSize;
    active.ortho.left = -s * asp; active.ortho.right = s * asp;
    active.ortho.top = s; active.ortho.bottom = -s;
    active.ortho.updateProjectionMatrix();
  }
  function useCamera(isOrtho) {
    if (!active) return;
    var from = active.camera.position.clone();
    active.orthoMode = !!isOrtho;
    active.camera = isOrtho ? active.ortho : active.persp;
    active.controls.object = active.camera;
    active.camera.position.copy(from);
    active.controls.update();
  }
  function setView(view) {
    if (!active) return;
    var ctl = active.controls, d = active.dist;
    var def = DEFS[active.modelId] || {};
    var isOrtho = !!def.ortho && (view === 'front' || view === 'left' || view === 'top');
    if (active.tween) { cancelAnimationFrame(active.tween); active.tween = 0; }
    useCamera(isOrtho);
    active.view = view;
    var pos = {
      front: [0, 0, d], left: [-d, 0, 0], top: [0, d, -0.001],
      iso: [d * 0.78, d * 0.62, d * 0.78]
    }[view] || [d * 0.78, d * 0.62, d * 0.78];
    var from = active.camera.position.clone();
    var t0 = performance.now();
    function step(now) {
      if (!active) return;
      var t = Math.min(1, (now - t0) / 260), e = 1 - Math.pow(1 - t, 3);
      active.camera.position.set(
        from.x + (pos[0] - from.x) * e,
        from.y + (pos[1] - from.y) * e,
        from.z + (pos[2] - from.z) * e
      );
      ctl.target.set(0, 0, 0);
      ctl.update();
      active.renderer.render(active.scene, active.camera);
      active.tween = t < 1 ? requestAnimationFrame(step) : 0;
    }
    active.tween = requestAnimationFrame(step);
    var pv = active.card.querySelector('.k12-3d-proj');
    if (pv && def.ortho) pv.innerHTML = projSvg(active.grid, view);
  }

  function startLoop() {
    if (!active) return;
    var stopAt = performance.now() + 400;
    function tick(now) {
      if (!active) return;
      active.controls.update();
      active.renderer.render(active.scene, active.camera);
      if (now < stopAt) active.raf = requestAnimationFrame(tick);
      else active.raf = 0;
    }
    if (active.raf) cancelAnimationFrame(active.raf);
    active.raf = requestAnimationFrame(tick);
  }

  function showModel(modelId, params, keepView) {
    if (!active || !DEFS[modelId]) return;
    var def = DEFS[modelId];
    var p = {};
    def.params.forEach(function (s) { p[s.k] = params[s.k]; });
    if (active.obj) {
      active.scene.remove(active.obj);
      active.obj.traverse(function (o) {
        if (o.geometry) o.geometry.dispose();
        if (o.material) {
          if (Array.isArray(o.material)) o.material.forEach(function (m) { m.dispose(); });
          else o.material.dispose();
        }
      });
    }
    active.modelId = modelId;
    active.obj = def.build(p, active.grid);
    active.setFold = active.obj.userData && active.obj.userData.setFold || null;
    active.scene.add(active.obj);
    active.dist = def.distOf ? def.distOf(p) : def.spatial ? 6.0
      : def.ortho ? 7.2 : def.faceSelect ? 4.8
        : (modelId === 'cuboid'
          ? Math.max(p.a, p.b, p.h) : Math.max(p.r * 2, p.h)) * 2.3 + 2;
    active.orthoSize = def.ortho ? 3.2 : active.dist * 0.65;
    fitCameras();
    active.controls.minDistance = active.dist * 0.35;
    active.controls.maxDistance = active.dist * 3;
    if (keepView) active.renderer.render(active.scene, active.camera);
    else setView('iso');
    var ro = active.card.querySelector('.k12-3d-read');
    if (ro) ro.innerHTML = def.read(p, active.grid);
  }

  function presetsHtml(def) {
    return def.presets ? '<span class="k12-3d-plbl">' + (def.faceSelect ? '展开图类型' : '预设组合') +
      '</span>' + def.presets.map(function (p, i) {
        return '<button type="button" class="k12-3d-view' + (i ? '' : ' is-on') +
          '" data-preset="' + i + '">' + esc(p.name) + '</button>';
      }).join('') : '';
  }
  function facesHtml(def) {
    return def.faceSelect ? '<span class="k12-3d-plbl">选中面</span>' +
      FACE_LABELS.map(function (l, i) {
        return '<button type="button" class="k12-3d-view' + (i ? '' : ' is-on') +
          '" data-face="' + i + '">' + l + '</button>';
      }).join('') : '';
  }
  function syncDynamicUI(card, modelId) {
    var def = DEFS[modelId], pbox = card.querySelector('.k12-3d-presets');
    var fbox = card.querySelector('.k12-3d-faces');
    if (pbox) pbox.innerHTML = presetsHtml(def);
    if (fbox) fbox.innerHTML = facesHtml(def);
    buildSliders(modelId);
  }
  function buildControls(card, modelIds) {
    var body = card.querySelector('.k12-3d-body');
    var def0 = DEFS[modelIds[0]];
    var tabs = modelIds.length > 1 ? '<div class="k12-3d-tabs">' + modelIds.map(function (id, i) {
      return '<button type="button" class="k12-3d-tab' + (i ? '' : ' is-on') +
        '" data-model="' + esc(id) + '">' + esc(DEFS[id].name) + '</button>';
    }).join('') + '</div>' : '';
    var vlabels = def0.viewLabels || ['正面', '左面', '上面', '等轴测', '复位'];
    var viewKeys = ['front', 'left', 'top', 'iso', 'reset'];
    var views = viewKeys.map(function (v, i) {
      return '<button type="button" class="k12-3d-view' + (v === 'iso' ? ' is-on' : '') +
        '" data-view="' + v + '">' + esc(vlabels[i]) + '</button>';
    }).join('');
    var disp = modelIds.some(function (id) { return DEFS[id].spatial; })
      ? '<div class="k12-3d-display"><button type="button" class="k12-3d-view is-on" data-disp="wire">线框</button>' +
        '<button type="button" class="k12-3d-view" data-disp="solid">半透明实体</button></div>'
      : def0.ortho
        ? '<div class="k12-3d-display"><button type="button" class="k12-3d-view is-on" data-hid="1">标出被挡块</button>' +
          '<button type="button" class="k12-3d-view" data-hid="0">全部同色</button></div>'
        : '';
    body.innerHTML = tabs + '<div class="k12-3d-presets">' + presetsHtml(def0) + '</div>' +
      '<div class="k12-3d-faces">' + facesHtml(def0) + '</div>' +
      '<div class="k12-3d-stage"><div class="k12-3d-canvas"></div>' +
      '<div class="k12-3d-hint">拖动旋转 · 滚轮/双指缩放</div></div>' +
      '<div class="k12-3d-views">' + views + '</div>' + disp +
      '<div class="k12-3d-sliders"></div>' +
      (def0.ortho ? '<div class="k12-3d-proj"></div>' : '') +
      '<div class="k12-3d-read"></div>';
  }

  function buildSliders(modelId) {
    var box = document.querySelector('#k12-3d .k12-3d-sliders');
    if (!box) return;
    var def = DEFS[modelId];
    box.innerHTML = def.params.map(function (s) {
      return '<label class="k12-3d-slider"><span>' + esc(s.label) +
        ' <b data-val="' + esc(s.k) + '">' + s.val + '</b></span>' +
        '<input type="range" data-k="' + esc(s.k) + '" min="' + s.min +
        '" max="' + s.max + '" step="' + s.step + '" value="' + s.val + '"></label>';
    }).join('');
  }

  function initScene(card, modelIds) {
    var wrap = card.querySelector('.k12-3d-canvas');
    var renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    var w = Math.max(240, wrap.clientWidth || 360), h = 260;
    renderer.setSize(w, h, false);
    renderer.domElement.setAttribute('aria-label', '可旋转缩放的立体几何模型');
    wrap.appendChild(renderer.domElement);

    var scene = new THREE.Scene();
    var camera = new THREE.PerspectiveCamera(42, w / h, 0.1, 200);
    var ortho = new THREE.OrthographicCamera(-5, 5, 5, -5, 0.1, 200);
    scene.add(new THREE.AmbientLight(0xffffff, 0.75));
    var hemi = new THREE.HemisphereLight(0xfff8f0, 0x8a8175, 0.55);
    scene.add(hemi);
    var dir = new THREE.DirectionalLight(0xffffff, 0.8);
    dir.position.set(6, 10, 8);
    scene.add(dir);

    var ctl = new THREE.OrbitControls(camera, renderer.domElement);
    ctl.enableDamping = true;
    ctl.dampingFactor = 0.09;
    ctl.enablePan = false;
    ctl.rotateSpeed = 0.85;
    ctl.zoomSpeed = 0.85;
    ctl.addEventListener('change', function () {
      if (active && !active.raf) active.renderer.render(active.scene, active.camera);
    });
    ctl.addEventListener('start', function () {
      if (active && active.orthoMode && DEFS[active.modelId] && DEFS[active.modelId].ortho) {
        useCamera(false);
        active.view = 'iso';
        var pv = active.card.querySelector('.k12-3d-proj');
        if (pv) pv.innerHTML = projSvg(active.grid, 'iso');
        active.card.querySelectorAll('.k12-3d-views [data-view]').forEach(function (x) {
          x.classList.toggle('is-on', x.getAttribute('data-view') === 'iso');
        });
      }
      startLoop();
    });

    var def = DEFS[modelIds[0]];
    var params = {};
    def.params.forEach(function (s) { params[s.k] = s.val; });
    active = {
      card: card, renderer: renderer, scene: scene, camera: camera,
      persp: camera, ortho: ortho, w: w, h: h, orthoSize: 5, orthoMode: false,
      controls: ctl, raf: 0, tween: 0, obj: null, dist: 10, modelId: modelIds[0],
      params: params, display: 'wire', view: 'iso', showHidden: true,
      presetIdx: 0, selFace: 0, setFold: null,
      grid: def.presets && def.presets[0].g ? cloneGrid(def.presets[0].g) : null
    };
    active.ro = new ResizeObserver(function () {
      if (!active) return;
      var cw = Math.max(240, wrap.clientWidth || 360);
      active.w = cw;
      fitCameras();
      active.renderer.setSize(cw, h, false);
      active.renderer.render(active.scene, active.camera);
    });
    active.ro.observe(wrap);
    renderer.domElement.addEventListener('webglcontextlost', function (e) {
      e.preventDefault();
      if (active) active.raf = 0;
      degrade(card, '3D 上下文丢失，已保留上方配图供阅读');
    });
    return params;
  }

  function degrade(card, msg) {
    disposeActive();
    var body = card.querySelector('.k12-3d-body');
    if (body) {
      body.hidden = false;
      body.innerHTML = '<p class="k12-3d-fallback">' + esc(msg) +
        '。可继续看本篇配图与正文，不影响学习。</p>';
    }
    var open = card.querySelector('.k12-3d-open');
    if (open) { open.disabled = true; open.textContent = '3D 不可用'; }
  }

  function buildCard(k, cfg) {
    var card = document.createElement('section');
    card.className = 'k12-3d';
    card.id = 'k12-3d';
    card.setAttribute('data-for', k);
    card.innerHTML =
      '<div class="k12-3d-head"><div>' +
      '<h3 class="k12-3d-title">🧊 ' + esc(cfg.title || '3D 观察') + '</h3>' +
      '<p class="k12-3d-sub">可旋转、缩放、切换视角，把平面配图脑补成立体结构</p>' +
      '</div><button type="button" class="k12-3d-open">打开 3D</button></div>' +
      '<div class="k12-3d-body" hidden></div>';

    var open = card.querySelector('.k12-3d-open');
    open.addEventListener('click', function () {
      if (active) {
        disposeActive();
        var b = card.querySelector('.k12-3d-body');
        b.hidden = true;
        b.innerHTML = '';
        open.textContent = '打开 3D';
        return;
      }
      open.disabled = true;
      open.textContent = '加载中…';
      var body = card.querySelector('.k12-3d-body');
      body.hidden = false;
      body.innerHTML = '<p class="k12-3d-loading">正在准备 3D 观察…</p>';
      if (!hasWebGL2()) {
        degrade(card, '当前浏览器不支持 WebGL2 3D 观察');
        return;
      }
      loadThree().then(function () {
        var ids = cfg.models.filter(function (m) { return !!DEFS[m]; });
        if (!ids.length) throw new Error('无可用模型');
        buildControls(card, ids);
        buildSliders(ids[0]);
        var params = initScene(card, ids);
        showModel(ids[0], params);
        open.textContent = '收起 3D';
        open.disabled = false;
        var tabBox = card.querySelector('.k12-3d-tabs');
        if (tabBox) tabBox.addEventListener('click', function (e) {
          var b = e.target.closest('[data-model]');
          if (!b || !active) return;
          card.querySelectorAll('.k12-3d-tab').forEach(function (x) { x.classList.remove('is-on'); });
          b.classList.add('is-on');
          active.modelId = b.getAttribute('data-model');
          active.params = {};
          DEFS[active.modelId].params.forEach(function (s) { active.params[s.k] = s.val; });
          active.grid = DEFS[active.modelId].presets && DEFS[active.modelId].presets[0].g
            ? cloneGrid(DEFS[active.modelId].presets[0].g) : null;
          active.presetIdx = 0; active.selFace = 0;
          syncDynamicUI(card, active.modelId);
          showModel(active.modelId, active.params);
        });
        card.querySelector('.k12-3d-views').addEventListener('click', function (e) {
          var b = e.target.closest('[data-view]');
          if (!b) return;
          var v = b.getAttribute('data-view');
          card.querySelectorAll('.k12-3d-views [data-view]').forEach(function (x) {
            x.classList.toggle('is-on', x === b);
          });
          setView(v === 'reset' ? 'iso' : v);
          if (v === 'reset' && active) {
            active.params = {};
            DEFS[active.modelId].params.forEach(function (s) { active.params[s.k] = s.val; });
            if (DEFS[active.modelId].presets) active.grid = cloneGrid(DEFS[active.modelId].presets[0].g);
            buildSliders(active.modelId);
            showModel(active.modelId, active.params);
          }
        });
        var preBox = card.querySelector('.k12-3d-presets');
        if (preBox) preBox.addEventListener('click', function (e) {
          var b = e.target.closest('[data-preset]');
          if (!b || !active) return;
          var pi = +b.getAttribute('data-preset');
          var pr = DEFS[active.modelId].presets[pi];
          if (!pr) return;
          preBox.querySelectorAll('[data-preset]').forEach(function (x) {
            x.classList.toggle('is-on', x === b);
          });
          active.presetIdx = pi;
          if (pr.g) active.grid = cloneGrid(pr.g);
          showModel(active.modelId, active.params);
        });
        var faceBox = card.querySelector('.k12-3d-faces');
        if (faceBox) faceBox.addEventListener('click', function (e) {
          var b = e.target.closest('[data-face]');
          if (!b || !active) return;
          faceBox.querySelectorAll('[data-face]').forEach(function (x) {
            x.classList.toggle('is-on', x === b);
          });
          active.selFace = +b.getAttribute('data-face');
          showModel(active.modelId, active.params);
        });
        var dispBox = card.querySelector('.k12-3d-display');
        if (dispBox) dispBox.addEventListener('click', function (e) {
          var b = e.target.closest('[data-disp],[data-hid]');
          if (!b || !active) return;
          dispBox.querySelectorAll('.k12-3d-view').forEach(function (x) { x.classList.remove('is-on'); });
          b.classList.add('is-on');
          if (b.hasAttribute('data-disp')) active.display = b.getAttribute('data-disp');
          if (b.hasAttribute('data-hid')) active.showHidden = b.getAttribute('data-hid') === '1';
          showModel(active.modelId, active.params);
        });
        card.querySelector('.k12-3d-sliders').addEventListener('input', function (e) {
          var inp = e.target.closest('input[data-k]');
          if (!inp || !active) return;
          var key = inp.getAttribute('data-k');
          active.params[key] = parseFloat(inp.value);
          var lbl = card.querySelector('[data-val="' + key + '"]');
          if (lbl) lbl.textContent = inp.value;
          if (key === 'fold' && active.setFold) {
            active.setFold(active.params.fold / 100);
            var ro = card.querySelector('.k12-3d-read');
            if (ro) ro.innerHTML = DEFS[active.modelId].read(active.params, active.grid);
          } else showModel(active.modelId, active.params, true);
        });
      }).catch(function (err) {
        console.error('[K12 3D]', err);
        degrade(card, '3D 资源加载失败');
      });
    });
    return card;
  }

  window.K12Render3D = function (k) {
    var cfg = MODELS[k];
    var old = document.getElementById('k12-3d');
    disposeActive();
    if (old) old.remove();
    if (!cfg) return;
    var band = document.getElementById('k12-band');
    // 跟坐标卡 / 关联卡放在同一个容器里，紧跟其后，避免落到整章正文末尾
    var host = (band && band.parentNode) ||
      document.getElementById('detail-view') || document.getElementById('detail-main');
    if (!host) return;
    var card = buildCard(k, cfg);
    var after = document.getElementById('k12-refs') || band;
    if (after && after.parentNode === host) host.insertBefore(card, after.nextSibling);
    else host.appendChild(card);
  };
})();
