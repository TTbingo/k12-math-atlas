let stageSearchIndex;
function runSearch() {
  const raw = document.getElementById('search-input').value.trim().toLowerCase();
  const list = document.getElementById('search-list');
  const terms = [...new Set([raw, coreQuery(raw), K12QR.pick(raw)].filter(Boolean))];
  if (!stageSearchIndex && raw) {
    stageSearchIndex = K12QR.pointPassages(POINTS);
  }
  const hits = raw ? stageSearchIndex.flatMap(({ point, passages }) => {
    for (const term of terms) {
      const title = K12QR.matches(point.t.toLowerCase(), term);
      const keyword = K12QR.matches(point.kw.join(' ').toLowerCase(), term);
      const passage = passages.find(p => K12QR.matches(p.toLowerCase(), term));
      if (title || keyword || passage) {
        const rank = (title ? 6 : keyword ? 5 : 3) - (term === raw ? 0 : 2);
        return [{ point, passage, term, rank }];
      }
    }
    return [];
  }).sort((a, b) => b.rank - a.rank) : POINTS.slice(0, 10).map(point => ({ point }));

  function render(limit) {
    list.replaceChildren();
    const status = document.createElement('li');
    status.textContent = raw ? (hits.length ? '命中 ' + hits.length + ' 篇' : '未找到匹配内容，试试更短的关键词') : '常用知识点';
    list.append(status);
    for (const { point, passage, term } of hits.slice(0, limit)) {
      const row = document.createElement('li');
      const button = document.createElement('button');
      button.type = 'button';
      const title = document.createElement('span');
      title.className = 'sr-title';
      title.textContent = point.t;
      const excerpt = document.createElement('span');
      excerpt.className = 'sr-sub';
      const text = passage || stageSearchText(point.pt || point.s);
      const start = Math.max(0, (term ? text.toLowerCase().indexOf(term) : 0) - 20);
      excerpt.textContent = (start ? '…' : '') + text.slice(start, start + 90);
      button.append(title, excerpt);
      button.onclick = () => {
        closeSearch();
        openDetail(point.id);
        if (!passage) return;
        locateStageMatch(point.id, term);
      };
      row.append(button);
      list.append(row);
    }
    if (hits.length > limit) {
      const row = document.createElement('li');
      const button = document.createElement('button');
      button.type = 'button';
      button.textContent = '显示全部 ' + hits.length + ' 篇';
      button.onclick = () => { render(hits.length); list.querySelectorAll('button')[limit]?.focus(); };
      row.append(button);
      list.append(row);
    }
  }
  render(22);
}

function openLinkedStageSearch() {
  const query = new URLSearchParams(location.search).get('q');
  if (!query) return;
  document.getElementById('search-modal').hidden = false;
  document.body.style.overflow = 'hidden';
  const input = document.getElementById('search-input');
  input.value = query;
  runSearch();
}
document.addEventListener('DOMContentLoaded', openLinkedStageSearch);

function stageSearchText(html) {
  const template = document.createElement('template');
  template.innerHTML = html;
  return template.content.textContent.trim();
}

function locateStageMatch(id, term) {
  requestAnimationFrame(() => {
    if (STATE.detailId !== id) return;
    const main = document.getElementById('detail-main');
    const match = [...main.querySelectorAll('p,li,figcaption,.pf-row,.ex-sol div,.sub-div')]
      .find(el => K12QR.matches(el.textContent.toLowerCase(), term));
    if (!match) return;
    const example = match.closest('.ex-card[hidden]');
    if (example) main.querySelector('#show-more-ex')?.click();
    // A matching answer remains folded until the learner asks to see it.
    const folded = match.closest('details:not([open])');
    const target = folded?.querySelector('summary') || match;
    if (!target.getClientRects().length) return;
    target.classList.add('k12-search-hit');
    target.scrollIntoView({ block: 'center' });
  });
}
