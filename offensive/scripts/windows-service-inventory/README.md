# Windows service inventory

Registry inspection for service wrappers and the SOAP requests that drove a
monitoring service. The first script answers "what starts this binary"; the other
two show why the same interface could run a second command.

| File | Language | Source writeup | Recorded purpose |
|---|---|---|---|
| [find-nssm-services.ps1](find-nssm-services.ps1) | PowerShell | [Overwatch](../../writeups/HTB/Medium/Overwatch.md) | Walks `HKLM:\SYSTEM\CurrentControlSet\Services` and prints the name and image path of every service whose path contains `nssm`, which exposes wrapper-managed services. |
| [overwatch-soap-killprocess.ps1](overwatch-soap-killprocess.ps1) | PowerShell | [Overwatch](../../writeups/HTB/Medium/Overwatch.md) | Sends a `KillProcess` SOAP request for `notepad` with the `IMonitoringService/KillProcess` action and checks that the process disappears. |
| [overwatch-soap-command-injection.ps1](overwatch-soap-command-injection.ps1) | PowerShell | [Overwatch](../../writeups/HTB/Medium/Overwatch.md) | Repeats the request with `notepad;type C:\Users\Administrator\Desktop\root.txt` as the process name, so the service shell runs a second command after the process call. |

The two SOAP scripts differ only in the `processName` value and the response
handling: the first prints a fixed message, the second returns the command output
through `Invoke-RestMethod`. Both post to `http://localhost:8000/MonitorService`.

## Related

- [Windows service and task hardening](../../../defensive/techniques/windows-service-hardening.md)
- [Windows event log review](../../../defensive/tools/windows-event-logs.md)
