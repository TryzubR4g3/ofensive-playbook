"""Synthetic audit decisions and independent expected rule identifiers."""

APPLICATIONS = (
    ("mfa.session", "mfa", "pending", "verified", "110211",
     "cca7f8d7-7f34-4a63-891c-87b8de1c46e1"),
    ("mfa.challenge", "subject", "mismatch", "match", "110212",
     "866eef4a-23c1-476e-98ad-25129ab07b9f"),
    ("password.reset", "subject", "mismatch", "match", "110213",
     "71af97c2-b200-4625-96b5-634c6ba535fa"),
    ("cart.purchase", "discount_source", "client", "server", "110214",
     "60a5ccf7-3937-419b-b0c6-551d0609e6d6"),
    ("account.delete", "permission", "denied", "granted", "110215",
     "ea66a981-450e-40aa-8717-32632845d243"),
    ("product.update", "permission", "denied", "granted", "110216",
     "b18dd963-a0d8-4353-94fc-3297d6a75f50"),
    ("avatar.store", "file_class", "directory_override", "image", "110217",
     "4fe6d18b-3144-4c06-b168-4d37bc7a21d4"),
)
CLEARED = "ce1134b4-13d1-46cf-a377-3e4c85d98e5d"
SERVICE = "75c82187-91ab-48c1-adef-1748e62aa6ee"
WEB = "5a43346b-ce1e-49d5-bc96-b7ec8a493b10"
WINDOWS = (
    ("Security", "1102", "", "110201", CLEARED),
    ("Security", "4624", "", None, None),
    ("System", "1102", "", None, None),
    ("Security", "4697", r"C:\WINDOWS\Temp\sample.exe", "110202", SERVICE),
    ("Security", "4697", r"C:\AppData\Local\Temp\a.exe", "110202", SERVICE),
    ("Security", "4697", r"C:\Windows\System32\sample.exe", None, None),
    ("Security", "4697", r"C:\Windows\Templates\sample.exe", None, None),
    ("Security", "4697", "", None, None),
)


DIRECTORY = (
    ("5136", "AttributeLDAPDisplayName", "msDS-KeyCredentialLink",
     "description", "OperationType", "%%14674", "%%14675", "110221",
     "fb44a283-b80b-482f-b15b-183f8f07d4f5"),
    ("4768", "PreAuthType", "0", "2", "Status", "0x0", "0x18", "110222",
     "201732e7-a4ab-4c20-81d0-a6ffdf3725e5"),
    ("4769", "TicketEncryptionType", "0x17", "0x12", "Status", "0x0",
     "0x7", "110223", "c09041c0-8453-496b-8d85-ed129f59f240"),
)


def windows_events():
    """Share native event field names and labels across all three engines."""
    for channel, event, service, wazuh, elastic in WINDOWS:
        fields = {"ServiceFileName": service} if service else {}
        yield channel, event, fields, wazuh, elastic
    for row in DIRECTORY:
        code, key, value, normal, gate, yes, no, wazuh, elastic = row
        fields = {key: value, gate: yes}
        yield "Security", code, fields, wazuh, elastic
        yield "Security", code, {key: normal, gate: yes}, None, None
        yield "Security", code, {key: value, gate: no}, None, None
        yield "Security", code, {gate: yes}, None, None
        yield "System", code, fields, None, None


def application_events():
    """Yield a positive and four controls for every application decision."""
    for action, field, bad, normal, wazuh, elastic in APPLICATIONS:
        event = {"schema": "audit-v1", "action": action,
                 "outcome": "success", field: bad}
        yield action, event.copy(), wazuh, elastic
        yield action + "-normal", {**event, field: normal}, None, None
        yield action + "-blocked", {**event, "outcome": "failure"}, None, None
        yield action + "-other", {**event, "schema": "other"}, None, None
        del event[field]
        yield action + "-unknown", event, None, None
