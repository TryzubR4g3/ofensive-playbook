"""Run compiled Sigma selections and native YARA against inert fixtures."""

import re
import sqlite3
import tempfile
from pathlib import Path
from subprocess import PIPE, run

from sigma.backends.sqlite import sqliteBackend
from sigma.collection import SigmaCollection
from yaml import safe_load

from siem.samples import windows_events

RULES = Path(__file__).resolve().parents[1] / "defensive" / "rules"
SECURITY = {
    "110201": "security-log-cleared",
    "110202": "service-in-temporary-directory",
    "110221": "key-credential-added",
    "110222": "kerberos-no-preauth",
    "110223": "kerberos-rc4-service-ticket",
}


def sigma_samples():
    """Label records independently of the generated SQLite expressions."""
    for channel, event, data, expected, _ in windows_events():
        yield ("windows", channel.lower()), {
            "EventID": int(event), **data,
        }, SECURITY.get(expected)
    files = [
        ("linux", "/srv/uploads/image.phtml", "web-upload-script"),
        ("linux", "/srv/uploads/sample.php", "web-upload-script"),
        ("linux", "/srv/uploads/photo.php.jpg", None),
        ("linux", "/srv/template.php", None),
        ("linux", "/root/.ssh/authorized_keys", "root-ssh-authorization"),
        ("linux", "/root/.ssh/authorized_keys.old", None),
        ("linux", "/home/demo/.ssh/authorized_keys", None),
        ("windows", r"C:\Test\SAM.bak", "registry-backup-file"),
        ("windows", r"C:\Test\system.bak", "registry-backup-file"),
        ("windows", r"C:\Test\security.bak", "registry-backup-file"),
        ("windows", r"C:\Test\filesystem.bak", None),
        ("windows", r"C:\Test\SAM.bak.txt", None),
    ]
    for product, target, expected in files:
        yield (product, "file_event"), {"TargetFilename": target}, expected


def check_events():
    """Route by log source, then execute pySigma's SQL in memory."""
    samples = list(sigma_samples())
    policies = sorted((RULES / "sigma").glob("*.yml"))
    assert {p.stem for p in policies} == {tag for _, _, tag in samples if tag}
    columns = sorted({key for _, row, _ in samples for key in row})
    schema = ", ".join(f"{key} COLLATE NOCASE" for key in columns)
    params = ", ".join("?" for _ in columns)
    with sqlite3.connect(":memory:") as db:
        db.execute(f"CREATE TABLE logs (sample INTEGER, {schema})")
        for path in policies:
            text = path.read_text(encoding="utf-8")
            source = safe_load(text)["logsource"]
            channel = source.get("service") or source["category"]
            stream = source["product"], channel
            db.execute("DELETE FROM logs")
            for number, (kind, row, _) in enumerate(samples):
                if kind == stream:
                    db.execute(f"INSERT INTO logs VALUES (?, {params})",
                               [number, *(row.get(k) for k in columns)])
            queries = sqliteBackend().convert(SigmaCollection.from_yaml(text))
            assert len(queries) == 1
            hits = [record[0] for record in db.execute(queries[0])]
            expected = [n for n, (_, _, name) in enumerate(samples)
                        if name == path.stem]
            assert sorted(hits) == expected, (path, queries, hits, expected)
            print("Sigma", path.stem, "matched", hits)
    print(f"Sigma: {len(policies)} rules, {len(samples)} events")


def check_files():
    """Require the exact set of native YARA matches for each fragment."""
    samples = [
        (b"GIF89a <?php", "BB_PHP_In_Image_Upload"),
        (b"GIF89a sample", None),
        (b"<?php", None),
        (b"-----BEGIN PRIVATE KEY-----\nTEST\n-----END PRIVATE KEY-----",
         "BB_Private_Key_In_Public_Artifact"),
        (b"-----BEGIN PRIVATE KEY-----", None),
        (b"<?php define('DB_NAME', define('DB_USER', define('DB_PASSWORD',",
         "BB_WordPress_Database_Config"),
        (b"<?php define('DB_NAME', define('DB_USER',", None),
        (b"class JConfig { $user = $password = $db =",
         "BB_Joomla_Database_Config"),
        (b"class Example { $user = $password = $db =", None),
        (b"INSERT INTO demo_users (user_login, user_pass)",
         "BB_SQL_Account_Export"),
        (b"INSERT INTO demo_users (username, color)", None),
        (b"root:$6$SYNTHETIC$TEST:10000:0:99999:7:::",
         "BB_Unix_Shadow_Export"),
        (b"root:x:0:0:example:/root:/bin/false", None),
        (b"-----BEGIN PGP PRIVATE KEY BLOCK-----\nTEST\n"
         b"-----END PGP PRIVATE KEY BLOCK-----", "BB_Armored_PGP_Private_Key"),
        (b"-----BEGIN PGP PRIVATE KEY BLOCK-----", None),
    ]
    policies = sorted((RULES / "yara").glob("*.yar"))
    names = {name for policy in policies for name in re.findall(
        r"^rule (\w+)", policy.read_text(encoding="utf-8"), re.MULTILINE
    )}
    assert names == {name for _, name in samples if name}
    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp) / "sample"
        for number, (data, expected) in enumerate(samples):
            path.write_bytes(data)
            result = run(["yara", *map(str, policies), str(path)],
                         text=True, stdout=PIPE, check=True)
            matches = [line.split()[0] for line in result.stdout.splitlines()]
            assert matches == ([expected] if expected else []), (
                number, matches, expected
            )
            if matches:
                print("YARA", expected, "matched", number)
    print(f"YARA: {len(names)} rules, {len(samples)} fragments")


if __name__ == "__main__":
    check_events()
    check_files()
