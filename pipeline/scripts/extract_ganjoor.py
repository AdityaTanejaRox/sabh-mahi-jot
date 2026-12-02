"""Flatten Ganjoor poems (Persian) into the same line records as extract_sggs.py.

usage: python -I extract_ganjoor.py <ganjoor-data root> <out.jsonl> <author code> <author latin> <spec.json>
spec.json: [[section_name_latin, "poets/<poet>/<cat path>"], ...] in reading order. Every poem of a category
(recursively, in table-of-contents order) is one "shabad"; each couplet (both misras joined) is one line.
Record: {seq, ang: poem number in section, line: couplet number, section_idx, section, author, author_latn,
shabad: ganjoor poem id, gurmukhi: the text (field name shared with the Gurbani extractor), title, url}
"""
import json
import sys
from pathlib import Path

root, out, code, latn, spec = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], sys.argv[4], sys.argv[5]
spec = json.loads(Path(spec).read_text(encoding="utf-8"))


def poems_of(cat_dir: Path):
    cat = json.loads((cat_dir / "_cat.json").read_text(encoding="utf-8"))
    for p in cat.get("Poems", []):
        yield root / "poets" / (p["FullUrl"].lstrip("/") + ".json")
    for c in cat.get("ChildCats", []):
        yield from poems_of(root / "poets" / c["FullUrl"].lstrip("/"))


recs, seq, shabads = [], 0, 0
for si, (sec_name, cat_path) in enumerate(spec):
    for pn, pf in enumerate(poems_of(root / cat_path), 1):
        d = json.loads(pf.read_text(encoding="utf-8"))
        shabads += 1
        by_couplet: dict[int, list[str]] = {}
        for v in sorted(d.get("Verses", []), key=lambda v: v["VOrder"]):
            by_couplet.setdefault(v.get("CoupletIndex", v["VOrder"]), []).append(v["Text"].strip())
        for k, (ci, parts) in enumerate(sorted(by_couplet.items()), 1):
            seq += 1
            recs.append({"seq": seq, "ang": pn, "line": k, "section_idx": si, "section": sec_name, "author": code,
                         "author_latn": latn, "shabad": f"g{d['Id']}", "gurmukhi": " / ".join(p for p in parts if p),
                         "title": d.get("Title"), "url": "https://ganjoor.net" + d.get("FullUrl", "")})
out.parent.mkdir(parents=True, exist_ok=True)
with out.open("w", encoding="utf-8") as f:
    for r in recs:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
print(json.dumps({"lines": seq, "poems": shabads, "sections": len(spec)}))
