import hashlib
import re
import subprocess
import sys
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

import yaml


def test_release_archive():
    subprocess.run([sys.executable, "scripts/package_skill.py"], check=True)
    path = Path("dist/shopagent-ai-skill.zip")
    assert hashlib.sha256(path.read_bytes()).hexdigest() == path.with_suffix(".zip.sha256").read_text().split()[0]
    assert path.stat().st_size < 5_000_000
    with ZipFile(path) as archive:
        names = set(archive.namelist())
        assert len(names) == len(archive.infolist()) <= 100
        assert {name for name in names if name.endswith("SKILL.md")} == {"SKILL.md"}
        assert {
            "README.md",
            "app/main.py",
            "src/sagent/__init__.py",
            "frontend/package-lock.json",
            "scripts/init_db.py",
            ".env.example",
            "requirements.txt",
            "docs/INSTALL.md",
            "app/rag/documents/return_policy.txt",
        } <= names
        assert not any(
            set(PurePosixPath(name).parts)
            & {
                "node_modules",
                "site-packages",
                "__pycache__",
                ".env",
                ".venv",
                ".model-cache",
                ".github",
                "tests",
                "dist",
            }
            for name in names
        )
        assert archive.testzip() is None
        metadata = yaml.safe_load(archive.read("SKILL.md").decode().split("---")[1])
        assert set(metadata) == {"name", "description"}
        assert metadata["name"] == "shopagent-ai"
        assert 1 <= len(metadata["description"]) <= 1024
        check_text_and_links(archive, names)


def check_text_and_links(archive, names):
    import posixpath

    forbidden = re.compile(
        r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|gsk_[A-Za-z0-9]{25,}|eyJ[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,}\."
    )
    for name in names:
        content = archive.read(name).decode("utf-8-sig")
        assert not forbidden.search(content), name
        if not name.endswith(".md"):
            continue
        for reference in re.findall(r"\]\(([^)]+)\)", content):
            if reference.startswith(("https://", "http://", "#")):
                continue
            target = posixpath.normpath(posixpath.join(posixpath.dirname(name), reference.split("#")[0]))
            assert target in names, (name, reference)
