import time
import unittest
from unittest import mock

from app import create_app
from extensions import db
from models import Job, JobOrigin, JobPlace, SourceRefresh
from utils import job_search


class JobSearchTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://"})
        self.client = self.app.test_client()
        with self.app.app_context():
            for source in ("uradprace", "dfevacancies", "carieremd", "taiwanjobs"):
                db.session.add(SourceRefresh(source=source, started_ns=time.time_ns()))
            db.session.add_all([
                Job(id=1, title="Zdravotní sestra", country="Czechia", region="Praha",
                    origin=JobOrigin(source="uradprace", external_id="1", company="Nemocnice Na Homolce")),
                Job(id=2, title="Registered Nurse - Community", country="United Kingdom", region="Leeds",
                    origin=JobOrigin(source="dfevacancies", external_id="2")),
                Job(id=3, title="Asistent medical", country="Moldova", region="Chișinău",
                    origin=JobOrigin(source="carieremd", external_id="3")),
                Job(id=4, title="家庭照顧服務員", country="Taiwan", region="",
                    origin=JobOrigin(source="taiwanjobs", external_id="4")),
            ])
            db.session.commit()
            job_search.sync()

    def ids(self, query, **params):
        page = self.client.get("/api/jobs", query_string={"page": 1, "page_size": 20, "q": query, **params})
        self.assertEqual(page.status_code, 200)
        return [job["id"] for job in page.json["jobs"]]

    def test_finds_original_reviewed_and_employer_words(self):
        self.assertEqual(sorted(self.ids("nurse")), [1, 2])  # 1 through reviewed wording
        self.assertEqual(sorted(self.ids("sestra")), [1, 2])  # The UK nurse too, via its occupation.
        self.assertEqual(self.ids("homolce"), [1])
        self.assertEqual(self.ids("nurs"), [2, 1])  # The start of a word is enough.
        self.assertEqual(self.ids("照顧"), [4])
        self.assertEqual(self.ids("home care"), [4])

    def places(self, query, **params):
        result = self.client.get("/api/jobs/places", query_string={"q": query, **params})
        self.assertEqual(result.status_code, 200)
        return result.json["places"]

    def test_narrow_a_search_by_place_in_either_order(self):
        with self.app.app_context():
            db.session.add_all([
                Job(id=5, title="Staff Nurse", country="United Kingdom", region="London",
                    origin=JobOrigin(source="dfevacancies", external_id="5")),
                Job(id=6, title="Night Nurse", country="United Kingdom", region="London",
                    places=[JobPlace(country="United Kingdom", region="Leeds")],
                    origin=JobOrigin(source="dfevacancies", external_id="6")),
                Job(id=7, title="Nurse", country="Japan", region="Tokyo"),
            ])
            db.session.commit()
            job_search.sync()
        # Search first: where the matches are, by country, then by region inside a country.
        self.assertEqual(self.places("nurse"), [{"code": "GB", "count": 3}, {"code": "CZ", "count": 1}, {"code": "JP", "count": 1}])
        self.assertEqual(self.places("nurse", country="GB"), [{"code": "Leeds", "name": "Leeds", "count": 2},
                                                              {"code": "London", "name": "London", "count": 2}])
        # Choosing a region keeps the words; choosing the region first and then searching is the same request.
        self.assertEqual(sorted(self.ids("nurse", country="GB", region="Leeds")), [2, 6])
        self.assertEqual(sorted(self.ids("nurse", country="GB", region="London")), [5, 6])
        self.assertEqual(sorted(self.ids("staff", country="GB", region="London")), [5])
        # Sources limited to their own country page stay out of the all-countries list.
        self.assertEqual(self.places("asistent"), [])
        self.assertEqual(self.places("asistent", country="MD"), [{"code": "Chișinău", "name": "Chișinău", "count": 1}])
        # Japan's menu uses prefecture codes; the count follows them and the filter accepts the code.
        self.assertEqual(self.places("nurse", country="JP"), [{"code": "JP-13", "name": "Tokyo", "count": 1}])
        self.assertEqual(self.ids("nurse", country="JP", region="JP-13"), [7])
        # No search or nothing searchable: no list.
        self.assertEqual(self.places(""), [])
        self.assertEqual(self.places("a"), [])

    def test_country_filter_and_single_country_sources(self):
        self.assertEqual(self.ids("nurse", country="CZ"), [1])
        self.assertEqual(self.ids("asistent"), [])  # carieremd stays off cross-country results
        self.assertEqual(self.ids("asistent", country="MD"), [3])

    def test_query_syntax_is_not_interpreted(self):
        for attack in ('nurse" OR "x', "NEAR(nurse sestra)", "nurse*", "-nurse", "title:nurse", "'; DROP TABLE job;--"):
            with self.subTest(attack=attack):
                self.client.get("/api/jobs", query_string={"page": 1, "page_size": 5, "q": attack}).json
        self.assertEqual(self.ids("x" * 500), [])
        self.assertEqual(len(self.ids("")), 4)  # An empty box means no search filter.

    def test_clumsy_and_hostile_input(self):
        # Typed, but nothing searchable: no jobs, not every job.
        for nothing in ("a", "*", '"', "🙂", "👩‍⚕️", "%", "<script>alert(1)</script>", "x" * 10000):
            with self.subTest(query=nothing[:20]):
                self.assertEqual(self.ids(nothing), [])
        # Stray punctuation, capitals, invisible characters and extra words still find the job.
        for messy in ('"nurse', "(nurse", "-nurse", "NURSE", "Nürse", "nu\u200brse", "\u202enurse",
                      "nurse\x00", "nurse 🙂", "nurse " * 500, "registered nurse jobs", "nurse and community"):
            with self.subTest(query=messy[:20]):
                self.assertIn(2, self.ids(messy))
        self.assertEqual(self.ids("NOT nurse"), [])  # "not" is just a word here, and no title has it.
        self.assertEqual(self.ids("nurse", q2="x"), self.ids("nurse"))

    def test_right_to_left_and_vietnamese_words(self):
        with self.app.app_context():
            db.session.add_all([
                Job(id=5, title="مهندس برمجيات", country="United Kingdom", region="",
                    origin=JobOrigin(source="dfevacancies", external_id="5")),
                Job(id=6, title="Y tá chăm sóc", country="United Kingdom", region="",
                    origin=JobOrigin(source="dfevacancies", external_id="6")),
            ])
            db.session.commit()
            job_search.sync()
        self.assertEqual(self.ids("مهندس"), [5])
        self.assertEqual(self.ids("việc làm y tá"), [6])  # Syllables match side by side.

    def test_changes_reach_the_index(self):
        with self.app.app_context():
            db.session.get(Job, 2).title = "Senior Chef"
            db.session.delete(db.session.get(Job, 1))
            db.session.commit()
            self.assertEqual(job_search.sync(), 1)
        self.assertEqual(self.ids("nurse"), [])
        self.assertEqual(self.ids("chef"), [2])

    def test_occupation_inside_a_longer_title(self):
        with self.app.app_context():
            db.session.add_all([
                Job(id=7, title="Kuchař do restaurace v Brně", country="Czechia", region="",
                    origin=JobOrigin(source="uradprace", external_id="7")),
                Job(id=8, title="Koordination Kuchař", country="Czechia", region="",
                    origin=JobOrigin(source="uradprace", external_id="8")),
                Job(id=9, title="Senior Software Engineer", country="United Kingdom", region="",
                    origin=JobOrigin(source="dfevacancies", external_id="9")),
            ])
            db.session.commit()
            job_search.sync()
            self.assertEqual(job_search.occupations("Headteacher’s PA"), "")
        self.assertEqual(self.ids("cocinero"), [7])  # Found by the occupation, not after a leading word.
        self.assertEqual(self.ids("厨师"), [7])
        # Search only: the listing keeps its original title and gets no reviewed label.
        job = self.client.get("/api/jobs/7", query_string={"lang": "es"}).json
        self.assertEqual(job["title"], "Kuchař do restaurace v Brně")
        self.assertFalse(((job.get("translation") or {}).get("fields") or {}).get("title"))

    def test_new_wording_rewrites_only_changed_entries(self):
        with self.app.app_context():
            with mock.patch.object(job_search.translation_progress, "revision", return_value="next"):
                self.assertEqual(job_search.sync(), 0)  # Same wording for every job: nothing rewritten.
                cursor = db.session.execute(db.text("SELECT wording, cursor FROM job_search_meta")).one()
        self.assertEqual(tuple(cursor), ("next", None))

    def test_indexing_waits_when_memory_is_low(self):
        with self.app.app_context():
            db.session.get(Job, 2).title = "Senior Chef"
            db.session.commit()
            with mock.patch.object(job_search, "free_memory_mb", return_value=40):
                self.assertEqual(job_search.sync(), 0)
            self.assertEqual(job_search.sync(), 1)

    def test_index_work_waits_for_imports(self):
        import fcntl
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as folder:
            database = Path(folder) / "jobboard.db"
            self.assertFalse(job_search.import_running(database))
            with database.with_suffix(".refresh.lock").open("a") as lock:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                self.assertTrue(job_search.import_running(database))
                fcntl.flock(lock, fcntl.LOCK_UN)
            self.assertFalse(job_search.import_running(database))

    def test_what_people_type_is_not_stored(self):
        self.ids("private words here")
        with self.app.app_context():
            dump = "\n".join(db.session.connection().connection.iterdump())
        self.assertNotIn("private words", dump)
