"""Flatten the Shabad OS SGGS collection into one JSONL of lines (Gurmukhi only).

usage: python -I extract_sggs.py <shabados/collections> <out.jsonl>
Each record: {seq, ang, line, section_idx, section, author, author_latn, shabad, shabad_seq, line_id, gurmukhi}
Translations in the source are third-party and are deliberately NOT copied.
"""
import json
import sys
import tomllib
from pathlib import Path

root = Path(sys.argv[1])
out = Path(sys.argv[2])


def load(kind: str, ident: str):
    if kind in ("lines", "line-groups"):
        p = root / kind / ident[0] / f"{ident}.toml" if kind == "line-groups" else None
        if kind == "lines":
            p = root / kind / ident[0] / ident[:2] / f"{ident}.toml"
        if not p.exists():
            hits = list((root / kind).rglob(f"{ident}.toml"))
            p = hits[0]
    else:
        p = root / kind / f"{ident}.toml"
    return tomllib.loads(p.read_text(encoding="utf-8"))


SRC_ID = sys.argv[3] if len(sys.argv) > 3 else "SGGS"
src = load("sources", SRC_ID)
authors = {}
recs = []
seq = 0
shabad_seq = 0
for si, sec_id in enumerate(src["sections"]):
    sec = load("sections", sec_id)
    sec_name = sec["name"].get("Latn") or sec["name"].get("Guru")
    for lg_id in sec["lineGroups"]:
        lg = load("line-groups", lg_id)
        shabad_seq += 1
        a = lg.get("author", "")
        if a and a not in authors:
            ad = load("authors", a)
            authors[a] = ad["name"].get("Latn", a)
        for lid in lg["lines"]:
            ln = load("lines", lid)
            prim = [c for c in ln.get("content", []) if c.get("type") == "primary"]
            if not prim:
                continue
            c = prim[0]
            seq += 1
            recs.append({
                "seq": seq, "ang": c.get("page"), "line": c.get("line"), "section_idx": si,
                "section": sec_name, "author": a, "author_latn": authors.get(a, a),
                "shabad": lg_id, "shabad_seq": shabad_seq, "line_id": lid,
                "gurmukhi": c["data"], "asset": c["asset"],
            })

out.parent.mkdir(parents=True, exist_ok=True)
with out.open("w", encoding="utf-8") as f:
    for r in recs:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
print(json.dumps({"lines": seq, "shabads": shabad_seq, "sections": len(src["sections"]),
                  "authors": len(authors), "angs": len({r['ang'] for r in recs})}))
