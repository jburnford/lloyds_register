"""Put the build and owner cells of an 1834-1885 entry back in their columns (2026-12-19). Used by ships_split.py.

parse_1830s.py finds the tonnage and then takes the next cells in order: where built, when built, owners, port
belonging to, voyage. Three things push those cells out of place, and an entry whose build year or owner is in the
wrong column finds no match in the next volume:

  notes in the build columns   under "Built" the register prints repairs in small type ("ptn Klsn & Srprs 54",
                "lrp. 46 nd.", "Drp 56 & 60"). Where Chandra reads the note and not the place, the note is taken for
                the place; a second note cell is not a year, so it is taken for the owners, and the owners and port each
                move one column right ("— Sr G. Wills | 137 | ptx Klsn | & Srprs 54 | Dewdney | Brixh'm").
  the year further along       1877-1885 rows that open with a dash and have lost their number are not read by the
                year-anchored parser, and the engine or dimension cells are taken for the place
                ("403 | 70HP. | Low Walker | 1854 | Earl of Durham"). The year cell is found and the cells around it
                taken as in parse_dim.
  two things in one cell       "N. Brns BB. Hk" (place, then a note), "1826 P. NT" (year, then a note),
                "N. Bms 1838" (place and year together).

The cells are rebuilt from the parsed fields (`rest` holds the cells after the owners). A note is never kept as a
place, year or owner: the field is left empty. Nothing else is corrected. Returns the six fields and what was done.
"""
import re

YEAR = re.compile(r"1[678]\d\d")
NOTE = re.compile(r"(?:^|[\s.&(])(?:[SsLlDdTt]?rprs?|[LlDdTt]rp|len|ptr|pt[nxdfw]{1,2}|ptn?w|N\.? ?D|nd|Y\.? ?M|Klsn|Kl|Ksn|N? ?TSds?|Tsds?|PP|BB|Hk|c\.f|I\. ?B|M\.? ?C|Cem|HP|Cy|Blk ?Hds|B\.Hds?|new dk|w\.f|over ?pt)(?=$|[\s.,&)\d])"
                  r"|^O\. ?&|^& |\bSrp\b|^pt\b|\d ?mo\b|\d ?HP\b|\d ?pts?\b|\bTS ?ds\b")
FIG = re.compile(r"[\d\s.,·/\-\"'½¼¾]+|\d.*\\frac.*|\d+ ?(?:mo|yrs?)\.?")
SURVEY = (re.compile(r"([A-Z][A-Za-z']{1,7})\. ?(.*)"), re.compile(r"([A-Z][A-Za-z']{1,4}) (.+)"))


def is_note(x): return bool(NOTE.search(x))
def is_fig(x): return bool(x) and bool(FIG.fullmatch(x)) and not YEAR.fullmatch(x)
def off(x): return is_note(x) or is_fig(x)          # a cell that cannot be a place, a year or an owner


def _dest(cell):
    for rx in SURVEY:
        m = rx.fullmatch(cell)
        if m: return m.group(1), m.group(2)
    return "", cell


def reslot(r):
    """r: a row of ships_<year>_<book>.tsv. Returns (fields, what) where fields has built_where, built_when, owners,
    port_belonging_to, survey_port, destined_voyage, and what is "" when nothing was changed."""
    f = {k: r[k] for k in ("built_where", "built_when", "owners", "port_belonging_to", "survey_port", "destined_voyage")}
    w, y, o = f["built_where"], f["built_when"], f["owners"]
    what = []
    # two things in one cell
    m = re.fullmatch(r"(1[678]\d\d)\b\D.*", y)
    if m: y = f["built_when"] = m.group(1); what.append("year_cut_from_note")
    m = re.fullmatch(r"(.*[A-Za-z].*?)[ ,.]+(1[678]\d\d)", w)
    if m and not y and not off(m.group(1)): w, y = f["built_where"], f["built_when"] = m.group(1).strip(), m.group(2); what.append("place_and_year_split")
    if w and not off(w.split()[0]) and not is_fig(w):
        m = NOTE.search(w)
        if m and len(re.sub(r"[^A-Za-z]", "", w[:m.start()])) >= 3: w = f["built_where"] = w[:m.start()].strip(" .,&"); what.append("note_cut_from_place")
    m = NOTE.search(o) if o and not off(o.split()[0]) else None
    if m and len(re.sub(r"[^A-Za-z]", "", o[:m.start()])) >= 3: o = f["owners"] = o[:m.start()].strip(" .,&"); what.append("note_cut_from_owner")
    sane = not off(w) and (not y or YEAR.fullmatch(y) or re.fullmatch(r"\d{1,2}", y)) and not off(o)
    if sane: return f, " ".join(what)
    # the cells after the tonnage, as the parser met them
    rest = r["rest"].split(" ¦ notes:")[0]
    tail = [x.strip() for x in rest.split("¦")] if rest.strip() else []
    if tail and tail[0] == r["port_belonging_to"]: S = [r["built_where"], r["built_when"], r["owners"]] + tail        # y kept even when empty: see below
    else: S = [r["built_where"], r["built_when"], r["owners"], r["port_belonging_to"], (r["survey_port"] + ". " + r["destined_voyage"]).strip(". ")]
    fast = not (tail and tail[0] == r["port_belonging_to"])
    if not fast and not r["built_when"]: S = [S[0]] + S[2:]       # no cell was taken for the year: an empty one is not a cell
    S[0] = w if not off(r["built_where"]) else S[0]
    get = lambda k: S[k] if k < len(S) else ""
    yi = next((k for k in range(1, min(len(S), 5)) if YEAR.fullmatch(S[k])), None)
    if yi is not None:
        if yi == 1 and not off(S[0]) and not off(get(2)): return f, " ".join(what)
        before = [x for x in S[:yi] if x and not off(x) and re.search(r"[A-Za-z]{2}", x)]
        f["built_where"], f["built_when"] = (before[-1] if before else ""), S[yi]
        k = yi + 1
        what.append("year_found_further_along" if yi > 1 else "note_for_place_left_out")
    else:
        k = 0
        while k < len(S) and off(S[k]): k += 1
        if k == 0:                                  # the place is in its place; a note for the owners is left out
            if off(f["owners"]): f["owners"] = ""; what.append("note_for_owner_left_out")
            return f, " ".join(what)
        f["built_where"] = f["built_when"] = ""
        if k >= 4 or k >= len(S):                   # nothing but notes: the line of notes under an entry
            f["owners"] = f["port_belonging_to"] = f["survey_port"] = f["destined_voyage"] = ""
            what.append("line_of_notes"); return f, " ".join(what)
        if (k == 1 and not fast) or not get(k):
            # one note for the place and no year cell, or an empty cell next: the owners are where the parser put them
            if off(f["owners"]): f["owners"] = ""
            what.append("note_for_place_left_out"); return f, " ".join(what)
        if k == 1 and fast: k = 2                   # eleven cells: the year's cell is the next whatever it holds
        what.append("notes_in_build_columns")
    bad = lambda x: off(x) or bool(re.search(r"\d", x))          # no owner or port holds a figure
    f["owners"] = "" if bad(get(k)) else get(k)
    f["port_belonging_to"] = "" if bad(get(k + 1)) else get(k + 1)
    f["survey_port"], f["destined_voyage"] = _dest(get(k + 2))
    return f, " ".join(what)
