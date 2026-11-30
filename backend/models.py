from extensions import db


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

    def to_dict(self, *, summary=False):
        data = {
            "id": self.id, "title": self.title, "country": self.country,
            "region": self.region, "visa_type": self.visa_type, "salary": self.salary,
            "currency": self.currency,
            "source": self.origin.source if self.origin else "local",
            "company": self.origin.company if self.origin else None,
            "salary_text": self.origin.salary_text if self.origin else None,
        }
        if not summary:
            data.update(description=self.description, apply_url=self.apply_url)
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


class SourceRefresh(db.Model):
    source = db.Column(db.String(40), primary_key=True)
    started_ns = db.Column(db.BigInteger, nullable=False)
