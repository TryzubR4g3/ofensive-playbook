"use strict";

function installThemeSelector() {
  const selector = document.getElementById("theme");
  const key = "breach-bastion.theme";

  function apply(value) {
    selector.value = ["light", "dark"].includes(value) ? value : "system";
    document.documentElement.dataset.theme = selector.value;
  }

  apply(document.documentElement.dataset.theme);
  selector.addEventListener("change", () => {
    apply(selector.value);
    try {
      localStorage.setItem(key, selector.value);
    } catch {
      // The selected theme still applies when storage is unavailable.
    }
  });
  window.addEventListener("storage", event => {
    if (event.key === key || event.key === null) apply(event.newValue);
  });
}

function installMobileMenu() {
  const button = document.getElementById("menu-button");
  const navigation = document.getElementById("navigation");

  function expand(open) {
    navigation.classList.toggle("open", open);
    button.setAttribute("aria-expanded", String(open));
  }

  button.addEventListener("click", () => expand(!navigation.classList.contains("open")));
  button.closest(".sidebar").addEventListener("keydown", event => {
    if (event.key === "Escape" && navigation.classList.contains("open")) {
      expand(false);
      button.focus();
    }
  });
  matchMedia("(max-width: 48rem)").addEventListener("change", () => expand(false));
}

function installSectionMenu() {
  const headings = document.querySelectorAll("article.prose > h2[id]");
  if (headings.length < 3) return;

  const menu = document.createElement("details");
  const docked = matchMedia("(min-width: 88rem) and (min-height: 38rem)");
  menu.className = "section-menu";
  const summary = document.createElement("summary");
  summary.textContent = "On this page";
  const nav = document.createElement("nav");
  nav.setAttribute("aria-label", "Document sections");
  for (const heading of headings) {
    const link = document.createElement("a");
    link.href = "#" + encodeURIComponent(heading.id);
    link.textContent = heading.textContent;
    link.addEventListener("click", event => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      if (!docked.matches) menu.open = false;
      heading.tabIndex = -1;
      heading.focus({preventScroll: true});
      // Native fragment navigation updates history and supports deep links.
    });
    nav.append(link);
  }
  menu.append(summary, nav);
  document.querySelector(".reader-actions").prepend(menu);
  docked.addEventListener("change", () => { menu.open = docked.matches; });
  menu.open = docked.matches;

  function markReadingPosition() {
    const toolbar = menu.closest(".toolbar");
    const top = Math.max(0, toolbar.getBoundingClientRect().bottom);
    // Include the gap left above a heading by the anchor scroll offset.
    const gap = parseFloat(getComputedStyle(document.documentElement).scrollPaddingTop) || 0;
    const boundary = Math.max(top, gap) + 1;
    let active = -1;
    for (let index = 0; index < headings.length; index++) {
      if (headings[index].getBoundingClientRect().top > boundary) break;
      active = index;
    }
    const previous = nav.querySelector("[aria-current]");
    const next = nav.children[active];
    if (previous === next) return;
    previous?.removeAttribute("aria-current");
    next?.setAttribute("aria-current", "location");
  }

  menu.addEventListener("toggle", () => {
    if (!menu.open) return;
    markReadingPosition();
    const current = nav.querySelector("[aria-current]");
    nav.scrollTop = current ? current.offsetTop - nav.clientHeight / 2 : 0;
  });
  window.addEventListener("scroll", () => {
    if (menu.open) markReadingPosition();
  }, {passive: true});
  menu.addEventListener("keydown", event => {
    if (event.key === "Escape" && menu.open && !docked.matches) {
      menu.open = false;
      summary.focus();
    }
  });
  function closeOutside(event) {
    if (!docked.matches && menu.open && !menu.contains(event.target)) menu.open = false;
  }
  document.addEventListener("click", closeOutside);
  document.addEventListener("focusin", closeOutside);
}

async function copyCode(event) {
  const button = event.target.closest(".copy-btn");
  if (!button) return;
  const code = button.closest(".code-block").querySelector("code");
  try {
    await navigator.clipboard.writeText(code.textContent);
    button.textContent = "Copied";
    button.dataset.status = "success";
  } catch {
    button.textContent = "Copy failed";
    button.dataset.status = "error";
  }
  clearTimeout(Number(button.dataset.timer));
  button.dataset.timer = setTimeout(() => {
    button.textContent = "Copy";
    delete button.dataset.status;
  }, 2400);
}

installThemeSelector();
installMobileMenu();
installSectionMenu();
document.documentElement.classList.add("js");
document.addEventListener("click", copyCode);

// Account for wrapping, text scaling and toolbar changes on rotation.
const toolbar = document.querySelector(".toolbar");
function measureToolbar() {
  document.documentElement.style.setProperty("--toolbar-height", toolbar.offsetHeight + "px");
}
measureToolbar();
new ResizeObserver(measureToolbar).observe(toolbar);
