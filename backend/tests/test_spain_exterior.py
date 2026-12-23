import unittest
from datetime import date

from utils import spain_exterior as spain


def item(unit, start="01/12/2026", end="15/12/2026", descripcion="Auxiliar administrativo.", titulo="AUXILIAR",
         organo="Ministerio de Asuntos Exteriores, Unión Europea y Cooperación", ref="222900"):
    return f"""<convocatorias><id>{ref}</id><descripcion>{descripcion}</descripcion>
        <disposiciones><documento>http://documentos.060.es/x/EMP_DISP_1.pdf</documento></disposiciones>
        <plazos><fechainicio>{start}</fechainicio><fechafin>{end}</fechafin></plazos>
        <titulo>{titulo}</titulo><organo>{organo}</organo><unidad>{unit}</unidad>
        <tipoconvocatoria>CONVOCATORIA</tipoconvocatoria><referencia>{ref}</referencia>
        <fechapublicacion>30/11/2026</fechapublicacion></convocatorias>"""


def export(*items):
    return ("<?xml version='1.0' encoding='UTF-8'?><convocatorias>" + "".join(items) + "</convocatorias>").encode()


class SpainExteriorTests(unittest.TestCase):
    today = date(2026, 12, 10)

    def test_embassy_call_with_country_city_and_deadline(self):
        rows = spain.parse_export(export(item("Embajada de España en Tegucigalpa (Honduras)")), self.today)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual((row["id"], row["country"], row["region"], row["title"]),
                         ("222900", spain.COUNTRIES["HN"].name, "Tegucigalpa", "Auxiliar administrativo"))
        self.assertTrue(row["apply_url"].endswith("EMP_DISP_1.pdf"))
        self.assertIn("30/11/2026", row["description"])
        # Expires at the end of December 15 in Madrid, the earlier of Madrid and Tegucigalpa.
        self.assertEqual(row["expires_at"], 1797375600)

    def test_spanish_country_names_and_units_without_a_country(self):
        cases = {"Consulado general de España en Chicago, EE.UU.": ("US", "Chicago"),
                 "Embajada de España en Irak.": ("IQ", ""),
                 "Consulado de España en Argel, Argelia.": ("DZ", "Argel"),
                 "EMBAJADA DE ESPAÑA EN VILNIUS": (None, ""),
                 "Agencia Española de Cooperación Internacional": (None, "")}
        for unit, expected in cases.items():
            with self.subTest(unit=unit):
                self.assertEqual(spain.place(unit), expected)

    def test_closed_suspect_generic_and_other_ministry_calls_are_left_out(self):
        rows = spain.parse_export(export(
            item("Embajada de España en Accra, Ghana.", end="09/12/2026", ref="1"),
            item("Embajada de España en Croacia", start="30/06/2026", end="09/07/2027", ref="2"),
            item("Embajada de España en Sofía, Bulgaria.", descripcion="Ver en la convocatoria",
                 titulo="VER EN LA CONVOCATORIA", ref="3"),
            item("Embajada de España en Accra, Ghana.", organo="Ministerio del Interior", ref="4"),
        ), self.today)
        self.assertEqual(rows, [])
        with self.assertRaises(ValueError):
            spain.parse_export(b"<html/>", self.today)


if __name__ == "__main__":
    unittest.main()
