"""Build the minimal Agensi upload archive and its SHA-256 sidecar."""

import hashlib
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "dist" / "shopagent-ai-skill.zip"

FILES = (
    "SKILL.md",
    "README.md",
    "pyproject.toml",
    "requirements.txt",
    ".env.example",
    "docs/INSTALL.md",
    "docs/AGENSI.md",
    "docs/DEPLOYMENT.md",
    "docs/SECURITY.md",
    "scripts/init_db.py",
    "src/sagent/__init__.py",
    "frontend/package.json",
    "frontend/package-lock.json",
    "frontend/vite.config.js",
    "frontend/index.html",
    "frontend/public/favicon.svg",
    "frontend/src/main.jsx",
    "frontend/src/App.jsx",
    "frontend/src/api.js",
    "frontend/src/index.css",
    "frontend/src/App.css",
    "app/agent/graph.py",
    "app/auth.py",
    "app/config.py",
    "app/database/connection.py",
    "app/llm.py",
    "app/main.py",
    "app/models/order.py",
    "app/models/workflow.py",
    "app/provider_guard.py",
    "app/schemas.py",
    "app/services/order_service.py",
    "app/services/workflows.py",
    "app/telemetry.py",
    "app/tool/order_tools.py",
    "app/rag/embeddings.py",
    "app/rag/loader.py",
    "app/rag/policy_tool.py",
    "app/rag/retriever.py",
    "app/rag/splitter.py",
    "app/rag/vectorstore.py",
    "app/rag/documents/faq.txt",
    "app/rag/documents/refund_policy.txt",
    "app/rag/documents/return_policy.txt",
    "app/rag/documents/shipping_policy.txt",
)


def main() -> None:
    # A closed allowlist prevents local files from leaking through directory globs.
    contents = {}
    for name in sorted(FILES):
        path = ROOT / name
        if path.resolve() != path or not path.is_file():
            raise ValueError(f"Required regular package file missing: {name}")
        contents[name] = path.read_bytes()
    if len(contents) > 100 or sum(len(data.decode("utf-8-sig")) for data in contents.values()) > 6_000_000:
        raise ValueError("Package exceeds text delivery limits")

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    temporary = OUTPUT.with_suffix(".zip.tmp")
    try:
        with ZipFile(temporary, "w", ZIP_DEFLATED) as archive:
            for name, data in contents.items():
                entry = ZipInfo(name)
                entry.create_system = 3
                entry.external_attr = 0o100644 << 16
                archive.writestr(entry, data, compress_type=ZIP_DEFLATED)
        if temporary.stat().st_size > 5_000_000:
            raise ValueError("Package exceeds the agent upload size limit")
        temporary.replace(OUTPUT)
    finally:
        temporary.unlink(missing_ok=True)

    checksum = hashlib.sha256(OUTPUT.read_bytes()).hexdigest()
    OUTPUT.with_suffix(".zip.sha256").write_text(f"{checksum}  {OUTPUT.name}\n", encoding="ascii")
    print(f"Created {OUTPUT} ({len(contents)} text files)")


if __name__ == "__main__":
    main()
