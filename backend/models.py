from flask import current_app

from extensions import db
from utils.countries import location_country
from utils.application_policy import ACCOUNT_RESUME, applicant_signup_closed, apply_gated, gate_source, publisher_only
from utils.job_preview import details_gated, excerpt, excerpt_language, signed_in
from utils.source_policy import CATALOG, attribution


class VisitorAgreement(db.Model):
    __bind_key__ = "agreements"
    id = db.Column(db.String(32), primary_key=True)
    edition = db.Column(db.String(80), nullable=False)
    language = db.Column(db.String(12), nullable=False)
    accepted_at = db.Column(db.BigInteger, nullable=False)


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(128), nullable=False)
    role = db.Column(db.String(20), default="seeker")


class Job(db.Model):
    __tablename__ = "job"
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(120), nullable=False)
    country = db.Column(db.String(120), nullable=False)
    region = db.Column(db.String(120), nullable=False)
    visa_type = db.Column(db.String(120))
    salary = db.Column(db.Integer)
    currency = db.Column(db.String(10))
    description = db.Column(db.Text)
    apply_url = db.Column(db.String(255))
    origin = db.relationship("JobOrigin", back_populates="job", uselist=False, cascade="all, delete-orphan")

    placement = db.relationship("Placement", back_populates="job", uselist=False)
    places = db.relationship("JobPlace", cascade="all, delete-orphan", order_by="(JobPlace.country, JobPlace.region)")
    support_facts = db.relationship("JobSupportFact", cascade="all, delete-orphan", order_by="JobSupportFact.kind")
    deadline = db.relationship("JobDeadline", uselist=False, cascade="all, delete-orphan")

    def to_dict(self, *, summary=False, country="", terms=(), editions=None, applicant_ready=False,
                residence_closed=False, residence_required=False):
        # A signed-in job seeker who lives where applying through iJobBoard is closed is treated like a
        # visitor from there: browsing stays open and gated listings link to the publisher.
        closed = applicant_signup_closed() or residence_closed
        locations = list(dict.fromkeys([(location_country(self.country), self.region),
                                        *((location_country(p.country), p.region) for p in self.places)]))
        selected = next(((c, r) for c, r in locations if (not country or c.casefold() == country.casefold())
                         and (not terms or any(term.casefold() in r.casefold() for term in terms))), locations[0])
        data = {
            "id": self.id, "title": self.title, "country": selected[0],
            "region": selected[1], "visa_type": self.visa_type, "salary": self.salary,
            "currency": self.currency,
            "source": self.origin.source if self.origin else "local",
            "company": self.origin.company if self.origin else None,
            "salary_text": self.origin.salary_text if self.origin else None,
        }
        if self.support_facts:
            data["support_facts"] = [fact.kind for fact in self.support_facts]
        if self.placement:
            data.update(company=self.placement.company, salary_text=self.placement.salary_text,
                        application_method="paused" if publisher_only(self.country)
                        else "unavailable" if closed else "direct",
                        placement_plan=self.placement.plan)
            if residence_required and not closed:
                data["residence_required"] = True
        if self.origin:
            data.update(attribution(self.origin.source))
            if editions and self.origin.source in editions:
                data["source_date"] = editions[self.origin.source]
        if summary:
            # Cards show the start of the description, which fades out; contact details never appear in it.
            data["excerpt"] = excerpt(self.description)
            data["excerpt_language"] = excerpt_language(data["excerpt"], self.origin and self.origin.source)
        else:
            data.update(description=self.description, apply_url=self.apply_url)
            if not self.placement and not closed and apply_gated(self.origin and self.origin.source,
                                                                 (c for c, _ in locations)):
                # The credit and source notice stay public. Only applying through the board is gated.
                data["apply_gate"] = ACCOUNT_RESUME
                if residence_required:
                    data["residence_required"] = True
                if not applicant_ready or residence_required:
                    data["apply_url"] = None
            publisher_link = self.origin and CATALOG.get(self.origin.source, {}).get("publisher_apply")
            # Where job seeker signup is closed, a gated listing links straight to the publisher.
            signup_closed = closed and gate_source(self.origin and self.origin.source)
            if not self.placement and (publisher_link or signup_closed or current_app.config.get("PUBLIC_PREVIEW")
                                       or any(publisher_only(c) for c, _ in locations)):
                data["application_method"] = "publisher"
            if len(locations) > 1:
                data["locations"] = [{"country": c, "region": r} for c, r in locations]
            if self.deadline:
                data["expires_at"] = self.deadline.expires_at
            if details_gated(self) and not signed_in():
                # Signed out: only the excerpt leaves the server. The credit and source link stay public.
                data.update(description=excerpt(self.description), apply_url=None,
                            details_gate="signup_closed" if applicant_signup_closed() else "account")
                data["excerpt_language"] = excerpt_language(data["description"], self.origin and self.origin.source)
                if data["details_gate"] == "signup_closed" and not self.placement and self.apply_url:
                    data["original_url"] = self.apply_url
        return data


