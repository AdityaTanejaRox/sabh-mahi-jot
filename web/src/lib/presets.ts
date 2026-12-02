// Curated entry doors into the cross-canon graph: the Sūtra Path presets and the Home trails. Endpoints are entity /
// hub ids from data/api-index.json (verified against the compiled graph: tests/test_api_index.py · api/_tests).

export interface PathPreset { id: string; label: string; from: string; to: string; blurb: string }

/** one-click Sūtra Paths across the Guru Granth Sahib */
export const PATH_PRESETS: PathPreset[] = [
  { id: "farid-tegh-bahadur", label: "Sheikh Farid → Guru Tegh Bahadur", from: "farid:person/farid", to: "m9:person/tegh-bahadur",
    blurb: "From the Sufi of Pakpattan to the ninth Guru, four centuries apart" },
  { id: "kabir-nanak", label: "Bhagat Kabir → Guru Nanak", from: "kabir:person/kabir", to: "m1:person/nanak",
    blurb: "The weaver of Kashi and the first Guru, through the ideas they share" },
  { id: "namdev-prahlaad", label: "Bhagat Namdev → Prahlaad", from: "namdev:person/namdev", to: "canon:person/prahlaad",
    blurb: "From the calico-printer to the child devotee whom no fire could burn" },
  { id: "haumai-naam", label: "Haumai → Naam", from: "canon:concept/haumai", to: "canon:concept/naam",
    blurb: "From the ego that divides to the Name that heals it" },
  { id: "ravidas-arjan", label: "Bhagat Ravidas → Guru Arjan", from: "ravidas:person/ravidas", to: "m5:person/arjan",
    blurb: "From the cobbler of Banaras to the Guru who gathered his bani" },
];

/** flagship concepts for the Concept Evolution switcher (hub slugs; /concepts/<slug>) */
export const FLAGSHIP_CONCEPTS = ["naam", "hukam", "haumai", "maaiaa", "sahaj", "gurmukh", "sabad", "jot", "raag-aasaa"];

/** the four first-visit trails on Home */
export const TRAILS = [
  { id: "japji", title: "Japji Sahib, Pauri by Pauri", kicker: "m1:1.1.1 · Guru Nanak · Ang 1",
    route: { view: "explore", slug: "guru-nanak", read: "1.1", locus: "m1:1.1.1" } },
  { id: "naam-voices", title: "The Naam in Thirteen Voices", kicker: "Across the banis · Naam",
    route: { view: "concepts", hub: "naam" } },
  { id: "raag-aasaa", title: "Who Sang in Raag Aasaa", kicker: "Across the banis · a raag shared by eleven voices",
    route: { view: "concepts", hub: "raag-aasaa" } },
  { id: "farid-tegh-bahadur", title: "Connect Sheikh Farid to Guru Tegh Bahadur", kicker: "Sūtra Path · live, line by line",
    route: { view: "paths", from: "farid:person/farid", to: "m9:person/tegh-bahadur" } },
] as const;
