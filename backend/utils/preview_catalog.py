"""Build the free preview's disposable catalog from approved public feeds only."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from app import create_app
from extensions import db
from models import SourceRefresh
from utils.hosted_refresh import refresh_due

CATALOG_FILE = Path(__file__).resolve().parents[1] / ".public-build" / "catalog.db"


def build_catalog(target):
    target.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=target.parent) as stage:
        path = Path(stage) / "jobs.db"
        app = create_app({"SQLALCHEMY_DATABASE_URI": "sqlite:///" + str(path), "PUBLIC_PREVIEW": True})
        refresh_due(app)
        with app.app_context():
            sources = db.session.scalars(db.select(SourceRefresh.source).order_by(SourceRefresh.source)).all()
            db.session.remove()
            if not sources:
                raise RuntimeError("No approved job feed could be published for this build.")
            # Package all committed pages in one file, including writes made in WAL mode.
            with db.engine.connect() as connection:
                connection.exec_driver_sql("PRAGMA wal_checkpoint(TRUNCATE)").close()
                connection.exec_driver_sql("PRAGMA journal_mode=DELETE").close()
            db.engine.dispose()
        os.replace(path, target)
        print(f"Built the public catalog from {', '.join(sources)}.", flush=True)


if __name__ == "__main__" and os.environ.get("JOBBOARD_PUBLIC_PREVIEW", "").lower() == "true":
    build_catalog(CATALOG_FILE)
