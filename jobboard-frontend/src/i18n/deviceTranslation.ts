/* Use installed browser models only. Downloadable packs require a separate user gesture. */
type Pair = { sourceLanguage: string; targetLanguage: string };
type Detector = { detect: (text: string) => Promise<{ detectedLanguage: string; confidence: number }[]> };
type Translator = { translate: (text: string) => Promise<string>; destroy: () => void };
type Device = {
  LanguageDetector?: { availability: () => Promise<string>; create: () => Promise<Detector> };
  Translator?: { availability: (pair: Pair) => Promise<string>; create: (pair: Pair) => Promise<Translator> };
};

const device = globalThis as Device;
let detector: Promise<Detector> | undefined;
const cache = new Map<string, string>();

export function hasDeviceTranslation() {
  return !!device.LanguageDetector && !!device.Translator;
}

function sameLanguage(source: string, target: string) {
  const from = new Intl.Locale(source).maximize(), to = new Intl.Locale(target).maximize();
  return from.language === to.language && from.script === to.script;
}

// Conservatively keep originals if the device rewrites numbers, links or permit codes.
const facts = /https?:\/\/[^\s<>]+|[\w.%+-]+@[\w.-]+\.\w+|\b(?:[Zz][Aa][Mm][Kk]|[Mm][Oo][Dd][Kk]|[A-Z]+[-/]?\d+[A-Z\d/-]*|USD|EUR|GBP|CZK|MYR|JPY|CNY|VND)\b|\d+(?:[.,/:–-]\d+)*|[%‰$€£¥₹₩₫]/gu;

export async function deviceText(text: string, target: string): Promise<string | undefined> {
  if (!device.LanguageDetector || !device.Translator || text.length > 12000) return;
  const key = JSON.stringify([target, text]);
  const cached = cache.get(key);
  if (cached !== undefined) return cached;
  try {
    if (!detector) {
      if (await device.LanguageDetector.availability() !== "available") return;
      detector ??= device.LanguageDetector.create().catch(error => { detector = undefined; throw error; });
    }
    const [guess] = await (await detector).detect(text);
    if (!guess || guess.confidence < 0.8 || guess.detectedLanguage === "und") return;
    let value = text;
    if (!sameLanguage(guess.detectedLanguage, target)) {
      const pair = { sourceLanguage: guess.detectedLanguage, targetLanguage: target };
      if (await device.Translator.availability(pair) !== "available") return;
      const translator = await device.Translator.create(pair);
      try { value = await translator.translate(text); } finally { translator.destroy(); }
      if (!value.trim() || JSON.stringify((text.match(facts) ?? []).sort()) !== JSON.stringify((value.match(facts) ?? []).sort())) return;
    }
    if (cache.size >= 160) cache.delete(cache.keys().next().value!);
    cache.set(key, value);
    return value;
  } catch { return undefined; }
}
