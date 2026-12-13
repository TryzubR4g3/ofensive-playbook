"""Check the defensive rules with optional engines in the Linux CI job."""

import tempfile
from pathlib import Path
from subprocess import run

from sigma.collection import SigmaCollection
from yaml import safe_load

RULES = Path(__file__).resolve().parents[1] / "defensive" / "rules"


def check_events() -> None:
    """Parse Sigma and check field selection against synthetic event pairs."""
    samples = {
        "security-log-cleared": ({"EventID": 1102}, {"EventID": 4624}),
        "service-in-temporary-directory": (
            {"EventID": 4697, "ServiceFileName": r"C:\Windows\Temp\demo.exe"},
            {"EventID": 4697, "ServiceFileName": r"C:\Windows\demo.exe"},
        ),
    }
    for path in sorted((RULES / "sigma").glob("*.yml")):
        text = path.read_text(encoding="utf-8")
        collection = SigmaCollection.from_yaml(text)
        assert len(collection.rules) == 1
        detection = safe_load(text)["detection"]
        assert detection["condition"] == "selection"
        fields = detection["selection"]
        assert set(fields) <= {"EventID", "ServiceFileName|contains"}
        paths = fields.get("ServiceFileName|contains", [])
        for expected, event in zip((True, False), samples[path.stem]):
            match = event["EventID"] == fields["EventID"] and (
                not paths or any(
                    part in event["ServiceFileName"] for part in paths
                )
            )
            assert match == expected, path
    assert {p.stem for p in (RULES / "sigma").glob("*.yml")} == set(samples)


def check_files() -> None:
    """Scan harmless file fragments and compare exact matching rule names."""
    rules = RULES / "yara" / "uploads.yar"
    samples = [
        (b"GIF89a <?php", ["BB_PHP_In_Image_Upload"]),
        (b"GIF89a sample", []),
        (b"<?php", []),
        (b"-----BEGIN PRIVATE KEY-----\nTEST\n-----END PRIVATE KEY-----",
         ["BB_Private_Key_In_Public_Artifact"]),
        (b"-----BEGIN PRIVATE KEY-----", []),
    ]
    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp) / "sample"
        for data, expected in samples:
            path.write_bytes(data)
            result = run(["yara", str(rules), str(path)], text=True,
                         capture_output=True, check=True)
            matches = [line.split()[0] for line in result.stdout.splitlines()]
            assert matches == expected, (matches, expected)


if __name__ == "__main__":
    check_events()
    check_files()
    print("Sigma and YARA checks passed.")
