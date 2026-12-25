"""Fingerprint the immutable visa-specific content and implementation.

Both the deployed app and the smoke test calculate this from their own checkout.
Only public guide assets and visa code are included: no secrets, database,
monitoring state, machine-specific values or unrelated workstream files.
"""
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FILES = (
    "backend/utils/visa_release.py",
    "backend/utils/visa_monitor.py",
    "backend/routes/visa_directory.py",
    "backend/data/visa_guides.json",
    "backend/data/visa_transitions.json",
    "backend/data/visa_translations.json",
    "backend/app/templates/visa_directory.html",
    "jobboard-frontend/src/i18n/visa_ui.json",
    "jobboard-frontend/public/theme/visa.css",
)


def release_edition(root=ROOT):
    digest = sha256()
    for name in FILES:
        digest.update(name.encode("utf-8") + b"\0")
        digest.update(sha256((root / name).read_bytes()).digest())
    return digest.hexdigest()
