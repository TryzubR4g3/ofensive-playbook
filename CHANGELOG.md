# Changelog

## Unreleased

### Library

- Added an alphabetical directory, links back to citing documents, source
  paths and case metadata.
- Added exact identifier and phrase search, filters, spelling suggestions,
  recent queries and access to additional results.
- Added local collections, section bookmarks, annotations, JSON backup,
  text size preferences and a focus mode.

### CLI and validation

- Unified document discovery and counted machine references separately
  from unique notes.
- Added an exact defensive tag filter and an editorial review report.
- Retained all explicit defensive references in coverage reports.
- Added browser checks and detection rule validation to CI.

### Defensive content

- Added HTTP, directory, file event and artifact checks for HTB and
  TryHackMe cases. Test the policies with offline packet replay, compiled
  Sigma queries, YARA scans and isolated Wazuh and Elastic Stack jobs.
- Added corresponding Wazuh and Elastic Security detections for seven
  application audit signals with synthetic positive and negative events.

- Added Snort 3 alerts, Wazuh Windows event rules and disabled Elastic
  Security detections. Added rule previews, engine filters, policy
  downloads and the `defense rules` command.

- Added Suricata monitoring and optional inline policies, Windows Security
  event rules in Sigma, and YARA checks for staged files.
- Added a glossary and an API permission comparison.
