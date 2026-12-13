# Contributing to Breach & Bastion

Start with a small correction, a source citation or a defensive reference.
Open an issue for changes to the information architecture or search behavior.
State which reader task is affected and include a reproduction using
synthetic data.

## Document review

Read the [file conventions](CONVENTIONS.md) and the complete source before
editing a case. Keep quotations, code and captures intact. Cite the section
that supports a conclusion. Distinguish the observed result from a suggested
mitigation and state what a reviewer should verify. Record the origin and
reuse terms of any new third-party material.

For a defensive rule, include the required telemetry, a synthetic positive
and negative example, possible false positives and the rule revision.
Keep blocking policies in a separate opt-in file. Use the
[detection rules](defensive/rules/README.md) as a reference.

## Application changes

Use Python's standard library for the CLI and static export. Follow PEP 8.
Keep repository access, document metadata, command presentation and browser
behavior separate. Document public interfaces in English. Include a focused
regression test when fixing a reproducible defect. Confirm the result in
both themes at a narrow and a wide viewport for reader changes.

## Checks before submitting

```bash
python brain.py check --editorial
python brain.py defense check
python brain.py lint --all
python brain.py export --check
python -m unittest discover -s tests
```

Include the affected paths, checks performed and any limitations in your
pull request. Use the [security policy](SECURITY.md) for private reports.
