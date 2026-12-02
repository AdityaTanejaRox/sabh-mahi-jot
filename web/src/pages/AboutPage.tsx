// #/about – what Sabh Mahi Jot is, who made it, what it is built on, and the colophon (sources and licences).
// Corpus numbers come from index.json; links live in lib/siteMeta.ts.
import { useEffect, useState } from "react";
import { loadIndex } from "../lib/data";
import { fmt } from "../lib/format";
import { DrawRule, Reveal } from "../lib/motion";
import { href } from "../lib/router";
import { CREATOR, LINEAGE } from "../lib/siteMeta";
import type { SiteIndex } from "../lib/types";
import "./about.css";

export default function AboutPage() {
  const [idx, setIdx] = useState<SiteIndex | null>(null);
  useEffect(() => {
    let live = true;
    loadIndex().then((i) => live && setIdx(i)).catch(() => undefined);
    return () => { live = false; };
  }, []);
  const lines = idx ? idx.packs.reduce((a, p) => a + (p.counts.spine_verses ?? 0), 0) : null;

  return (
    <div className="page about">
      <section className="ab-hero" style={{ gridTemplateColumns: "1fr" }}>
        <div className="ab-hero-txt">
          <Reveal className="ab-role">About · ਸਭ ਮਹਿ ਜੋਤਿ</Reveal>
          <Reveal as="h1" className="ab-name" delay={1}>Sabh Mahi Jot</Reveal>
          <Reveal as="p" className="ab-bio" delay={2}>
            A living map of the Sri Guru Granth Sahib and the saints who sang of the same Light: the Dasam Granth, Bhai Gurdas and
            Bhai Nand Lal, and the Sufi masters Rumi, Iraqi, Attar and Sultan Bahu. {lines ? fmt(lines) : "Over 200,000"} lines in their
            own script, with the voices who sang them, the raags and works they sang in, and the ideas that run between them.
            Every link on the map names the line of Gurbani it stands on, so you can always go back to the Guru’s own words.
          </Reveal>
          <Reveal as="p" className="ab-bio" delay={3}>
            Made by {CREATOR.name}. It is built on <a href={LINEAGE[0].url} target="_blank" rel="noopener noreferrer">Viśvarūpa</a>, an
            open-source knowledge graph of India’s Sanskrit scriptures by Himanshu Mohanty, released under the MIT licence: the reader,
            the study graph, the 3D cosmos and the path finder are his design, turned here toward the Granth.
          </Reveal>
          <Reveal className="ab-cta" delay={4}>
            <a className="btn primary ab-primary" href={href({ view: "explore" })}>Start reading <span aria-hidden>→</span></a>
            <a className="ab-pill" href={href({ view: "observatory" })}>Explore the 3D Cosmos <span aria-hidden>→</span></a>
            {CREATOR.website ? <a className="ab-pill" href={CREATOR.website} target="_blank" rel="noopener noreferrer">{CREATOR.websiteLabel} ↗</a> : null}
          </Reveal>
        </div>
      </section>

      <DrawRule className="ab-rule" />

      <Reveal as="section" className="ab-colophon" aria-labelledby="ab-honest-h">
        <header className="ab-sec-hd">
          <div className="eyebrow">How to read what you find here</div>
          <h2 className="display-3" id="ab-honest-h">What is the Guru’s, and what is ours</h2>
        </header>
        <dl className="ab-ledger">
          <div><dt>The Gurmukhi</dt><dd>Exactly as it stands in the Granth, never retyped. Only the vishraam (pause) marks of the source are
            left out of the display.</dd></div>
          <div><dt>The romanisation</dt><dd>Made by code from the Gurmukhi, to help you read along. It follows how Gurbani is usually
            read aloud, but it is a reading aid, not a scholarly transliteration.</dd></div>
          <div><dt>The English</dt><dd>Where a line has English, it is a <i>study rendering</i> written for this project and marked as
            such. It is an aid to understanding, not a translation with any authority. For the meaning, go to the Gurmukhi, a
            trusted teeka, and the sangat.</dd></div>
          <div><dt>The links</dt><dd>Names of the Divine, figures, places and ideas are found by matching the words of each line.
            Each link quotes the words it rests on. Some will be wrong, and they are marked for review rather than hidden.</dd></div>
        </dl>
      </Reveal>

      <Reveal as="section" className="ab-colophon" aria-labelledby="ab-colophon-h">
        <header className="ab-sec-hd">
          <div className="eyebrow">Colophon</div>
          <h2 className="display-3" id="ab-colophon-h">Sources &amp; licences</h2>
        </header>
        <dl className="ab-ledger">
          <div><dt>Gurbani</dt><dd>Sri Guru Granth Sahib, standard 1,430-ang pagination, Gurmukhi from the Shabad OS database (MIT).
            Its translations are not used.</dd></div>
          <div><dt>Dasam Granth, Bhai Gurdas, Bhai Nand Lal</dt><dd>Gurmukhi from the Shabad OS database (MIT). Which parts of
            the Dasam Granth are Guru Gobind Singh's own is debated; this follows the Shabad OS edition.</dd></div>
          <div><dt>Rumi, Iraqi, Attar, Sultan Bahu</dt><dd>Persian text from Ganjoor's public data export (ganjoor.net). Classical
            texts; Ganjoor states no licence for the export, so it is credited here.</dd></div>
          <div><dt>Software</dt><dd>Viśvarūpa by Himanshu Mohanty and contributors (MIT), adapted for Gurbani.</dd></div>
          <div className="ab-lic"><dt>Licences</dt><dd>Code MIT · Graph data and study renderings CC BY 4.0</dd></div>
        </dl>
      </Reveal>
    </div>
  );
}
