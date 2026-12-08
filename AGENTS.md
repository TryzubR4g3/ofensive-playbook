# Repository instructions

## Language and source preservation

- Write all repository prose in English. This includes writeups, documentation, note titles, CLI help, diagnostics and examples.
- Proofread the English in every section of each writeup you review, including headings, explanations, lists and captions. Do this for every review, normalization or catalog extraction task. Correct spelling, grammar, punctuation and word choice, and check technical terms and product names for correct spelling and consistent capitalization.
- Copyedit in place. Keep the original phrasing, headings, sequence, and level of detail wherever they are clear. Make the smallest edits needed for English, clarity, and technical accuracy. When a passage needs more explanation, add a short sentence that explains the purpose of the step or what the evidence means. Preserve every original observation and technical fact.
- Write the entire writeup as a clear teaching guide, including the report overview, headings, captions, and conclusion. Use the imperative for routine lab steps and evidence checks. State observations and results directly. Reserve first person for an observation or decision that depends on the writer's perspective. Avoid repetitive openings such as "I signed in" and editorial narration such as "the author reports."
- When the author says the lab is complete, state the completion directly and use `Documented`. Use a specific result heading or `Lab completion`. Never label it `Reported outcome` or qualify the completion with requests for separate proof.
- Keep commentary beside captures focused on what happened and why it matters. If a password reset used a newly generated token, describe that directly. Preserve the captures verbatim and mention differences between tokens, timestamps, or other transient values only when they matter to the case.
- Preserve every original step, explanation, command, script, output, screenshot, link and result in the visible body of the writeup. Keep code, captures and quoted material verbatim. Keep the lab record in ordinary Markdown.
- Use [Ra](writeups/TRY/Hard/Ra.md) as the presentation reference. Choose headings, numbered sections and a table of contents to fit the material in each writeup. Preserve the original observations and evidence in the sections where they belong.
- Preserve the purpose of each original heading. Keep a clear action heading such as `Let's map the surface` when the section explains how the attack surface was identified. Use short paragraphs and blank lines around lists and fenced blocks. Place a brief explanation beside each observation so readers can tell what the evidence shows and why it matters.
- Use inline code for parameter names and identifiers. Label fenced blocks according to what they contain. Use `text` for captured URLs and raw output, and the relevant language label for source code. Preserve the captured contents verbatim.
- When a case includes a recorded payload, preserve it verbatim with the case evidence. Explain the affected trust boundary, the observed result, and the defensive control supported by the evidence. Preserve any technical uncertainty the author explicitly notes.
- Extract both offensive analysis and defensive guidance for every reviewed writeup. Check the existing notes for the vulnerability, attack surface, trust boundary, prerequisites, evidence, and impact, as well as detection, mitigations, regression checks, and analysis tools. Add missing coverage and link it from the writeup. Keep recorded attack commands, payloads, and outcomes with the original evidence.
- Use `Limited detail` for a placeholder or for a lab that stops before the author records an outcome. Describe the last recorded step directly. Do not invent missing steps or outcomes.

## Writeup coverage and handoff

- Read [CONVENTIONS.md](CONVENTIONS.md) before each writeup or catalog task. Apply the sections relevant to the files being edited, including the report format, naming and links.
- Before rewriting any part of a writeup, read the author's full record from start to finish, including the surrounding prose, requests, responses and results. Establish what happened in each section and use the exact technical term supported by the evidence when choosing a heading or explanation.
- Read and edit one writeup at a time. Apply the conventions by hand after reviewing the case in context. Correct the English and Markdown where needed, then complete the applicable catalog review and extraction in the same pass.
- Reread the complete edited writeup line by line before marking it complete. Check every title, heading, caption, list item, and sentence beside a capture for spelling, grammar, capitalization, and technical clarity. Confirm that the prose teaches the reader, that completed outcomes are stated directly, and that captured material remains verbatim.
- Review each diff against the relevant conventions before moving to the next writeup. Confirm that every section has been proofread, that the edits preserve all original information and visible evidence, and that related notes are linked. Use read-only checks to verify formatting, links and coverage across the repository.
- Use the platform-specific directory and the case name. PortSwigger Web Security Academy writeups belong under `writeups/PortSwigger/`. Keep existing filenames unless a rename is part of the task.
- For a new or updated writeup, check its platform's entry in `brain defense audit` and validate its defensive references with `brain defense check`.
- Check Git status for new files before reporting completion. Describe local, tracked and published work accurately. When a group such as PortSwigger is the focus, list the files or link the directory and report that group's coverage explicitly.

