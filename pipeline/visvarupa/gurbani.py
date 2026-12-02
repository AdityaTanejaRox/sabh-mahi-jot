"""Gurbani: the Sri Guru Granth Sahib as Tradition Packs, one per author (or author family).

Source: a flattened, Gurmukhi-only export of the Shabad OS database (MIT), produced by
`pipeline/scripts/extract_sggs.py` into `data/raw/sggs/sggs.jsonl`. Only the primary Gurmukhi is used; Shabad OS's
third-party translations are never read.

Locus grammar: `<corpus>:<section>.<ang>.<line>` where section is the 1-based section number of the Granth
(1 Jap … 5 Siree Raag … 51 Raagmala), ang is the page (1–1430) and the last number the pankti's place on that ang:
`m1:1.1.1` = Guru Nanak, Jap, Ang 1, line 1. The spine's books are the sections (raags), its units are angs.

Deterministic layers (no LLM): passages (Gurmukhi verbatim + readable romanisation), shabad segments with their
author as speaker, SPOKE edges (author → first line of each shabad), raag membership (author COMPOSED_IN raag), and
lexicon tags (MENTIONS) for the figures, places and ideas listed in `GURBANI_LEXICON`, quoted verbatim.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import re
from collections import Counter, defaultdict
from pathlib import Path

from .util import read_json, read_jsonl, repo_root, write_json, write_jsonl

# ---------------------------------------------------------------------------------------------- packs
# (slug, id/corpus, title, Gurmukhi title, short, accent, thesis, [Shabad OS author codes])
PACKS = [
    ("guru-nanak", "m1", "Guru Nanak Dev Ji", "ਗੁਰੂ ਨਾਨਕ ਦੇਵ ਜੀ", "Mahalla 1", "#d9a441",
     "The first Guru: one Creator, the Naam, and a life of truthful living, honest work and sharing.", ["NANK"]),
    ("guru-angad", "m2", "Guru Angad Dev Ji", "ਗੁਰੂ ਅੰਗਦ ਦੇਵ ਜੀ", "Mahalla 2", "#c97b4a",
     "The second Guru, Bhai Lehna made Angad, 'a limb' of Nanak: saloks on the Guru's grace and the disciple's surrender.",
     ["ANGD"]),
    ("guru-amar-das", "m3", "Guru Amar Das Ji", "ਗੁਰੂ ਅਮਰਦਾਸ ਜੀ", "Mahalla 3", "#7fa36b",
     "The third Guru: the Shabad of the Guru against haumai, and Anand, the bliss of the soul's union.", ["AMAR"]),
    ("guru-ram-das", "m4", "Guru Ram Das Ji", "ਗੁਰੂ ਰਾਮਦਾਸ ਜੀ", "Mahalla 4", "#5f9fb4",
     "The fourth Guru: the longing of the soul-bride for Hari, and the Lavan of the wedding with the Lord.", ["RAMD"]),
    ("guru-arjan", "m5", "Guru Arjan Dev Ji", "ਗੁਰੂ ਅਰਜਨ ਦੇਵ ਜੀ", "Mahalla 5", "#c2566b",
     "The fifth Guru, compiler of the Granth: Sukhmani, the jewel of peace, and the sweetness of His Will.", ["ARJN"]),
    ("guru-tegh-bahadur", "m9", "Guru Tegh Bahadur Ji", "ਗੁਰੂ ਤੇਗ ਬਹਾਦਰ ਜੀ", "Mahalla 9", "#8a7bd0",
     "The ninth Guru: detachment, fearlessness, and the body's brief span against the eternal Name.", ["TGBD"]),
    ("bhagat-kabir", "kabir", "Bhagat Kabir Ji", "ਭਗਤ ਕਬੀਰ ਜੀ", "Kabir", "#d3c27a",
     "The weaver of Kashi: love of Ram beyond temple and mosque, and the fearless word of the true devotee.", ["KABI"]),
    ("bhagat-namdev", "namdev", "Bhagat Namdev Ji", "ਭਗਤ ਨਾਮਦੇਵ ਜੀ", "Namdev", "#6fb39a",
     "The calico-printer of Maharashtra: a child's devotion that made the Lord drink milk and turn the temple round.",
     ["NMDV"]),
    ("bhagat-ravidas", "ravidas", "Bhagat Ravidas Ji", "ਭਗਤ ਰਵਿਦਾਸ ਜੀ", "Ravidas", "#b47ac0",
     "The cobbler of Banaras: Begampura, the city without sorrow, and the Lord who raises the lowly.", ["RAVI"]),
    ("sheikh-farid", "farid", "Sheikh Farid Ji", "ਸ਼ੇਖ ਫਰੀਦ ਜੀ", "Farid", "#a9864f",
     "The Sufi of Pakpattan: the pain of separation, humility, and the grave that waits for every body.", ["FRID"]),
    ("bhagat-bani", "bhagat", "Bani of the Bhagats", "ਭਗਤ ਬਾਣੀ", "Bhagats", "#7a9fd8",
     "Eleven more saints of many castes and regions, from Jaidev to Surdas, gathered by the Guru as one voice of devotion.",
     ["BENI", "TRIL", "DHNA", "JEDV", "BKHN", "RMND", "SDNA", "SAIN", "PMND", "SRDS", "PIPA"]),
    ("bhatt-bani", "bhatt", "Savaiye of the Bhatts", "ਭੱਟਾਂ ਦੇ ਸਵੱਯੇ", "Bhatts", "#d98f5c",
     "The bards who sang the Guru's glory: the one Light passing from Guru Nanak through each Guru.", []),
    ("gursikh-bani", "sikh", "Bani of the Gursikhs", "ਗੁਰਸਿੱਖਾਂ ਦੀ ਬਾਣੀ", "Gursikhs", "#9cb86a",
     "Satta and Balwand's Ramkali Vaar and Baba Sundar's Sadd: the court of the Guru seen by those who served it.",
     ["SETB", "SNDR"]),
    ("raagmala", "raagmala", "Raagmala", "ਰਾਗਮਾਲਾ", "Raagmala", "#9a9a9a",
     "The closing catalogue of raags and raaginis (authorship debated).", []),
    ("guru-gobind-singh", "m10", "Guru Gobind Singh Ji", "ਗੁਰੂ ਗੋਬਿੰਦ ਸਿੰਘ ਜੀ", "Dasam Granth", "#e0a85a",
     "The tenth Guru, as gathered in the Dasam Granth: Jaap, Akal Ustat, the Zafarnama. Which compositions are his own "
     "is debated among Sikh scholars; this follows the Shabad OS edition.", ["GGSN"]),
    ("bhai-gurdas", "gurdas", "Bhai Gurdas Ji", "ਭਾਈ ਗੁਰਦਾਸ ਜੀ", "Bhai Gurdas", "#c98c7a",
     "The scribe of the first Granth: his Vaaran, called the key to Gurbani, and his Kabitt Savaiye.", ["BGDB", "BGSJ"]),
    ("bhai-nand-lal", "nandlal", "Bhai Nand Lal Ji", "ਭਾਈ ਨੰਦ ਲਾਲ ਜੀ", "Nand Lal (Goya)", "#86b0c9",
     "The Persian poet of Guru Gobind Singh's court, Goya: ghazals of longing for the Guru, the Ganj Nama and the "
     "Zindagi Nama, here in Gurmukhi script.", ["NLGY"]),
    ("maulana-rumi", "rumi", "Maulana Rumi", "مولانا جلال‌الدین رومی", "Rumi", "#d97a8c",
     "Maulana Jalaluddin Rumi (Maulana Rum): the Masnavi, the reed's lament of separation, and the Divan of his "
     "master Shams Tabrizi, sung in Shams's name.", ["RUMI"]),
    ("fakhruddin-iraqi", "iraqi", "Fakhruddin Iraqi", "فخرالدین عراقی", "Iraqi", "#b98fd6",
     "The Sufi poet of divine love: the Lama'at (Divine Flashes) and his ghazals of the Beloved seen in every face.",
     ["IRAQ"]),
    ("fariduddin-attar", "attar", "Fariduddin Attar", "فریدالدین عطار", "Attar", "#8fbf8f",
     "The Conference of the Birds: thirty birds cross seven valleys to find the Simurgh and find themselves.",
     ["ATTR"]),
    ("sultan-bahu", "bahu", "Sultan Bahu", "سلطان باهو", "Sultan Bahu", "#c7b36b",
     "The Punjabi Sufi saint of the Qadiri order: his Persian ghazals of the Name (Hu) and the seeker's heart.",
     ["BAHU"]),
]

# Each source file (data/raw/sggs/<file>) and how its lines are addressed:
#   page  → section.page.n-th line on the page   (Guru Granth Sahib, Dasam Granth: the printed saroop)
#   group → section.n-th shabad/pauri.line in it  (Bhai Gurdas, Bhai Nand Lal: no page numbers in the source)
#   given → section.poem.couplet as extracted     (Ganjoor: Rumi, Iraqi, Attar, Bahu)
SOURCES = [
    ("sggs.jsonl", "page", "", "src:sggs-shabados"),
    ("SDGR.jsonl", "page", "", "src:dasam-shabados"),
    ("VBGJ.jsonl", "group", "", "src:gurdas-shabados"),
    ("KSBG.jsonl", "group", "", "src:gurdas-shabados"),
    ("GZNL.jsonl", "group", "Divan-e Goya · ", "src:nandlal-shabados"),
    ("JBNL.jsonl", "group", "Jot Bigas · ", "src:nandlal-shabados"),
    ("GJNL.jsonl", "group", "Ganj Nama · ", "src:nandlal-shabados"),
    ("ZNNL.jsonl", "group", "", "src:nandlal-shabados"),
    ("rumi.jsonl", "given", "", "src:ganjoor"),
    ("iraqi.jsonl", "given", "", "src:ganjoor"),
    ("attar.jsonl", "given", "", "src:ganjoor"),
    ("bahu.jsonl", "given", "", "src:ganjoor"),
]
SOURCE_META = {
    "src:sggs-shabados": ("Sri Guru Granth Sahib (Gurmukhi), Shabad OS database", "https://github.com/shabados/database",
                          "MIT (Shabad OS database); Gurbani itself is not copyrighted"),
    "src:dasam-shabados": ("Sri Dasam Granth (Gurmukhi), Shabad OS database", "https://github.com/shabados/database",
                           "MIT (Shabad OS database)"),
    "src:gurdas-shabados": ("Vaaran and Kabitt Savaiye of Bhai Gurdas, Shabad OS database",
                            "https://github.com/shabados/database", "MIT (Shabad OS database)"),
    "src:nandlal-shabados": ("Works of Bhai Nand Lal Goya (Gurmukhi script), Shabad OS database",
                             "https://github.com/shabados/database", "MIT (Shabad OS database)"),
    "src:ganjoor": ("Ganjoor (ganjoor.net) public data export, Persian text", "https://github.com/ganjoor/ganjoor-data",
                    "Classical Persian text (public domain); Ganjoor's export states no licence; attributed to Ganjoor"),
}
MID_LABEL = {"page": "Ang", "group": "Part", "given": "Poem"}

# ---------------------------------------------------------------------------------------------- romanisation
_CONS = {
    "ਕ": "k", "ਖ": "kh", "ਗ": "g", "ਘ": "gh", "ਙ": "ng", "ਚ": "ch", "ਛ": "chh", "ਜ": "j", "ਝ": "jh", "ਞ": "nj",
    "ਟ": "t", "ਠ": "th", "ਡ": "d", "ਢ": "dh", "ਣ": "n", "ਤ": "t", "ਥ": "th", "ਦ": "d", "ਧ": "dh", "ਨ": "n",
    "ਪ": "p", "ਫ": "ph", "ਬ": "b", "ਭ": "bh", "ਮ": "m", "ਯ": "y", "ਰ": "r", "ਲ": "l", "ਵ": "v", "ੜ": "r",
    "ਸ": "s", "ਹ": "h", "ਸ਼": "sh", "ਖ਼": "kh", "ਗ਼": "g", "ਜ਼": "z", "ਫ਼": "f", "ਲ਼": "l",
}
_MATRA = {"ਾ": "aa", "ਿ": "i", "ੀ": "ee", "ੁ": "u", "ੂ": "oo", "ੇ": "e", "ੈ": "ai", "ੋ": "o", "ੌ": "au"}
_VOWEL = {"ਅ": "a", "ਆ": "aa", "ਇ": "i", "ਈ": "ee", "ਉ": "u", "ਊ": "oo", "ਏ": "e", "ਐ": "ai", "ਓ": "o", "ਔ": "au"}
_NASAL = {"ੰ", "ਂ"}
_DIGITS = str.maketrans("੦੧੨੩੪੫੬੭੮੯", "0123456789")
_VISHRAAM = re.compile(r"[;.,]")
_DECOMP = {"ਸ਼": "ਸ਼", "ਖ਼": "ਖ਼", "ਗ਼": "ਗ਼", "ਜ਼": "ਜ਼", "ਫ਼": "ਫ਼", "ਲ਼": "ਲ਼"}


def _is_gurmukhi(s: str) -> bool:
    return any("\u0a05" <= ch <= "\u0a74" for ch in s)


_AR_DIACRITICS = re.compile("[\u064B-\u065F\u0670\u06D6-\u06ED]")
_AR_PUNCT = re.compile("[\u060C\u061B\u061F\u06D4«»!?.,:;()\\[\\]\"'/]")


def norm_persian(s: str) -> str:
    """Persian match form: diacritics and tatweel dropped, Arabic yeh/kaf unified, ZWNJ joined"""
    s = _AR_DIACRITICS.sub("", s).replace("\u0640", "").replace("ي", "ی").replace("ك", "ک").replace("ة", "ه")
    return s.replace("\u200c", "")


def _tokens(text: str) -> tuple[list[str], list[str]]:
    """(match tokens, the same words as written)"""
    if _is_gurmukhi(text):
        t = [t for t in clean_gurmukhi(text).split(" ") if t and not re.fullmatch(r"[॥।੦-੯\d]+", t)]
        return t, t
    words = [w for w in _AR_PUNCT.sub(" ", text).split() if norm_persian(w)]
    return [norm_persian(w) for w in words], words


def clean_gurmukhi(s: str) -> str:
    """Gurmukhi as displayed: the source's vishraam (pause) marks removed, spacing tidied. Letters untouched."""
    s = _VISHRAAM.sub("", s)
    return re.sub(r"\s+", " ", s).strip()


