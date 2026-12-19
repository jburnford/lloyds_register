"""Split the 'name, rig and master' text of each 1830s register entry, and carry repeated names down.

The registers print a ship's name once and a dash for each further ship of that name. Chandra returns the
name, the rig (S, Bg, Bk, Sr, Sw, Sp ...) and survey marks (s.C, C.36, pt I.B.) in one or two cells in no
fixed order. Nothing here corrects a reading; `name_basis` says where each name came from:
  printed        the name is printed on the entry
  carried        the entry has a dash; the name is the last printed name above it
  carried_part   a dash and a second part ("— of Caithness" under "Earl Balcarras"): first word above + the part
  none           no name could be made
"""
import csv, re, glob, collections, sys
from not_names import note_only, strip_lead_notes, run_marks
from slipped import reslot
RIG = {"S","Bg","Bk","Sr","Sw","Sp","Sk","G","K","Stm","Cr","Bn","H","L","Lr","Dr","Yt","Bgn","Sch","Bq","Sl","Ct","Gt","Hy","Dg","Py","Lg","Yl","St","Sm","Bt","Br"}
MARK = re.compile(r"^(s\.?[A-Z&.]*\d*|[CFWSYZ]\.?(&[A-Z]\.?)*\.?\d{2}|pt|I\.?B\.?|r\.?s\.?|F\.|C\.|\d{2}|S\.d|d|s|Ves\.?|over|sC|sW|s\.|ND\.?|lrp|trp\.?|Drp\.?|Srprs)$")
DASH = ("—", "–", "-", "―", "_")
SURVEY = re.compile(r"\b(pt )?[IL]\. ?B\b\.?|\b[A-Z]{0,2}\.? ?[CFSWYH]\.? ?(& ?[A-Za-z]\.? ?)*\d{2}\b|\bs\. ?[CW](&[CW])?\b\.?|(?<=[a-z]) \d{2,3}$")
def split(text):
    text = re.sub(r"^\s*([—–―_-])(?=\S)", r"\1 ", text)                                   # "—Sp" -> "— Sp"
    text = re.sub(r"(?<=[a-z])(Bg|Bk|Sr|Sw|Sp|Sk)(?=s\.|\s|$)|(?<=[a-z])(S)(?=s\.)", r" \1\2 ", text)  # "ProvidenceSr" -> "Providence Sr"
    text = re.sub(r"(?<=[a-z])\s?(Bg|Bk|Sr|Sw|Sp|Sk|S|G)s\.? ?[A-Za-z.&]{0,6}(?=\s*(¦|$))", r" \1 ", text)      # "Gulnare Ss.C", "Mariner Bgs" -> name, rig
    cells = [SURVEY.sub(" ", c).strip() for c in text.split("¦")]
    cells = [c for c in cells if c]
    if not cells: return "", "", "", False, ""
    toks = " ".join(cells).split()
    ditto = toks[0] in DASH or toks[0].startswith(DASH)
    if ditto: toks = toks[1:] if toks[0] in DASH else [toks[0].lstrip("".join(DASH))] + toks[1:]
    # master: the last cell when there are two or more; else what follows the rig
    if len(cells) >= 3:                                   # name | rig | master, or stray cells after the master
        cells = [cells[0] + " " + cells[1], cells[2]] if cells[1] in RIG else cells[:2]
    last = cells[-1].split() if len(cells) > 1 else None
    name, rig, marks, master = [], "", [], []
    i = 0
    if last is not None:
        head = " ".join(cells[:-1]).split()
        if ditto: head = head[1:] if head and head[0] in DASH else head
        for t in head:
            if not rig and t in RIG and (name or ditto or True): rig = t
            elif MARK.match(t): marks.append(t)
            elif not rig and not marks: name.append(t)
            else: marks.append(t)
        for t in last:
            if not master and not rig and t in RIG: rig = t
            elif not master and MARK.match(t) and not re.fullmatch(r"[A-Z]\.", t): marks.append(t)
            else: master.append(t)
    else:
        seen = False
        for t in toks:
            if not seen and not rig and t in RIG and name or (not seen and ditto and not rig and t in RIG): rig = t; seen = True
            elif seen: (marks if MARK.match(t) and not master and not re.fullmatch(r"[A-Z]\.", t) else master).append(t)
            else: name.append(t)
        if not seen and ditto: master, name = name, []
    return " ".join(name), rig, " ".join(master), ditto, " ".join(marks)

