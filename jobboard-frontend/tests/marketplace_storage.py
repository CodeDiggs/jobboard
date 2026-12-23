"""Rehearse résumé access and restoration using only a newly created, disposable PostgreSQL cluster."""
import os
import secrets
import select
import shutil
import socket
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import psycopg
import requests
from cryptography.fernet import Fernet

from marketplace_consent import ROOT, create_web_app, listing, pdf


START_WORKER = """
from render_app import create_web_app
from werkzeug.serving import make_server
with make_server("127.0.0.1", 0, create_web_app(), threaded=True) as server:
    print(server.server_port, flush=True)
    server.serve_forever()
"""


def app_environment(uri, signing_key, document_key):
    return {
        "DATABASE_URL": uri.replace("postgresql://", "postgresql+psycopg://", 1),
        "JOBBOARD_ENV": "production", "JOBBOARD_PUBLIC_PREVIEW": "false",
        "JOBBOARD_LOCAL_TRANSLATIONS": "false", "JWT_SECRET_KEY": signing_key,
        "RESUME_ENCRYPTION_KEY": document_key.decode(), "PUBLIC_APP_URL": "",
        "RENDER_EXTERNAL_URL": "", "STRIPE_SECRET_KEY": "", "STRIPE_WEBHOOK_SECRET": "",
        "STRIPE_BILLING_PORTAL_CONFIGURATION": "",
    }


@contextmanager
def worker(folder, settings):
    backend = folder / "backend"
    shutil.copytree(ROOT / "backend", backend, ignore=shutil.ignore_patterns(
        "__pycache__", "instance", "*.sqlite3", "*.db", ".env", ".env.*"))
    for part in ("public", "dist", "src/i18n"):
        shutil.copytree(ROOT / "jobboard-frontend" / part, folder / "jobboard-frontend" / part)
    with (folder / "web.log").open("w") as log:
        process = subprocess.Popen([sys.executable, "-c", START_WORKER], cwd=backend,
                                   env={**os.environ, **settings}, stdout=subprocess.PIPE, stderr=log, text=True)
        try:
            readable, _, _ = select.select([process.stdout], [], [], 30)
            port = process.stdout.readline().strip() if readable else ""
            if not port.isdecimal():
                raise RuntimeError("Disposable worker failed to start.\n" + (folder / "web.log").read_text()[-3200:])
            yield "http://127.0.0.1:" + port
        finally:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
            process.stdout.close()


def request(session, method, origin, path, status=200, **options):
    response = session.request(method, origin + path, timeout=15, **options)
    assert response.status_code == status, (method, path, response.status_code, status)
    return response


def account(origin, email, role):
    session = requests.Session()
    session.trust_env = False
    terms = request(session, "GET", origin, "/terms?format=json&lang=en").json()
    request(session, "POST", origin, "/agreement", json={
        "decision": "accept", "agree": True, "lang": "en", "edition": terms["edition"],
        "challenge": terms["challenge"]})
    auth = request(session, "POST", origin, "/api/register", 201, json={
        "email": email, "role": role, "password": secrets.token_urlsafe(24), "terms_edition": terms["edition"],
        "agree_terms": True, "minimum_age": True, "residence_confirmed": True, "lang": "en"}).json()
    session.headers["Authorization"] = "Bearer " + auth["access_token"]
    return session, auth["user"]["id"]


def upload(session, origin, pages):
    return request(session, "PUT", origin, "/api/me/resume", files={
        "resume": (f"fixture-{pages}.pdf", pdf(pages), "application/pdf")}).json()["resume"]["version"]


def share(session, origin, job_id, version, name):
    return request(session, "POST", origin, f"/api/jobs/{job_id}/applications", 201, json={
        "name": name, "consent": True, "resume_version": version}).json()["id"]


@contextmanager
def local_cluster(folder, binaries):
    data = folder / "cluster"
    password = secrets.token_urlsafe(32)
    password_file = folder / "init-password"
    password_file.write_text(password + "\n")
    password_file.chmod(0o600)
    subprocess.run([binaries / "initdb", "-D", data, "-U", "postgres", "--auth=scram-sha-256",
                    "--pwfile", password_file, "--encoding=UTF8", "--locale=C"], check=True,
                   stdout=subprocess.DEVNULL)
    password_file.unlink()
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as reservation:
        reservation.bind(("127.0.0.1", 0))
        port = reservation.getsockname()[1]
    # The rehearsal binds only to loopback, with no Unix-domain sockets or external services.
    options = f"-h 127.0.0.1 -p {port} -c unix_socket_directories=''"
    control = [binaries / "pg_ctl", "-D", data, "-w", "-t", "30"]
    subprocess.run([*control, "-l", folder / "postgres.log", "-o", options, "start"], check=True,
                   stdout=subprocess.DEVNULL)
    try:
        with patch.dict(os.environ, {"PGPASSWORD": password}):
            yield f"postgresql://postgres@127.0.0.1:{port}/"
    finally:
        subprocess.run([*control, "-m", "fast", "stop"], check=True, stdout=subprocess.DEVNULL)


