# Security glossary

## Authorization

Authorization determines which actions an identity may perform. A service
can permit a user to edit a record while reserving specific fields for
administrators. Compare [function-level authorization](../defensive/techniques/api-function-authorization.md)
with [property-level permissions](../defensive/techniques/api-mass-assignment.md).

## Control and evidence

A control protects a security property. Evidence records what happened
during a particular observation. A log entry can establish that a request
arrived. A separate state check establishes whether a change persisted.
See [evidence handling](../defensive/techniques/evidence-handling.md).

## Detection and prevention

An intrusion detection system (IDS) reports observations. An inline intrusion
prevention system (IPS) can enforce a traffic policy. Endpoint detection and
response (EDR) products collect and analyze events on hosts. Review the
[detection rules](../defensive/rules/README.md) for examples and prerequisites.

## Identifiers and standards

| Reference | What it describes | How to use it |
|---|---|---|
| [CWE](https://cwe.mitre.org/about/index.html) | A weakness class | Identify the root cause. |
| [CVE](https://www.cve.org/) | A specific vulnerability record | Check product versions and advisory applicability. |
| [OWASP API Security](https://owasp.org/API-Security/) | API risk categories | Record the edition and the affected permission boundary. |
| [OWASP ASVS](https://asvs.owasp.org/) | Verification requirements | Cite the requirement and its version alongside the evidence. |
| [MITRE ATT&CK](https://attack.mitre.org/) | Observed adversary behavior | Document the observation that supports the mapping. |

## Comparing two API controls

| Question | Operation permissions | Property permissions |
|---|---|---|
| What decision is required? | May this role invoke the operation? | Which fields may this role change? |
| Which record helps? | Permission matrix by method and route | Write schema and persisted state |
| Which outcome needs checking? | Denied operations have no side effects | Protected fields retain authorized values |

Follow the [API security review](../defensive/playbooks/api-security-review.md)
to check both decisions.
