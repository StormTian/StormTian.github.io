"use strict";
(() => {
  const $ = id => document.getElementById(id);
  const trigger = $("ui-search-open");
  const dialog = $("ui-search");
  const query = $("ui-query");
  const results = $("ui-search-results");
  const status = $("ui-search-status");
  const entries = (window.ADA_COURSE_INDEX || []).map(e => ({
    ...e, titleNorm: e.title.toLowerCase(), textNorm: e.text.toLowerCase(), metaNorm: (e.kind + " " + e.topic).toLowerCase()
  }));
  const norm = x => x.toLowerCase().trim();
  const tokens = x => norm(x).split(/\s+/).filter(Boolean);
  function addHighlight(parent, value, words) {
    let start = 0;
    const lower = value.toLowerCase();
    while (start < value.length) {
      const found = words.map(w => [lower.indexOf(w, start), w.length]).filter(([i]) => i >= 0);
      found.sort(([a, lenA], [b, lenB]) => a - b || lenB - lenA);
      if (!found.length) break;
      const [i, length] = found[0];
      parent.append(value.slice(start, i));
      const mark = document.createElement("mark");
      mark.textContent = value.slice(i, i + length);
      parent.append(mark);
      start = i + length;
    }
    parent.append(value.slice(start));
  }
  function snippet(e, words) {
    const first = words.map(word => e.textNorm.indexOf(word)).filter(i => i >= 0).sort((a, b) => a - b)[0] || 0;
    const start = Math.max(0, first - 25);
    const end = Math.min(e.text.length, Math.max(first + 38, start + 83));
    return (start ? "…" : "") + e.text.slice(start, end) + (end < e.text.length ? "…" : "");
  }
  function showResults() {
    const words = tokens(query.value);
    if (!words.length) { status.textContent = ""; results.replaceChildren(); return; }
    const matches = entries
      .map(e => [e, words.every(w => e.titleNorm.includes(w) || e.metaNorm.includes(w) || e.textNorm.includes(w))
        ? words.reduce((n,w) => n + (e.titleNorm.includes(w) ? 8 : e.metaNorm.includes(w) ? 3 : 1), 0) : -1])
      .filter(([, score]) => score >= 0).sort(([, a], [, b]) => b - a);
    status.textContent = words.length ? (matches.length ? `找到 ${matches.length} 项` : "没有匹配结果。换一个更短的关键词再试。") : "输入关键词搜索课程。也可从课程列表选择一篇。";
    results.replaceChildren();
    for (const [e] of matches) {
      if (!/^(?:(?:index|topic-\d+|lesson-\d+|core-\d+)\.html|\.\.\/agent-authorization\/day-\d+\.html)$/.test(e.path)) continue;
      const li = document.createElement("li");
      const a = document.createElement("a");
      a.href = e.path;
      const title = document.createElement("strong");
      const meta = document.createElement("span");
      meta.className = "result-meta";
      meta.textContent = e.topic || e.kind;
      addHighlight(title, e.title, words);
      a.append(title);
      if (meta.textContent && !e.title.includes(meta.textContent)) a.append(meta);
      if (words.length && e.text) {
        const preview = document.createElement("span");
        preview.className = "result-snippet";
        addHighlight(preview, snippet(e, words), words);
        a.append(preview);
      }
      li.append(a);
      results.append(li);
    }
  }
  function open() {
    if (dialog.open) return;
    showResults();
    dialog.showModal();
    query.focus();
    query.select();
  }
  function close() { if (dialog.open) dialog.close(); }
  trigger.addEventListener("click", open);
  $("ui-search-close").addEventListener("click", close);
  query.addEventListener("input", showResults);
  dialog.addEventListener("click", e => { if (e.target === dialog) close(); });
  query.addEventListener("keydown", e => {
    if (e.isComposing) return;
    if (e.key === "ArrowDown") { e.preventDefault(); results.querySelector("a")?.focus(); }
    if (e.key === "Enter") { e.preventDefault(); results.querySelector("a")?.click(); }
  });
  results.addEventListener("keydown", e => {
    if (e.key !== "ArrowUp" && e.key !== "ArrowDown") return;
    const links = Array.from(results.querySelectorAll("a"));
    const current = links.indexOf(document.activeElement);
    if (current < 0) return;
    e.preventDefault();
    const next = current + (e.key === "ArrowUp" ? -1 : 1);
    (next < 0 ? query : links[next])?.focus();
  });
  document.addEventListener("keydown", e => {
    if (e.isComposing) return;
    const typing = /^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement?.tagName) || document.activeElement?.isContentEditable;
    if (!dialog.open && ((e.key === "/" && !typing && !e.ctrlKey && !e.metaKey && !e.altKey) || (e.key.toLowerCase() === "k" && (e.ctrlKey || e.metaKey)))) {
      e.preventDefault();
      open();
    }
  });
  if (matchMedia("(max-width:49rem)").matches) for (const toc of document.querySelectorAll(".toc")) toc.open = false;
})();
