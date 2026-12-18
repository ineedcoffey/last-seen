"""The submission zip is `git archive` of HEAD: check what it would contain."""

import subprocess
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_zip_contents(tmp_path):
    out = tmp_path / "submission.zip"
    subprocess.run(
        ["git", "archive", "--format=zip", "--prefix=LastSeen/", "-o", str(out), "HEAD"],
        cwd=ROOT,
        check=True,
    )
    names = zipfile.ZipFile(out).namelist()
    for required in (
        "LastSeen/src/last_seen/core/game.py",
        "LastSeen/assets/maps/main.txt",
        "LastSeen/README.md",
        "LastSeen/scripts/make_submission.sh",
    ):
        assert required in names
    for forbidden in (".venv/", "dist/", "docs/lectures/", "assets/vendor/", "__pycache__/"):
        assert not any(forbidden in name for name in names), forbidden


def test_submission_script_is_executable():
    script = ROOT / "scripts" / "make_submission.sh"
    assert script.stat().st_mode & 0o111