# ---- added in the link review (see REPORT.md) ----
LATE_RIG = {"Scw", "Sew", "ScwStm", "SewStm", "ScwSr", "SewSr", "Stm", "Pad", "Pdl", "Bkn", "Ktch", "Dy", "Wk"}
OFFNO = re.compile(r"(?<![\d.,/])(\d{3,5})(?![\d,./]|\s?HP|\s?yrs|\s?mo)")
PAIR = re.compile(r"(?<![\d.,/])(\d{2,5}) (\d{2,5})(?![\d,./]| ?HP| ?ft| ?tons?| ?ts\b| ?lb| ?yrs| ?mo)")
SIGNAL = re.compile(r" ?[A-Z]\. ?[A-Z]\. ?[A-Z]\.? ?[A-Z]|\s[A-Z]{4}\b")
def official_no(name_cell, rest, tons="", year=1877):
    """The first free-standing 3-5 digit number in the name cell, else in the first small-type note. A candidate only.
    A tonnage is not taken (2026-12-19). A ship without an official number (foreign ships, or the cell lost) has its
    gross and net tons as the first figures of the notes ("292 257", "Iron 2499 2317", "502"), and they were read as
    its number. A figure is a tonnage when a second figure follows it that could be its net tons (0.35 to 1 times
    it); when it stands in such a pair further along the notes; or, from 1874, when no pair follows in the notes, no
    signal letters follow the figure, and it lies between 0.6 and 2 times the register tons. (Before 1874 the notes
    give no tonnage for sailing ships, and low official numbers are common: "129 ¦ pt I.B.".)"""
    pair = lambda m: m and .35 * int(m.group(1)) <= int(m.group(2)) <= int(m.group(1))
    notes = rest.split("notes:", 1)[1].split("¦") if "notes:" in rest else [""]
    later = [m for c in notes[1:] for m in PAIR.finditer(c) if pair(m)]
    t = int(tons) if tons.isdigit() else 0
    for text in (name_cell, notes[0]):
        for m in OFFNO.finditer(text):
            if text[max(0, m.start() - 4):m.start()].strip().lower().endswith(("no", "no.")): continue
            n = m.group(1)
            if pair(PAIR.match(text, m.start())): return ""
            if any(n in p.groups() for p in later): return ""
            if not later and not SIGNAL.match(text, m.end()) and year >= 1874 and t and .6 * t <= int(n) <= 2 * t: return ""
            return n
    return ""
NOTE_RX = re.compile(r"(?:^|\s)(?:\d{3,6}\b|[rRfF]\.? ?& ?[YZ]|Iron\b|Steel\b|Comp\b|Cem\b|MC\b|pt\.? ?I\.?B|I\.B\.|overpt|soverpt|ptr\.|Y\.?M\.|\(late|\(ex|\d+ ?HP|Asp\.|c\.f\.|lm\.|New named|[sS]\.[sS]\.|ND\.|Drp\.|Srprs|Rest\.)")
def clean_name_cell(text):
    """1864 on: the notes printed in small type under a name (official number, 'Iron Cem.72', 'r.&YM.65', 'pt I.B.') are
    sometimes read onto the same line as the name. Everything from the first such note is cut from the name cell.
    Returns the cell, or NONAME when nothing but notes was there."""
    cell, sep, rest = text.partition("¦")
    cell = re.sub(r"^[\s*✕✳✠✱️]+", "", cell)
    m = NOTE_RX.search(cell)
    if m: cell = cell[:m.start()]
    return (cell.strip() or "NONAME") + " " + sep + rest