def run(base_uri, folder, binaries):
    databases = ("marketplace", "before_withdrawal", "after_withdrawal")
    with psycopg.connect(base_uri + "postgres", autocommit=True) as connection:
        for name in databases:
            connection.execute(psycopg.sql.SQL("CREATE DATABASE {}").format(psycopg.sql.Identifier(name)))
        print("Disposable PostgreSQL", connection.execute("SHOW server_version").fetchone()[0], flush=True)
    uri = base_uri + "marketplace"
    signing_key, document_key = secrets.token_urlsafe(48), Fernet.generate_key()
    settings = app_environment(uri, signing_key, document_key)
    before, after = folder / "before.dump", folder / "after.dump"
    profile = "/api/me/resume/download"

    with worker(folder / "second", settings) as second:
        with worker(folder / "first", settings) as first:
            seeker, seeker_id = account(first, "seeker-a@example.invalid", "seeker")
            control, _ = account(second, "seeker-b@example.invalid", "seeker")
            owner, owner_id = account(second, "employer-a@example.invalid", "employer")
            other, other_id = account(first, "employer-b@example.invalid", "employer")
            with patch.dict(os.environ, settings):
                fixture_app = create_web_app()
                roster, job_id = listing(fixture_app, owner_id, "Shared-storage fixture A")
                other_roster, other_job = listing(fixture_app, other_id, "Shared-storage fixture B")

            version = upload(seeker, first, 1)
            original = request(seeker, "GET", second, profile, headers={"If-Match": f'"{version}"'}).content
            assert original.startswith(b"%PDF-")
            request(owner, "GET", second, profile, 403)
            assert request(owner, "GET", first, roster).json() == []
            app_id = share(seeker, second, job_id, version, "Applicant A")
            attachment = roster + "/" + app_id + "/resume"
            assert request(owner, "GET", first, attachment).content == original

            control_id = share(control, first, other_job, upload(control, second, 3), "Applicant B")
            other_file = other_roster + "/" + control_id + "/resume"
            control_pdf = request(control, "GET", first, profile).content
            assert request(other, "GET", second, other_file).content == control_pdf
            request(other, "GET", first, attachment, 404)
            request(owner, "GET", second, other_file, 404)

            new_version = upload(seeker, second, 2)
            stale = request(seeker, "GET", first, profile, 412, headers={"If-Match": f'"{version}"'})
            assert stale.json()["code"] == "resume_changed"
            replacement = request(seeker, "GET", first, profile, headers={"If-Match": f'"{new_version}"'}).content
            assert replacement.startswith(b"%PDF-") and replacement != original
            assert request(owner, "GET", second, attachment).content == original
            with psycopg.connect(uri) as connection:
                stored_profile = connection.execute(
                    "SELECT document FROM applicant_resume WHERE owner_id=%s", (seeker_id,)).fetchone()[0]
                stored_copy = connection.execute(
                    "SELECT document FROM job_application WHERE id=%s", (app_id,)).fetchone()[0]
                assert stored_profile != replacement and stored_copy != original
                assert Fernet(document_key).decrypt(stored_profile) == replacement
                assert Fernet(document_key).decrypt(stored_copy) == original

            subprocess.run([binaries / "pg_dump", "-Fc", "-f", before, uri], check=True)
            request(seeker, "DELETE", second, "/api/me/applications/" + app_id)
            for origin in (first, second):
                assert request(owner, "GET", origin, roster).json() == []
                request(owner, "GET", origin, attachment, 404)
                assert request(other, "GET", origin, other_file).content == control_pdf
            subprocess.run([binaries / "pg_dump", "-Fc", "-f", after, uri], check=True)
        request(owner, "GET", second, attachment, 404)
        assert request(seeker, "GET", second, profile).content == replacement
        print("PASS: both workers served the agreed bytes, enforced withdrawal and isolated employers; "
              "the remaining worker retained the replacement profile.", flush=True)

    for name, archive, withdrawn in ((databases[1], before, False), (databases[2], after, True)):
        restored = base_uri + name
        subprocess.run([binaries / "pg_restore", "--exit-on-error", "--no-owner", "--no-acl",
                        "--dbname", restored, archive], check=True)
        with worker(folder / name, app_environment(restored, signing_key, document_key)) as origin:
            assert request(seeker, "GET", origin, profile).content == replacement
            assert request(other, "GET", origin, other_file).content == control_pdf
            request(other, "GET", origin, attachment, 404)
            applicants = request(owner, "GET", origin, roster).json()
            if withdrawn:
                assert applicants == []
                request(owner, "GET", origin, attachment, 404)
                print("PASS: post-withdrawal backup kept A withdrawn and B readable.", flush=True)
            else:
                assert [row["id"] for row in applicants] == [app_id]
                assert request(owner, "GET", origin, attachment).content == original
                print("OBSERVED: pre-withdrawal backup restored A's earlier application and readable copy.", flush=True)
    wrong_key = app_environment(base_uri + databases[2], signing_key, Fernet.generate_key())
    with worker(folder / "different-key", wrong_key) as origin:
        request(seeker, "GET", origin, profile, 503)
        request(other, "GET", origin, other_file, 503)
    print("PASS: with a different test document key, neither surviving PDF could be downloaded.", flush=True)


if __name__ == "__main__":
    with TemporaryDirectory(prefix="ijb-marketplace-") as temp:
        folder = Path(temp)
        pg_bin = os.environ.get("MARKETPLACE_PG_BIN") or subprocess.check_output(
            ["pg_config", "--bindir"], text=True).strip()
        binaries = Path(pg_bin)
        with local_cluster(folder, binaries) as base_uri:
            run(base_uri, folder, binaries)
