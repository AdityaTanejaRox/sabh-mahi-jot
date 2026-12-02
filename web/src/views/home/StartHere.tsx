// "Start here": the first thing under the opening – five plain doors, one per thing a visitor can do (read, ask,
// connect two names, explore in 3D, help), each saying what happens in a sentence, plus how to read a verse
// reference. id="start-here" is the hero's "New here?" scroll target. Counts come from index.json.
import type { ReactNode } from "react";
import { href, type Route } from "../../lib/router";
import { useUI } from "../../lib/store";
import type { SiteIndex } from "../../lib/types";
import { Reveal } from "../../lib/motion";
import { sacredTexts } from "./words";
import "./start.css";

const ICONS: Record<string, ReactNode> = {
  read: <path d="M3.5 5.5c2.6-1.2 5.4-1.2 8.5.6v13c-3.1-1.8-5.9-1.8-8.5-.6zM20.5 5.5c-2.6-1.2-5.4-1.2-8.5.6v13c3.1-1.8 5.9-1.8 8.5-.6z" />,
  ask: <path d="M4 5.5h16v10.5H10l-4.5 3.5V16H4zM9 10.5h.01M12 10.5h.01M15 10.5h.01" />,
  connect: <><circle cx="5.5" cy="16.5" r="2.4" /><circle cx="18.5" cy="7.5" r="2.4" /><circle cx="12" cy="12" r="1.6" /><path d="M7.4 15.1l3.3-2.3M13.3 11.1l3.3-2.3" /></>,
  cosmos: <><circle cx="12" cy="12" r="2.6" /><ellipse cx="12" cy="12" rx="9.5" ry="4" transform="rotate(-24 12 12)" /><circle cx="19.6" cy="8.3" r="1" /></>,
  help: <><circle cx="12" cy="12" r="8.5" /><path d="M12 8v8M8 12h8" /></>,
  library: <><path d="M4.5 4.5h3v15h-3zM9.5 4.5h3v15h-3zM14.5 5.2l2.9-.8 3.6 14.3-2.9.8z" /></>,
};

interface Door { k: string; title: string; body: string; cta: string; to?: Route; act?: () => void; note?: string }

export default function StartHere({ idx }: { idx: SiteIndex | null }) {
  const { setScholarOpen } = useUI();
  const texts = sacredTexts(idx?.packs.length);
  const doors: Door[] = [
    { k: "read", title: "Read a Bani", to: { view: "explore" }, cta: "Choose a bani",
      body: `Open any of the ${texts} and read it ang by ang: the Gurmukhi, a romanisation to read along, and English beside it wherever a rendering has been written.` },
    { k: "ask", title: "Ask a question", act: () => setScholarOpen(true), cta: "Ask a question", note: "Needs a free AI key, set up once",
      body: "Ask in plain English, such as “What is Hukam?”. You get a short answer, the exact verses it comes from, and a map of who is involved." },
    { k: "connect", title: "See how two names connect", to: { view: "paths" }, cta: "Find a connection",
      body: "Pick any two figures or ideas, say Bhagat Kabir and Guru Tegh Bahadur, and follow the chain of lines that links them, across the banis." },
    { k: "cosmos", title: "Explore everything in 3D", to: { view: "observatory" }, cta: "Enter the 3D Cosmos",
      body: "Fly through every bani, figure, idea and raag as a sky of stars, and zoom into any one of them." },
    { k: "library", title: "Open the library", act: () => window.location.assign("/library/index.html"), cta: "Open the library",
      body: "The Kar Naino Deedar roadmap and discourse atlas, the complete Anurag Sagar guide with its PDF, and the saints still to join the map." },
    { k: "help", title: "Help it grow", to: { view: "renaissance" }, cta: "Ways to help",
      body: "Use Sabh Mahi Jot inside your AI assistant, or help write the line-by-line English." },
  ];
  return (
    <section className="sh" id="start-here" aria-labelledby="sh-title">
      <header className="sh-hd">
        <Reveal className="eyebrow">Start here</Reveal>
        <Reveal as="h2" id="sh-title" className="display-2" delay={1}>What you can do on Sabh Mahi Jot</Reveal>
        <Reveal as="p" className="lede" delay={2}>
          Sabh Mahi Jot gathers the Sri Guru Granth Sahib, the Dasam Granth, Bhai Gurdas and Bhai Nand Lal, and the Sufi masters Rumi,
          Iraqi, Attar and Sultan Bahu: {texts} in one map where every link points to the line it comes from. Pick a place to begin.
        </Reveal>
      </header>
      <ol className="sh-grid">
        {doors.map((d, i) => {
          const inner = (
            <>
              <span className="sh-ico" aria-hidden><svg viewBox="0 0 24 24" width="26" height="26">{ICONS[d.k]}</svg></span>
              <span className="sh-t">{d.title}</span>
              <span className="sh-body">{d.body}</span>
              {d.note ? <span className="sh-note">{d.note}</span> : null}
              <span className="sh-go">{d.cta} <span aria-hidden>→</span></span>
            </>
          );
          return (
            <Reveal as="li" key={d.k} className="sh-item" delay={1 + i}>
              {d.to ? <a className="sh-card" href={href(d.to)}>{inner}</a>
                : <button type="button" className="sh-card" onClick={d.act}>{inner}</button>}
            </Reveal>
          );
        })}
      </ol>
      <Reveal as="p" className="sh-tip" delay={3}>
        <b>Reading a reference:</b> <span className="locus sh-locus">m1:1.2.5</span> means Mahalla 1 (Guru Nanak), section 1 (Jap),
        Ang 2, line 5. Click any reference like it on the site to read that line.
      </Reveal>
    </section>
  );
}