norm = lambda s: re.sub(r"[^a-z]", "", s.lower())
if __name__ == "__main__":
    OUT = sys.argv[1] if len(sys.argv) > 1 else "."
    for f in sorted(glob.glob("ships_18*.tsv")):
        rows = list(csv.DictReader(open(f, encoding="utf-8"), delimiter="\t"))
        prev = ""; st = collections.Counter(); out = []
        vol = rows[0]["year"] + {"shipowners": "S", "underwriters": "U"}.get(rows[0]["book"], "")
        # Chandra sometimes repeats one row many times down a faint page. Three or more identical rows in a row
        # are a repeat: the first is kept, the rest are left out and counted.
        sig = [(r["name_rig_master"].replace("—", "").strip(), r["tons"], r["built_where"], r["owners"]) for r in rows]
        rep = [False] * len(rows); i = 0
        while i < len(rows):
            j = i
            while j + 1 < len(rows) and sig[j + 1] == sig[i]: j += 1
            if j - i >= 2:
                for k in range(i + 1, j + 1): rep[k] = True
            i = j + 1
        # lists of subscribers, Chandra's loops and stuck names (not_names.py, 2026-12-19)
        marks = run_marks(rows, lambda r: r["name_rig_master"].split("¦")[0].strip(), lambda r: r["name_rig_master"].partition("¦")[2].strip(),
                          lambda r: r["no_as_printed"], lambda r: (r["chunk"], r["table"]))
        before = ""        # the last name before the current run of names sharing prev's first word
        for n, r in enumerate(rows):
            if rep[n]: st["repeated_row_left_out"] += 1; continue
            if marks[n] in ("list", "loop"): st[marks[n] + "_row_left_out"] += 1; continue
            late = int(r["year"]) >= 1864
            nrm = r["name_rig_master"]; lead, sep, tail = nrm.partition("¦")
            if strip_lead_notes(lead.strip()) != lead.strip(): st["note_before_name_cut"] += 1; nrm = strip_lead_notes(lead.strip()) + " " + sep + tail
            name, rig, master, ditto, smarks = split(clean_name_cell(nrm) if late else nrm)
            if name == "NONAME" or name.startswith("NONAME "): name = name[6:].strip()
            # a "name" that opens with a rig is the rig and master of an entry whose name cell was empty ("Sr C. Balls")
            nt = name.split()
            if nt and (nt[0] in RIG - {"S", "G", "K", "H", "L"} or (late and nt[0] in LATE_RIG)) and (len(nt) == 1 or not rig):
                st["rig_read_as_name"] += 1
                if not rig: rig = nt[0]
                if not master: master = " ".join(nt[1:])
                name = ""
            if late and rig == "" and master.split()[:1] and master.split()[0].rstrip(".") in (RIG | LATE_RIG) - {"S", "G", "K", "H", "L"}:
                rig = master.split()[0].rstrip("."); master = " ".join(master.split()[1:])       # "Sw. J. Freeman" in the master cell
            # a "name" that is really a survey note ("s.C.24,C.rp.29") or one stray letter is no name
            if name and (re.search(r"\d", name) or len(norm(name)) < 2 or re.match(r"^[a-z]\.", name) or note_only(name)): st["note_read_as_name"] += 1; name = ""
            n0 = norm(name)
            part = name.split()[0] in ("&", "of", "and") if name else False
            if marks[n] == "stuck":            basis, full = "none", ""       # the name of the row above repeated down the table
            elif (ditto or part) and name and prev: basis, full = "carried_part", prev.split()[0] + " " + name
            elif ditto and prev:                   basis, full = "carried", prev
            elif not name and prev and (rig or master): basis, full = "carried_no_dash", prev
            elif name and len(prev.split()) > 1 and n0 < norm(prev.split()[0]) and norm(prev.split()[0] + name) >= norm(prev) and n0[:2] < norm(before)[:2]:
                basis, full = "carried_part_inferred", prev.split()[0] + " " + name     # "Bowser" under "Sir Andrew": out of order alone, in order as "Sir Bowser"
            elif name:                             basis, full = "printed", name
            else:                                  basis, full = "none", ""
            # the extra test above: the name must also be out of order against the name before the run. Without it one
            # misplaced two-word name ("Rio ...") glued its first word onto every name that followed (Rio Remina, Rio Renown).
            if full and prev and full.split()[0] != prev.split()[0]: before = prev
            if full: prev = full
            st[basis] += 1; st["rig"] += bool(rig); st["master"] += bool(master)
            # build and owner cells put back in their columns (slipped.py, 2026-12-19); the 1830-33 books are left as read
            cols, what = reslot(r) if int(r["year"]) >= 1834 else ({}, "")
            for x in what.split(): st[x] += 1
            out.append({"entry_id": f"{vol}_{n:05d}", "vol": vol, "year": r["year"], "book": r["book"], "chunk": r["chunk"], "no_as_printed": r["no_as_printed"],
                        "ship_name": full, "name_basis": basis, "rig": rig, "master": master, "marks": smarks,
                        **{k: cols.get(k, r[k]) for k in ("tons", "built_where", "built_when", "owners", "port_belonging_to", "survey_port", "destined_voyage", "name_rig_master")},
                        "official_no": official_no(r["name_rig_master"].split("¦")[0], r["rest"], cols.get("tons", r["tons"]), int(r["year"])) if int(r["year"]) >= 1872 else ""})
        with open(f"{OUT}/entries_{vol}.tsv", "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, list(out[0]), delimiter="\t", lineterminator="\n"); w.writeheader(); w.writerows(out)
        # are printed names in alphabetical order? a name out of order is a likely misreading or a split error
        pn = [norm(o["ship_name"]) for o in out if o["name_basis"] == "printed"]
        ooo = sum(1 for a, b in zip(pn, pn[1:]) if b[:3] < a[:3])
        print(f, len(out), dict(st), "printed names out of order:", ooo, "of", len(pn))
