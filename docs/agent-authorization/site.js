(() => {
  const box = document.getElementById('search');
  if (!box) return;
  const items = [...document.querySelectorAll('[data-lesson]')];
  const empty = document.getElementById('no-results');
  const index = new Map(window.lessonIndex.map(x => [x.n, x.text.normalize('NFKC').toLowerCase()]));
  box.addEventListener('input', () => {
    const words = box.value.normalize('NFKC').toLowerCase().trim().split(/\s+/u).filter(Boolean);
    let count = 0;
    for (const item of items) {
      item.hidden = !words.every(word => index.get(Number(item.dataset.lesson)).includes(word));
      if (!item.hidden) count++;
    }
    empty.hidden = count !== 0;
  });
})();
