"""A public version changes on committed catalogue writes and when a deadline passes."""
import hashlib
import json
import time

from flask import current_app
from sqlalchemy.exc import IntegrityError

from extensions import db
from models import GetOnBoardOffer, HimalayasOffer, JobDeadline, ListingRevision, NavOffer, SolidOffer, SourceRefresh
from utils.forem import version as forem_version
from utils.mission_editions import DAY, MISSION_SOURCES
from utils.partner_availability import available_collections
from utils.source_policy import CATALOG, authorized, grant_digest, grants

FRESH_INDEXED_SOURCES = MISSION_SOURCES | {"drhfpnc", "werkensx"}


def mark_listings_changed():
    """Advance the version in the transaction that changes what readers can see."""
    bump = db.update(ListingRevision).where(ListingRevision.id == 1).values(version=ListingRevision.version + 1)
    if not db.session.execute(bump).rowcount:
        try:
            with db.session.begin_nested():
                db.session.add(ListingRevision(id=1, version=1))
                db.session.flush()
        except IntegrityError:
            db.session.execute(bump)


def fresh_sources(sources):
    cutoff = int((time.time() - DAY) * 1_000_000_000)
    return db.select(SourceRefresh.source).where(
        SourceRefresh.source.in_(sources), SourceRefresh.started_ns > cutoff)


def listing_version():
    latest_deadline = db.select(db.func.max(JobDeadline.expires_at)).where(
        JobDeadline.expires_at <= int(time.time())).scalar_subquery()
    revision = db.select(ListingRevision.version).where(ListingRevision.id == 1).scalar_subquery()
    website_deadline = db.select(db.func.max(SolidOffer.ends)).where(SolidOffer.ends <= int(time.time())).scalar_subquery()
    technology_deadline = db.select(db.func.max(GetOnBoardOffer.expires)).where(
        GetOnBoardOffer.expires <= int(time.time())).scalar_subquery()
    remote_deadline = db.select(db.func.max(HimalayasOffer.visible_until)).where(
        HimalayasOffer.visible_until <= int(time.time())).scalar_subquery()
    nav_deadline = db.select(db.func.max(NavOffer.visible_until)).where(
        NavOffer.visible_until <= int(time.time())).scalar_subquery()
    revisions = db.session.execute(db.select(revision, latest_deadline, website_deadline, technology_deadline,
                                             remote_deadline, nav_deadline)).one()
    approvals = grants()
    active = sorted((key, grant_digest(key, approvals)) for key in approvals if authorized(key, approvals))
    fresh = sorted(db.session.scalars(fresh_sources(FRESH_INDEXED_SOURCES | {"getonboard"})))
    # A policy withdrawal changes the directory even when cached offers have not expired.
    remote_policy = CATALOG["himalayas"]["access"]
    return hashlib.sha256(json.dumps([*revisions, active, forem_version(), fresh, remote_policy,
                                      sorted(available_collections(current_app).items())]).encode()).hexdigest()[:24]
