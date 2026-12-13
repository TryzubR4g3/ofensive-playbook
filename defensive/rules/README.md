# Detection rules

These rules support triage of web exposure, repeated login submissions,
suspicious uploads and changes to Windows hosts. Treat a match as a lead.
Confirm it against the service owner, event timeline and approved changes.
The files are examples for local validation. The reader never loads a
policy into a sensor.

## Network monitoring and prevention

Download the [Suricata monitoring policy](suricata/monitor.rules).
Define the protected web segment in HOME_NET and confirm that the sensor
can inspect HTTP after TLS termination. Verify that local rule IDs are free.

| SID | Observation | Check before escalating |
|---|---|---|
| 9901001 | Request for the root environment file | Review the response status, returned data classification and authorized inventory checks. |
| 9901002 | Request for Git configuration | Confirm the server denies access and correlate with application logs. |
| 9901003 | Fifteen login submissions from a source within one minute | Compare with authentication failures and successful sessions. Shared gateways and integration tests can raise this alert. |

The login policy assumes a POST form at the root login route. It counts
requests. The application log establishes the outcome. Review the
[throttling controls](../techniques/login-throttling.md) and
[credential exposure guidance](../techniques/secret-handling.md).

The separate [inline IPS policy](suricata/inline-opt-in.rules) contains
two drop rules for the configuration paths. Use it only on an inline sensor
protecting sites where both resources must always be private. Validate
the monitoring policy first. After approval, replace the corresponding
alert rules with the drop rules in a staging policy. Keep login monitoring
in alert mode. Restore the monitoring policy if legitimate requests fail.

Check each file independently with a configured Suricata installation
from the repository root.

```bash
suricata -T -S defensive/rules/suricata/monitor.rules
suricata -T -S defensive/rules/suricata/inline-opt-in.rules
```

## Endpoint events

Use these Sigma rules with the Windows Security channel. Map fields to
the destination SIEM or EDR schema before enabling alerts.

- [Security log cleared](sigma/security-log-cleared.yml) matches event 1102.
  Review the subject, host and maintenance ticket. Approved log resets can
  produce this event.
- [Service installed with a temporary path](sigma/service-in-temporary-directory.yml)
  matches event 4697 with a temporary path in the service command line.
  Enable Security System Extension auditing and check the service signer,
  installer and change window. A temporary argument can also cause a match.

See [Windows event log review](../tools/windows-event-logs.md) and
[service hardening](../techniques/windows-service-hardening.md).
The service rule maps to [ATT&CK T1543.003](https://attack.mitre.org/techniques/T1543/003/)
as a review hypothesis. An installation alone does not establish intent.

## File inspection

The [YARA rules](yara/uploads.yar) flag an apparent JPEG, PNG or GIF
containing a PHP opening tag and pairs of private key delimiters in
publication artifacts. Scan isolated copies. Documentation samples, benign
metadata and test keys can match. Review the file type, provenance and
publication scope before acting. Avoid placing matched key material in logs.

```bash
yara defensive/rules/yara/uploads.yar path/to/staged-file
```

Use [upload validation and isolation](../techniques/file-upload.md) as the
primary control. A clean signature scan gives limited assurance.

## Validation

Test a synthetic Windows Security event with ID 1102 and an ordinary event
with ID 4624. Only the first should match the log clearing rule. For event
4697, compare a temporary executable location with a normal system directory.
For YARA, compare a short synthetic image header containing the opening tag
with an image header alone. Use synthetic markers for key tests.

Record the engine version, rule revision, matching sample IDs and known
false positives before promotion. Check the [Suricata HTTP keywords](https://docs.suricata.io/en/latest/rules/http-keywords.html),
[Sigma specification](https://sigmahq.io/sigma-specification/specification/sigma-rules-specification.html)
and [YARA rule syntax](https://yara.readthedocs.io/en/stable/writingrules.html).