def _akhars(word: str) -> list[dict]:
    """word → [{c: consonant latin or None, v: vowel latin or None (None = inherent), nasal, gem, half}]"""
    for k, v in _DECOMP.items():
        word = word.replace(k, v)
    out: list[dict] = []
    i = 0
    gem = False
    while i < len(word):
        ch = word[i]
        nxt = word[i + 1] if i + 1 < len(word) else ""
        if ch == "ੱ":
            gem = True
        elif ch + nxt in _CONS and nxt == "਼":
            out.append({"c": _CONS[ch + nxt], "v": None, "gem": gem, "half": False, "nasal": False})
            gem = False
            i += 1
        elif ch in _CONS:
            out.append({"c": _CONS[ch], "v": None, "gem": gem, "half": False, "nasal": False})
            gem = False
        elif ch == "੍" and out:  # pairin: the previous akhar carries no vowel (ਪ੍ਰ → pr)
            out[-1]["half"] = True
        elif ch in _MATRA and out and out[-1]["c"] and out[-1]["v"] is None:
            out[-1]["v"] = _MATRA[ch]
        elif ch in _VOWEL:
            out.append({"c": None, "v": _VOWEL[ch], "gem": False, "half": False, "nasal": False})
        elif ch in _NASAL and out:
            out[-1]["nasal"] = True
        elif ch in "ੑੵ਼":
            pass
        i += 1
    return out


