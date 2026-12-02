// "Voices of the Canon": the eight copperplate medallions (FIGURES), each with a verbatim quotation taken ONLY from
// the compiled data (quotes.ts): the figure's own spoken verse where the Bani ships its passages, otherwise the
// short Gurmukhi quote stored on one of the figure's cited connections. With neither, the card keeps its role line
// (our own words, a description, never a quotation) and the first verse on which the graph cites the figure.
// Everything loads only when the strip approaches the viewport.
import { useEffect, useRef, useState, type CSSProperties } from "react";
import { LocusBadge } from "../../components/Bits";
import { entityTable, loadIndex, readRoute } from "../../lib/data";
import { packColor, plainPred } from "../../lib/format";
import { Reveal, useInView } from "../../lib/motion";
import { href } from "../../lib/router";
import type { PackIndexEntry } from "../../lib/types";
import "./home.css";
import { halfLines } from "./Hero";
import { resolveVoices, type Voice } from "./quotes";
import { shortTitle, spellCap } from "./words";

/** the voices on the home strip: no portraits (the Gurus and Bhagats are not depicted), a Gurmukhi initial instead */
const FIGURES = [
  { name: "nanak", label: "Guru Nanak", initial: "ਨ", slug: "guru-nanak", id: "m1:person/nanak" },
  { name: "angad", label: "Guru Angad", initial: "ਅ", slug: "guru-angad", id: "m2:person/angad" },
  { name: "amardas", label: "Guru Amar Das", initial: "ਅ", slug: "guru-amar-das", id: "m3:person/amardas" },
  { name: "ramdas", label: "Guru Ram Das", initial: "ਰ", slug: "guru-ram-das", id: "m4:person/ramdas" },
  { name: "arjan", label: "Guru Arjan", initial: "ਅ", slug: "guru-arjan", id: "m5:person/arjan" },
  { name: "tegh-bahadur", label: "Guru Tegh Bahadur", initial: "ਤ", slug: "guru-tegh-bahadur", id: "m9:person/tegh-bahadur" },
  { name: "kabir", label: "Bhagat Kabir", initial: "ਕ", slug: "bhagat-kabir", id: "kabir:person/kabir" },
  { name: "farid", label: "Sheikh Farid", initial: "ਫ", slug: "sheikh-farid", id: "farid:person/farid" },
] as const;
type FigureName = (typeof FIGURES)[number]["name"];

/** short editorial roles: descriptions, not quotations */
const ROLE: Record<FigureName, string> = {
  nanak: "The first Guru, from Talwandi to Kartarpur",
  angad: "Bhai Lehna, made a limb of the Guru",
  amardas: "The third Guru, who served at Goindwal",
  ramdas: "The fourth Guru, founder of Ramdaspur",
  arjan: "The fifth Guru, who compiled the Granth",
  "tegh-bahadur": "The ninth Guru, who gave his head for the freedom of faith",
  kabir: "The weaver of Kashi",
  farid: "The Sufi of Pakpattan",
};

function Initial({ ch }: { ch: string }) {
  return <span className="vc-initial" lang="pa" aria-hidden>{ch}</span>;
}

