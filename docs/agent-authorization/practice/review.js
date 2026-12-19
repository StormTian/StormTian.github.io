document.querySelectorAll('[data-lesson-review] [data-review-question]').forEach(question => {
  const actions = question.querySelector('.review-actions');
  const submit = question.querySelector('[data-review-submit]');
  const reset = question.querySelector('[data-review-reset]');
  const feedback = question.querySelector('[data-review-result]');
  const analysis = question.querySelector('[data-review-analysis]');
  const choices = [...question.querySelectorAll('input[type="radio"]')];
  const startOver = () => {
    feedback.textContent = '';
    analysis.hidden = true;
    reset.hidden = true;
    delete question.dataset.state;
  };
  actions.hidden = false;
  choices.forEach(input => input.addEventListener('change', startOver));
  submit.addEventListener('click', () => {
    const chosen = choices.find(input => input.checked);
    if (!chosen) {
      feedback.textContent = '先选一个答案。';
      choices[0].focus();
      return;
    }
    const correct = chosen.value === question.dataset.answer;
    question.dataset.state = correct ? 'correct' : 'incorrect';
    feedback.textContent = correct ? '答对了。' : '这次没答对。';
    analysis.hidden = false;
    reset.hidden = false;
  });
  reset.addEventListener('click', () => {
    choices.forEach(input => { input.checked = false; });
    startOver();
    choices[0].focus();
  });
});

// Bookmarks to the old player now point at the review inside D01.
if (window.location.hash === '#review-body') {
  const drawer = document.getElementById('after-class-review');
  if (drawer && !drawer.open) drawer.open = true;
}
