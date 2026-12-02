"""Gurbani packs: romanisation, lexicon tagging, and the committed packs passing every gate."""
from pathlib import Path

import pytest

from visvarupa.gurbani import PACKS, build_lexicon, clean_gurmukhi, romanise, tag_line

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("g, want", [
    ("ੴ ਸਤਿ ਨਾਮੁ ਕਰਤਾ ਪੁਰਖੁ ਨਿਰਭਉ ਨਿਰਵੈਰੁ;", "ik oankaar sat naam kartaa purakh nirbhau nirvair"),
    ("ਹੈ ਭੀ ਸਚੁ; ਨਾਨਕ. ਹੋਸੀ ਭੀ ਸਚੁ ॥੧॥", "hai bhee sach naanak hosee bhee sach ||1||"),
    ("ਓੜਕ ਓੜਕ ਭਾਲਿ ਥਕੇ", "orak orak bhaal thake"),
    ("ਸੈਭੰ ਗੁਰ ਪ੍ਰਸਾਦਿ ॥", "saibhan gur prasaad ||"),
])
def test_romanise(g, want):
    assert romanise(g) == want


def test_clean_keeps_letters_drops_vishraam():
    assert clean_gurmukhi("ਹੈ ਭੀ ਸਚੁ; ਨਾਨਕ. ਹੋਸੀ") == "ਹੈ ਭੀ ਸਚੁ ਨਾਨਕ ਹੋਸੀ"


def test_tag_line_quotes_the_verbatim_word():
    single, multi = build_lexicon()
    hits = {e[1]: w for e, w in tag_line("ਹੁਕਮੀ ਹੋਵਨਿ ਆਕਾਰ ਹੁਕਮੁ ਨ ਕਹਿਆ ਜਾਈ".split(), single, multi)}
    assert hits == {"hukam": "ਹੁਕਮੀ"}


def test_every_author_pack_validates():
    from visvarupa.gates import validate_path

    for slug, *_ in PACKS:
        p = ROOT / "packs" / slug
        if not p.exists():
            pytest.skip("packs not ingested (run `uv run visvarupa ingest-gurbani`)")
        _, issues, _ = validate_path(p, budgets=False)
        errors = [i for i in issues if i.severity == "error"]
        assert not errors, (slug, errors[:3])
