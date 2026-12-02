// Copperplate artwork (optimised WebP from pipeline/scripts/process_assets.py → public/assets/).
// Width/height always set (zero layout shift); lazy + async below the fold, fetchpriority=high for the hero.
//   <Art name="plate-mahabharata" alt="…" />          plates (900 w), banners/hero/arch (1600 w + 800 w srcset)
//   <Icon name="curse" size={18} />                   12 mechanics/kind icons (transparent gold, 256²)
//   <Medallion name="krishna" size={112} />           8 circular figure portraits (320²)
// Light theme: black-ground engravings are re-inked as sepia-on-parchment by CSS (.art.engraving), icons are
// darkened to bronze (.ico) – see styles.css "artwork".
import type { CSSProperties } from "react";
import { ASSET_DIMS } from "../lib/assets.gen";
import { PACK_PLATES } from "../lib/data";
import type { PackIndexEntry } from "../lib/types";

const BASE = `${import.meta.env.BASE_URL}assets/`;

export const ICONS = ["curse", "boon", "vow", "conflict", "prophecy", "person", "place", "object", "concept", "text", "bridge", "event"] as const;
export type IconName = (typeof ICONS)[number];

/** entity kind / mechanic / layer → icon */
export function iconFor(kind: string): IconName | null {
  const k = kind.toLowerCase();
  if ((ICONS as readonly string[]).includes(k)) return k as IconName;
  if (k === "group" || k === "lineage" || k === "seer") return "person";
  if (k === "concept" || k === "practice" || k === "emotion" || k === "dilemma" || k === "tattva" || k === "deity") return "concept";
  if (k === "story" || k === "ritual") return "event";
  if (k === "meter" || k === "ascription" || k === "hymn") return "text";
  if (k === "hub") return "bridge";
  return null;
}

export const FIGURES: readonly { name: string; label: string; slug: string; id: string }[] = []; // no portraits: the Gurus and Bhagats are not depicted
export type FigureName = string;
const FIGURE_BY_ID = new Map<string, FigureName>(FIGURES.map((f) => [f.id, f.name]));
/** medallion for an entity id, if we have one (e.g. chain casts, hub members) */
export const figureFor = (id: string): FigureName | null => FIGURE_BY_ID.get(id) ?? null;

/** legacy slug → plate map; index.json (manifest ui.plate) is the source of truth – see plateOf */
export const PLATE: Record<string, string> = {};

/** the pack's copperplate asset, if it has been processed (process_assets.py); null → draw the TitlePlate */
export function plateOf(slug: string): string | null {
  const name = PACK_PLATES.get(slug) ?? PLATE[slug];
  return name && ASSET_DIMS[name] ? name : null;
}

const dims = (name: string): [number, number] => ASSET_DIMS[name] ?? [1, 1];

/** A Bani's bookplate: its copperplate art, or – for a text whose art has not been made yet – an engraved
 *  title plate (yantra in the pack's accent + the Gurmukhi title), so every shelf, atlas and band stays complete. */
export function PackArt({ p, sizes, priority, alt = "" }: {
  p: Pick<PackIndexEntry, "slug" | "title">; sizes?: string; priority?: boolean; alt?: string;
}) {
  const name = plateOf(p.slug);
  return name ? <Art name={name} alt={alt} sizes={sizes} priority={priority} /> : <TitlePlate title={p.title} />;
}

export function TitlePlate({ title }: { title: PackIndexEntry["title"] }) {
  const petals = Array.from({ length: 32 }, (_, i) => i * 11.25);
  return (
    <svg className="art title-plate" viewBox="0 0 900 600" preserveAspectRatio="xMidYMid slice" aria-hidden>
      <rect width="900" height="600" className="tp-ground" />
      <g className="tp-frame">
        <rect x="22" y="22" width="856" height="556" />
        <rect x="34" y="34" width="832" height="532" />
      </g>
      {/* the light only: every frame that shows a plate prints the title beside it */}
      <g className="tp-yantra" transform="translate(450 282)">
        {[176, 150, 60].map((r) => <circle key={r} r={r} />)}
        {petals.map((a, k) => <line key={a} transform={`rotate(${a})`} x1="0" y1={k % 2 ? -76 : -70} x2="0" y2={k % 2 ? -118 : -138} />)}
        <circle r="14" className="tp-bindu" />
      </g>
      <title>{title.en ?? title.iast ?? ""}</title>
    </svg>
  );
}