def _roman_word(word: str) -> str:
    if word == "ੴ":
        return "ik oankaar"
    if not any("\u0a05" <= ch <= "\u0a5e" or ch in "\u0a72\u0a73\u0a74" for ch in word):
        return word.translate(_DIGITS).replace("॥", "||")
    ak = _akhars(word)
    n = len(ak)
    if not n:
        return ""
    # final sihari/aunkar on a consonant is not pronounced in a word of two or more akhars
    if n >= 2 and ak[-1]["c"] and ak[-1]["v"] in ("i", "u"):
        ak[-1]["v"] = ""
    # schwa: word-final dropped; medial dropped in V C(a) C V (one deletion breaks the next context)
    vow = []
    for j, a in enumerate(ak):
        if a["c"] is None:
            vow.append(a["v"])
            continue
        if a["half"]:
            vow.append("")
            continue
        if a["v"] is not None:
            vow.append(a["v"])
            continue
        if j == n - 1:
            vow.append("a" if (n == 1 or a["nasal"]) else "")
            continue
        if a["nasal"]:
            vow.append("a")
            continue
        prev_has_v = j > 0 and vow[j - 1] != ""
        nxt = ak[j + 1]
        if nxt["c"] is None:
            nxt_has_v = True
        elif nxt["half"]:
            nxt_has_v = False
        elif j + 1 == n - 1:  # the next akhar ends the word: only a written long vowel counts
            nxt_has_v = nxt["v"] not in (None, "")
        else:
            nxt_has_v = nxt["v"] != ""
        vow.append("" if (prev_has_v and nxt_has_v) else "a")
    out = []
    for a, v in zip(ak, vow):
        if a["c"]:
            out.append((a["c"][0] if a["gem"] else "") + a["c"])
        out.append(v)
        if a["nasal"]:
            out.append("n")
    return "".join(out)


def romanise(gurmukhi: str) -> str:
    """Readable Gurbani romanisation (deterministic, for reading along and search, not a scholarly transliteration):
    'ੴ ਸਤਿ ਨਾਮੁ ਕਰਤਾ ਪੁਰਖੁ' → 'ik oankaar sat naam kartaa purakh'."""
    words = clean_gurmukhi(gurmukhi).split(" ")
    return " ".join(w for w in (_roman_word(x) for x in words) if w)


