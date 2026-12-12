"""Keep private PDF contents encrypted and serve only the reconstructed document."""
import io
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken
from flask import abort, current_app, send_file
from werkzeug.utils import secure_filename

MAX_BYTES = 5 * 1024 * 1024


def cipher():
    configured = current_app.config.get("RESUME_ENCRYPTION_KEY")
    if configured:
        try:
            return Fernet(configured)
        except (ValueError, TypeError):
            abort(503, "Résumé storage needs a valid encryption key.")
    if current_app.config.get("JOBBOARD_ENV") == "production":
        abort(503, "Résumé storage is awaiting configuration.")
    # Publish a complete private key atomically so concurrent local workers agree.
    folder = Path(current_app.instance_path)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "resume.key"
    if not path.exists():
        with tempfile.NamedTemporaryFile(dir=folder, delete=False) as candidate:
            try:
                candidate.write(Fernet.generate_key())
                candidate.close()
                try:
                    os.link(candidate.name, path)
                except FileExistsError:
                    pass
            finally:
                os.unlink(candidate.name)
    return Fernet(path.read_bytes())


def read_upload(file):
    if not file or not file.filename or not file.filename.lower().endswith(".pdf"):
        abort(400, "Choose a PDF résumé.")
    raw = file.stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        abort(413, "The PDF must be 5 MiB or smaller.")
    if not raw.startswith(b"%PDF-"):
        abort(400, "Choose a valid PDF document.")
    try:
        result = subprocess.run([sys.executable, str(Path(__file__).with_name("resume_pdf.py"))],
                                input=raw, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=9)
    except subprocess.TimeoutExpired:
        abort(400, "This PDF is too complex. Export a simpler copy.")
    if result.returncode or not 0 < len(result.stdout) <= MAX_BYTES:
        abort(400, "Upload an unlocked PDF of up to 30 pages without scripts or embedded files.")
    stem = secure_filename(file.filename[:-4])[:100] or "resume"
    return stem + ".pdf", cipher().encrypt(result.stdout)


def download(record, *, etag=True):
    try:
        data = cipher().decrypt(record.document)
    except InvalidToken:
        abort(503, "This document is temporarily unavailable.")
    response = send_file(io.BytesIO(data), mimetype="application/pdf", as_attachment=True,
                         download_name=record.filename, max_age=0, etag=etag)
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response
