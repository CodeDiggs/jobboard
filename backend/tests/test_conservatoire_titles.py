import unittest

from utils.translation_text import fixed_translation, listing_field


def show(title, target, source='choisirpublic'):
    return fixed_translation(listing_field({'title': title, 'source': source}, 'title'), target)


class ConservatoireTitleTests(unittest.TestCase):
    def test_subject_posts_and_hours_come_through_exactly(self):
        title = 'Professeur de piano 1 poste de 12 heures hebdomadaires H/F'
        self.assertEqual(show(title, 'en'), 'Piano teacher · 1 post · 12 hours a week (male/female)')
        self.assertEqual(show(title, 'ja'), 'ピアノ講師 · 募集1名 · 週12時間 (男性・女性)')
        self.assertEqual(show('Professeur d\'acoustique 1 poste de 3 heures hebdomadaires H/F', 'cs'),
                         'Učitel/ka akustiky · 1 místo · 3 hodiny týdně (muži/ženy)')

    def test_several_posts_and_minutes(self):
        self.assertEqual(show('Professeur de flûte 2 postes de 1 heure 30 hebdomadaires', 'en'),
                         'Flute teacher · 2 posts · 1 hour 30 minutes a week')
        self.assertEqual(show('Professeur de flûte 5 postes de 8 heures hebdomadaires', 'cs'),
                         'Učitel/ka hry na flétnu · 5 míst · 8 hodin týdně')

    def test_sought_profile_is_translated(self):
        self.assertEqual(
            show('Professeur de Musique de chambre - profil recherché pianiste 1 poste de 12 heures/semaine H/F', 'en'),
            'Chamber music teacher (pianist sought) · 1 post · 12 hours a week (male/female)')

    def test_unknown_subject_associate_post_or_other_source_stays_original(self):
        for title, source in (('Professeur de violon 1 poste de 12 heures hebdomadaires H/F', 'choisirpublic'),
                              ('Professeur associé de danse jazz 1 poste de 1 heure 30 hebdomadaires H/F', 'choisirpublic'),
                              ('Professeur de piano 1 poste de 12 heures hebdomadaires H/F', 'usajobs')):
            with self.subTest(title=title):
                self.assertIsNone(show(title, 'en', source))

    def test_french_reader_sees_the_published_title(self):
        title = 'Professeur de piano 1 poste de 12 heures hebdomadaires H/F'
        self.assertEqual(show(title, 'fr'), title)
