const countryCodes: Record<string, string> = { Japan: "JP", USA: "US", Germany: "DE", Sweden: "SE" };

export function countryName(country: string) {
  return country === "USA" ? "United States" : country;
}

export function countryFlag(country: string) {
  const code = countryCodes[country];
  return code ? Array.from(code, char => String.fromCodePoint(127397 + char.charCodeAt(0))).join("") : "◎";
}