## Repository map and extraction

| Location | Role |
|---|---|
| `writeups/<platform>/` | Case records, with observations, raw commands, requests, payloads, outputs and outcomes in their original context |
| `scripts/<function>/` | Source code inventory and exact standalone extracts with native file extensions |
| `tools/` | Existing reference notes grouped by tool domain |
| `techniques/` | Existing technical notes grouped by subject or platform |
| `playbooks/` | Existing workflow notes grouped by phase |
| `exploits/` | Existing vulnerability, lab and exploit references |
| `payloads/` | Existing payload references by type, including SQL and XSS |
| `privesc/` | Existing Linux and Windows privilege-escalation references |
| `defense/techniques/` | Reusable notes on vulnerability classes, trust boundaries, detection and mitigations |
| `defense/playbooks/` | Reusable review workflows, diagnostic checks and regression procedures |
| `defense/tools/` | Analysis tool workflows and defensive command references |
| `brain_core/` | CLI implementation, catalog loading, audits and advisory retrieval |
| `docs/`, `tests/`, `.github/workflows/` | Maintenance documentation, regression tests and CI |

For each writeup, link the relevant notes from both parts of the review. Put
offensive analysis under `techniques/`. Explain the underlying vulnerability,
the signal that exposed it, and the difference between the observed impact
and any prerequisites for further impact. Record a reusable control or
detection signal under `defense/techniques/`, a repeatable defensive check
under `defense/playbooks/`, and a diagnostic command or analysis workflow
under `defense/tools/`. Keep case-specific attack records and their exact
commands in the source writeup.

When reviewing embedded code, identify the original case, language, purpose,
and whether the text is source code, a fragment, a transcript, or an external
reference. Group [the source code inventory](scripts/README.md) by function.
Copy eligible standalone code verbatim with its native extension and record
its provenance. Preserve all code and captures in the original writeup.

The legacy commands use the directory map in `brain_core/legacy.py` and
the topic definitions in `brain_core/legacy_topics.py`. The catalog loader
reads the three `defense/` subdirectories. The coverage audit scans all of
`writeups/`, including PortSwigger.

## CLI

- Keep `brain.py` as a thin entry point. Put CLI parsing and display in `brain_core/cli.py`. Keep Markdown parsing, catalog ranking, writeup auditing and advisory retrieval separate from CLI output.
- Give every catalog note a unique kebab-case ID and meaningful English labels and keywords. Link related defensive notes with relative paths.
- Run `python brain.py defense check` and `python -m unittest discover -s tests` after changing catalog notes, writeup metadata or CLI behavior. See [CONVENTIONS.md](CONVENTIONS.md) for Markdown layout and [README.md](README.md) for command examples.

## Documentation

- Update the GitHub-facing [README](README.md) in the same change as user-visible CLI behavior, repository layout or writeup coverage. Keep flags and examples consistent with the implemented commands.
- Use [CONVENTIONS.md](CONVENTIONS.md) for file formats and the [maintenance guide](docs/defense-cli-plan.md) for architecture, dated audit results and verification procedures.
- Keep all new prose in English. Check relative Markdown links and validate command examples from the repository root. Use the CLI audit for live counts. Label any saved counts with their scope and date.