# ---------------------------------------------------------------------------------------------- lexicon
# (kind, slug, label, class, [Gurmukhi stems or exact forms]); a stem ending in a consonant also matches the
# stem + ੁ ਿ ੈ ੋ ਹਿ endings; forms in quotes '…' match exactly. Multi-word forms match across word boundaries.
GURBANI_LEXICON: list[tuple[str, str, str, str, list[str]]] = [
    # the One and the names of the Divine
    ("concept", "ik-oankaar", "Ik Oankaar", "the-one", ["'ੴ'", "'ਏਕੰਕਾਰੁ'", "'ਏਕੰਕਾਰ'", "'ਏਕੰਕਾਰਿ'", "'ਓਅੰਕਾਰਿ'", "'ਓਅੰਕਾਰੁ'"]),
    ("concept", "hari", "Hari", "name-of-the-divine", ["'ਹਰਿ'", "'ਹਰੀ'", "'ਹਰੇ'", "'ਹਰਿਹਾਂ'"]),
    ("concept", "raam", "Raam", "name-of-the-divine", ["ਰਾਮ", "'ਰਾਮਾ'", "'ਰਾਮੈ'", "'ਰਮਈਆ'", "'ਰਮਈਏ'"]),
    ("concept", "gobind", "Gobind", "name-of-the-divine", ["ਗੋਬਿੰਦ", "ਗੋਵਿੰਦ", "'ਗੋਬਿਦ'", "'ਗੋਬਿਦੁ'"]),
    ("concept", "gopaal", "Gopaal", "name-of-the-divine", ["ਗੋਪਾਲ"]),
    ("concept", "prabh", "Prabh", "name-of-the-divine", ["ਪ੍ਰਭ", "'ਪ੍ਰਭੂ'"]),
    ("concept", "thaakur", "Thaakur", "name-of-the-divine", ["ਠਾਕੁਰ", "'ਠਾਕੁਰੁ'"]),
    ("concept", "kartaar", "Kartaar", "name-of-the-divine", ["ਕਰਤਾਰ", "'ਕਰਤਾ'", "'ਕਰਤੇ'"]),
    ("concept", "naaraaein", "Naaraaein", "name-of-the-divine", ["ਨਾਰਾਇਣ", "ਨਾਰਾਇਨ", "ਨਰਾਇਣ"]),
    ("concept", "niranjan", "Niranjan", "name-of-the-divine", ["ਨਿਰੰਜਨ", "'ਨਿਰੰਜਨੁ'"]),
    ("concept", "vaahiguru", "Vaahiguru", "name-of-the-divine", ["ਵਾਹਿਗੁਰੂ", "'ਵਾਹਗੁਰੂ'", "'ਵਾਹਿ ਗੁਰੂ'"]),
    ("concept", "allah", "Allah", "name-of-the-divine", ["'ਅਲਹ'", "'ਅਲਾਹ'", "'ਅਲਹੁ'", "'ਅਲਾਹੁ'", "'ਅਲਹਿ'", "'الله'", "'ਅੱਲਾਹ'"]),
    ("concept", "khudaa", "Khudaa", "name-of-the-divine", ["'ਖੁਦਾਇ'", "'ਖੁਦਾਈ'", "'ਖੁਦਾ'", "'ਖ਼ੁਦਾ'", "'ਖ਼ੁਦਾਇ'", "'خدا'", "'خدای'", "'خداوند'"]),
    ("concept", "maadho", "Maadho", "name-of-the-divine", ["'ਮਾਧੋ'", "'ਮਾਧਉ'", "'ਮਾਧਵੇ'"]),
    ("concept", "muraar", "Muraar", "name-of-the-divine", ["'ਮੁਰਾਰਿ'", "'ਮੁਰਾਰੀ'", "'ਮੁਰਾਰੇ'"]),
    ("concept", "akaal-purakh", "Akaal Purakh", "name-of-the-divine", ["'ਅਕਾਲ ਪੁਰਖ'", "'ਅਕਾਲ ਪੁਰਖੁ'", "'ਅਕਾਲ ਮੂਰਤਿ'"]),
    # the way
    ("concept", "naam", "Naam", "way", ["ਨਾਮ", "'ਨਾਉ'", "'ਨਾਇ'", "'ਨਾਵੈ'", "'ਨਾਂਉ'", "'ਨਾਮਿ'"]),
    ("concept", "hukam", "Hukam", "way", ["ਹੁਕਮ", "'ਹੁਕਮੀ'", "'ਹੁਕਮੇ'"]),
    ("concept", "sabad", "Sabad", "way", ["ਸਬਦ", "ਸ਼ਬਦ", "'ਸਬਦੇ'"]),
    ("concept", "satguru", "Satguru", "way", ["ਸਤਿਗੁਰ", "'ਸਤਿਗੁਰੂ'", "'ਸਤਿਗੁਰੁ'", "'ਸਤਗੁਰ'", "'ਸਤਿਗੁਰਿ'"]),
    ("concept", "gurmukh", "Gurmukh", "way", ["ਗੁਰਮੁਖ", "'ਗੁਰਮੁਖੇ'"]),
    ("concept", "manmukh", "Manmukh", "way", ["ਮਨਮੁਖ"]),
    ("concept", "simran", "Simran", "way", ["ਸਿਮਰਨ", "'ਸਿਮਰਿ'", "'ਸਿਮਰੀਐ'", "'ਸਿਮਰਤ'", "'ਸਿਮਰਹੁ'", "'ਸਿਮਰਣੁ'"]),
    ("concept", "seva", "Sevaa", "way", ["'ਸੇਵਾ'", "'ਸੇਵ'", "'ਸੇਵਹਿ'", "'ਸੇਵਿਆ'"]),
    ("concept", "sangat", "Sangat", "way", ["ਸੰਗਤ", "ਸੰਗਤਿ", "'ਸਤਸੰਗਤਿ'", "'ਸਤਸੰਗਤ'"]),
    ("concept", "saadh-sangat", "Saadh Sangat", "way", ["'ਸਾਧਸੰਗਿ'", "'ਸਾਧਸੰਗਤਿ'", "'ਸਾਧ ਸੰਗਿ'", "'ਸਾਧਸੰਗ'", "'ਸਾਧਸੰਗੁ'"]),
    ("concept", "bhagat", "Bhagati", "way", ["'ਭਗਤਿ'", "'ਭਗਤੀ'", "'ਭਗਤਿਂ'"]),
    ("concept", "kirpaa", "Kirpaa", "grace", ["'ਕਿਰਪਾ'", "'ਕ੍ਰਿਪਾ'"]),
    ("concept", "nadar", "Nadar", "grace", ["ਨਦਰ", "'ਨਦਰੀ'"]),
    ("concept", "prasaad", "Gur Prasaad", "grace", ["'ਪ੍ਰਸਾਦਿ'", "'ਪਰਸਾਦਿ'", "'ਪਰਸਾਦੀ'"]),
    ("concept", "amrit", "Amrit", "grace", ["ਅੰਮ੍ਰਿਤ", "'ਅੰਮ੍ਰਿਤੁ'"]),
    ("concept", "sach", "Sach", "truth", ["ਸਚ", "ਸਾਚ", "'ਸਚੁ'", "'ਸਚਾ'", "'ਸਚੇ'", "'ਸਾਚਾ'", "'ਸਾਚੇ'"]),
    ("concept", "gyaan", "Giaan", "truth", ["ਗਿਆਨ", "'ਗਿਆਨੁ'", "'ਗਿਆਨੀ'"]),
    ("concept", "dhiaan", "Dhiaan", "way", ["ਧਿਆਨ", "'ਧਿਆਈਐ'", "'ਧਿਆਇ'", "'ਧਿਆਵਹਿ'"]),
    ("concept", "jot", "Jot", "truth", ["'ਜੋਤਿ'", "'ਜੋਤੀ'", "'ਜੋਤ'"]),
    ("concept", "sahaj", "Sahaj", "state", ["ਸਹਜ", "'ਸਹਜੇ'", "'ਸਹਿਜ'", "'ਸਹਿਜਿ'", "'ਸਹਜਿ'"]),
    ("concept", "anand", "Anand", "state", ["ਅਨੰਦ", "ਆਨੰਦ", "'ਅਨੰਦੁ'"]),
    ("concept", "vismaad", "Vismaad", "state", ["ਵਿਸਮਾਦ", "ਬਿਸਮਾਦ"]),
    ("concept", "mukti", "Mukti", "state", ["'ਮੁਕਤਿ'", "'ਮੁਕਤੀ'", "'ਮੁਕਤੁ'"]),
    ("concept", "dargah", "Dargah", "state", ["ਦਰਗਹ", "'ਦਰਗਾਹ'"]),
    ("concept", "bairaag", "Bairaag", "state", ["ਬੈਰਾਗ", "'ਬੈਰਾਗੀ'", "'ਬੈਰਾਗਨਿ'"]),
    ("concept", "prem", "Prem", "state", ["ਪ੍ਰੇਮ", "'ਪ੍ਰੀਤਿ'", "'ਪ੍ਰੀਤਮ'"]),
    ("concept", "bhau", "Bhau", "state", ["'ਭਉ'", "'ਭੈ'"]),
    ("concept", "santokh", "Santokh", "virtue", ["ਸੰਤੋਖ", "ਸੰਤੋਖਿ"]),
    ("concept", "daiaa", "Daiaa", "virtue", ["'ਦਇਆ'", "'ਦਇਆਲ'", "'ਦਇਆਲੁ'"]),
    ("concept", "halemi", "Halemi", "virtue", ["'ਹਲੇਮੀ'", "'ਨਿਮਰਤਾ'", "'ਗਰੀਬੀ'"]),
    # what binds
    ("concept", "haumai", "Haumai", "bondage", ["ਹਉਮੈ", "'ਹਉ'"]),
    ("concept", "maaiaa", "Maaiaa", "bondage", ["'ਮਾਇਆ'", "'ਮਾਇਆਂ'"]),
    ("concept", "moh", "Moh", "bondage", ["ਮੋਹ"]),
    ("concept", "kaam", "Kaam", "bondage", ["'ਕਾਮ'", "'ਕਾਮੁ'", "'ਕਾਮਿ'"]),
    ("concept", "krodh", "Krodh", "bondage", ["ਕ੍ਰੋਧ", "'ਕਰੋਧੁ'", "'ਕਰੋਧ'"]),
    ("concept", "lobh", "Lobh", "bondage", ["ਲੋਭ"]),
    ("concept", "ahankaar", "Ahankaar", "bondage", ["ਅਹੰਕਾਰ", "ਅਹੰਕਾਰੀ", "'ਅਹੰਕਾਰਿ'"]),
    ("concept", "doojaa-bhaau", "Doojaa Bhaau", "bondage", ["'ਦੂਜੈ ਭਾਇ'", "'ਦੂਜਾ ਭਾਉ'", "'ਦੂਜੈ ਭਾਇ'", "'ਦੂਜਾ ਭਾਉ'"]),
    ("concept", "jam", "Jam", "bondage", ["'ਜਮ'", "'ਜਮੁ'", "'ਜਮਕਾਲ'", "'ਜਮਦੂਤ'", "'ਜਮਦੂਤਾ'"]),
    ("concept", "kaal", "Kaal", "bondage", ["'ਕਾਲ'", "'ਕਾਲੁ'", "'ਕਾਲਿ'"]),
    ("concept", "man", "Man", "self", ["'ਮਨ'", "'ਮਨੁ'", "'ਮਨਿ'", "'ਮਨੂਆ'", "'ਮਨੈ'"]),
    ("concept", "karam", "Karam", "self", ["'ਕਰਮ'", "'ਕਰਮੁ'", "'ਕਰਮਿ'"]),
    ("concept", "dharam", "Dharam", "self", ["ਧਰਮ", "'ਧਰਮੁ'"]),
    ("concept", "trai-gun", "Trai Gun", "self", ["'ਤ੍ਰੈ ਗੁਣ'", "'ਤ੍ਰੈਗੁਣ'", "'ਤ੍ਰਿਹੁ ਗੁਣ'", "'ਤ੍ਰੈ ਗੁਣੀ'"]),
    # figures
    ("person", "kabir", "Bhagat Kabir", "bhagat", ["'ਕਬੀਰ'", "'ਕਬੀਰਾ'", "'ਕਬੀਰੁ'", "'ਕਬੀਰਿ'"]),
    ("person", "namdev", "Bhagat Namdev", "bhagat", ["'ਨਾਮਦੇਉ'", "'ਨਾਮਦੇਵ'", "'ਨਾਮਦੇਇ'", "'ਨਾਮਦੇਅ'"]),
    ("person", "ravidas", "Bhagat Ravidas", "bhagat", ["'ਰਵਿਦਾਸ'", "'ਰਵਿਦਾਸੁ'", "'ਰੈਦਾਸ'", "'ਰਵਿਦਾਸਾ'"]),
    ("person", "trilochan", "Bhagat Trilochan", "bhagat", ["'ਤ੍ਰਿਲੋਚਨ'", "'ਤਿਲੋਚਨ'", "'ਤ੍ਰਿਲੋਚਨੁ'", "'ਤਿਲੋਚਨੁ'"]),
    ("person", "dhanna", "Bhagat Dhanna", "bhagat", ["'ਧੰਨਾ'", "'ਧੰਨੈ'", "'ਧੰਨੇ'"]),
    ("person", "sain", "Bhagat Sain", "bhagat", ["'ਸੈਨੁ'", "'ਸੈਣੁ'"]),
    ("person", "jaidev", "Bhagat Jaidev", "bhagat", ["'ਜੈਦੇਉ'", "'ਜੈਦੇਵ'", "'ਜੈਦੇਵੁ'"]),
    ("person", "farid", "Sheikh Farid", "bhagat", ["'ਫਰੀਦਾ'", "'ਫਰੀਦ'", "'ਫਰੀਦੁ'"]),
    ("person", "prahlaad", "Prahlaad", "devotee", ["'ਪ੍ਰਹਲਾਦ'", "'ਪ੍ਰਹਿਲਾਦ'", "'ਪ੍ਰਹਲਾਦੁ'", "'ਪ੍ਰਹਿਲਾਦੁ'", "'ਪ੍ਰਹਲਾਦਿ'"]),
    ("person", "dhroo", "Dhroo", "devotee", ["'ਧ੍ਰੂ'", "'ਧ੍ਰੂਅ'", "'ਧ੍ਰੂਅਿ'"]),
    ("person", "harnaakhas", "Harnaakhas", "tyrant", ["'ਹਰਣਾਖਸੁ'", "'ਹਰਨਾਖਸੁ'", "'ਹਰਣਾਖਸ'", "'ਹਰਨਾਖਸ'"]),
    ("person", "ajaamal", "Ajaamal", "devotee", ["'ਅਜਾਮਲੁ'", "'ਅਜਾਮਲ'"]),
    ("person", "ganikaa", "Ganikaa", "devotee", ["'ਗਨਿਕਾ'", "'ਗਣਿਕਾ'"]),
    ("person", "bidar", "Bidar", "devotee", ["'ਬਿਦਰ'", "'ਬਿਦਰੁ'", "'ਬਿਦੁਰ'"]),
    ("person", "sudaamaa", "Sudaamaa", "devotee", ["'ਸੁਦਾਮਾ'", "'ਸੁਦਾਮੇ'"]),
    ("person", "dropati", "Dropati", "devotee", ["'ਦ੍ਰੋਪਤੀ'", "'ਦ੍ਰੋਪਦੀ'"]),
    ("person", "naarad", "Naarad", "sage", ["'ਨਾਰਦ'", "'ਨਾਰਦੁ'"]),
    ("person", "sukdev", "Sukdev", "sage", ["'ਸੁਕਦੇਵ'", "'ਸੁਖਦੇਵ'", "'ਸੁਕਦੇਉ'"]),
    ("person", "janak", "Janak", "sage", ["'ਜਨਕ'", "'ਜਨਕੁ'", "'ਜਨਕਿ'"]),
    ("person", "biaas", "Biaas", "sage", ["'ਬਿਆਸ'", "'ਬਿਆਸੁ'"]),
    ("person", "baalmeek", "Baalmeek", "sage", ["'ਬਾਲਮੀਕ'", "'ਬਾਲਮੀਕੁ'", "'ਬਾਲਮੀਕਿ'"]),
    ("person", "brahmaa", "Brahmaa", "deity", ["'ਬ੍ਰਹਮਾ'", "'ਬ੍ਰਹਮੈ'", "'ਬ੍ਰਹਮੇ'"]),
    ("person", "bisan", "Bisan", "deity", ["'ਬਿਸਨੁ'", "'ਬਿਸਨ'"]),
    ("person", "mahes", "Mahes", "deity", ["'ਮਹੇਸ'", "'ਮਹੇਸੁ'", "'ਸਿਵ'", "'ਸਿਵਿ'", "'ਸਿਵੁ'"]),
    ("person", "ind", "Ind", "deity", ["'ਇੰਦ'", "'ਇੰਦ੍ਰ'", "'ਇੰਦ੍ਰੁ'", "'ਇੰਦੁ'"]),
    ("person", "krisan", "Krisan", "deity", ["'ਕ੍ਰਿਸਨ'", "'ਕ੍ਰਿਸਨੁ'", "'ਕਿਸਨ'", "'ਕਿਸਨੁ'"]),
    ("person", "raavan", "Raavan", "tyrant", ["'ਰਾਵਣੁ'", "'ਰਾਵਣ'", "'ਰਾਵਨ'", "'ਰਾਵਨੁ'"]),
    ("person", "kans", "Kans", "tyrant", ["'ਕੰਸੁ'", "'ਕੰਸ'"]),
    ("person", "gorakh", "Gorakh", "yogi", ["'ਗੋਰਖੁ'", "'ਗੋਰਖ'"]),
    ("person", "angad", "Guru Angad", "guru", ["'ਅੰਗਦ'", "'ਅੰਗਦੁ'", "'ਅੰਗਦਿ'"]),
    ("person", "amardas", "Guru Amardas", "guru", ["'ਅਮਰਦਾਸ'", "'ਅਮਰਦਾਸੁ'", "'ਅਮਰਦਾਸਿ'"]),
    ("person", "ramdas", "Guru Ramdas", "guru", ["'ਰਾਮਦਾਸ'", "'ਰਾਮਦਾਸੁ'", "'ਰਾਮਦਾਸਿ'"]),
    # the Sufi voices (Persian), with the same names where Gurbani uses them
    ("concept", "ishq", "Ishq", "state", ["'عشق'", "'ਇਸ਼ਕ'", "'ਇਸਕ'", "'ਇਸਕੁ'", "'ਇਸ਼ਕਿ'"]),
    ("concept", "noor", "Noor", "truth", ["'نور'", "'ਨੂਰ'", "'ਨੂਰੁ'", "'ਨੂਰਿ'"]),
    ("concept", "haq", "Haq", "truth", ["'حق'", "'ਹੱਕ'", "'ਹਕ'", "'ਹਕੁ'"]),
    ("concept", "fanaa", "Fanaa", "state", ["'فنا'", "'ਫ਼ਨਾ'"]),
    ("concept", "yaar", "Yaar (the Beloved)", "the-one", ["'یار'", "'ਯਾਰ'", "'ਯਾਰੁ'"]),
    ("concept", "murshid", "Murshid (the Guide)", "way", ["'مرشد'", "'پیر'", "'ਮੁਰਸ਼ਦ'", "'ਮੁਰਸ਼ਿਦ'"]),
    ("concept", "zikr", "Zikr (Remembrance)", "way", ["'ذکر'", "'ਜ਼ਿਕਰ'", "'ਜਿਕਰ'"]),
    ("person", "shams-tabrizi", "Shams Tabrizi", "sufi", ["'شمس تبریز'", "'شمس تبریزی'", "'شمس الدین'", "'شمس‌الدین'", "'شمس دین'"]),
    ("person", "mansur", "Mansur al-Hallaj", "sufi", ["'منصور'", "'ਮਨਸੂਰ'"]),
    ("person", "muhammad", "Prophet Muhammad", "prophet", ["'محمد'", "'مصطفی'", "'ਮੁਹੰਮਦ'", "'ਮੁਹੰਮਦਿ'"]),
    ("person", "musa", "Musa (Moses)", "prophet", ["'موسی'", "'ਮੂਸਾ'"]),
    ("person", "isa", "Isa (Jesus)", "prophet", ["'عیسی'", "'ਈਸਾ'"]),
    ("person", "sanai", "Sanai", "sufi", ["'سنایی'", "'سنائی'"]),
    ("person", "attar", "Attar", "sufi", ["'عطار'"]),
    # places
    ("place", "kaasee", "Kaasee", "pilgrimage", ["'ਕਾਸੀ'", "'ਕਾਂਸੀ'", "'ਬਨਾਰਸਿ'", "'ਬਨਾਰਸੀ'"]),
    ("place", "makaa", "Makaa", "pilgrimage", ["'ਮਕਾ'", "'ਮਕੇ'", "'ਮਕੈ'", "'مکه'", "'کعبه'", "'ਕਾਬਾ'", "'ਕਅਬਾ'"]),
    ("place", "gangaa", "Gangaa", "pilgrimage", ["'ਗੰਗਾ'", "'ਗੰਗ'", "'ਗੰਗੁ'"]),
    ("place", "jamunaa", "Jamunaa", "pilgrimage", ["'ਜਮੁਨਾ'", "'ਜਮੁਨ'"]),
    ("place", "kedaar", "Kedaar", "pilgrimage", ["'ਕੇਦਾਰ'", "'ਕੇਦਾਰੁ'"]),
    ("place", "duaarikaa", "Duaarikaa", "pilgrimage", ["'ਦੁਆਰਿਕਾ'", "'ਦੁਆਰਕਾ'", "'ਦੁਆਰਾਵਤੀ'"]),
    ("place", "mathuraa", "Mathuraa", "pilgrimage", ["'ਮਥੁਰਾ'"]),
    ("place", "gaiaa", "Gaiaa", "pilgrimage", ["'ਗਇਆ'"]),
    ("place", "laNkaa", "Lankaa", "realm", ["'ਲੰਕਾ'"]),
    ("place", "baikunth", "Baikunth", "realm", ["'ਬੈਕੁੰਠ'", "'ਬੈਕੁੰਠਿ'", "'ਬੈਕੁੰਠੁ'"]),
    ("place", "sach-khand", "Sach Khand", "realm", ["'ਸਚ ਖੰਡਿ'", "'ਸਚਖੰਡਿ'", "'ਸਚਿ ਖੰਡਿ'", "'ਸਚ ਖੰਡ'"]),
    ("place", "sumer", "Sumer", "realm", ["'ਸੁਮੇਰ'", "'ਸੁਮੇਰੁ'", "'ਸੁਮੇਰਿ'"]),
    ("place", "kailaas", "Kailaas", "realm", ["'ਕੈਲਾਸ'", "'ਕੈਲਾਸੁ'"]),
    ("place", "goindvaal", "Goindvaal", "sikh-place", ["'ਗੋਇੰਦਵਾਲ'", "'ਗੋਇੰਦਵਾਲੁ'"]),
    ("place", "raamdaaspur", "Raamdaaspur", "sikh-place", ["'ਰਾਮਦਾਸਪੁਰਿ'", "'ਰਾਮਦਾਸਪੁਰ'"]),
]
_ENDINGS = ("", "ੁ", "ਿ", "ੈ", "ੋ", "ਹਿ")


