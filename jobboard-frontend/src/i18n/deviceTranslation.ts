import listingCodes from "./listingCodes.json";
import visaSponsorship from "./visaSponsorship.json";
import visaSponsorshipOffers from "./visaSponsorshipOffers.json";
import specialistTerms from "./specialistTerms.json";
import qualificationStrength from "./qualificationStrength.json";
import payPeriods from "./payPeriods.json";

/* Use installed browser models only. Downloadable packs require a separate user gesture. */
type Pair = { sourceLanguage: string; targetLanguage: string };
type Detector = { detect: (text: string) => Promise<{ detectedLanguage: string; confidence: number }[]> };
type Translator = { translate: (text: string) => Promise<string>; destroy: () => void };
type Device = {
  LanguageDetector?: { availability: () => Promise<string>; create: () => Promise<Detector> };
  Translator?: { availability: (pair: Pair) => Promise<string>; create: (pair: Pair) => Promise<Translator> };
};

const sponsorshipPatterns = new Map(Object.entries(visaSponsorship).map(([language, pattern]) => [language, new RegExp(pattern, "iu")]));
const sponsorshipOffers = new Map(Object.entries(visaSponsorshipOffers).map(([language, pattern]) =>
  [language, new RegExp("^(?:" + pattern + ")$", "iu")]));
function offersSponsorship(text: string, language?: string) {
  const patterns = language ? [sponsorshipOffers.get(language)] : [...sponsorshipOffers.values()];
  return text.split(/[\n.!。！;；]+/u).some(clause => patterns.some(pattern => pattern?.test(clause.trim())));
}
const strengthPatterns = new Map(Object.entries(qualificationStrength).map(([language, pattern]) => [language, new RegExp(pattern, "iu")]));
const specialistPatterns = new Map(Object.entries(specialistTerms).map(([language, entries]) => [
  language, entries.map(entry => ({ source: new RegExp(entry.source, "iu"), meaning: new RegExp(entry.meaning, "iu") })),
]));
const device = globalThis as Device;
let detector: Promise<Detector> | undefined;
const cache = new Map<string, string>();

export function hasDeviceTranslation(knownSource = false) {
  return !!device.Translator && (knownSource || !!device.LanguageDetector);
}

function sameLanguage(source: string, target: string) {
  const from = new Intl.Locale(source).maximize(), to = new Intl.Locale(target).maximize();
  return from.language === to.language && from.script === to.script;
}

// Codes can touch CJK text. A prefix of a Latin word such as Czech PLNĚNÍ is not a currency.
const word = listingCodes.latinWord;
const payPeriodPatterns = Object.entries(payPeriods).map(([period, patterns]) =>
  [period, new RegExp(`(?<![${word}])(?:${patterns.latin})(?![${word}])|(?:${patterns.other})`, "iu")] as const);
function payPeriodSequence(text: string) {
  const matches = payPeriodPatterns.flatMap(([period, pattern]) =>
    Array.from(text.normalize("NFC").matchAll(new RegExp(pattern.source, "giu")),
      match => ({ start: match.index, length: match[0].length, period })));
  matches.sort((a, b) => a.start - b.start || b.length - a.length || a.period.localeCompare(b.period));
  const result: string[] = [];
  let end = -1;
  for (const match of matches) if (match.start >= end) {
    result.push(match.period);
    end = match.start + match.length;
  }
  return result;
}

function payClauseSignatures(text: string) {
  return text.split(/[;；\r\n|]+/u).map(clause => ({
    numbers: clause.match(/\p{Nd}+/gu) ?? [], periods: [...new Set(payPeriodSequence(clause))],
  })).filter(clause => clause.numbers.length);
}

