<div align="center">

<img src="web/public/emblem.svg" width="96" alt="Sabh Mahi Jot emblem" />

# Sabh Mahi Jot · ਸਭ ਮਹਿ ਜੋਤਿ

**The Light within all: a living, line-cited map of the Sri Guru Granth Sahib**

</div>

> ਸਭ ਮਹਿ ਜੋਤਿ ਜੋਤਿ ਹੈ ਸੋਇ ॥ — *Within all is the Light, and that Light is the One.* (Guru Nanak, Sohila, Ang 13)

Sabh Mahi Jot puts all 60,555 lines of the Sri Guru Granth Sahib into one explorable graph, beside the saints who sang of the same Light: Guru Gobind Singh (Dasam Granth), Bhai Gurdas, Bhai Nand Lal, and the Sufi masters Maulana Rumi, Fakhruddin Iraqi, Fariduddin Attar and Sultan Bahu (about 227,000 lines in all). A [library](web/public/library/index.html) holds the Kar Naino Deedar discourse guides and the Anurag Sagar.

- **Read** the Granth voice by voice and ang by ang: the Gurmukhi exactly as it stands, a romanisation to read along, and English study renderings where they have been written (Japji Sahib so far).
- **Study graph** for each voice (Guru Nanak … Guru Tegh Bahadur, Bhagat Kabir, Namdev, Ravidas, Sheikh Farid, the other Bhagats, the Bhatts, the Gursikhs, Raagmala): every figure, place, idea and raag it names.
- **3D Cosmos**: fourteen galaxies, one per voice, around a golden core of the ideas they share. Colour the sky by voice, by kind, or by **raag**.
- **Across the banis**: one idea (Naam, Hukam, Haumai, Maaiaa …) or one raag followed through every voice that names it.
- **Find Connections**: the shortest line-cited thread between any two names, e.g. Sheikh Farid → Guru Tegh Bahadur.
- **Ask a question** (bring your own free AI key) and **Add to your AI** (a remote MCP server at `/api/mcp`).

Every link cites the line of Gurbani it stands on (`m1:1.1.11` = Mahalla 1, section 1 Jap, Ang 1, line 11).

## Built on Viśvarūpa

This project is a fork of **[Viśvarūpa](https://github.com/himanshumohanty-git24/visvarupa)** by Himanshu Mohanty and contributors (MIT), an open-source knowledge graph of India's Sanskrit scriptures. The reader, study graph, 3D cosmos, path finder, gates and compiler are its design; this fork replaces the nine Sanskrit packs with the Guru Granth Sahib and adapts the pipeline and site to Gurmukhi. Agent rules from the original live in `CLAUDE.md` and still apply where they make sense (provenance, never retyping scripture, licences as data).

## Sources

- **Gurbani:** the [Shabad OS database](https://github.com/shabados/database) (MIT), primary Gurmukhi only, standard 1,430-ang pagination. Its third-party translations are not used.
- **Dasam Granth, Bhai Gurdas, Bhai Nand Lal:** the same Shabad OS database (MIT).
- **Rumi, Iraqi, Attar, Sultan Bahu:** Persian text from [Ganjoor's public data export](https://github.com/ganjoor/ganjoor-data) (classical texts; the export states no licence, so it is credited). Extract with `pipeline/scripts/extract_ganjoor.py` and the specs in `pipeline/scripts/ganjoor/`.
- **Anurag Sagar:** English edition ed. Bhai Jamal (2008), shared unaltered under CC BY-NC-ND 3.0.
- **English:** study renderings written for this project (CC BY 4.0), marked as such on every line. They are a reading aid, not an authoritative translation.

## Run it

```bash
uv sync && export PYTHONUTF8=1
# 1. flatten Shabad OS into data/raw/sggs/sggs.jsonl (gitignored)
git clone --depth 1 https://github.com/shabados/database /tmp/shabados
python3 -I pipeline/scripts/extract_sggs.py /tmp/shabados/collections data/raw/sggs/sggs.jsonl SGGS
for s in SDGR VBGJ KSBG GZNL GJNL JBNL ZNNL; do python3 -I pipeline/scripts/extract_sggs.py /tmp/shabados/collections data/raw/sggs/$s.jsonl $s; done
# Persian (clone https://github.com/ganjoor/ganjoor-data to /tmp/gd)
python3 -I pipeline/scripts/extract_ganjoor.py /tmp/gd data/raw/sggs/rumi.jsonl RUMI "Maulana Rumi" pipeline/scripts/ganjoor/rumi.spec.json   # likewise iraqi, attar, bahu
# 2. build the packs (one per voice) + English study renderings from study/gurbani/*.tsv
uv run visvarupa ingest-gurbani
uv run visvarupa validate packs && uv run visvarupa build-bridges
# 3. compile the site data and run the site
uv run visvarupa compile
cd web && pnpm install && pnpm dev
```

The committed `packs/` are all Vercel needs: `vercel.json` runs `web/scripts/build.sh`, which compiles them and builds `web/dist`.

## Add English for another bani

Write `study/gurbani/<name>.tsv` with one `locus<TAB>English` per line (loci from the reader), then `uv run visvarupa ingest-gurbani` and `uv run visvarupa validate packs`. The gates reject any line whose locus does not exist.

## Licence

Code MIT (see `LICENSE`, which keeps the original Viśvarūpa notice) · graph data and study renderings CC BY 4.0.