def _forms(spec: list[str]) -> set[str]:
    out: set[str] = set()
    for f in spec:
        if f.startswith("'") and f.endswith("'"):
            out.add(f[1:-1])
        elif f[-1] in _CONS or f[-1] == "਼":
            out.update(f + e for e in _ENDINGS)
        else:
            out.add(f)
    return out


def build_lexicon() -> tuple[dict[str, tuple], list[tuple[list[str], tuple]]]:
    """→ (single-word form → entry, [(multi-word token list, entry)])"""
    single: dict[str, tuple] = {}
    multi: list[tuple[list[str], tuple]] = []
    for entry in GURBANI_LEXICON:
        for f in _forms(entry[4]):
            if not _is_gurmukhi(f):
                f = norm_persian(f)
            toks = f.split(" ")
            if len(toks) > 1:
                multi.append((toks, entry))
            else:
                single.setdefault(f, entry)
    return single, multi


def tag_line(tokens: list[str], single: dict, multi: list, orig: list[str] | None = None) -> list[tuple[tuple, str]]:
    """tokens of one cleaned line → [(entry, verbatim matched words)] (one hit per entry per line). `orig` holds the
    words as written when the tokens are normalised (Persian), so the quote stays verbatim."""
    orig = orig or tokens
    hits: dict[str, tuple[tuple, str]] = {}
    for toks, entry in multi:
        n = len(toks)
        for i in range(len(tokens) - n + 1):
            if tokens[i:i + n] == toks and entry[1] not in hits:
                hits[entry[1]] = (entry, " ".join(orig[i:i + n]))
    for t, o in zip(tokens, orig):
        e = single.get(t)
        if e and e[1] not in hits:
            hits[e[1]] = (e, o)
    return list(hits.values())