function salaryPeriodsPreserved(source: string, value: string) {
  const original = payPeriodSequence(source), translated = payPeriodSequence(value);
  const kinds = [...new Set(original)].sort();
  if (kinds.join(",") !== [...new Set(translated)].sort().join(",")) return false;
  // Keep explicitly separated numeric clauses with no period as well.
  if (kinds.length > 1 && original.join(",") !== translated.join(",")) return false;
  if (!kinds.length) return true;
  const clauses = payClauseSignatures(source);
  return clauses.length < 2 || JSON.stringify(clauses) === JSON.stringify(payClauseSignatures(value));
}
const code = `(?<![${word}])(?:${listingCodes.code}|${listingCodes.caseInsensitiveCode})(?![${word}])`;
const caseInsensitiveCode = new RegExp(`^(?:${listingCodes.caseInsensitiveCode})$`, "u");
const facts = new RegExp(String.raw`https?://[^\s<>]+|[\w.%+-]+@[\w.-]+\.\w+|${code}|\d+(?:[.,/:–-]\d+)*|[%‰$€£¥₹₩₫]`, "gu");
const czechRoleEnding = new RegExp(`(?<![${word}])${listingCodes.czechRoleEnding}(?![${word}])`, "giu");

function listedFacts(text: string) {
  const endings = text.includes("CE") && text.includes("/")
    ? new Set(Array.from(text.matchAll(czechRoleEnding), match => match.index + match[0].length - 2)) : undefined;
  return JSON.stringify(Array.from(text.matchAll(facts))
    .filter(match => !endings?.has(match.index))
    .map(([value]) => caseInsensitiveCode.test(value) ? value.toUpperCase() : value).sort());
}

export async function deviceText(text: string, target: string, sourceHint?: string, salary = false, revision?: string | null): Promise<string | undefined> {
  if (!device.Translator || text.length > 12000) return;
  const key = JSON.stringify([target, text, sourceHint, salary, revision]);
  const cached = cache.get(key);
  if (cached !== undefined) return cached;
  try {
    let source = sourceHint;
    if (!source) {
      if (!device.LanguageDetector) return;
      if (!detector) {
        if (await device.LanguageDetector.availability() !== "available") return;
        detector ??= device.LanguageDetector.create().catch(error => { detector = undefined; throw error; });
      }
      const [guess] = await (await detector).detect(text);
      if (!guess || guess.confidence < 0.8 || guess.detectedLanguage === "und") return;
      source = guess.detectedLanguage;
    }
    let value = text;
    if (!sameLanguage(source, target)) {
      const pair = { sourceLanguage: source, targetLanguage: target };
      if (await device.Translator.availability(pair) !== "available") return;
      const translator = await device.Translator.create(pair);
      try { value = await translator.translate(text); } finally { translator.destroy(); }
      const words = (input: string) => input.toLowerCase().replace(/[^\p{L}\p{M}\p{N}]/gu, "");
      if (words(value) === words(text)) return;
      const sameFacts = listedFacts(text) === listedFacts(value);
      const sameNumbers = JSON.stringify(text.match(/\p{Nd}+/gu)) === JSON.stringify(value.match(/\p{Nd}+/gu));
      const deniesSponsorship = [...sponsorshipPatterns.values()].some(pattern => pattern.test(text));
      const translatedDenial = !!sponsorshipPatterns.get(target)?.test(value);
      if (deniesSponsorship !== translatedDenial ||
          offersSponsorship(text) !== offersSponsorship(value, target)) return;
      const repetitions = value.match(/([\p{L}\p{M}]{2,12})(?:[ \t]*\1){3,}/giu) ?? [];
      if (!value.trim() || !sameFacts || !sameNumbers || repetitions.some(part => !text.toLowerCase().includes(part.toLowerCase()))) return;
    }
    if (salary && !salaryPeriodsPreserved(text, value)) return;
    if (specialistPatterns.get(target)?.some(term => term.source.test(text) && !term.meaning.test(value))) return;
    if (sourceHint && strengthPatterns.get(target)?.test(value)) return;
    if (sourceHint === "sv") {
      const named = /^(?:till|för|på)\s+([A-ZÅÄÖ][\p{L}\p{M}\p{N}_’&-]*)[.!]?$/u.exec(text);
      if (named && !new RegExp(`(?<![${word}])${named[1]}(?![${word}])`, "u").test(value)) return;
    }
    if (cache.size >= 160) cache.delete(cache.keys().next().value!);
    cache.set(key, value);
    return value;
  } catch { return undefined; }
}
