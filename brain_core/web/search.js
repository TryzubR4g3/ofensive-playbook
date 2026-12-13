"use strict";

const root = document.body.dataset.root;
const input = document.getElementById("q");
const search = input.closest(".search");
const results = document.getElementById("results");
const statusLine = results.querySelector("[role=status]");
const matches = document.getElementById("matches");
const scope = document.getElementById("scope");
const kind = document.getElementById("kind");
const more = document.getElementById("more");
const historyKey = "breach-bastion.queries";
const pageSize = 25;
let generation = 0;
let indexRequest;
let hits = [];
let terms = [];
let recentQueries = [];
try {
  const values = JSON.parse(localStorage.getItem(historyKey));
  if (Array.isArray(values)) recentQueries = values.filter(v => typeof v === "string").slice(0, 6);
} catch {}

if (/Mac|iPhone|iPad/.test(navigator.platform)) {
  search.querySelector("kbd").textContent = "⌘ K";
}

function persistQueries(values) {
  recentQueries = values;
  try { localStorage.setItem(historyKey, JSON.stringify(values)); } catch {}
}

function loadIndex() {
  indexRequest ??= fetch(root + "search-index.json?v=__VERSION__")
    .then(response => {
      if (!response.ok) throw new Error("Index unavailable");
      return response.json();
    })
    .then(entries => {
      for (const [select, key] of [[scope, "section"], [kind, "type"]]) {
        const values = [...new Set(entries.map(entry => entry[key]).filter(Boolean))].sort();
        for (const value of values) {
          select.add(new Option(value[0].toUpperCase() + value.slice(1), value));
        }
      }
      return entries.map(librarySearch.prepare);
    }).catch(error => {
      indexRequest = undefined;
      throw error;
    });
  return indexRequest;
}

function highlighted(value) {
  const fragment = document.createDocumentFragment();
  if (!terms.length) return document.createTextNode(value);
  const pattern = terms.map(term => term.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|");
  let offset = 0;
  for (const match of value.matchAll(new RegExp(pattern, "gi"))) {
    fragment.append(value.slice(offset, match.index));
    const mark = document.createElement("mark");
    mark.textContent = match[0];
    fragment.append(mark);
    offset = match.index + match[0].length;
  }
  fragment.append(value.slice(offset));
  return fragment;
}

function showPage() {
  const start = matches.childElementCount;
  for (const {item, reason, excerpt} of hits.slice(start, start + pageSize)) {
    const link = document.createElement("a");
    link.className = "hit";
    link.href = root + item.url;
    link.append(highlighted(item.title));
    const meta = document.createElement("small");
    meta.textContent = [item.type, item.platform || item.section, reason].join(" · ");
    link.append(meta);
    if (excerpt) {
      const offset = Math.max(0, librarySearch.fold(item.text).indexOf(excerpt) - 36);
      const detail = document.createElement("small");
      detail.append(highlighted(item.text.slice(offset, offset + 145)));
      link.append(detail);
    }
    link.addEventListener("click", () => {
      const text = input.value.trim();
      if (text) persistQueries([text, ...recentQueries.filter(q => q !== text)].slice(0, 6));
    });
    matches.append(link);
  }
  more.hidden = matches.childElementCount >= hits.length;
  statusLine.textContent = hits.length === 1 ? "1 match" :
    "Showing " + matches.childElementCount + " of " + hits.length + " matches";
  if (start) matches.children[start]?.focus();
}

function dismiss() {
  generation++;
  results.hidden = true;
  input.setAttribute("aria-expanded", "false");
}

function offer(text) {
  const choice = document.createElement("button");
  choice.className = "hit";
  choice.textContent = text;
  choice.addEventListener("click", () => {
    input.value = text;
    input.focus();
    render();
  });
  matches.append(choice);
}

async function render() {
  const token = ++generation;
  results.hidden = false;
  results.scrollTop = 0;
  more.hidden = true;
  input.setAttribute("aria-expanded", "true");
  matches.replaceChildren();
  statusLine.textContent = "Loading library…";
  try {
    const entries = await loadIndex();
    if (token !== generation) return;
    const phrase = input.value.trim();
    if (!phrase && !scope.value && !kind.value) {
      statusLine.textContent = recentQueries.length ? "Recent searches" :
        'Try a title, "exact phrase", CWE number or platform:TryHackMe.';
      recentQueries.forEach(offer);
      return;
    }
    const query = librarySearch.parse(phrase);
    if (scope.value) query.filters.push(["section", scope.value]);
    if (kind.value) query.filters.push(["type", kind.value]);
    hits = librarySearch.rank(entries, query);
    terms = [...query.quoted, ...query.words, ...query.ids.map(id => id.replaceAll(" ", "-"))];
    if (hits.length) {
      showPage();
    } else {
      const hint = librarySearch.suggest(entries, query);
      statusLine.textContent = hint ? "No matches. Did you mean…" :
        "No matches. Try fewer words or clear a filter.";
      if (hint) offer(hint);
    }
  } catch {
    if (token === generation) statusLine.textContent = "Index unavailable. Edit the search to retry.";
  }
}

input.addEventListener("input", render);
input.addEventListener("focus", render);
input.addEventListener("click", () => { if (results.hidden) render(); });
scope.addEventListener("change", render);
kind.addEventListener("change", render);
more.addEventListener("click", showPage);
for (const name of ["focusin", "click"]) {
  document.addEventListener(name, event => {
    if (!search.contains(event.target) && !event.composedPath().includes(search)) dismiss();
  });
}
document.addEventListener("keydown", event => {
  if (event.isComposing || document.querySelector("dialog[open]")) return;
  const shortcut = (event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k";
  if (shortcut || (event.key === "/" && !event.target.closest("input,textarea,select,[contenteditable]"))) {
    event.preventDefault();
    input.focus();
    input.select();
    if (results.hidden) render();
  } else if (search.contains(event.target)) {
    if (event.key === "Escape") {
      event.preventDefault();
      input.value = scope.value = kind.value = "";
      input.focus();
      dismiss();
      return;
    }
    if (results.hidden || event.target.matches("select")) return;
    const links = Array.from(matches.children);
    if (!more.hidden) links.push(more);
    if (!links.length) return;
    if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      event.preventDefault();
      const current = links.indexOf(document.activeElement);
      const index = event.key === "ArrowDown" ? (current + 1) % links.length
        : current <= 0 ? links.length - 1 : current - 1;
      links[index].focus();
    } else if (event.key === "Enter" && event.target === input) {
      links[0].click();
    }
  }
});
