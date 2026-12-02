import type { Country } from "../api";

export function unvacanciesBoard(country?: Country) {
  return country?.boards.find(board => /^https:\/\/unvacancies\.org\/jobs\/location\/[a-z0-9]+(?:-[a-z0-9]+)*$/.test(board.url));
}
