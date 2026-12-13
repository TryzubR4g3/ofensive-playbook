# Detection rules

These rules support triage of web exposure, repeated login submissions,
suspicious uploads and changes to Windows hosts. Treat a match as a lead.
Confirm it against the service owner, event timeline and approved changes.
The files are examples for local validation. The reader never loads a
policy into a sensor.

The [HTB and TryHackMe guide](host-cases.md) links HTTP requests, directory
changes, Kerberos events, file writes and backup contents to the original
case records. Start with the alert ID and check the evidence needed to
distinguish an incident from a legitimate administrative change.

For authentication, pricing, deletion and upload decisions, use the
[application audit guide](application-audit.md). It maps each case to
[Wazuh JSON event rules](wazuh/application-audit.xml) and the
[Elastic Security bundle](elastic/detections.ndjson).

Run `python brain.py defense rules` for the live inventory. Filter with
`--engine snort`, `--engine wazuh` or `--engine elk`. Check the local
ID namespace before importing any rule. Keep previous policies available
for rollback and review false positives before routing alerts to a queue.

| Observation | Network policy | Windows or web logs |
|---|---|---|
| Requests for configuration files | [Snort 3](snort/monitor.rules) or [Suricata](suricata/monitor.rules) | [Elastic Security](elastic/detections.ndjson) checks for a successful response |
| Repeated login submissions | [Snort 3](snort/monitor.rules) or [Suricata](suricata/monitor.rules) | Compare with authentication outcomes in application logs |
| Security log cleared | No packet evidence required | [Wazuh](wazuh/windows-security.xml), [Elastic Security](elastic/detections.ndjson) or [Sigma](sigma/security-log-cleared.yml) |
| New service references a temporary path | No packet evidence required | [Wazuh](wazuh/windows-security.xml), [Elastic Security](elastic/detections.ndjson) or [Sigma](sigma/service-in-temporary-directory.yml) |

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

## Snort 3

The [Snort 3 policy](snort/monitor.rules) uses HTTP inspection and the
normalized URI path. Check the address ranges and ensure the sensor sees
HTTP requests after TLS termination. SIDs `9902001` and `9902002` cover
the same configuration paths as Suricata. A request alone cannot establish
whether the server returned private data.

SID `9902003` uses Snort's [detection filter](https://docs.snort.org/rules/options/post/detection_filter).
It begins alerting when one source exceeds 14 matching POST requests in
60 seconds. Later requests can generate additional events. Account for
shared proxies and avoid counting alerts from two sensors as separate
requests. Check the [URI selector](https://docs.snort.org/rules/options/payload/http/uri)
against the application's route definitions.

Use the local path to your Snort 3 configuration for this syntax check.

```bash
snort -T -c /etc/snort/snort.lua -R defensive/rules/snort/monitor.rules
```

## Wazuh

The [Wazuh group](wazuh/windows-security.xml) expects decoded Windows
Security events. Review the [upstream parent rules](https://github.com/wazuh/wazuh/blob/v4.12.0/ruleset/rules/0580-win-security_rules.xml)
against the installed ruleset before testing in a staging manager.

| Local ID | Parent | Expected fields | Review |
|---|---|---|---|
| 110201 | 63103 or 60117 | Security channel and event 1102 | Confirm the log reset was authorized. The Eventlog provider can take the 63103 branch. |
| 110202 | 60103 or 60100 | Security event 4697 and `win.eventdata.serviceFileName` | Check the service executable, arguments and signer against approved installations. |

Use the [custom rule workflow](https://documentation.wazuh.com/current/user-manual/ruleset/rules/custom.html)
and a separate local XML file. Check application JSON with
[wazuh-logtest](https://documentation.wazuh.com/current/user-manual/reference/tools/wazuh-logtest.html).
For Windows events, verify the agent envelope and parent selection with
the native EventChannel decoder. Pasting an already decoded JSON alert
into the JSON decoder skips that stage.
Check for an existing active response that could act on the assigned
levels or groups. The supplied group defines no response actions.

## Elastic Security for ELK

Review the disabled [NDJSON rules](elastic/detections.ndjson) in an
isolated Kibana space. Use the [Elastic Security rule import](https://www.elastic.co/docs/solutions/security/detect-and-alert/manage-detection-rules).
Compare `rule_id` values before import to avoid replacing local work.
Keep the rules disabled while reviewing the data views and previewing
matches. Set the index patterns to match your Elastic Agent, Beats or
Logstash output.

- The Windows rules use `winlog.channel` and `event.code`. The service
  rule also needs `winlog.event_data.ServiceFileName`. Check that the
  field is mapped as a keyword and preserves backslashes for the
  [EQL comparison](https://www.elastic.co/docs/reference/query-languages/eql/eql-syntax).
- The web rule needs `url.path` and numeric `http.response.status_code`.
  Compare a synthetic 200 response on a private configuration path with
  a 403 on that path and a 200 on an ordinary page. Only the first should
  match. Check for catch-all pages before classifying a data exposure.
- Each rule runs every five minutes with a six-minute lookback when
  enabled. Check ingestion lag, duplicates and maintenance windows first.

## Sigma endpoint events

Use the Windows Security channel for the two rules below and the
[directory rules](host-cases.md#directory-audit-events). Route the
[file event rules](host-cases.md#file-creation-and-overwrite-events)
to the appropriate Linux or Windows source. Map fields to the destination
SIEM or EDR schema before enabling alerts.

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
Use the [release checks](yara/exposure.yar) for configuration files,
database exports and backups.

```bash
yara defensive/rules/yara/uploads.yar path/to/staged-file
```

Use [upload validation and isolation](../techniques/file-upload.md) as the
primary control. A clean signature scan gives limited assurance.

## Validation

The **Test SIEM policies** workflow runs on changes to the Wazuh and
Elastic policies or their test inputs in `tests/siem/`. The
[maintenance guide](../../docs/defense-cli-plan.md#detection-tests)
describes the isolation boundary and the expected alerts.

Test a synthetic Windows Security event with ID 1102 and an ordinary event
with ID 4624. Only the first should match the log clearing rule. For event
4697, compare a temporary executable location with a normal system directory.
For YARA, compare a short synthetic image header containing the opening tag
with an image header alone. Use synthetic markers for key tests.

Record the engine version, rule revision, matching sample IDs and known
false positives before promotion. Check the [Suricata HTTP keywords](https://docs.suricata.io/en/latest/rules/http-keywords.html),
[Sigma specification](https://sigmahq.io/sigma-specification/specification/sigma-rules-specification.html)
and [YARA rule syntax](https://yara.readthedocs.io/en/stable/writingrules.html).