class SolidOffer(db.Model):
    """Website-only SOLID.Jobs inventory, independent from the public Job/JobOrigin tables."""
    key = db.Column(db.String(36), primary_key=True)
    title = db.Column(db.Text, nullable=False)
    company = db.Column(db.Text, nullable=False)
    link = db.Column(db.Text, nullable=False)
    starts = db.Column(db.BigInteger, nullable=False)
    ends = db.Column(db.BigInteger, nullable=False, index=True)
    signature = db.Column(db.String(64), nullable=False)
    checked = db.Column(db.BigInteger, nullable=False, default=0)
    retry_after = db.Column(db.BigInteger, nullable=False, default=0)
    places = db.relationship("SolidPlace", cascade="all, delete-orphan", order_by="SolidPlace.city", lazy="selectin")


class SolidPlace(db.Model):
    offer_key = db.Column(db.ForeignKey("solid_offer.key"), primary_key=True)
    city = db.Column(db.String(150), primary_key=True, index=True)


class HimalayasOffer(db.Model):
    """Country-specific remote roles licensed for the website only."""
    market = db.Column(db.String(2), primary_key=True)
    guid = db.Column(db.Text, primary_key=True)
    title = db.Column(db.Text, nullable=False)
    company = db.Column(db.Text, nullable=False)
    apply_url = db.Column(db.Text, nullable=False)
    expires = db.Column(db.BigInteger, nullable=False)
    visible_until = db.Column(db.BigInteger, nullable=False, index=True)


class HeadcountOffer(db.Model):
    """Website-only Vietnam jobs from Headcount Labs (ODbL). Employer names and descriptions are never stored."""
    job_id = db.Column(db.String(64), primary_key=True)
    title = db.Column(db.Text, nullable=False)
    city = db.Column(db.Text, nullable=False)
    posting_url = db.Column(db.Text, nullable=False)
    apply_url = db.Column(db.Text, nullable=False)
    posted = db.Column(db.BigInteger)
    credit_text = db.Column(db.Text)
    credit_link = db.Column(db.Text)
    confirmed = db.Column(db.BigInteger, nullable=False, index=True)


