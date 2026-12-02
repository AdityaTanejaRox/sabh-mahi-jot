// Number words and short titles for editorial copy. The numbers and titles always come from the compiled data;
// only the spelling is ours.
import { fmt } from "../../lib/format";
import type { PackIndexEntry } from "../../lib/types";

const WORDS = ["no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen"];

/** 9 → "nine" (falls back to digits above twelve) */
export const spell = (n: number): string => WORDS[n] ?? fmt(n);

/** 9 → "Nine" */
export const spellCap = (n: number): string => {
  const s = spell(n);
  return s.charAt(0).toUpperCase() + s.slice(1);
};

/** 9 → "nine Banis" (cap → "Nine Banis"); unknown yet → "Banis". Copy never hard-codes the count. */
export const sacredTexts = (n: number | null | undefined, cap = false): string =>
  n ? `${cap ? spellCap(n) : spell(n)} Banis` : cap ? "The Banis" : "Banis";

/** manifest ui.short if set; else "Kashmir Śaivism (Trika)" → "Kashmir Śaivism", "The Principal Upaniṣads" →
 *  "Principal Upaniṣads" */
export function shortTitle(p: PackIndexEntry): string {
  return p.short ?? (p.title.en ?? p.slug).replace(/\s*\(.*\)\s*$/, "").replace(/^The\s+/, "");
}

/** the sum of one count over every Bani in the index */
export function total(packs: PackIndexEntry[], key: "entities" | "edges" | "spine_verses" | "cited_verses"): number {
  return packs.reduce((a, p) => a + (p.counts[key] ?? 0), 0);
}
