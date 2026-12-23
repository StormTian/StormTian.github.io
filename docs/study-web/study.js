(() => {
  const drawer = document.getElementById('after-class-review');
  const review = document.querySelector('[data-lesson-review]');
  if (drawer && review) initReview();
  function initReview() {
  const questions = [...review.querySelectorAll('[data-review-question]')];
  const progressBox = review.querySelector('[data-review-progress]');
  const progress = progressBox?.querySelector('progress');
  const count = progressBox?.querySelector('[data-review-count]');
  const updateProgress = () => {
    const submitted = questions.filter(question => question.dataset.state);
    if (!progress || !count) return;
    progress.value = submitted.length;
    count.textContent = submitted.length === questions.length
      ? `已答 ${submitted.length} / ${questions.length} 题，答对 ${submitted.filter(q => q.dataset.state === 'correct').length} 题`
      : `已答 ${submitted.length} / ${questions.length} 题`;
    questions.forEach((question, index) => {
      const next = question.querySelector('[data-review-next]');
      if (!next) return;
      next.hidden = index < questions.length - 1
        ? !question.dataset.state || Boolean(questions[index+1].dataset.state)
        : submitted.length !== questions.length;
    });
  };
  if (progressBox) progressBox.hidden = false;
  updateProgress();
  questions.forEach((question, index) => {
    const actions = question.querySelector('.review-actions');
    const submit = question.querySelector('[data-review-submit]');
    const reset = question.querySelector('[data-review-reset]');
    const next = question.querySelector('[data-review-next]');
    const feedback = question.querySelector('[data-review-result]');
    const analysis = question.querySelector('[data-review-analysis]');
    const choices = [...question.querySelectorAll('input[type="radio"]')];
    const startOver = () => {
      feedback.textContent = '';
      analysis.hidden = true;
      reset.hidden = true;
      delete question.dataset.state;
      updateProgress();
    };
    actions.hidden = false;
    choices.forEach(input => input.addEventListener('change', startOver));
    submit.addEventListener('click', () => {
      const chosen = choices.find(input => input.checked);
      if (!chosen) {
        feedback.textContent = '还未选择答案。选一个选项后再检查。';
        choices[0].focus();
        return;
      }
      const correct = chosen.value === question.dataset.answer;
      question.dataset.state = correct ? 'correct' : 'incorrect';
      feedback.textContent = correct ? '答对了。' : '这次没答对。';
      analysis.hidden = false;
      reset.hidden = false;
      updateProgress();
    });
    reset.addEventListener('click', () => {
      choices.forEach(input => { input.checked = false; });
      startOver();
      choices[0].focus();
    });
    next?.addEventListener('click', () => {
      const target = next.dataset.reviewNext === 'question-2'
        ? questions[index + 1]?.querySelector('input')
        : document.getElementById('review-close-title');
      target?.focus();
    });
  });

  }
  const links = [...document.querySelectorAll('.lesson-toc a[href^="#"]')];
  const targets = links.map(link => document.getElementById(decodeURIComponent(link.hash.slice(1))));
  let frame = 0;
  function track() {
    frame = 0;
    let active = -1;
    targets.forEach((section, index) => {
      if (section && section.getBoundingClientRect().top <= 140) active = index;
    });
    const last = targets.at(-1);
    const atBottom = window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 4;
    if (atBottom && last && last.getBoundingClientRect().top < window.innerHeight) active = targets.length - 1;
    links.forEach((link, index) => {
      if (index === active) link.setAttribute('aria-current', 'location');
      else link.removeAttribute('aria-current');
    });
  }
  function queueTrack() {
    if (!frame) frame = requestAnimationFrame(track);
  }
  // The old standalone address and the shortcut both open the same drawer.
  function syncHash() {
    if (['#review-body','#after-class-review'].includes(window.location.hash) && drawer && !drawer.open) {
      drawer.open = true;
      drawer.scrollIntoView({block: 'start'});
    }
    let key;
    try { key = decodeURIComponent(window.location.hash.slice(1)); } catch {}
    const route = key ? document.getElementById(key) : null;
    if (route?.matches('details.route-detail') && !route.open) {
      route.open = true;
      route.scrollIntoView({block: 'start'});
    }
    queueTrack();
  }
  document.querySelectorAll('a[href="#review-body"],a[href="#after-class-review"]').forEach(shortcut => {
    shortcut.addEventListener('click', () => { if (drawer) drawer.open = true; });
  });
  window.addEventListener('hashchange', syncHash);
  window.addEventListener('scroll', queueTrack, {passive: true});
  window.addEventListener('resize', queueTrack);
  drawer?.addEventListener('toggle', queueTrack);
  syncHash();
})();