# ---------------------------------------------------------------------------------------------- build
def _author_slug(latn: str) -> str:
    s = latn.lower()
    s = re.sub(r"^(guru|bhagat|bhatt|baba|sheikh|poet)\s+", "", s)
    s = s.replace("ē", "e").replace("ṇ", "n")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def ingest(src: Path | None = None) -> dict:
    root = repo_root()
    raw_dir = root / "data/raw/sggs"
    by_code = {}
    for slug, pid, *_rest in PACKS:
        for code in _rest[-1]:
            by_code[code] = (slug, pid)
    lines: list[dict] = []
    shas: dict[str, str] = {}
    for si, (fname, mode, prefix, src_id) in enumerate(SOURCES):
        f = raw_dir / fname
        if not f.exists():
            continue
        shas[src_id] = hashlib.sha256(f.read_bytes() + shas.get(src_id, "").encode()).hexdigest()
        rows = list(read_jsonl(f))
        per_ang: Counter = Counter()
        grp_no: dict[tuple, int] = {}
        in_grp: Counter = Counter()
        for r in rows:
            r["src"], r["mode"], r["srcfile"] = src_id, mode, si
            r["section"] = prefix + r["section"]
            if mode == "page":  # pankti number on its page (a printed line can hold two panktis)
                per_ang[r["ang"]] += 1
                r["mid"], r["last"] = r["ang"], per_ang[r["ang"]]
            elif mode == "group":
                key = (r["section_idx"], r["shabad"])
                if key not in grp_no:
                    grp_no[key] = sum(1 for k in grp_no if k[0] == r["section_idx"]) + 1
                in_grp[key] += 1
                r["mid"], r["last"] = grp_no[key], in_grp[key]
            else:
                r["mid"], r["last"] = r["ang"], r["line"]
        lines += rows
    bhatt_codes = {r["author"] for r in lines if r["author_latn"].startswith("Bhatt ")}
    for code in bhatt_codes:
        by_code[code] = ("bhatt-bani", "bhatt")
    for r in lines:
        if r["author"] not in by_code and r["section"] == "Raagmala":
            by_code[r["author"]] = ("raagmala", "raagmala")
    missing = {r["author_latn"] for r in lines if r["author"] not in by_code}
    if missing:
        raise ValueError(f"authors with no pack: {sorted(missing)}")
    single, multi = build_lexicon()
    per_pack: dict[str, list[dict]] = defaultdict(list)
    for r in lines:
        per_pack[by_code[r["author"]][0]].append(r)
    report: dict = {"lines": len(lines), "packs": {}}
    for order, (slug, pid, title, gtitle, short, accent, thesis, _codes) in enumerate(PACKS, 1):
        rows = per_pack.get(slug, [])
        if not rows:
            continue
        # sections numbered per pack, in reading order across its sources
        # each source keeps its own section numbers (the Granth's 1 Jap … 51 Raagmala); a pack built from several
        # sources numbers the later ones after the earlier ones
        offset: dict[int, int] = {}
        base = 0
        for sf in sorted({r["srcfile"] for r in rows}):
            offset[sf] = base
            base += max(r["section_idx"] for r in lines if r["srcfile"] == sf) + 1
        for r in rows:
            r["sec"] = offset[r["srcfile"]] + r["section_idx"] + 1
        sec_names = {r["sec"]: r["section"] for r in rows}
        report["packs"][slug] = _write_pack(root, order, slug, pid, title, gtitle, short, accent, thesis, rows,
                                            sec_names, single, multi, shas)
    report["study"] = promote_study(root)  # the English study renderings survive every re-ingest
    return report


