from extensions import db
from utils.countries import location_country
from utils.source_policy import attribution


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

    places = db.relationship("JobPlace", cascade="all, delete-orphan", order_by="(JobPlace.country, JobPlace.region)")
    deadline = db.relationship("JobDeadline", uselist=False, cascade="all, delete-orphan")

    def to_dict(self, *, summary=False, country="", terms=(), editions=None):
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
        if self.origin:
            data.update(attribution(self.origin.source))
            if editions and self.origin.source in editions:
                data["source_date"] = editions[self.origin.source]
        if not summary:
            data.update(description=self.description, apply_url=self.apply_url)
            if len(locations) > 1:
                data["locations"] = [{"country": c, "region": r} for c, r in locations]
            if self.deadline:
                data["expires_at"] = self.deadline.expires_at
        return data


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


class JobDeadline(db.Model):
    job_id = db.Column(db.ForeignKey("job.id"), primary_key=True)
    expires_at = db.Column(db.BigInteger, nullable=False)


class SourceRefresh(db.Model):
    source = db.Column(db.String(40), primary_key=True)
    started_ns = db.Column(db.BigInteger, nullable=False)


class SourcePublication(db.Model):
    """The publisher’s snapshot date and the agreement used for collection."""
    source = db.Column(db.String(40), primary_key=True)
    digest = db.Column(db.String(64))
    source_date = db.Column(db.String(10))
