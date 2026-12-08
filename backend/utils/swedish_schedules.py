"""Read complete, explicitly labelled Swedish shift schedules."""
import re

from babel.lists import format_list

from utils.site_language import formatting_locale, ui_text


HEADING = re.compile(r"arbet(?:stid(?:er)?|sschema)(?:[ \t]*:[ \t]*|[ ]*\t[ \t]*)([^\r\n]+)", re.I)
TIME_WORDS = {
    "dag": "daytime", "dagtid": "daytime", "tidig morgon": "early mornings", "morgon": "mornings",
    "kväll": "evenings", "kvällar": "evenings", "kvällstid": "evenings",
    "natt": "nights", "nätter": "nights", "nattetid": "nights",
    "helg": "weekends", "helger": "weekends", "helgerna": "weekends", "vardagar": "weekdays",
    "skift": "Shift work", "skiftarbete": "Shift work", "skiftgång": "Shift work",
}
ROTATIONS = {"treskift": "Three-shift schedule", "tre skift": "Three-shift schedule",
             "tvåskift": "Two-shift schedule", "två skift": "Two-shift schedule"}
FREQUENCIES = {"varannan helg": "Every other weekend", "varje helg": "Every weekend",
               "alla dagar": "Shifts run every day of the week", "alla veckans dagar": "Shifts run every day of the week"}
VARIES = "du kommer att variera mellan att arbeta "
FLEXIBLE_HOURS = re.compile(r"flexibel arbetstid|flexibla arbetstider", re.I)


def shift_times(text, target):
    if FLEXIBLE_HOURS.fullmatch(text):
        return ui_text(target, "Flexible working hours")
    if text in ROTATIONS:
        return ui_text(target, ROTATIONS[text])
    if re.fullmatch(r"[23]-skift", text):
        return ui_text(target, "Schedule with {shifts} shifts", shifts=text[0])
    if text == "schema":
        return ui_text(target, "According to the work schedule")
    if text in FREQUENCIES:
        return ui_text(target, FREQUENCIES[text])
    parts = re.split(r"\s*(,|/|\boch\b|\bsamt\b|\beller\b)\s*", text)
    words, joins = parts[::2], parts[1::2]
    if not all(word in TIME_WORDS for word in words):
        return None
    values = [ui_text(target, TIME_WORDS[word]) for word in words]
    if not joins:
        return values[0]
    if set(joins) == {"/"}:
        return "/".join(values)
    if set(joins) == {","}:
        return ("、" if target in ("ja", "zh-Hans", "zh-Hant") else ", ").join(values)
    if any(join != "," for join in joins[:-1]) or joins[-1] not in ("och", "samt", "eller"):
        return None
    return format_list(values, style="or" if joins[-1] == "eller" else "standard", locale=formatting_locale(target))


def swedish_schedule(text, target):
    if text.casefold() == "varje dag, dygnet runt.":
        return ui_text(target, "Every day, around the clock.")
    if FLEXIBLE_HOURS.fullmatch(text.removesuffix(".")):
        period = "。" if target in ("ja", "zh-Hans", "zh-Hant") else "."
        return ui_text(target, "Flexible working hours") + (period if text.endswith(".") else "")
    line = HEADING.fullmatch(text)
    if not line:
        return None
    source = " ".join(line[1].strip().removesuffix(".").casefold().split())
    fields = []
    if workload := re.match(r"(\d{1,3}(?:[.,]\d+)?\s?%) tjänst,\s*", source):
        fields.append(workload[1])
        source = source[workload.end():]
    times, comma, last = source.rpartition(", ")
    frequency = FREQUENCIES.get(last) if comma else None
    if frequency:
        source = times
    if source.startswith("skiftarbete: "):
        fields.append(ui_text(target, "Shift work"))
        source = source.removeprefix("skiftarbete: ")
    if source.startswith(VARIES):
        fields.append(ui_text(target, "Varying schedule"))
        source = source.removeprefix(VARIES)
    rotation = re.fullmatch(r"(treskift|tre skift|tvåskift|två skift|[23]-skift)\s*\(([^()]+)\)", source)
    if rotation:
        periods = shift_times(rotation[2], target)
        if not periods:
            return None
        fields.append(f"{shift_times(rotation[1], target)} ({periods})")
    else:
        periods = shift_times(source, target)
        if not periods:
            return None
        fields.append(periods)
    if frequency:
        fields.append(ui_text(target, frequency))
    return ui_text(target, "Work schedule: {value}", value=" · ".join(fields))