export default function Voices() {
  const ref = useRef<HTMLElement>(null);
  const near = useInView(ref, "700px");
  const [packs, setPacks] = useState<PackIndexEntry[] | null>(null);
  const [first, setFirst] = useState<Record<string, string | null>>({});
  const [voices, setVoices] = useState<Record<string, Voice | null> | null>(null);

  useEffect(() => {
    if (!near) return;
    let live = true;
    loadIndex().then((i) => {
      if (!live) return;
      setPacks(i.packs);
      resolveVoices(FIGURES, i.packs).then((v) => live && setVoices(v)).catch(() => live && setVoices({}));
    }).catch(() => live && setVoices({}));
    const slugs = [...new Set(FIGURES.map((f) => f.slug))];
    Promise.all(slugs.map((s) => entityTable(s).then((t) => FIGURES.filter((f) => f.slug === s).map((f) => {
      const i = t.byId.get(f.id);
      return [f.id, i === undefined ? null : t.rows[i][6]] as [string, string | null];
    })).catch(() => [] as [string, string | null][])))
      .then((xs) => { if (live) setFirst(Object.fromEntries(xs.flat())); });
    return () => { live = false; };
  }, [near]);

  const packOf = (slug: string) => packs?.find((p) => p.slug === slug);

  return (
    <section className="vc" ref={ref} aria-labelledby="vc-title">
      <header className="hm-head">
        <Reveal className="eyebrow">{spellCap(FIGURES.length)} voices · every line quoted word for word</Reveal>
        <Reveal as="h2" id="vc-title" className="display-2" delay={1}>Voices of the Banis</Reveal>
        <Reveal as="p" className="lede" delay={2}>
          Gurus and Bhagats whose bani the Granth gathers. Each line is quoted exactly as it stands in the Granth, with its
          reference. Tap a name to open that voice’s page.
        </Reveal>
      </header>

      <ol className="vc-grid" aria-label="Figures">
        {FIGURES.map((f, i) => {
          const p = packOf(f.slug);
          const v = voices ? voices[f.id] ?? null : undefined;
          const open = href({ view: "explore", slug: f.slug, focus: f.id });
          const locus = v === undefined ? null : v ? v.locus : first[f.id] ?? null;
          const readSlug = v ? v.slug : f.slug;
          return (
            <Reveal as="li" key={f.id} className="vc-card" delay={1 + (i % 4)} style={{ "--pk": packColor(f.slug) } as CSSProperties}>
              <a className="vc-medal" href={open} aria-label={`${f.label}: open their page`}>
                <span className="vc-ring" aria-hidden />
                <Initial ch={f.initial} />
              </a>
              <div className="vc-text">
                <span className="vc-pack">{p ? shortTitle(p) : " "}</span>
                <h3 className="vc-name"><a href={open}>{f.label}</a></h3>
                <p className="vc-role">{ROLE[f.name]}</p>
                {v === undefined ? (
                  <span className="vc-q-sk skeleton" aria-hidden />
                ) : v ? (
                  <figure className="vc-q">
                    <QuoteText text={v.text} verse={v.kind === "spoken"} />
                    <figcaption className="vc-q-cap">
                      {v.kind === "spoken" ? (
                        <>Spoken by {v.speaker}{packOf(v.slug) ? <> · {shortTitle(packOf(v.slug)!)}</> : null}</>
                      ) : v.edge ? (
                        <>Quoted for <span className="vc-q-edge">{v.edge.sLabel} <i>{plainPred(v.edge.p)}</i> {v.edge.tLabel}</span></>
                      ) : null}
                    </figcaption>
                  </figure>
                ) : null}
                <div className="vc-meta">
                  {locus ? (
                    <>
                      <LocusBadge locus={locus} to={v?.to} />
                      <a className="vc-read" href={href(readRoute(readSlug, locus))}>Read line <span aria-hidden>→</span></a>
                    </>
                  ) : v === undefined ? null : <span className="vc-none">no cited verse yet</span>}
                </div>
              </div>
            </Reveal>
          );
        })}
      </ol>
    </section>
  );
}

const DEVA = /[\u0A00-\u0A7F]/; // Gurmukhi block

/** The quotation exactly as stored. A verse is split into its half-lines at the daṇḍas, and each line's last word
 *  is kept together with its daṇḍa so the mark never wraps onto a line of its own (layout only; no character
 *  is added, dropped or changed). Long sandhi compounds get a smaller size so they fit unbroken.
 *  Gurmukhi quotes get lang="pa" and the Gurmukhi face. */
function QuoteText({ text, verse }: { text: string; verse: boolean }) {
  const deva = DEVA.test(text);
  const lines = verse ? halfLines(text, deva ? "dev" : "iast") : [text];
  const longest = Math.max(0, ...text.split(/\s+/).map((w) => w.length));
  const cls = [deva ? "vc-q-deva" : "", longest > 26 ? "vc-q-long" : ""].filter(Boolean).join(" ");
  return (
    <blockquote lang={deva ? "sa" : "sa-Latn"} className={cls || undefined}>
      {lines.map((l, k) => {
        const m = /^(.*\s)?([^\s|।॥]+\s*[|।॥]+)$/u.exec(l);
        return (
          <span key={k} className="vc-q-l">
            {m ? <>{m[1] ?? ""}<span className="vc-q-nw">{m[2]}</span></> : l}
          </span>
        );
      })}
    </blockquote>
  );
}