def _write_pack(root: Path, order: int, slug: str, pid: str, title: str, gtitle: str, short: str, accent: str,
                thesis: str, rows: list[dict], sec_names: dict[int, str], single: dict, multi: list,
                shas: dict[str, str]) -> dict:
    pack = root / "packs" / slug
    for sub in ("corpus", "nodes", "edges"):
        d = pack / sub
        if d.exists():
            for f in sorted(d.rglob("*.jsonl")):
                if not f.name.startswith(("extracted-", "curated-")):
                    f.unlink()
    corpus = pid
    today = dt.date.today().isoformat()

    def loc(r: dict) -> str:
        return f"{corpus}:{r['sec']}.{r['mid']}.{r['last']}"

    # authors → person nodes in this pack
    authors: dict[str, dict] = {}
    for r in rows:
        a = authors.setdefault(r["author"], {"latn": r["author_latn"], "first": loc(r), "n": 0, "shabads": set(),
                                              "raags": Counter()})
        a["n"] += 1
        a["shabads"].add(r["shabad"])
        a["raags"][r["sec"]] += 1
    aid = {code: f"{pid}:person/{_author_slug(a['latn'])}" for code, a in authors.items()}

    # passages + spine
    by_book: dict[str, list] = defaultdict(list)
    units: dict[str, list[str]] = defaultdict(list)
    seen: set[str] = set()
    for r in rows:
        L = loc(r)
        if L in seen:
            continue
        seen.add(L)
        gm = _is_gurmukhi(r["gurmukhi"])
        g = clean_gurmukhi(r["gurmukhi"]) if gm else r["gurmukhi"].strip()
        rec = {"locus": L, "dev": g, "speaker": aid[r["author"]],
               "quality": {"dev": "source", **({"sa": "romanised"} if gm else {})},
               "props": {k: v for k, v in {"ang": r["ang"] if r["mode"] == "page" else None,
                                           "shabad": r["shabad"], "section": r["section"],
                                           "title": r.get("title"), "url": r.get("url")}.items() if v}}
        if gm:
            rec["sa"] = romanise(r["gurmukhi"])
        by_book[str(r["sec"])].append(rec)
        units[f"{r['sec']}.{r['mid']}"].append(str(r["last"]))
    for b, recs in by_book.items():
        write_jsonl(pack / "corpus" / corpus / f"{b}.jsonl", recs)
    books = {b: sec_names[int(b)] for b in sorted(by_book, key=int)}
    mid = MID_LABEL[rows[0]["mode"]]
    spine_units = [{"path": u, "verses": vs, "name": f"{sec_names[int(u.split('.')[0])]} · {mid} {u.split('.')[1]}"}
                   for u, vs in sorted(units.items(), key=lambda kv: tuple(int(x) for x in kv[0].split(".")))]
    write_json(pack / "corpus" / f"{corpus}.structure.json",
               {"corpus": corpus, "levels": ["section", mid.lower(), "line"], "units": spine_units, "sections": [],
                "books": books})

    # shabad segments + SPOKE (author → first line of each shabad)
    segs, spoke = [], []
    first_last: dict[str, list] = {}
    for r in rows:
        fl = first_last.setdefault(r["shabad"], [loc(r), loc(r), r["author"]])
        fl[1] = loc(r)
    for sh, (a, b, code) in first_last.items():
        segs.append({"id": f"seg:{pid}:{sh}", "corpus": corpus, "from": a, "to": b, "speaker": aid[code],
                     "speaker_raw": authors[code]["latn"]})
        spoke.append({"s": aid[code], "p": "SPOKE", "t": a, "basis": "text", "status": "auto",
                      "props": {"layer": "structural", "method": "shabad-author"},
                      "prov": [{"locus": a, "to": b, "by": "gurbani-ingest"}]})

    nodes: dict[str, dict] = {}
    for code, a in authors.items():
        nodes[aid[code]] = {"id": aid[code], "kind": "person", "label": a["latn"], "class": "author",
                            "basis": "text", "status": "auto",
                            "props": {"layer": "structural", "lines": a["n"], "shabads": len(a["shabads"]),
                                      "author_of_bani": True},
                            "prov": [{"locus": a["first"], "by": "gurbani-ingest"}]}
    # raags as concept nodes (shared across authors → hubs), author COMPOSED_IN raag
    raag_edges = []
    for code, a in authors.items():
        for sec, n in sorted(a["raags"].items()):
            name = sec_names[sec]
            rid = f"{pid}:concept/{re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-')}"
            first = next(loc(r) for r in rows if r["author"] == code and r["sec"] == sec)
            is_raag = name.startswith("Raag ") or name == "Siree Raag"
            nodes.setdefault(rid, {"id": rid, "kind": "concept", "label": name, "class": "raag" if is_raag else "section",
                                   "basis": "text", "status": "auto",
                                   "props": {"layer": "structural", ("raag" if is_raag else "section"): sec},
                                   "prov": [{"locus": first, "by": "gurbani-ingest"}]})
            raag_edges.append({"s": aid[code], "p": "COMPOSED_IN", "t": rid, "basis": "text", "status": "auto",
                               "why": f"{a['latn']}: {n} lines in {name}",
                               "props": {"layer": "structural", "lines": n},
                               "prov": [{"locus": first, "by": "gurbani-ingest"}]})

    # lexicon tags
    mentions, mcount = [], Counter()
    for r in rows:
        L = loc(r)
        toks, orig = _tokens(r["gurmukhi"])
        for entry, words in tag_line(toks, single, multi, orig):
            kind, eslug, label, cls, _ = entry
            nid = f"{pid}:{kind}/{eslug.lower()}"
            if nid in nodes and nodes[nid].get("class") == "author":
                continue
            if nid not in nodes:
                first_form = entry[4][0].strip("'")
                nodes[nid] = {"id": nid, "kind": kind, "label": label, "class": cls, "basis": "text",
                              "sa": first_form,
                              "status": "auto",
                              "props": {"layer": "structural", "discovered": "gurbani:lexicon"},
                              "prov": [{"locus": L, "quote": words, "by": "gurbani-ingest"}]}
            mcount[nid] += 1
            mentions.append({"s": L, "p": "MENTIONS", "t": nid, "basis": "derived", "status": "auto",
                             "props": {"layer": "structural", "method": "gurbani-lexicon"},
                             "prov": [{"locus": L, "quote": words, "by": "gurbani-ingest"}]})
    for nid, c in mcount.items():
        nodes[nid]["props"]["mentions"] = c

    write_jsonl(pack / "nodes" / "structural.jsonl", sorted(nodes.values(), key=lambda n: n["id"]), sort_key="id")
    write_jsonl(pack / "edges" / "speakers.jsonl", spoke)
    write_jsonl(pack / "edges" / "raags.jsonl", raag_edges)
    write_jsonl(pack / "edges" / "mentions.jsonl", mentions)
    write_jsonl(pack / "segments.jsonl", sorted(segs, key=lambda s: s["id"]), sort_key="id")
    reg = []
    for n in sorted(nodes.values(), key=lambda n: n["id"]):
        entry = next((e for e in GURBANI_LEXICON if f"{pid}:{e[0]}/{e[1].lower()}" == n["id"]), None)
        als = sorted({romanise(f) for f in _forms(entry[4]) if _is_gurmukhi(f)} - {n["label"].lower()}) if entry else []
        als = [{"a": a, "lang": "pa", "t": "inflected"} for a in als if a]
        reg.append({"id": n["id"], "label": n["label"], "kind": n["kind"], "aliases": als})
    write_json(pack / "alias_registry.json", {"contract": "visvarupa.aliases/1", "entities": reg})
    core = read_json(Path(__file__).with_name("core_ontology.json"))["kinds"]
    classes = defaultdict(set)
    for n in nodes.values():
        if n.get("class"):
            classes[n["kind"]].add(n["class"])
    write_json(pack / "ontology.json", {
        "extends": "core",
        "kinds": {k: {**core[k], "classes": core[k].get("classes", []) + sorted(c - set(core[k].get("classes", [])))}
                  for k, c in sorted(classes.items())},
        "predicates": {"COMPOSED_IN": {"domain": ["person"], "range": ["concept"], "layer": "structural",
                                       "desc": "an author composed bani in this raag or section"}},
    })
    src_ids = list(dict.fromkeys(r["src"] for r in rows))
    persian = not any(_is_gurmukhi(r["gurmukhi"]) for r in rows[:50])
    work = SOURCE_META[src_ids[0]][0].split(",")[0]
    manifest = {
        "contract": "visvarupa.pack/1", "id": pid, "slug": slug, "version": today,
        "title": {"en": title, "iast": short, "sa": gtitle},
        "tradition": "sufi" if persian else "gurmat", "thesis": thesis,
        "corpora": [{"id": corpus, "title": title, "edition": "; ".join(SOURCE_META[x][0] for x in src_ids),
                     "levels": ["section", mid.lower(), "line"], "structure": f"corpus/{corpus}.structure.json",
                     "passages": f"corpus/{corpus}", "sources": src_ids}],
        "sources": [{"id": x, "role": "primary-text", "lang": "fa" if persian else "pa", "title": SOURCE_META[x][0],
                     "url": SOURCE_META[x][1], "licence": SOURCE_META[x][2], "redistribute": True,
                     "sha256": shas.get(x), "retrieved": today,
                     "notes": ("Original text only; the source's translations and summaries are not used. "
                               + ("Vishraam marks removed for display; romanisation by deterministic code."
                                  if not persian else "Each line is one couplet, its two half-lines joined by ' / '."))}
                    for x in src_ids],
        "licence": {"graph": "CC-BY-4.0", "text": "; ".join(SOURCE_META[x][2] for x in src_ids)},
        "coverage": {"layers": [f"L1 spine (section · {mid.lower()} · line)", "L2 authorship and sections",
                                "L2 lexicon-tagged figures, places and ideas"],
                     "pending": "line-by-line study renderings and the extracted teachings"},
        "ui": {"order": order, "accent": accent, "accent_light": accent, "short": short},
    }
    write_json(pack / "manifest.json", manifest)
    (pack / "README.md").write_text(
        f"# {title} · {gtitle}\n\n{thesis}\n\nScope: every line of {work} attributed to "
        f"{', '.join(sorted(a['latn'] for a in authors.values()))} ({len(seen)} lines).\n\n"
        f"Loci are `<corpus>:<section>.<{mid.lower()}>.<line>`. Built by `visvarupa ingest-gurbani`; do not edit "
        "structural files by hand.\n", encoding="utf-8")
    return {"lines": len(seen), "authors": len(authors), "nodes": len(nodes), "mentions": len(mentions),
            "shabads": len(segs)}