class HeadcountState(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    watermark = db.Column(db.String(40))
    next_poll = db.Column(db.BigInteger, nullable=False, default=0)
    next_full = db.Column(db.BigInteger, nullable=False, default=0)
    month = db.Column(db.String(7), nullable=False, default="")
    records = db.Column(db.Integer, nullable=False, default=0)
    last_success = db.Column(db.BigInteger)


class EeasOffice(db.Model):
    """An EU Delegation vacancy index found through the EEAS-wide vacancy list."""
    slug = db.Column(db.String(120), primary_key=True)
    site = db.Column(db.Integer, nullable=False)
    last_qualified = db.Column(db.BigInteger, nullable=False)


class HimalayasCheck(db.Model):
    last_success = db.Column(db.BigInteger, nullable=True)
    market = db.Column(db.String(2), primary_key=True)
    next_check = db.Column(db.BigInteger, nullable=False)


class NavOffer(db.Model):
    """Original-language website notices. Public job endpoints never query their contents."""
    uuid = db.Column(db.String(36), primary_key=True)
    title = db.Column(db.Text, nullable=False)
    company = db.Column(db.Text, nullable=False)
    city = db.Column(db.Text, nullable=False)
    apply_url = db.Column(db.Text, nullable=False)
    visible_until = db.Column(db.BigInteger, nullable=False, index=True)


class NavFeedState(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    page = db.Column(db.String(80), nullable=False)
    etag = db.Column(db.Text)
    next_poll = db.Column(db.BigInteger, nullable=False, default=0)
    next_review = db.Column(db.BigInteger, nullable=False, default=0)


class GetOnBoardOffer(db.Model):
    """Website-only inventory, separate from the board's public Job records."""
    key = db.Column(db.String(255), primary_key=True)
    published = db.Column(db.BigInteger, nullable=False)
    expires = db.Column(db.BigInteger, nullable=False, index=True)
    fields = db.Column(db.JSON, nullable=False)


class GetOnBoardPlace(db.Model):
    offer_key = db.Column(db.ForeignKey("get_on_board_offer.key"), primary_key=True)
    market = db.Column(db.String(2), primary_key=True)
    city = db.Column(db.Text, primary_key=True)
    __table_args__ = (db.Index("ix_get_on_board_market_city", "market", "city"),)


class JobOrigin(db.Model):
    """Extra fields for imported jobs. Existing local jobs retain their IDs and schema."""
    job_id = db.Column(db.ForeignKey("job.id"), primary_key=True)
    source = db.Column(db.String(40), nullable=False)
    external_id = db.Column(db.String(220), nullable=False)
    company = db.Column(db.Text)
    salary_text = db.Column(db.Text)
    active = db.Column(db.Boolean, nullable=False, default=True)
    job = db.relationship(Job, back_populates="origin")
    __table_args__ = (db.UniqueConstraint("source", "external_id"),)


class JobPlace(db.Model):
    """Secondary workplaces. The existing job row keeps the primary location."""
    job_id = db.Column(db.ForeignKey("job.id"), primary_key=True)
    country = db.Column(db.String(120), primary_key=True)
    region = db.Column(db.String(120), primary_key=True)
    __table_args__ = (db.Index("ix_job_place_country_region", "country", "region"),)


class JobSupportFact(db.Model):
    """A benefit or work-permit category explicitly confirmed for this vacancy."""
    job_id = db.Column(db.ForeignKey("job.id"), primary_key=True)
    kind = db.Column(db.String(32), primary_key=True)
    __table_args__ = (db.Index("ix_job_support_kind_job", "kind", "job_id"),)


class JobDeadline(db.Model):
    job_id = db.Column(db.ForeignKey("job.id"), primary_key=True)
    expires_at = db.Column(db.BigInteger, nullable=False)


job_location_index = db.Index("ix_job_country_region", Job.country, Job.region)
deadline_index = db.Index("ix_job_deadline_expires_at", JobDeadline.expires_at)


class ListingRevision(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    version = db.Column(db.BigInteger, nullable=False)


class StreamCursor(db.Model):
    source = db.Column(db.String(40), primary_key=True)
    snapshot_ns = db.Column(db.BigInteger, nullable=False)
    through = db.Column(db.BigInteger, nullable=False)


class SourceRefresh(db.Model):
    source = db.Column(db.String(40), primary_key=True)
    started_ns = db.Column(db.BigInteger, nullable=False)


class SourcePublication(db.Model):
    """The publisher’s snapshot date and the agreement used for collection."""
    source = db.Column(db.String(40), primary_key=True)
    digest = db.Column(db.String(64))
    source_date = db.Column(db.String(10))


class RevokedSession(db.Model):
    jti = db.Column(db.String(64), primary_key=True)
    expires_at = db.Column(db.BigInteger, nullable=False, index=True)


class Placement(db.Model):
    id = db.Column(db.String(36), primary_key=True)
    owner_id = db.Column(db.ForeignKey("user.id"), nullable=False, index=True)
    plan = db.Column(db.String(16), nullable=False)
    amount = db.Column(db.Integer, nullable=False)
    days = db.Column(db.Integer, nullable=False)
    status = db.Column(db.String(16), nullable=False, default="draft")
    title = db.Column(db.String(120), nullable=False)
    company = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text, nullable=False)
    country = db.Column(db.String(2))
    region = db.Column(db.String(120))
    salary_text = db.Column(db.String(120))
    url = db.Column(db.String(2048))
    created_at = db.Column(db.BigInteger, nullable=False)
    starts_at = db.Column(db.BigInteger)
    ends_at = db.Column(db.BigInteger, index=True)
    attempt = db.Column(db.Integer, nullable=False, default=1)
    session_id = db.Column(db.String(255), unique=True)
    payment_intent = db.Column(db.String(255), unique=True)
    job_id = db.Column(db.ForeignKey("job.id"), unique=True)
    job = db.relationship(Job, back_populates="placement")


class PlacementPayment(db.Model):
    payment_intent = db.Column(db.String(255), primary_key=True)
    reversed = db.Column(db.Boolean, nullable=False, default=False)


class EmployerBillingCustomer(db.Model):
    owner_id = db.Column(db.ForeignKey("user.id"), primary_key=True)
    livemode = db.Column(db.Boolean, primary_key=True)
    reference = db.Column(db.String(36), unique=True, nullable=False)
    customer_id = db.Column(db.String(255), unique=True)


class ApplicantResume(db.Model):
    version = db.Column(db.String(36), nullable=False)
    owner_id = db.Column(db.ForeignKey("user.id"), primary_key=True)
    filename = db.Column(db.String(120), nullable=False)
    updated_at = db.Column(db.BigInteger, nullable=False)
    document = db.deferred(db.Column(db.LargeBinary, nullable=False))


class JobApplication(db.Model):
    id = db.Column(db.String(36), primary_key=True)
    placement_id = db.Column(db.ForeignKey("placement.id"), nullable=False, index=True)
    applicant_id = db.Column(db.ForeignKey("user.id"), nullable=False, index=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    created_at = db.Column(db.BigInteger, nullable=False)
    filename = db.Column(db.String(120), nullable=False)
    document = db.deferred(db.Column(db.LargeBinary, nullable=False))
    placement = db.relationship(Placement)
    __table_args__ = (db.UniqueConstraint("placement_id", "applicant_id"),)


class AccountAccess(db.Model):
    user_id = db.Column(db.ForeignKey("user.id"), primary_key=True)
    generation = db.Column(db.Integer, nullable=False, default=0)
    recovery_hash = db.Column(db.String(64), unique=True)


class AccountTerms(db.Model):
    """The Terms of Use acceptance and age confirmation recorded at signup."""
    user_id = db.Column(db.ForeignKey("user.id"), primary_key=True)
    receipt_id = db.Column(db.String(32), nullable=False)
    edition = db.Column(db.String(80), nullable=False)
    language = db.Column(db.String(12), nullable=False)
    accepted_at = db.Column(db.BigInteger, nullable=False)
    minimum_age = db.Column(db.Integer, nullable=False)
    # Separate consent to storage outside Vietnam, asked of Vietnamese visitors only.
    transfer_consent_at = db.Column(db.BigInteger)


class AccountResidence(db.Model):
    """The country a job seeker says they live in: asked at signup, or before applying for accounts made earlier.

    Job seeker accounts and applying through iJobBoard are closed where SIGNUP_CLOSED lists the country.
    """
    user_id = db.Column(db.ForeignKey("user.id"), primary_key=True)
    country = db.Column(db.String(2), nullable=False)
    stated_at = db.Column(db.BigInteger, nullable=False)


class AccountActivity(db.Model):
    """Last sign-in, used for the résumé retention period."""
    user_id = db.Column(db.ForeignKey("user.id"), primary_key=True)
    last_sign_in = db.Column(db.BigInteger, nullable=False, index=True)


class EmailOptOut(db.Model):
    """An address that asked, by replying, to stop a kind of email. Recorded by support with `flask mail-opt-out`."""
    email = db.Column(db.String(120), primary_key=True)
    kind = db.Column(db.String(16), primary_key=True)  # "alerts" (applications and listing reminders) or "all"
    recorded_at = db.Column(db.BigInteger, nullable=False)


class EmailReminder(db.Model):
    """A scheduled email that went out, so it is sent only once.

    kind "ending": ref is the placement id. kind "resume": ref is "<user id>:<last sign-in>", so a later
    sign-in starts a new 24-month period and, if that one runs out too, a new notice.
    """
    kind = db.Column(db.String(16), primary_key=True)
    ref = db.Column(db.String(64), primary_key=True)
    sent_at = db.Column(db.BigInteger, nullable=False, index=True)


class ApplicationHandoff(db.Model):
    """An imported job the applicant opened from iJobBoard. No résumé or form data is sent anywhere."""
    applicant_id = db.Column(db.ForeignKey("user.id"), primary_key=True)
    job_id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(255), nullable=False)
    company = db.Column(db.String(255))
    source = db.Column(db.String(40), nullable=False)
    expires_at = db.Column(db.BigInteger)
    opened_at = db.Column(db.BigInteger, nullable=False)
