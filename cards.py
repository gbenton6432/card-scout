"""Reads card number and parallel from a listing title, to group listings of the same card."""
import re

PARALLELS = [  # words that mark a parallel/insert; anything else is treated as base
    "x fractor", "xfractor", "refractor", "raywave", "wave", "mojo", "shimmer", "hyper", "sepia",
    "silver", "gold", "green", "blue", "red", "orange", "purple", "black", "pink", "aqua", "teal",
    "white", "yellow", "bronze", "camo", "tiger", "zebra", "snakeskin", "cracked ice", "disco",
    "lazer", "laser", "scope", "holo", "reverse", "auto", "autograph", "patch", "relic",
    "variation", "sp", "ssp", "image variation",
    "superfractor", "speckle", "atomic", "lava", "ice", "shock", "sparkle", "negative",
]
_PAR = sorted(PARALLELS, key=len, reverse=True)


def _norm(t):
    return " " + re.sub(r"[^a-z0-9/]+", " ", t.lower()).strip() + " "


def card_key(title, player, set_name, tcg=False):
    """(card number, parallel) parsed from a title. Pokémon-style '223/197' is a card number;
    sports-style '/99' is a numbered parallel."""
    t = _norm(title)
    if tcg:
        m = re.search(r"\b(\d{1,3})\s?/\s?\d{2,3}\b", title) or re.search(r"#\s*(\d{1,3})", title)
        t = re.sub(r"\d{1,3}\s?/\s?\d{2,3}", " ", t)
        found = [p.replace(" ", "") for p in _PAR if f" {p} " in t and p not in _norm(set_name)]
        return (str(int(m.group(1))) if m else ""), "+".join(sorted(set(found))) or "base"
    for w in _norm(set_name).split() + _norm(player).split():
        t = t.replace(f" {w} ", " ")  # don't read "Prizm" or a player's name as a parallel
    num = re.search(r"#\s*([a-z]{0,5}\s?-?\s?\d{1,4}[a-z]?)", title.lower())
    number = re.sub(r"[\s-]", "", num.group(1)).upper() if num else ""
    serial = re.search(r"/\s?(\d{1,4})\b", t)
    found, rest = [], t
    for p in _PAR:
        if f" {p} " in rest:
            found.append(p.replace(" ", ""))
            rest = rest.replace(f" {p} ", " ")
    if serial:
        found.append(f"/{serial.group(1)}")
    return number, "+".join(sorted(found)) or "base"


# Phrases trusted in a listing's description (boilerplate like "refractors ship in top loaders" is
# plural or has no parallel word next to it, so it doesn't match)
_DESC = re.compile(r"\b((?:(?:gold|green|blue|red|orange|purple|black|pink|aqua|teal|white|yellow|bronze|silver|sepia|"
                   r"camo|tiger|zebra|lava|ice|shock|atomic|speckle|sparkle|negative|mojo|wave|raywave)\s+)*"
                   r"(?:refractor|x-?fractor|superfractor|raywave|mojo|shimmer|speckle|atomic|sparkle|cracked ice|"
                   r"(?:gold|green|blue|red|orange|purple|black|pink|aqua|silver|sepia) (?:prizm|wave|shimmer|holo)))\b(?!s)", re.I)


def words_of(text, set_name="", player=""):
    """Parallel words (card_key's form, without the serial) found in a piece of text."""
    t = _norm(text)
    for w in _norm(set_name).split() + _norm(player).split():
        t = t.replace(f" {w} ", " ")
    found = []
    for p in _PAR:
        if f" {p} " in t:
            found.append(p.replace(" ", ""))
            t = t.replace(f" {p} ", " ")
    return found


def parallel_from_item(it, set_name="", player=""):
    """(parallel words, 'specifics' | 'description') from a full eBay item, or (None, None).
    The seller's Parallel/Variety item detail first; then one clear phrase in the description."""
    for a in it.get("localizedAspects") or []:
        if re.search(r"parallel|variety", a.get("name", ""), re.I):
            w = words_of(a.get("value", ""), set_name, player)
            if w:
                return w, "specifics"
    desc = re.sub(r"<[^>]+>", " ", it.get("description") or "")
    desc = re.sub(r"&nbsp;|&#160;", " ", desc)[:2000]
    found = {re.sub(r"\s+", " ", m.group(1).lower()) for m in _DESC.finditer(desc)}
    if len(found) == 1:  # more than one different phrase = a template or a multi-card listing
        w = words_of(found.pop(), set_name, player)
        if w:
            return w, "description"
    return None, None


def merge_parallel(title_par, words):
    """Add parallel words from the listing details to a title parallel that had none (keeps /99)."""
    parts = [p for p in (title_par or "base").split("+") if p and p != "base"]
    if not words or any(not p.startswith("/") for p in parts):
        return None
    return "+".join(sorted(set(words) | set(parts)))
