import unittest
from datetime import datetime, timezone
from unittest.mock import patch

from bs4 import BeautifulSoup

from utils import caribbean_netherlands as rcn


def html(markup):
    return BeautifulSoup(markup, "html.parser")


def notice(workplace, body="", rights="CC0 1.0 Universal"):
    return html(f'<meta name="DCTERMS.rights" content="{rights}"><h1>Example vacancy</h1>'
                f'<main><aside>MBO4 | {workplace} | 36 uur | Vacaturenummer: HRM_28_1 | '
                f'Sluitingsdatum: 15 december 2028</aside>{body}</main>')


class CaribbeanNetherlandsTests(unittest.TestCase):
    url = rcn.INDEX + "/example-vacancy"

    def test_publisher_reference_workplace_rights_and_deadline(self):
        with patch.object(rcn, "page", return_value=notice("Bonaire", "<ul><li>Het Nederlanderschap.</li></ul>")):
            job = rcn.vacancy(self.url, 0)
            deadline = int(datetime(2028, 12, 16, 4, tzinfo=timezone.utc).timestamp())
            self.assertEqual((job["id"], job["country"], job["region"], job["expires_at"]),
                             ("HRM_28_1", rcn.COUNTRIES["BQ"].name, "Bonaire", deadline))
            self.assertEqual(job["description"], "Het Nederlanderschap.")
            self.assertIsNone(rcn.vacancy(self.url, deadline))
        self.assertEqual(rcn.closing_time("15 december 2028 om 12:00 uur"), deadline - 12 * 3600)
        self.assertEqual(rcn.closing_time("15 december 2028."), deadline)
        for markup in (notice("Saba", rights="All rights reserved"), notice("Saba", "© Another employer"),
                       notice("", "De opleiding vindt plaats op Curaçao.")):
            with self.subTest(markup=markup), patch.object(rcn, "page", return_value=markup):
                self.assertIsNone(rcn.vacancy(self.url, 0))
        with patch.object(rcn, "page", return_value=notice("", "Na de opleiding word je geplaatst op een van de eilanden van Caribisch Nederland.")):
            row = rcn.vacancy(self.url, 0)
            self.assertEqual((row["region"], row["locations"]), ("", []))

    def test_scoped_index_and_withdrawals(self):
        link = f'<a href="{self.url}">vacature</a>'
        index = html(f'<h1>Vacatures</h1><main>{link}{link}<a href="https://example.org/other">link</a></main>')
        with patch.object(rcn.time, "time", return_value=0), patch.object(rcn, "page", side_effect=[index, notice("Saba")]) as fetch:
            self.assertEqual([job["region"] for job in rcn.fetch_rcn()], ["Saba"])
            self.assertEqual(fetch.call_count, 2)
        with patch.object(rcn, "page", return_value=html("<h1>Vacatures</h1><main>Er zijn geen openstaande vacatures.</main>")):
            self.assertEqual(rcn.fetch_rcn(), [])
        with patch.object(rcn, "page", return_value=html("<h1>Vacatures</h1><main>Tijdelijk onbereikbaar</main>")):
            with self.assertRaises(ValueError):
                rcn.fetch_rcn()
