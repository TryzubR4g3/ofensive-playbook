# Breach & Bastion product roadmap

The static edition should help a reader find a precise reference, inspect
the original evidence and return to it later. Markdown remains the source
of truth. Readers can use the library without an account or a hosted API.

## Delivery and review

| Area | Available in this branch | Next review |
|---|---|---|
| Inventory | Shared discovery and decoding, source paths and distinct reference counts | Investigate unsupported file types when adding collections. |
| Search | Ranked local index, phrases, exact identifiers, filters and suggestions | Maintain a small set of real queries with expected top results. |
| Reading | Centered layout, wrapping, keyboard navigation, themes, text scaling and print styles | Review 200% zoom, page breaks and screen reader behavior by hand. |
| Editorial | Status and platform from case headers, duplicate titles and missing incoming references | Verify each proposed link against its source before adding it. |
| Navigation | [Glossary](glossary.md), A–Z directory and links back to citing notes | Add comparisons when several notes answer similar questions. |
| Personal library | Local collections, section notes, reading history and JSON transfer | Test backup compatibility before changing the storage schema. |
| CLI | Exact tag selection, match explanations and explicit control associations | Compare the first result for the same catalog queries on the web. |
| Distribution | Static export, contribution templates, changelog and CI checks | Confirm redistribution rights for code, notes and captures before licensing a release. |

## Repeatable checks

Follow the [quick start](user-guide.md#quick-start) from a fresh checkout.
Search for `CWE-915` and confirm that the technique on API mass assignment
is easy to find. Compare the result with
`python brain.py defense search --tag CWE-915 --type technique`.

Run `python brain.py export --check` before the browser checks. Install
`playwright-core@1.58.2` under `dist/qa/reader` with npm, set `BROWSER_PATH`
to a local Chromium browser and run `node tests/reader.cjs`. Set `PYTHON`
if the interpreter is unavailable as `python`. The test uses an isolated
profile and a loopback preview. It checks both themes at 320, 768 and
1440 CSS pixels. Set `READER_SHOTS=1` to capture the home page at each width.

Follow the [maintenance guide](defense-cli-plan.md) for catalog checks.
Keep the [detection policies](../defensive/rules/README.md) separate from
the reader. Validate each policy in staging with representative telemetry
before enabling it. Track findings and compatibility changes in the
[changelog](../CHANGELOG.md).

Use the [application audit cases](../defensive/rules/application-audit.md)
to compare Wazuh and Elastic Security alert coverage for the same decisions.
