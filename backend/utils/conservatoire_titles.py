"""French conservatoire teaching posts, rendered whole from reviewed wording.

Municipal conservatoires on Choisir le service public publish posts as
"Professeur de piano 1 poste de 12 heures hebdomadaires H/F". The subject,
the number of posts and the weekly hours are read exactly; anything else
(an associate post, an unknown subject, other conditions) keeps the
published title.
"""
import re

FRENCH_SOURCES = ('choisirpublic', 'drhfpnc', 'leforem', 'frdiplomatie')

POST = re.compile(
    r"Professeur d(?:e |')(?P<subject>[^\d-]+?)"
    r"(?:\s+-\s+profil recherché (?P<profile>\w+))?"
    r"\s+(?P<posts>\d{1,2}) postes? de (?P<hours>\d{1,2})(?: heures?(?: (?P<minutes>[0-5]\d))?)?"
    r"(?: heures)?(?: hebdomadaires|/semaine)"
    r"(?:\s+(?P<gender>H/F|F/H))?", re.I)

# Reviewed names of the teacher, per subject as published (lower case).
TEACHERS = {
    'piano': {'en': 'Piano teacher', 'cs': 'Učitel/ka klavíru', 'de': 'Klavierlehrer/in', 'es': 'Profesor/a de piano',
              'ms': 'Guru piano', 'vi': 'Giáo viên piano', 'ja': 'ピアノ講師', 'zh-Hans': '钢琴教师', 'zh-Hant': '鋼琴教師'},
    'flûte': {'en': 'Flute teacher', 'cs': 'Učitel/ka hry na flétnu', 'de': 'Flötenlehrer/in', 'es': 'Profesor/a de flauta',
              'ms': 'Guru flut', 'vi': 'Giáo viên sáo flute', 'ja': 'フルート講師', 'zh-Hans': '长笛教师', 'zh-Hant': '長笛教師'},
    'contrebasse': {'en': 'Double bass teacher', 'cs': 'Učitel/ka hry na kontrabas', 'de': 'Kontrabasslehrer/in',
                    'es': 'Profesor/a de contrabajo', 'ms': 'Guru double bass', 'vi': 'Giáo viên đàn contrabass',
                    'ja': 'コントラバス講師', 'zh-Hans': '低音提琴教师', 'zh-Hant': '低音提琴教師'},
    'acoustique': {'en': 'Acoustics teacher', 'cs': 'Učitel/ka akustiky', 'de': 'Lehrkraft für Akustik',
                   'es': 'Profesor/a de acústica', 'ms': 'Guru akustik', 'vi': 'Giáo viên âm học', 'ja': '音響学講師',
                   'zh-Hans': '声学教师', 'zh-Hant': '聲學教師'},
    'musique de chambre': {'en': 'Chamber music teacher', 'cs': 'Učitel/ka komorní hry', 'de': 'Lehrkraft für Kammermusik',
                           'es': 'Profesor/a de música de cámara', 'ms': 'Guru muzik kamar', 'vi': 'Giáo viên nhạc thính phòng',
                           'ja': '室内楽講師', 'zh-Hans': '室内乐教师', 'zh-Hant': '室內樂教師'},
    'danse jazz': {'en': 'Jazz dance teacher', 'cs': 'Učitel/ka jazzového tance', 'de': 'Jazztanzlehrer/in',
                   'es': 'Profesor/a de danza jazz', 'ms': 'Guru tarian jazz', 'vi': 'Giáo viên múa jazz', 'ja': 'ジャズダンス講師',
                   'zh-Hans': '爵士舞教师', 'zh-Hant': '爵士舞教師'},
}

PROFILES = {
    'pianiste': {'en': 'pianist sought', 'cs': 'hledáme klavíristu/klavíristku', 'de': 'gesucht: Pianist/in',
                 'es': 'se busca pianista', 'ms': 'pemain piano dicari', 'vi': 'cần người chơi piano', 'ja': 'ピアニスト募集',
                 'zh-Hans': '需钢琴演奏者', 'zh-Hant': '需鋼琴演奏者'},
}


def _cs_plural(n, one, few, many):
    return one if n == 1 else few if 2 <= n <= 4 else many


def posts_text(n, target):
    return {
        'en': f'{n} post' if n == 1 else f'{n} posts',
        'cs': f"{n} {_cs_plural(n, 'místo', 'místa', 'míst')}",
        'de': f'{n} Stelle' if n == 1 else f'{n} Stellen',
        'es': f'{n} plaza' if n == 1 else f'{n} plazas',
        'ms': f'{n} jawatan',
        'vi': f'{n} vị trí',
        'ja': f'募集{n}名',
        'zh-Hans': f'{n}个职位',
        'zh-Hant': f'{n}個職位',
    }[target]


def hours_text(h, m, target):
    if m:
        return {
            'en': f"{h} {'hour' if h == 1 else 'hours'} {m} minutes a week",
            'cs': f"{h} {_cs_plural(h, 'hodina', 'hodiny', 'hodin')} {m} minut týdně",
            'de': f"{h} {'Stunde' if h == 1 else 'Stunden'} {m} Minuten pro Woche",
            'es': f"{h} {'hora' if h == 1 else 'horas'} y {m} minutos semanales",
            'ms': f'{h} jam {m} minit seminggu',
            'vi': f'{h} giờ {m} phút mỗi tuần',
            'ja': f'週{h}時間{m}分',
            'zh-Hans': f'每周{h}小时{m}分钟',
            'zh-Hant': f'每週{h}小時{m}分鐘',
        }[target]
    return {
        'en': f"{h} {'hour' if h == 1 else 'hours'} a week",
        'cs': f"{h} {_cs_plural(h, 'hodina', 'hodiny', 'hodin')} týdně",
        'de': f"{h} {'Stunde' if h == 1 else 'Stunden'} pro Woche",
        'es': f"{h} {'hora semanal' if h == 1 else 'horas semanales'}",
        'ms': f'{h} jam seminggu',
        'vi': f'{h} giờ mỗi tuần',
        'ja': f'週{h}時間',
        'zh-Hans': f'每周{h}小时',
        'zh-Hant': f'每週{h}小時',
    }[target]


def conservatoire_title(field, target, gender_labels):
    """Return the reviewed rendering, the published text for French, or None."""
    if field.kind != 'title' or field.source not in FRENCH_SOURCES:
        return None
    match = POST.fullmatch(' '.join(field.text.split()))
    if not match:
        return None
    teacher = TEACHERS.get(match['subject'].casefold())
    profile = PROFILES.get((match['profile'] or '').casefold()) if match['profile'] else {}
    if teacher is None or profile is None or (match['minutes'] and 'heure' not in match[0]):
        return None
    if target == 'fr':
        return field.text
    if target not in teacher or (match['gender'] and target not in gender_labels):
        return None
    head = teacher[target] + (f' ({profile[target]})' if profile else '')
    parts = [head, posts_text(int(match['posts']), target), hours_text(int(match['hours']), match['minutes'], target)]
    gender = f" ({gender_labels[target]})" if match['gender'] else ''
    return ' · '.join(parts) + gender
