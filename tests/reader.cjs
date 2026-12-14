// Run against the exported files with an isolated browser profile.
const assert = require("node:assert/strict");
const path = require("node:path");
const {spawn} = require("node:child_process");
const {once} = require("node:events");
const {chromium} = require(path.resolve("dist/qa/reader/node_modules/playwright-core"));
const ranking = require("../brain_core/web/ranking.js");

const sample = [
  {title: "Résumé", url: "one.html", text: "CWE-79", tags: "API"},
  {title: "Other", url: "two.html", text: "CWE-798", tags: "review"}
].map(item => ranking.prepare({...item, section: "defense", type: "technique"}));
for (const query of ["resume", "CWE-79", 'type:technique "résumé"', "tag:api"]) {
  assert.deepEqual(ranking.rank(sample, ranking.parse(query)).map(hit => hit.item.url), ["one.html"]);
}

// Read the examples from the exported guide so they cannot drift from the index.
async function checkDocumentedQueries(page) {
  const cells = await page.locator("article table td:last-child code").allTextContents();
  const queries = cells.filter(text => ranking.parse(text).filters.length);
  assert(queries.length, "No browser queries found in the README");
  for (const query of queries) {
    await page.fill("#q", query);
    await page.locator(".result-status").filter({hasText: /match|unavailable/i}).waitFor();
    assert(await page.locator("#matches a").count(), "No results for " + query);
    await page.keyboard.press("Escape");
  }
}

async function run() {
  const server = spawn(process.env.PYTHON || "python", ["-B", "-c",
    "from pathlib import Path; from brain_core.preview import serve; serve(Path('dist/brain'), 0)"]);
  server.stderr.resume();
  let browser;
  try {
    const [ready] = await once(server.stdout, "data", {signal: AbortSignal.timeout(15000)});
    const url = ready.toString().match(/http:\/\/127\.0\.0\.1:\d+\//)[0];
    browser = await chromium.launch({executablePath: process.env.BROWSER_PATH});
    const page = await browser.newPage();
    page.setDefaultTimeout(5000);
    const errors = [];
    page.on("pageerror", error => errors.push(error.message));
    await page.route("**/*", route => route.request().url().startsWith(url)
      ? route.continue() : route.abort());
    await page.goto(url + "README.html");
    await checkDocumentedQueries(page);
    for (const width of [320, 768, 1440]) {
      await page.setViewportSize({width, height: 900});
      for (const mode of ["dark", "light"]) {
        await page.goto(url);
        await page.selectOption("#theme", mode);
        await page.getByText("Browse detection rules", {exact: false}).first().click();
        if (process.env.READER_SHOTS && mode === "dark") {
          await page.screenshot({path: "dist/qa/detections-" + width + ".png"});
        }
        await page.locator('.engines a[href$="wazuh/index.html"]').click();
        assert.equal(await page.locator(".rule-list li").count(), 12);
        if (width === 320 && mode === "dark") {
          await page.locator('.rule-list a[href$="110211.html"]').click();
          await page.getByRole("link", {name: "Case evidence"}).click();
          await page.waitForURL("**/application-audit.html");
          assert.equal(await page.locator("article table tbody a").count(), 7);
          await page.goBack();
          await page.goBack();
          await page.locator('.rule-list a[href$="110221.html"]').click();
          await page.getByRole("link", {name: "HTB and TryHackMe cases"}).click();
          await page.waitForURL("**/host-cases.html");
          assert.equal(await page.locator('article a[href$="/Logging.html"]').count(), 1);
          assert.equal(await page.locator('article a[href$="/Wreath.html"]').count(), 1);
          assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
          await page.goBack();
          await page.goBack();
        }
        await page.locator('.rule-list a[href$="110202.html"]').click();
        await page.waitForURL("**/wazuh/110202.html", {waitUntil: "load"});
        assert.match(await page.innerText("pre code"), /serviceFileName/);
        assert.equal(await page.locator("a[download]").getAttribute("href"), "windows-security.xml");
        const overflow = await page.evaluate(() => [...document.querySelectorAll("html, body *")]
          .filter(node => node.clientWidth && node.scrollWidth > node.clientWidth + 1 &&
            node.matches("html, pre, .wrap, .prose, nav, .code-block"))
          .map(node => [node.tagName, node.className, node.scrollWidth, node.clientWidth]));
        assert.deepEqual(overflow, [], JSON.stringify({width, mode, overflow}));
        await page.fill("#q", "engine:elk 4697");
        await page.locator("#matches a").first().waitFor();
        assert.equal(await page.locator("#matches a").count(), 1);
        await page.locator("#matches a").first().click();
        assert.equal(await page.locator("a[download]").getAttribute("href"), "detections.ndjson");
        await page.goto(url);
        await page.keyboard.press("Control+k");
        await page.fill("#q", "CWE-915 type:technique");
        await page.locator("#matches a").first().waitFor();
        await page.keyboard.press("ArrowDown");
        await page.keyboard.press("Enter");
        await page.waitForURL("**/api-mass-assignment.html");
        assert.equal(await page.locator("html").getAttribute("data-theme"), mode);
        assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
        await page.goto(url + "CONVENTIONS.html");
        await page.evaluate(() => {
          document.querySelector("pre code").textContent = "sample".repeat(150);
          // Test the copy handler without replacing the user's clipboard.
          Object.defineProperty(navigator, "clipboard", {
            value: {writeText: async value => { window.copiedText = value; }}
          });
        });
        assert(await page.evaluate(() => [...document.querySelectorAll("pre,html")].every(
          node => node.scrollWidth <= node.clientWidth + 1)));
        await page.locator(".copy-btn").first().click();
        assert.equal(await page.evaluate(() => window.copiedText), "sample".repeat(150));
        if (width === 1440) {
          await page.locator(".section-menu nav a").first().click();
          assert(await page.evaluate(() => document.activeElement.matches("h2")));
        }
        if (process.env.READER_SHOTS && mode === "dark") {
          await page.goto(url);
          await page.screenshot({path: "dist/qa/library-" + width + ".png"});
        }
      }
    }
    await page.goto(url + "defensive/techniques/api-mass-assignment.html");
    await page.click(".personal");
    await page.fill('[name="note"]', "Check ownership");
    await page.click("#annotation button");
    await page.keyboard.press("Escape");
    await page.reload();
    await page.click(".personal");
    assert.match(await page.innerText("#bookmarks"), /Check ownership/);
    const [backup] = await Promise.all([page.waitForEvent("download"), page.click("#backup")]);
    await page.click("#bookmarks button");
    await page.setInputFiles("#backup-file", await backup.path());
    await page.locator("#bookmarks button").waitFor();
    assert.match(await page.innerText("#bookmarks"), /Check ownership/);
    await page.click("#bookmarks button");
    await page.keyboard.press("Escape");
    await page.fill("#q", "api");
    await page.click("#more");
    assert((await page.locator("#matches a").count()) > 25);
    await page.keyboard.press("Escape");
    assert(await page.locator("#results").isHidden());
    assert.deepEqual(errors, []);
    console.log("Reader checks passed at 320, 768 and 1440 px in both themes.");
  } finally {
    server.kill();
    await browser?.close();
  }
}

run().catch(error => { console.error(error); process.exitCode = 1; });
