function initSearch() {
  var input = document.getElementById('search-input');
  var clear = document.getElementById('search-clear');
  var drop = document.getElementById('search-drop');
  var index, revision = 0, timer;
  function openResults() { drop.classList.add('open'); }
  function closeResults() { clearTimeout(timer); revision++; drop.classList.remove('open'); }
  async function run() {
    var request = ++revision;
    var q = input.value.trim().toLowerCase();
    clear.classList.toggle('show', !!q);
    if (!q) { closeResults(); return; }
    openResults();
    drop.textContent = '正在搜索高中正文…';
    try {
      await ensureUnpacked();
      if (request !== revision) return;
      if (!index) {
        var template = document.createElement('template');
        index = CHAPTERS.map(function (chapter) {
          template.innerHTML = BODIES_MAP[chapter.id] || '';
          return { chapter: chapter, passages: K12QR.seniorPassages(template.content)
            .map(function (el) { return el.textContent.trim(); }).filter(Boolean) };
        });
        template.innerHTML = '';
      }
      var alias = K12QR.pick(q);
      var hits = [];
      index.forEach(function (entry) {
        var chapter = entry.chapter;
        var title = chapter.title.toLowerCase();
        var metadata = chapter.search.toLowerCase();
        var match = function (text, word) {
          return Boolean(word) && K12QR.matches(text.toLowerCase(), word);
        };
        var literal = entry.passages.find(function (text) { return match(text, q); });
        var related = !literal && alias && entry.passages.find(function (text) { return match(text, alias); });
        var rank = match(title, q) ? 4 : match(metadata, q) ? 3 : literal ? 2 :
          match(metadata, alias) || related ? 1 : 0;
        if (rank) hits.push({ c: chapter, rank: rank, passage: literal || related,
          term: literal ? q : related ? alias : '' });
      });
      hits.sort(function (a, b) { return b.rank - a.rank; });
      function render(limit) {
        drop.textContent = hits.length ? '命中 ' + hits.length + ' 篇' : '未找到匹配的章节或正文';
        hits.slice(0, limit).forEach(function (hit) {
          var b = document.createElement('button');
          b.type = 'button';
          b.className = 'sr-item';
          var title = document.createElement('div');
          title.className = 'sr-t';
          title.textContent = hit.c.title;
          var sub = document.createElement('div');
          sub.className = 'sr-s';
          var text = hit.passage || hit.c.summary;
          var at = hit.term ? text.toLowerCase().indexOf(hit.term) : 0;
          var start = Math.max(0, at - 24);
          sub.textContent = (start ? '…' : '') + text.slice(start, start + 90);
          b.append(title, sub);
          b.onclick = function () { closeResults(); openDetail(hit.c.id, null, hit.term); };
          drop.append(b);
        });
        if (hits.length > limit) {
          var more = document.createElement('button');
          more.type = 'button';
          more.className = 'sr-item';
          more.textContent = '显示全部 ' + hits.length + ' 篇';
          more.onclick = function () { render(hits.length); drop.querySelectorAll('button')[limit]?.focus(); };
          drop.append(more);
        }
      }
      render(12);
    } catch (e) {
      if (request === revision) drop.textContent = '无法读取高中正文，请刷新后重试';
    }
  }
  function schedule() { clearTimeout(timer); timer = setTimeout(run, 90); }
  input.addEventListener('input', function (e) { if (!e.isComposing) schedule(); });
  input.addEventListener('compositionend', schedule);
  input.addEventListener('focus', function () { if (input.value.trim()) schedule(); });
  clear.onclick = function () { input.value = ''; run(); input.focus(); };
  document.addEventListener('click', function (e) {
    if (e.target.isConnected && !e.target.closest('.search-wrap')) closeResults();
  });
  document.addEventListener('keydown', function (e) {
    if (e.isComposing || e.defaultPrevented) return;
    if (e.key === 'Escape' && drop.classList.contains('open')) {
      e.preventDefault(); closeResults();
    }
    if (e.key === '/' && !e.altKey && !e.ctrlKey && !e.metaKey &&
        !e.target.closest('input, textarea, select, [contenteditable], .k12-drawer')) {
      e.preventDefault(); input.focus();
    }
  });
  var query = new URLSearchParams(location.search).get('q');
  if (query) { input.value = query; schedule(); }
}