def promote_study(root: Path | None = None) -> dict:
    """study/gurbani/*.tsv (`locus<TAB>English`, written for this project) → english/visvarupa-study/<corpus>.jsonl
    overlays in the packs that own each corpus, and the study source declared in their manifests."""
    from .english import STUDY_KEY, STUDY_SOURCE, STUDY_SRC

    root = root or repo_root()
    owner = {pid: slug for slug, pid, *_ in PACKS}
    by_corpus: dict[str, dict[str, str]] = defaultdict(dict)
    for f in sorted((root / "study" / "gurbani").glob("*.tsv")):
        for ln in f.read_text(encoding="utf-8").splitlines():
            if not ln.strip() or ln.startswith("#"):
                continue
            loc, en = ln.split("\t", 1)
            by_corpus[loc.split(":")[0]][loc] = en.strip()
    out = {}
    for corpus, recs in by_corpus.items():
        slug = owner[corpus]
        pack = root / "packs" / slug

        def key(loc: str) -> tuple[int, ...]:
            return tuple(int(x) for x in loc.split(":")[1].split("."))

        rows = [{"locus": loc, "en": en, "src": STUDY_SRC} for loc, en in sorted(recs.items(), key=lambda kv: key(kv[0]))]
        write_jsonl(pack / "english" / STUDY_KEY / f"{corpus}.jsonl", rows, sort_key=None)
        mp = pack / "manifest.json"
        man = read_json(mp)
        if not any(s["id"] == STUDY_SRC for s in man["sources"]):
            man["sources"].append(dict(STUDY_SOURCE))
            man["corpora"][0]["sources"].append(STUDY_SRC)
        write_json(mp, man)
        out[slug] = len(rows)
    return out
