"""Rows and names that are not ship entries (2026-12-19). Shared by ships_split.py and parse_late.py.

Three things were being read as ships and, having no match in any other volume, became one-volume ships:

  list tables   the lists of subscribers printed in the 1874-1885 books ("1868 | Elliott, John, & Co. | Calcutta |
                1867 | Findlay, Richardson & Co."): the year a firm joined stands where the entry number and the tonnage
                stand in the register. A table where at least half the rows have a year in both places is left out.
  loops         Chandra repeating one row down a faint page, sometimes counting as it goes ("Aug 23", "Aug 24" ...;
                "Tern" ninety times with one master and one tonnage). ships_split.py already left out rows identical in
                name, tons, place and owner; a loop whose other cells drift was kept. The first row is kept, the rest
                left out; a counting loop is left out whole.
  stuck names   the name, master and tons of one row repeated down the left of a table while the right-hand cells
                (place built, owners) are read properly row by row ("Bilboa Sw" 45 times). The rows are real entries
                with a wrong name: they are kept without a name, so the linker passes over them.

and a "name" can be a note printed under or over the name, read in its place: a repair or survey note ("YM.",
"ptr. &", "pt I.B."), the material ("(Iron)"), a fate posted on the entry ("LOST", "Wrecked"), a month, a deck note
("Well deck", "1Dk"), or a firm from a list. `note_only` says so. Such a name used to be carried down to the
dashes below it as well.

Nothing here corrects a reading. Thresholds were set by reading the runs of five or more equal names in every volume.
"""
import re

MONTH = re.compile(r"(?:Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sept?|Oct|Nov|Dec)\.?")           # not May: a ship's name
FATE = re.compile(r"\(?(?:lost|wrecked|broken up|missing|foundered|abandoned|condemned|burnt|dismantled|sunk)"
                  r"(?: \d{1,2}[.,]\d{2})?\)?\.?", re.I)
MATERIAL = re.compile(r"\(?(?:Iron|Wood|Steel|Comp)\.?\)?\.?", re.I)
DECK = re.compile(r"(?:Well|Spar|Awning|Shelter|Hurricane|Shade) deck|\d ?Dks?|Under \d+|100 ?A ?1|\[.*\]|BT ?\d[\d.,]*", re.I)
FIRM = re.compile(r"& ?Co\b|\bLtd\b|& Sons?\b|\bBros\b|\bCompany\b")
# survey and repair notes: a strong one names a note outright; the weak ones only fill out a note line
STRONG = re.compile(r"\(?(?:Y\.? ?M\.?|ym|pt[a-z]?s?\.?(?:I\.?B\.?)?|p'tr\.?|I\. ?B\.?|over ?pt|c\.? ?f\.?|lm\.|[lLDdS]?rprs\.?|[lLD]rp\.?|N\.?D\.?|M\.?C\.?)\)?[.,]?")
WEAK = re.compile(r"[A-Za-z]\.|&|—|over|nd\.|ph\.|len\.|B\.|\d{1,2}[a-z.,]*")
BARE_RIG = re.compile(r"(?:Scw|Sew|Sow|Scr|ScwStm|SewStm|PadStm|Pad|Stm|ScSr|TwnSc|TwSc)\.?")


def note_only(name):
    """True when the whole 'name' is a note, a fate, a material, a month, a deck or class mark, or a firm."""
    s = name.strip()
    if not s: return False
    if MONTH.fullmatch(s) or FATE.fullmatch(s) or MATERIAL.fullmatch(s) or DECK.fullmatch(s) or FIRM.search(s): return True
    toks = s.split()
    return any(STRONG.fullmatch(t) for t in toks) and all(STRONG.fullmatch(t) or WEAK.fullmatch(t) for t in toks)


def strip_lead_notes(cell):
    """'YM. 49 Philo Bk' -> 'Philo Bk': a note line read in front of the name on the same line. Only when the cell
    opens with a strong note and a capitalised word of three letters or more follows the notes."""
    toks = cell.split()
    if not toks or not STRONG.fullmatch(toks[0]): return cell
    k = 1
    # a capital initial is not passed over: "I.B. H. Brown" keeps "H. Brown" (a master under a lost dash, as before)
    while k < len(toks) and (STRONG.fullmatch(toks[k]) or (WEAK.fullmatch(toks[k]) and not re.fullmatch(r"[A-Z]\.", toks[k]))): k += 1
    if k < len(toks) and re.match(r"[A-Z][a-z']{2,}", toks[k]) and not STRONG.fullmatch(toks[k]): return " ".join(toks[k:])
    return cell


def _repeated(vals):
    """One value (or very few) down a run: filled in at least half the rows, and at most a quarter as many values as rows."""
    full = [v for v in vals if v]
    return len(full) * 2 >= len(vals) and len(set(full)) <= max(1, len(vals) // 4)


def run_marks(rows, name, master, no, table):
    """For each parsed row: "" (an entry), "list", "loop" or "stuck". `name`, `master`, `no`, `table` are functions of a
    row; a row must also have "tons", "built_where" and "owners"."""
    marks = [""] * len(rows)
    # list tables
    i = 0
    while i < len(rows):
        j = i
        while j + 1 < len(rows) and table(rows[j + 1]) == table(rows[i]): j += 1
        t = rows[i:j + 1]
        yy = sum(1 for r in t if re.fullmatch(r"18\d\d", no(r)) and re.fullmatch(r"18\d\d", r["tons"]))
        if len(t) >= 4 and yy * 2 >= len(t):
            for k in range(i, j + 1): marks[k] = "list"
        i = j + 1
    # runs of one name
    i = 0
    while i < len(rows):
        j = i; key = name(rows[i])
        while j + 1 < len(rows) and name(rows[j + 1]) == key and table(rows[j + 1]) == table(rows[i]): j += 1
        n = j - i + 1
        if n >= 5 and key and not marks[i]:
            R = rows[i:j + 1]
            rm, rt = _repeated([master(r) for r in R]), _repeated([r["tons"] for r in R])
            rw, ro = _repeated([r["built_where"] for r in R]), _repeated([r["owners"] for r in R])
            empty = lambda f: not any(f(r) for r in R)
            t = [int(r["tons"]) for r in R if r["tons"].isdigit()]
            counting = len(t) >= 5 and sum(1 for a, b in zip(t, t[1:]) if b - a == 1) >= 0.7 * (len(t) - 1)
            right = (rw or empty(lambda r: r["built_where"])) and (ro or empty(lambda r: r["owners"]))
            if counting:
                for k in range(i, j + 1): marks[k] = "loop"
            elif right and rm + rt + rw + ro >= 2:
                for k in range(i + 1, j + 1): marks[k] = "loop"
            elif rt and (rm or empty(master)) and re.search(r"[A-Za-z]{3}", key) and not BARE_RIG.fullmatch(key):
                for k in range(i + 1, j + 1): marks[k] = "stuck"
        i = j + 1
    return marks
