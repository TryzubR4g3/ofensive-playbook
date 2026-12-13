# Detection guide for HTB and TryHackMe cases

Use the linked case to understand the observation and the rule ID to
find a candidate alert. The lab tests use synthetic records. The routes,
event fields and file markers below describe the test conditions. The
original cases may have different paths or no audit trail at all.
Sigma and Elastic IDs are abbreviated to their first eight characters.

## HTTP requests

Compare the [Snort 3](snort/monitor.rules) and
[Suricata](suricata/monitor.rules) alerts at a point with visible HTTP.
Check the destination, request time, response status and bytes returned.
A denied request can still trigger every alert in this table.

| Case | Snort / Suricata | Signal and follow-up |
|---|---|---|
| [Borderlands](../../offensive/writeups/TRY/Hard/Borderlands.md) and [Chronicle](../../offensive/writeups/TRY/Easy/chronicle.md) | `9902004` / `9901004` | A request for Git HEAD or index metadata warrants a check of the deployment manifest. Identify authorized repository scans. |
| [MonitorsFour](../../offensive/writeups/HTB/Easy/MonitorsFour.md) and [LazyAdmin](../../offensive/writeups/TRY/Easy/lazyadmin.md) | `9902005` / `9901005` | Check whether a requested SQL export, including a compressed copy, belongs in the public download area. Compare its digest with the release inventory. |
| [RootMe](../../offensive/writeups/TRY/Easy/rrootme.md) and [Gallery](../../offensive/writeups/TRY/Easy/gallery666.md) | `9902006` / `9901006` | A request for a script under an uploads directory can follow a file write. Correlate the resolved path with the file event and server handler. |
| [Dav](../../offensive/writeups/TRY/Easy/bsidesgtdav.md) | `9902007` / `9901007` | Verify whether the WebDAV service accepted a script write and whether the authenticated identity had publishing rights. |
| [Thompson](../../offensive/writeups/TRY/Easy/bsidesgtthompson.md) | `9902008` / `9901008` | Compare a Tomcat Manager upload request with the release window, operator and approved package digest. |
| [MonitorsFour](../../offensive/writeups/HTB/Easy/MonitorsFour.md) | `9902009` / `9901009` | Check container creation requests against the daemon event log and expected orchestration identity. Routine deployments can match. |

Keep these signals in monitoring mode. The [optional inline policy](suricata/inline-opt-in.rules)
only covers the two private configuration paths described in the
[review guide](README.md).

## Directory audit events

Collect Windows Security events from the relevant domain controllers.
Verify directory change auditing and the object's audit settings for
event 5136. Keep the original field names and values when mapping
[Wazuh](wazuh/directory-security.xml) and
[Elastic Security](elastic/detections.ndjson) events.
Compare the same event across engines before counting distinct incidents.

| Case and Sigma rule | Wazuh / Elastic | Required evidence and review |
|---|---|---|
| [Logging](../../offensive/writeups/HTB/Medium/Logging.md) · [Key credential](sigma/key-credential-added.yml) `15abb168` | `110221` / `fb44a283` | Event 5136 records a value added to `msDS-KeyCredentialLink` with operation `%%14674`. Match the writer and object to approved device enrollment. A removal should stay quiet. |
| [Attacktive Directory](../../offensive/writeups/TRY/Medium/attacktivedirectory.md) · [Preauthentication](sigma/kerberos-no-preauth.yml) `10422e31` | `110222` / `201732e7` | Event 4768 with status `0x0` and `PreAuthType` equal to `0` indicates successful issuance without preauthentication. Verify the account exception and source host. |
| [Checkpoint](../../offensive/writeups/HTB/Medium/Checkpoint.md) and [Soupedecode](../../offensive/writeups/TRY/Easy/soupedocde01.md) · [Service ticket](sigma/kerberos-rc4-service-ticket.yml) `6731d128` | `110223` / `c09041c0` | Event 4769 with status `0x0` and `TicketEncryptionType` equal to `0x17` identifies RC4 use. Check legacy service requirements and the requester's usual ticket volume. |

## File creation and overwrite events

Route file creation and overwrite records to the appropriate Sigma
`file_event` source. Preserve the full `TargetFilename`, host, process and
actor. A file read alone cannot establish that the file changed.

- [Wreath](../../offensive/writeups/TRY/Networks/Easy/Wreath.md) ·
  [Windows backup names](sigma/registry-backup-file.yml) `27b26087`.
  Check whether the named backup files came from an authorized job.
  Review destination permissions before examining sensitive contents.
- [Silentium](../../offensive/writeups/HTB/Easy/Silentium.md) ·
  [Root SSH authorization](sigma/root-ssh-authorization.yml) `47d78b2b`.
  Compare the key fingerprints with the provisioning inventory and
  verify the change window.
- [MakeSense](../../offensive/writeups/HTB/Medium/MakeSense.md) and
  [Vulnversity](../../offensive/writeups/TRY/Easy/vulnversity.md) ·
  [Upload script](sigma/web-upload-script.yml) `b4ce4af0`.
  Check whether the web process created a script under an uploads
  directory. Confirm that the storage location disallows execution.

## Release and backup inspection

Run [YARA](yara/exposure.yar) on isolated, extracted copies. Use the
artifact digest, location and rule name for triage. Keep matched data
out of tickets and logs. Examples and redacted templates can match.

| Case | YARA rule | What to verify |
|---|---|---|
| [MakeSense](../../offensive/writeups/HTB/Medium/MakeSense.md) | `BB_WordPress_Database_Config` | Check whether WordPress database settings belong in the publication artifact. |
| [Daily Bugle](../../offensive/writeups/TRY/Hard/dailybugle.md) | `BB_Joomla_Database_Config` | Review Joomla configuration fields against the release allowlist. |
| [Enigma](../../offensive/writeups/HTB/Easy/Enigma.md) | `BB_SQL_Account_Export` | Verify whether the SQL account fields contain actual records or only sample data. |
| [Kobold](../../offensive/writeups/HTB/Easy/Kobold.md) and [DevArea](../../offensive/writeups/HTB/Medium/DevArea.md) | `BB_Unix_Shadow_Export` | Check backup scope and access controls for a root password record with aging fields. |
| [Anonforce](../../offensive/writeups/TRY/Easy/bsidesgtanonforce.md) | `BB_Armored_PGP_Private_Key` | Check the provenance of the paired OpenPGP delimiters. A marker match cannot establish that a private key is usable. |
