// Share copy of the app's fixed pages (crawler meta tags and /api/og?type=page&page=…).
export const PAGES = {
  cosmos: ["The 3D Cosmos · Sabh Mahi Jot", "Every entity of every Bani in one sky: one galaxy per text around the golden core of cross-text hubs."],
  renaissance: ["Open Renaissance · Sabh Mahi Jot", "Coverage of the canon, how to add a Bani, and the remote MCP server that lets any AI cite Sabh Mahi Jot verse by verse."],
  about: ["About · Sabh Mahi Jot", "Who built Sabh Mahi Jot and why: an open, verse-cited knowledge graph of classical Indian Banis."],
  compare: ["Comparator · Sabh Mahi Jot", "The Rāmāyaṇa and the Mahābhārata side by side: two topologies of dharma, computed from the verse-cited graph."],
  paths: ["Sūtra Path · Sabh Mahi Jot", "Trace the verse-cited thread between any two figures, places or concepts across nine Banis: every hop stands on its verse."],
  concepts: ["Concept Evolution · Sabh Mahi Jot", "Watch one concept travel through the Banis that attest it, verse by verse, from the Vedas to Kashmir Śaivism."],
  chains: ["Karma Chains · Sabh Mahi Jot", "Curses, boons, vows and dharma conflicts traced hop by hop through the epics; every hop cites its verse."],
};

/** a name as a title shows it (data labels such as the Aṣṭāvakra Gītā's "aṣṭāvakra" keep their own case) */
export const cap = (s) => (s ? s.charAt(0).toUpperCase() + s.slice(1) : s);