export function assetUrl(name: string): string {
  return `${BASE}${name}.webp`;
}

export function Art({ name, alt = "", priority = false, className = "", sizes, style, engraving = true }: {
  name: string; alt?: string; priority?: boolean; className?: string; sizes?: string; style?: CSSProperties;
  /** black-ground engraving → sepia re-ink on parchment (default true) */
  engraving?: boolean;
}) {
  if (!ASSET_DIMS[name]) return null; // artwork not shipped (the Sanskrit canon's engravings were retired)
  const [w, h] = dims(name);
  // responsive cuts written by process_assets.py: plates have -480, wide art has -800
  const cuts = [480, 800].filter((v) => ASSET_DIMS[`${name}-${v}`]);
  const srcSet = cuts.length ? [...cuts.map((v) => `${assetUrl(`${name}-${v}`)} ${v}w`), `${assetUrl(name)} ${w}w`].join(", ") : undefined;
  return (
    <img
      src={assetUrl(name)}
      srcSet={srcSet}
      sizes={srcSet ? sizes ?? "100vw" : undefined}
      width={w}
      height={h}
      alt={alt}
      loading={priority ? "eager" : "lazy"}
      decoding={priority ? "sync" : "async"}
      // React 19 knows fetchPriority
      fetchPriority={priority ? "high" : "auto"}
      className={`art${engraving ? " engraving" : ""}${className ? ` ${className}` : ""}`}
      style={style}
      draggable={false}
    />
  );
}

export function Icon({ name, size = 18, title, className = "" }: { name: IconName; size?: number; title?: string; className?: string }) {
  return (
    <img
      src={assetUrl(`icons/${name}`)} width={size} height={size} alt={title ?? ""} title={title}
      loading="lazy" decoding="async" className={`ico${className ? ` ${className}` : ""}`} draggable={false}
      aria-hidden={title ? undefined : true}
    />
  );
}

export function Medallion({ name, size = 96, alt, className = "" }: { name: FigureName; size?: number; alt?: string; className?: string }) {
  return (
    <img
      src={assetUrl(`figures/${name}`)} width={size} height={size} alt={alt ?? ""} loading="lazy" decoding="async"
      className={`medallion${className ? ` ${className}` : ""}`} draggable={false}
    />
  );
}

/** the brand mark: one point of light (jot) in two rings, its rays reaching every direction – drawn inline, no asset */
const RAYS = Array.from({ length: 24 }, (_, i) => i * 15);
export function Emblem({ size = 28, className = "", spin = false }: { size?: number; className?: string; spin?: boolean }) {
  const small = size <= 40;
  return (
    <svg width={size} height={size} viewBox="-50 -50 100 100" aria-hidden
      className={`emblem emblem-jot${spin ? " emblem-spin" : ""}${className ? ` ${className}` : ""}`}>
      <g fill="none" stroke="#c9a45c" strokeWidth={small ? 3.2 : 1.6} strokeLinecap="round">
        <circle r="46" />
        {!small && <circle r="40" strokeWidth="0.8" opacity="0.7" />}
        {RAYS.map((a, k) => (
          <line key={a} x1="0" y1={k % 2 ? -17 : -13} x2="0" y2={k % 2 ? -29 : (small ? -36 : -35)} transform={`rotate(${a})`}
            opacity={k % 2 ? 0.55 : 1} strokeWidth={small ? (k % 2 ? 0 : 3) : (k % 2 ? 0.9 : 1.6)} />
        ))}
      </g>
      <circle r={small ? 8 : 7} fill="#e8c77a" />
      {!small && <circle r="12" fill="none" stroke="#c9a45c" strokeWidth="0.8" opacity="0.8" />}
    </svg>
  );
}
