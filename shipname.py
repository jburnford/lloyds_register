"""The name key shared by link_ships.py and match_lrf.py (2026-12-19).

Chandra often reads the rig, material and deck marks printed after a ship's name as part of the name: "Syrian Scw",
"Hawk Scw (Iron)", "Aconcagua I Bk", "C.A. I 3m Sr", "Afonso Primeiro WoodSr", "Albion I TwnSc 1Dk" (about 25,000
entries, most of them 1850-1890). Those marks are taken off the end of the name before it is compared. A material
letter or word (I, W, C, Wood, Iron) goes only when a rig mark followed it, so "Botley Wood" keeps its Wood. At least
one word is always kept. Ligatures and accents are written out (Phœbus = Phoebus, Nordenskjöld = Nordenskjold),
since the catalogue and the other books spell them so. Registry entry keys (registry.py nkey) are not changed by this.
"""
import re, unicodedata

RIG = re.compile(r"(?:Wood|Iron|Stl|Steel|Comp|Wd|W|I|C)?(?:Scw|Sew|Sow|Scr|ScSr|ScSt|Sc|TwnSc|TwnScw|Twn|Pad|PadStm|"
                 r"ScwStm|SewStm|SowStm|Stm|Bk|Bkn|Bn|Bg|Bgn|Sr|Sw|Sch|Sp|Sl|Sk|Ck|Gt|Kt|Hy|Lg|Gal|Kch|Ktch|Pol|Snw|Lug|Smk|Hoy|Yt|Yawl)\.?")
JUNK = re.compile(r"\(?(?:Iron|Wood|Steel|Comp|WRECKED|Wrecked|LOST|Lost)\)?|\d+m|\d?Dk|[.…—–-]+")
MATERIAL = re.compile(r"(?:Wood|Iron|Stl|Steel|Comp|Wd|W|I|C|S)\.?")


def plain(s):
    s = (s or "").replace("œ", "oe").replace("Œ", "Oe").replace("æ", "ae").replace("Æ", "Ae").replace("ß", "ss")
    return "".join(ch for ch in unicodedata.normalize("NFKD", s) if not unicodedata.combining(ch))


FATE = re.compile(r"\((?:WRECKED|LOST|CONDEMNED|DISMANTLED|BROKEN UP|MISSING|FOUNDERED|ABANDONED|BURNT|SUNK)[^)]*\)", re.I)


def strip_marks(s):
    # a fate posted on the entry, with or without its date: "Avon (WRECKED 6,91) Iron Pad Str", "Vesta (CONDEMNED 3.99)"
    w = FATE.sub(" ", plain(s)).split() or plain(s).split()
    rig = False
    while len(w) > 1:
        t = w[-1]
        if RIG.fullmatch(t): rig = True
        elif t.startswith("(") and JUNK.fullmatch(t): pass
        elif re.fullmatch(r"\d+m|\d?Dk|[.…—–-]+", t): pass
        elif rig and MATERIAL.fullmatch(t): pass
        else: break
        w.pop()
    return " ".join(w)


def name_key(s):
    s = strip_marks(s).lower()
    s = re.sub(r"\b(the|of)\b", "", s).replace("&", "and")
    return re.sub(r"[^a-z]", "", s)
