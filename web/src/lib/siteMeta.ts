// The maker and the projects behind Sabh Mahi Jot – one place for every link the About page, header, footer and
// ⌘K search show, so they never drift apart.

export const CREATOR = {
  name: "Aditya Taneja",
  role: "Builder",
  website: "https://github.com/AdityaTanejaRox",
  websiteLabel: "GitHub",
} as const;

export interface LineageProject {
  name: string;
  /** live site; absent for projects without a public deployment */
  url?: string;
  host?: string;
  blurb: string;
  current?: boolean;
}

/** what Sabh Mahi Jot is built on */
export const LINEAGE: LineageProject[] = [
  { name: "Viśvarūpa", url: "https://github.com/himanshumohanty-git24/visvarupa", host: "github.com/himanshumohanty-git24/visvarupa",
    blurb: "The open-source knowledge graph of India's Sanskrit scriptures this site is built on (MIT)" },
  { name: "Shabad OS", url: "https://github.com/shabados/database", host: "github.com/shabados/database",
    blurb: "The open Gurbani database the Gurmukhi comes from (MIT)" },
  { name: "Sabh Mahi Jot", blurb: "The Guru Granth Sahib as one verse-cited map", current: true },
];

/** ⌘K keywords that open the About page. */
export const ABOUT_KEYWORDS = ["About", "Aditya Taneja", "creator", "maker", "colophon", "credits", "Viśvarūpa",
  ...LINEAGE.filter((p) => !p.current).map((p) => p.name)];
