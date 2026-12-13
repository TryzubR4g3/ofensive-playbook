"use strict";

(() => {
  const key = "breach-bastion.library.v1";
  const dialog = document.querySelector("#library");
  const button = document.querySelector(".personal");
  const form = document.querySelector("#annotation");
  const section = form.elements.section;
  const message = dialog.querySelector(".storage-status");
  const scale = dialog.querySelector("#scale");
  const focusMode = dialog.querySelector("#focus-mode");
  const article = document.querySelector("article.prose");
  const source = article?.dataset.url;
  const headings = [...document.querySelectorAll("article.prose h2[id]")];
  const title = document.querySelector("h1")?.textContent;
  const identity = item => JSON.stringify([item.url, item.anchor]);
  const defaultState = () => ({version: 1, bookmarks: [], recent: [], scale: "standard", focus: false});

  function readItem(item) {
    if (!item || !["url", "anchor", "title", "collection", "note"].every(
      name => typeof item[name] === "string" && item[name].length <= 4000
    )) throw new Error("Invalid bookmark");
    // A backup may only address documents under the current export root.
    if (!item.url.endsWith(".html") || /[:?#%\\\x00-\x1f]/.test(item.url) ||
        item.url.split("/").some(part => !part || part === "." || part === "..")) {
      throw new Error("Invalid document path");
    }
    const {url, anchor, title, collection, note} = item;
    return {url, anchor, title, collection, note};
  }

  function decode(text) {
    const data = JSON.parse(text);
    if (data.version !== 1 || !Array.isArray(data.bookmarks) ||
        !["standard", "large", "larger"].includes(data.scale) ||
        typeof data.focus !== "boolean") throw new Error("Invalid format");
    return {version: 1, scale: data.scale, focus: data.focus,
      bookmarks: data.bookmarks.map(readItem), recent: (data.recent || []).map(readItem).slice(0, 10)};
  }

  let state = defaultState();
  let unreadable = false;
  function refresh() {
    try {
      const raw = localStorage.getItem(key);
      state = raw ? decode(raw) : defaultState();
      unreadable = false;
    } catch {
      unreadable = true;
      message.textContent = "Local storage unavailable. Changes last for this page only.";
    }
  }

  function applyPreferences() {
    scale.value = state.scale;
    focusMode.checked = state.focus;
    document.documentElement.dataset.scale = state.scale;
    document.body.classList.toggle("focus-mode", state.focus && Boolean(article));
  }

  function save(next, feedback = "") {
    if (!unreadable) {
      try {
        localStorage.setItem(key, JSON.stringify(next));
        message.textContent = feedback;
      } catch {
        message.textContent = "Browser storage is full or disabled. Export a backup before leaving.";
        unreadable = true;
      }
    }
    state = next;
    applyPreferences();
  }

  function list(target, entries, editable) {
    target.replaceChildren();
    if (!entries.length) {
      target.textContent = editable ? "Save a page or section while reading." : "No recent documents.";
      return;
    }
    for (const item of entries) {
      const row = document.createElement("div");
      row.className = "saved-row";
      const link = document.createElement("a");
      link.textContent = item.title;
      link.href = root + item.url + (item.anchor ? "#" + encodeURIComponent(item.anchor) : "");
      row.append(link);
      if (editable) {
        const remove = document.createElement("button");
        remove.textContent = "Remove";
        remove.setAttribute("aria-label", "Remove " + item.title);
        remove.onclick = () => {
          const bookmarks = state.bookmarks.filter(other => identity(other) !== identity(item));
          save({...state, bookmarks}, "Bookmark removed.");
          showLists();
          dialog.querySelector("header button").focus();
        };
        row.append(remove);
        const info = document.createElement("small");
        info.textContent = [item.collection, item.note].filter(Boolean).join(" · ");
        if (info.textContent) row.append(info);
      }
      target.append(row);
    }
  }

  function showLists() {
    const sorted = [...state.bookmarks].sort((a, b) => a.collection.localeCompare(b.collection));
    list(dialog.querySelector("#bookmarks"), sorted, true);
    list(dialog.querySelector("#recent"), state.recent, false);
  }

  function fillNote() {
    const bookmark = state.bookmarks.find(item => item.url === source && item.anchor === section.value);
    form.elements.collection.value = bookmark?.collection || "";
    form.elements.note.value = bookmark?.note || "";
    form.querySelector("button").textContent = bookmark ? "Update bookmark" : "Save bookmark";
  }

  refresh();
  applyPreferences();
  if (source) {
    form.hidden = false;
    section.add(new Option("Whole page", ""));
    for (const heading of headings) section.add(new Option(heading.textContent, heading.id));
    section.onchange = fillNote;
    const current = {url: source, title, anchor: "", collection: "", note: ""};
    function remember() {
      const previous = state.recent.find(item => item.url === source);
      const recent = state.recent.filter(item => item.url !== source);
      save({...state, recent: [previous || current, ...recent].slice(0, 10)});
    }
    remember();
    window.addEventListener("pagehide", () => {
      if (!unreadable) refresh();
      if (!state.recent.some(item => item.url === source)) return;
      const visible = headings.filter(heading => heading.getBoundingClientRect().top <= toolbar.offsetHeight + 40);
      const last = visible.at(-1);
      const position = {...current, anchor: last?.id || "", title: last ? title + " / " + last.textContent : title};
      save({...state, recent: state.recent.map(item => item.url === source ? position : item)});
    });
  }

  button.hidden = false;
  button.onclick = () => {
    if (!unreadable) refresh();
    applyPreferences();
    if (source) {
      const active = headings.filter(heading => heading.getBoundingClientRect().top <= toolbar.offsetHeight + 40);
      section.value = active.at(-1)?.id || "";
      fillNote();
    }
    showLists();
    dialog.showModal();
  };
  form.onsubmit = event => {
    event.preventDefault();
    const label = section.selectedOptions[0].textContent;
    const item = {url: source, anchor: section.value, title: section.value ? title + " / " + label : title,
      note: form.elements.note.value.trim(), collection: form.elements.collection.value.trim() || "Reading list"};
    const bookmarks = state.bookmarks.filter(other => identity(other) !== identity(item));
    save({...state, bookmarks: [item, ...bookmarks]}, "Bookmark saved.");
    showLists();
    fillNote();
  };
  scale.onchange = () => save({...state, scale: scale.value});
  focusMode.onchange = () => save({...state, focus: focusMode.checked});
  dialog.querySelector("#clear-history").onclick = () => {
    persistQueries([]);
    save({...state, recent: []}, "Reading and search history cleared.");
    showLists();
  };
  dialog.querySelector("#backup").onclick = () => {
    const file = new Blob([JSON.stringify({...state, recent: []}, null, 2)], {type: "application/json"});
    const link = document.createElement("a");
    link.href = URL.createObjectURL(file);
    link.download = "breach-bastion-bookmarks.json";
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 1000);
  };
  const upload = dialog.querySelector("#backup-file");
  dialog.querySelector("#restore").onclick = () => upload.click();
  upload.onchange = async () => {
    const file = upload.files[0];
    if (!file) return;
    try {
      if (file.size > 5000000) throw new Error("File too large");
      const data = decode(await file.text());
      const valid = new Set((await loadIndex()).map(entry => entry.item.url));
      if (data.bookmarks.some(item => !valid.has(item.url))) throw new Error("Unknown document");
      const merged = new Map([...data.bookmarks, ...state.bookmarks].map(item => [identity(item), item]));
      save({...data, recent: state.recent, bookmarks: [...merged.values()]}, "Imported. Existing notes kept.");
      showLists();
      if (source) fillNote();
    } catch {
      message.textContent = "Import failed. Check the backup format, document paths and index availability.";
    } finally {
      upload.value = "";
    }
  };
  window.addEventListener("storage", event => {
    if (event.key === key || event.key === null) {
      refresh();
      applyPreferences();
      if (dialog.open) showLists();
    }
  });
})();
