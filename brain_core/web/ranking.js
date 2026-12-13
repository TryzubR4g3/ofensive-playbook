"use strict";

// Keep the index independent of the DOM so ranking can be tested offline.
const librarySearch = (() => {
  const identifier = /\b(?:cwe[- ]\d+|cve[- ]\d{4}[- ]\d{4,}|api\d+[: -]\d{4})\b/gi;
  const aliases = new Map([
    ["mfa", "multi factor authentication"], ["2fa", "two factor authentication"],
    ["sqli", "sql injection"], ["xss", "cross site scripting"],
    ["bopla", "mass assignment"], ["edr", "endpoint detection"]
  ]);

  function fold(value) {
    return value.normalize("NFKD").replace(/\p{M}/gu, "").toLowerCase();
  }

  function normalize(value) {
    return fold(value).replace(/[^\p{L}\p{N}]+/gu, " ").trim();
  }

  function prepare(item) {
    const slug = item.url.split("/").pop().replace(/\.html$/, "");
    const body = item.section === "defense" && item.type !== "index"
      ? item.text.split("## References")[0] : item.text;
    const fields = [item.title, slug, item.tags || "", body];
    const ids = new Set(fields.flatMap(field => (field.match(identifier) || []).map(normalize)));
    return {
      item, ids, title: normalize(item.title), slug: normalize(slug),
      tags: (item.tags || "").split(",").map(normalize).filter(Boolean),
      path: normalize(item.url), text: normalize(body)
    };
  }

  function parse(query) {
    const filters = [];
    const words = [];
    const quoted = [];
    const ids = [];
    const plain = query.replace(/\b(type|section|platform|status|tag|technology|engine):("[^"]+"|\S+)/gi,
      (_, key, value) => {
        filters.push([key.toLowerCase(), normalize(value)]);
        return " ";
      });
    const rest = plain.replace(identifier, value => {
      ids.push(normalize(value));
      return " ";
    }).replace(/"([^"]+)"/g, (_, phrase) => {
      quoted.push(normalize(phrase));
      return " ";
    });
    words.push(...normalize(rest).split(" ").filter(Boolean));
    return {filters, words: [...new Set(words)], quoted, ids, query: normalize(plain)};
  }

  function accepts(entry, [key, value]) {
    const {item} = entry;
    if (key === "technology" || key === "tag") return entry.tags.includes(value);
    if (key === "engine" && value === "elk") return item.engine === "elastic";
    return normalize(item[key] || "") === value;
  }

  function match(entry, query) {
    if (!query.filters.every(filter => accepts(entry, filter))) return null;
    if (!query.ids.every(id => entry.ids.has(id))) return null;
    const {title, slug, tags, path, text} = entry;
    const fields = [title, slug, ...tags, path, text];
    if (!query.quoted.every(phrase => fields.some(field => field.includes(phrase)))) return null;
    let score = 0;
    let reason = "";
    let excerpt = "";
    for (const word of query.words) {
      if (title.includes(word) || slug.includes(word)) {
        score += 6;
        reason ||= "Title";
      } else if (tags.some(tag => tag.includes(word))) {
        score += 4;
        reason ||= "Tag";
      } else if (path.includes(word)) {
        score += 2;
        reason ||= "Path";
      } else if (text.includes(word)) {
        score += 1;
        excerpt ||= word;
      } else if (aliases.has(word) && fields.some(field => field.includes(aliases.get(word)))) {
        reason = "Synonym";
      } else {
        return null;
      }
    }
    let priority = 0;
    if (query.query && [title, slug].includes(query.query)) {
      priority = 4;
      reason = "Exact title or ID";
    } else if (tags.includes(query.query)) {
      priority = 3;
      reason = "Exact tag";
    } else if (query.ids.length) {
      priority = 2;
      reason = "Identifier";
    } else if (query.query && title.includes(query.query)) {
      priority = 1;
      reason = "Title phrase";
    }
    if (query.quoted.length) {
      reason ||= "Phrase";
      excerpt ||= query.quoted[0];
    }
    return {item: entry.item, priority, score, excerpt, reason: reason || (excerpt ? "Text" : "Filter")};
  }

  function rank(entries, query) {
    if (!query.query && !query.filters.length) return [];
    return entries.map(entry => match(entry, query)).filter(Boolean)
      .sort((a, b) => b.priority - a.priority || b.score - a.score ||
        a.item.title.localeCompare(b.item.title, "en") || a.item.url.localeCompare(b.item.url));
  }

  function suggest(entries, query) {
    if (query.words.length !== 1 || query.ids.length || query.quoted.length) return "";
    const word = query.words[0];
    if (word.length < 4 || word.length > 50) return "";
    const candidates = new Set();
    for (const entry of entries) {
      if (!query.filters.every(filter => accepts(entry, filter))) continue;
      for (const term of entry.title.split(" ")) {
        if (Math.abs(term.length - word.length) <= 1) candidates.add(term);
      }
    }
    // Accept a single insertion, deletion, substitution or transposition.
    for (const term of candidates) {
      let i = 0;
      while (i < term.length && term[i] === word[i]) i++;
      const a = term.slice(i);
      const b = word.slice(i);
      if (a.slice(1) === b || b.slice(1) === a || a.slice(1) === b.slice(1) ||
          (a[0] === b[1] && a[1] === b[0] && a.slice(2) === b.slice(2))) return term;
    }
    return "";
  }

  return {prepare, parse, rank, suggest, fold};
})();

if (typeof module !== "undefined") module.exports = librarySearch;
