"""Lloyd's Register, 1889 to 1900: one row per numbered entry, as Chandra read it. Nothing is corrected.
The cells of a row shift from page to page, so columns are found by what they hold:
  ids (number in book, official number, signal letters) | name (master, rig, material nearby) | tons |
  ... | build year, with builder, place and owners around it | port of registry and flag
Three arrangements:
  "a"  1895 steamers, 1896-1900 sailing vessels: year | builder | where | owners | dimensions | port, flag
  "b"  1889: ids in one cell; name, rig and material on one line; where, builder | year | owners | port
  "c"  1890: name, master and rig on one line | flag | tons | dimensions | where | year | builder | ... | owners | port
Writes ships_late_<year><book>.tsv and, for the linker, entries_<year><book>.tsv.
The name cell (2026-12-21): see cut_name and _c_split below. ships_late keeps the cell as read (name_cell) and what
was made of it (name_mark: b or i, the type of the first line; master, a master and his dates with no name; blank or
leaders, no name read; notes, a note from the first letter; under_dash, the name read under a stray dash)."""
import glob, re, csv, sys, collections
sys.path.insert(0, "/home/jic823/lloyds_1890_chandra")
from parse_chandra import tables
# Invented tables (2026-12-13): on some blank or unreadable pages Chandra made up a table (a form with "Name Address City
# State Zip Phone" or "Name Age Sex Height Weight Hair Eyes" heads and "John Smith, 123 Main St" rows, a list of Chrysler
# cars ...). invented_tables.py finds them; their rows are left out. Run it as a script for the list.
from invented_tables import invented
from not_names import note_only, run_marks, BARE_RIG
VOLS = [("HECROS1886", 1886, "", "c"), ("HECROS1887", 1887, "", "c"), ("HECROS1888", 1888, "", "b"), ("HESROSU1888", 1888, "UR", "c"), ("lloydsregisters28unkngoog", 1889, "", "b"), ("HECROS1890", 1890, "", "c"), ("HECROS1892SV", 1892, "SV", "a"), ("HECROS1893SV", 1893, "SV", "a"), ("HECROS1894SV", 1894, "SV", "a"), ("HECROS1892ST", 1892, "St", "s"), ("HECROS1893ST", 1893, "St", "s"), ("HECROS1894ST", 1894, "St", "s"), ("Lloyds-Register-of-Shipping-1895-Steamers", 1895, "St", "s"),
        ("HECROS1896SV", 1896, "SV", "a"), ("HECROS1897SV", 1897, "SV", "a"), ("HECROS1897ST", 1897, "St", "s"), ("HECROS1898SV", 1898, "SV", "a"), ("HECROS1898ST", 1898, "St", "s"), ("HECROS1899SV", 1899, "SV", "a"), ("HECROS1899ST", 1899, "St", "s"), ("HECROSSV1900", 1900, "SV", "a"), ("HECROS1900ST", 1900, "St", "s")]
tag = lambda s: re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", s)).strip()
lines = lambda s: [x for x in (tag(p) for p in s.split(" | ")) if x]
MAT = r"(?:Wood|Iron|Steel|Comp|Cmp|Irn|Stl)"
RIGW = r"(?:\d ?Mst ?|\d ?m ?)?(?:Bkn|Bk|Bq|Bg|Bn|Sr|Sp|Sw|Ktch|Kt|K|Cr|Lr|Yl|Dy|Lug|S|Sc ?Sr|Sc ?Bk|ScStm|Stm|Sc|Pad ?\w*|Tw ?Sc\w*)"
RIG_A = re.compile(r"^" + MAT + r"\s?(?:&\s?" + MAT + r"\s?)?" + RIGW + r"?\b", re.I)          # "WoodBk", "Steel 4MstBk"
RIG_B = re.compile(r"\s(\S*[a-z]\S*|S|K)\s(Iron|Wood|Steel|Comp\w*)\b.*$")                                   # "... Bk Iron"
RIG_C = re.compile(r"\s([WISC](?:\d ?m ?)?(?:Bkn|Bk|Bg|Bn|Sr|Sp|Sw|Kt|K|S|Lr|Cr)|[WISC]bk)$")  # "... WBk", "... IS"
DIM = re.compile(r"^\d{2,3}['.·,\-]\s?\d{1,2}\b")
FLAGS = "British|Norwegian|Swedish|Danish|German|Dutch|French|Italian|Russian|Spanish|Portuguese|Portug'se|Greek|Austrian|Austro-Hung\\.?|Belgian|United States|American|Chilian|Chilean|Brazilian|Argentine|Peruvian|Hawaiian|Turkish|Uruguayan|Japanese|Haytian|Nicaraguan|Mexican|Finnish"
YEAR = re.compile(r"1[5-9]\d\d")
# ---- the name cell (2026-12-21). On many rows Chandra reads the whole of the name column on one line, so the "name" was
# "Moss Rose (ABANDONED) Crosbie -87 W Bk" or "Coriolanus J. Gitting 91-91 ssLon. No. 3-3,89 1BH Cem 2Dks". The name ends
# where the first of these begins: the master's dates ("91-91", "-87", "[82-81]", "Baynes 86"), a survey, deck or repair
# note ("ssLon. No. 3", "F&YM6,90", "HT Liv. 89", "cf", "Salted", "2Dks", "1BHCem", "Well deck", "Elec. light"), a
# bracket ("(ex Winona)", "(WRECKED 2,92)"), or the material and rig ("WoodBk", "Steel Sc 3 Mst Sr"). Dates follow a
# master, never a ship's name: the initials and surname before them ("J. Gitting"), or failing initials the last word
# ("Auriga Thomas -90"), are the master; where nothing else stands before the dates ("D. Garziano -95") the row has no
# name of its own: the ditto dash was lost, and the name is the one above. Nothing read is thrown away: the cell as read
# is kept in ships_late_<key>.tsv (name_cell), where renamings.py finds the "(ex ...)" names.
_RW = r"(?:\d ?Mst|Twin|Tw|Sc|Pad|Bkn|Bk|Bg|Bn|Sr|Sp|Sw|Ktch|Kt|K|Lr|Yl|Dandy|Dy|Lug|Cr|Sk|Stm|Flat|S)"
RIG_IN = re.compile(r"(?:(?<=\s)|^)" + r"(?:Wood|Iron|Steel|Comp)\s?(?:& ?(?:Wood|Iron|Steel)\s?)?(?:" + _RW + r"\s?)+(?=\s|$|\d)"
                    r"|(?:(?<=\s)|^)(?:S[oce]w ?S ?tm|S[OC]WSTM|Pad ?[Ss]tm)\b")
DATE_IN = re.compile(r"[\[(]?(?:(?<![\d,.\-])\d\d\s?-\s?\d\d\b|(?<![\d,.\w])[-~]\s?\d\d\b|(?<=[a-zé])-\d\d\b|(?<=[a-zé])\s?\d\d(?=\s|$|[\])])|(?<=\.)(?<!No\.)\s\d\d(?=\s|$))")
NOTE_IN = re.compile(r"\bss ?(?=[A-Z])|(?:\b[FRZ] ?& ?)?\bYM ?\d|\b[FR] ?& ?[CY]\b|\b[Hh][Tt] ?(?=[A-Z][a-z])|\bcf\b|\bSalted\b|\b\d ?Dks?\b|\bDks? ?\("
                     r"|\b\d ?B ?H\w* ?Cem|\bpt ?[A-Z]{2}\b|\bWell deck|\bElec\.|\bWeb frames|\bSpar ?dk|\bAwn\w* ?dk|\(|\bC\d{1,2},\d\d")
INITM = re.compile(r"(?:^|\s)((?:[A-Z][a-z]{0,2}\.\s?){1,4}(?:(?:de|du|van|von|der|den|le|la|Mc|Mac|St\.)\s?)*[A-ZÅÄÖØÜÉ][^\s]*)$")
PARTICLE = re.compile(r"(?:De|Du|Di|Da|Del|Van|Von|Den|Ter|Le|La|Mc|Mac|St\.?)$")
MASTER_LINE = re.compile(r"(?:[A-Z][a-z]{0,2}\.\s?)+[A-ZÅÄÖØÜÉ]|.*(?:\d\d-\d\d|\s-\d\d\b)")
C_RIG_IN = re.compile(r"\s((?:W|I|C|S|Stl|Irn|Cmp)\s?(?:(?:Sc|Pad|Tw|\d ?m)\s?)*(?:Bkn|Bk|Bg|Bn|Sr|Sp|Sw|Kt|K|S|Lr|Cr|Str)(?:Yt)?)\s+(?:(" + FLAGS + r"|[A-Z][a-z]+(?:'n|'se|an|sh|ch|ek)\b)|\d)")
C_BRACKET = re.compile(r"\s*\((?:ex|late|now|or)\b[^)]*\)?|\s*\((?:WRECKED|LOST|STRANDED|BROKEN UP|CONDEMNED|MISSING|FOUNDERED|ABANDONED|BURNT|SUNK|DISMANTLED|HULK|COLLISION)[^)]*\)?")
C_RIG_END = re.compile(r"\s((?:W|I|C|Stl|Irn|Cmp)\s(?:\d ?m\s?)?(?:(?:Sc|Pad|Tw)\s?)*(?:Bkn|Bk|Bg|Bn|Sr|Sp|Sw|Kt|K|S|Lr|Cr|Str)(?:Yt)?)$")      # "Sirio Lavarello W Bk"
def _c_old_kept(name, italics):
    """Whether the parser of before 2026-12-21 kept this row of a Universal Register (it left out a row whose name came out empty)."""
    master = ""
    for it in italics:
        if it and it in name: master = it; name = name.replace(it, " ")
    m = re.search(r"\s(" + FLAGS + r")$", name)
    if m: name = name[:m.start()]
    dated = re.search(r"\s\d\d-\d\d\b|\s-\d\d\b", name)
    name = re.sub(r"\s+", " ", re.sub(r"\s\d\d-\d\d\b|\s-\d\d\b", " ", name)).strip()
    m = RIG_C.search(" " + name)
    if m: name = (" " + name)[:m.start()].strip()
    w = name.split()
    if not master and (m or dated) and len(w) >= 2 and not name.endswith(")"): name = re.sub(r"(\s[A-Z]\.)+$", "", " ".join(w[:-1]))
    return bool(re.sub(r"\s*-\d\d$", "", name).strip())
def _c_split(name, italics):
    """The name line of a Universal Register (1886-1890): "Darling Downs Keen [82-81]", "Vizen I Sc Sr Brazilian Para",
    "Karl Magnus (ex Wilhelmina Brodersen) WSr". -> name, master, rig, flag, and whether the master was the last word."""
    d = dict(name="", master="", rig="", flag="", word=False)
    for it in italics:
        if it and it in name: d["master"] = it; name = name.replace(it, " ")
    m = re.search(r"\s(" + FLAGS + r")$", name)
    if m: d["flag"] = m.group(1); name = name[:m.start()]
    # a former name or a fate in brackets stands straight after the name, before the master: "Jennie S. Sinclair (ex Beta)",
    # "Sirio (ex Gimello) Lavarello W Bk", "Marco (WRECKED) Misrochi". All before the bracket is the name.
    head = None; bm = C_BRACKET.search(name)
    if bm and re.search(r"[A-Za-z]{2}", name[:bm.start()]) and not re.search(r"\d", name[:bm.start()]):
        head = name[:bm.start()].strip(); name = " " + name[bm.start():]
    # the dates stand in square brackets, or with one year only: "[82-81]", "63-", "~87"
    name = re.sub(r"\s*[\[(]\s?(\d\d)?\s?[-~]\s?(\d\d)?\s?[\])]?(?=\s|$)", lambda m: " %s-%s " % (m.group(1) or "", m.group(2) or "") if m.group(1) or m.group(2) else " ", name)
    name = re.sub(r"\s(\d\d)-(?=\s|$)", r" -\1 ", name); name = re.sub(r"[~\[]\s?(\d\d)\b\]?", r" -\1", name)
    m = C_RIG_IN.search(name)        # the rig with the flag and the rest of the row run on after it
    if m: d["rig"] = m.group(1); d["flag"] = d["flag"] or m.group(2) or ""; name = name[:m.start()]
    # former names and fates in brackets are no part of the name
    if head is not None or re.match(r"\s*[^(\s]", name): name = C_BRACKET.sub(" ", name)
    dated = re.search(r"\s\d\d-\d\d\b|\s-\d\d\b", name)
    name = re.sub(r"\s+", " ", re.sub(r"\s\d\d-\d\d\b|\s-\d\d\b", " ", name)).strip()
    m = RIG_C.search(" " + name) or C_RIG_END.search(" " + name)
    if m: d["rig"] = d["rig"] or m.group(1); name = (" " + name)[:m.start()].strip()
    if head is not None:
        if name and not d["master"] and len(name.split()) <= 3 and re.match(r"[A-Z]", name): d["master"] = name
        d["name"] = head; d["word"] = bool(m or dated); return d
    w = name.split()       # with the italics lost, the master is the last word before the dates or the rig
    if not d["master"] and (m or dated or d["rig"]) and len(w) >= 2 and not name.endswith(")"):
        d["master"] = w[-1]; name = re.sub(r"(\s[A-Z]\.)+$", "", " ".join(w[:-1])); d["word"] = True
    d["name"] = re.sub(r"\s*-\d\d$", "", name).strip(" [(")
    return d
def cut_name(s, master_line=False):
    """The name cell's first line -> (name, master, rig, kind). kind: "" nothing cut, "date", "note" or "rig" (what the
    name ended at), "master" (a master and his dates only: the dash was lost), "notes" (a note from the first letter)."""
    lead = RIG_IN.match(s); rig = ""
    if lead and s[lead.end():].strip(): rig = lead.group(0).strip(); s = s[lead.end():].strip()
    hits = sorted((x.start(), k) for k, rx in (("date", DATE_IN), ("note", NOTE_IN), ("rig", RIG_IN)) for x in [rx.search(s)] if x)
    if not hits: return ("", s, rig, "master") if rig and INITM.fullmatch(s) else (s, "", rig, "")
    pos, kind = hits[0]
    pre = s[:pos].strip(" ,;:"); rest = s[pos:]
    if not rig:
        r = RIG_IN.search(rest); rig = r.group(0).strip() if r else ""
    if kind != "date" and pos == 0: return s, "", rig, ("rig" if kind == "rig" else "notes")
    master = ""; mm = INITM.search(pre)
    if kind == "date" or rig and lead:
        w = pre.split()
        if mm: master = mm.group(1); pre = pre[:mm.start()].strip()
        elif len(w) == 2 and PARTICLE.match(w[0]): master, pre = pre, ""
        elif len(w) >= 2: master, pre = w[-1], " ".join(w[:-1])
        else: master, pre = pre, ""
        if not pre: return "", master, rig, "master"
    elif mm and mm.start() > 0 and not master_line: master = mm.group(1); pre = pre[:mm.start()].strip()
    return pre, master, rig, kind
def ids(c, o, sig=r"[A-Z]{4}"):
    """Take the id cells off the front; returns the index of the next cell."""
    i = 0
    first = True
    while i < len(c) and i < 3:
        toks = [t for x in c[i] for t in re.sub(r"[.*†✠]", "", x).split()]
        if not toks:
            if first: return None
            i += 1; continue
        if not all(re.fullmatch(r"\d{1,6}|" + sig + r"|[A-Z]", t) for t in toks): break
        for t in toks:
            if t.isdigit():
                if first and len(t) <= 4 and not o["no"]: o["no"] = t
                elif not o["official_no"] and len(t) >= 3: o["official_no"] = t
                elif not o["no"] and len(t) <= 4: o["no"] = t
            elif len(t) >= 3: o["signal"] = o["signal"] or t
        first = False; i += 1
    return i if o["no"] or o["official_no"] else None
def tonnage(o, fam):
    """Which figure is register (net) tonnage. 1830-1890 and 1889 print net (register) tonnage first; from 1892 the books print
    gross, then under deck, then net (sailing: "Total" over "under deck-net", with net digits often spaced, e.g. "-4 9 5").
    So for families a and s, tons = net, the last figure; gross goes to tons_gross. A lone figure is kept for sailing ships
    (gross and net differ by a few per cent) but not for steamers (they differ by a third)."""
    t, other = o["tons"], o["tons_other"].strip()
    if fam not in ("a", "s"):
        o["tons_basis"] = "register" if t else ""; return
    g = int(t) if t.isdigit() else None; n = None
    if fam == "a":
        if "-" in other:
            d = re.sub(r"\s", "", other.rsplit("-", 1)[1])
            if d.isdigit(): n = int(d)
        elif re.fullmatch(r"\d{2,5}", other): n = int(other)
    else:
        toks = [x for x in other.split() if re.fullmatch(r"\d{2,5}", x)]
        if toks: n = int(toks[1] if len(toks) >= 2 else toks[0])
    if n is not None and (n < 5 or (g and not .25 * g <= n <= 1.02 * g)): n = None
    o["tons_gross"] = str(g) if g else ""
    if n: o["tons"], o["tons_basis"] = str(n), "net"
    elif g and fam == "a": o["tons"], o["tons_basis"] = str(g), "gross"
    else: o["tons"], o["tons_basis"] = "", ""
def parse_row(r, fam):
    italics = [tag(m) for x in r for m in re.findall(r"<i>(.*?)</i>", x)]
    c = [lines(x) for x in r]
    if len(c) < 9: return None
    o = dict(name_cell="", name_mark="", master_cell="", no="", official_no="", signal="", name="", master="", material_rig="", tons="", tons_other="", tons_gross="", tons_basis="", built_year="", builder="", built_where="", owners="", port="", flag="")
    # steamers (1893): the entry number read into the name cell and the id column lost -> "276 Davin 75-88"
    m = re.fullmatch(r"(\d{1,4})\s+([A-Z—].*)", c[0][0]) if fam in ("s", "b") and c[0] else None
    if m: c = [[m.group(1)], [m.group(2)] + c[0][1:]] + c[1:]
    # Universal Register (1886, 1890): official number, then entry number, in their own columns. With no official number
    # (most foreign ships) the first cell is empty; with a short one (older British ships) the two were taken the wrong way round
    pos_ids = None
    if fam == "c" and len(c) >= 12:
        j0, j1 = " ".join(c[0]), " ".join(c[1])
        if not j0 and re.fullmatch(r"\d{1,4}", j1): c = c[1:]
        elif re.fullmatch(r"\d{1,6}", j0) and re.fullmatch(r"\d{1,4}", j1): pos_ids = (j0, j1)
    i = ids(c, o, r"[A-Z]{3,4}" if fam == "b" else r"[A-Z]{4}")
    # 1889 (Google scan): where the page was cropped the number columns are lost; a row that opens with a name or a dash
    # and has a tonnage cell and a build year is an entry without its number
    if i is None and fam == "b" and c[0] and re.match(r"[*\s]*(?:[A-Z][a-z']|—)", c[0][0]) \
            and any(x and re.match(r"\d{2,5}\b", x[0]) for x in c[1:4]) and any(x and YEAR.match(x[0]) for x in c[3:]):
        i = 0
    if i is None or i >= len(c): return None
    if pos_ids: o["official_no"], o["no"] = pos_ids
    if fam == "c" and o["official_no"] and not o["no"]: o["no"], o["official_no"] = o["official_no"], ""
    while i < len(c) and not (c[i] and re.search(r"[A-Za-z—]", c[i][0])): i += 1
    # Universal Register: a short class or code column ("G", "NV", "DN") before the name
    if fam == "c" and i + 1 < len(c) and c[i] and re.fullmatch(r"[A-Z]{1,3}\.?", c[i][0]) and c[i + 1] and re.match(r"[*\s]*[A-Z][a-z'A-Z]", c[i + 1][0]): i += 1
    # the name cell: the first cell with letters. A cell of leaders ("....."), or an empty cell with the tonnage after it, is a
    # ditto row whose dash was not read: until 2026-12-21 the search ran on to the right and took the builder or the
    # owner for the name ("W. Robertson", "H. Fellows &"). An entry number read on a line of its own above the name is dropped.
    i0 = i; mark = ""
    while i < len(c):
        x = c[i]
        if x and re.fullmatch(r"[.…·\s]{2,}", x[0]): mark = "leaders"; x[0] = "—"; break
        if x and re.fullmatch(r"\d{1,4}", x[0]) and len(x) > 1 and re.search(r"[A-Za-z—]", x[1]):
            if not o["no"]: o["no"] = x[0]
            del x[0]
        if x and re.search(r"[A-Za-z—]", x[0]): break
        if x and i > i0 and fam != "c" and re.fullmatch(r"-?\d{2,5}(-\d{2,5})?", x[0].replace(" ", "")): mark = "blank"; break
        i += 1
    if i >= len(c): return None
    if mark == "blank": nm = ["—"]; i = i0
    else: nm = c[i]; i += 1
    o["name_cell"] = " | ".join(nm)
    # a dash or a mark read on a line of its own above the name: "— | Ipiros | Jeanoulis -88". The second line is the name
    # when the master stands on the third and the second is not itself a master, a rig or a note
    if fam != "c" and len(nm) >= 3 and re.fullmatch(r"[—–\-.…· *]+", nm[0]) and re.match(r"[A-ZÆØÅÄÖÜ][\w'’.-]*[a-zæøåäöüé]", nm[1]) \
            and not MASTER_LINE.match(nm[1]) and not RIG_IN.search(nm[1]) and not NOTE_IN.search(nm[1]) and MASTER_LINE.match(nm[2]):
        nm = nm[1:]; mark = "under_dash"
    name = nm[0]; o["name_mark"] = mark
    marks0 = re.findall(r"<(b|i)>\s*" + re.escape(name[:12]), r[i - 1]) if mark != "blank" and i - 1 < len(r) else []
    if marks0 and not mark: o["name_mark"] = marks0[0]
    # the entry number or the official number read in front of the name: "161 Camperdown", "95814 Englishman"
    m = re.match(r"(\d{1,6})\.?\s+(?=[A-ZÆØÅÄÖÜ—])", name)
    if m and not re.match(r"\d ?(?:Dk|B ?H|Mst|M\b)", name):
        d = m.group(1); name = name[m.end():]
        if len(d) <= 4 and not o["no"]: o["no"] = d
        elif len(d) >= 5 and not o["official_no"]: o["official_no"] = d
    # a signal code or an ex-name read into the name cell
    for x in list(nm[1:]):
        m = re.match(r"([A-Z]{4})\b", x)
        if m and not o["signal"]: o["signal"] = m.group(1)
        if re.fullmatch(r"\d{4,6}", x):
            if not o["official_no"]: o["official_no"] = x
            nm.remove(x)
    if fam == "b":
        m = RIG_B.search(" " + name)
        if m: o["material_rig"] = (m.group(2) + " " + m.group(1)).strip(); name = (" " + name)[:m.start()].strip()
        if len(nm) > 1: o["master"] = re.sub(r"^\d ?M\w* ?\w{1,3} (?=[A-Z])", "", nm[1])
    elif fam == "c":
        old_kept = _c_old_kept(name, italics)
        d = _c_split(name, italics)
        if not d["name"]: d = _c_split(name, [])        # the whole line in italics: the type cannot tell the master from the name
        name = d["name"] if old_kept else ""            # a row left out before stays out, so the rows keep their numbers
        if old_kept and not name: name = "—"; o["name_mark"] = "blank"
        o["master"] = d["master"]; o["flag"] = d["flag"]; o["material_rig"] = d["rig"]
        if not d["word"] and i < len(c) and c[i] and re.fullmatch(r"[WISC]\w{0,6}", c[i][0]): o["material_rig"] = c[i][0]; i += 1
        if len(nm) > 1 and not o["master"]: o["master"] = nm[1]
    else:
        if len(nm) > 1 and not RIG_A.match(nm[1]): o["master"] = nm[1]
        for j in range(i - 1, min(i + 3, len(c))):
            hit = next((x for k, x in enumerate(c[j]) if (j >= i or k >= 1) and RIG_A.match(x)), None)
            if hit:
                o["material_rig"] = hit
                if j > i and not o["master"] and c[i]: o["master"] = c[i][0]
                if j >= i: i = j + 1
                break
    if fam in ("a", "s") and re.fullmatch(r"[A-Z]{4}", name.strip()):      # the signal letters read in the name's place
        o["signal"] = o["signal"] or name.strip(); name = "—"; mark = o["name_mark"] = "blank"
    if fam != "c" and mark != "blank":
        pre, mast, rig, kind = cut_name(name, any(MASTER_LINE.match(x) for x in nm[1:]))
        if kind in ("date", "note", "rig", "master"):
            name = pre or "—"
            if mast and (kind == "master" or not o["master"] or not MASTER_LINE.match(o["master"])): o["master"] = mast
            if rig and not o["material_rig"]: o["material_rig"] = rig
        if kind in ("master", "notes"): o["name_mark"] = kind
    if fam != "c" and o["master"]:          # the master's line run on into his dates, the notes and the rig
        hits = [x for x in (DATE_IN.search(o["master"]), NOTE_IN.search(o["master"]), RIG_IN.search(o["master"])) if x and x.start() > 0]
        if hits:
            r = RIG_IN.search(o["master"])
            if r and not o["material_rig"]: o["material_rig"] = r.group(0).strip()
            o["master_cell"] = o["master"]            # as read, for renamings.py: "(ex Joseph Fish)" stands on the master's line
            o["master"] = o["master"][:min(x.start() for x in hits)].strip(" ,;[(")
    o["name"] = re.sub(r"\s*-\d\d$", "", name).strip()
    if not o["name"] and fam != "c" and nm[0].strip(): o["name"] = "—"; o["name_mark"] = o["name_mark"] or "blank"     # the row stays, without a name of its own
    o["master"] = re.sub(r"\s*(\d\d)?-\d\d(-\d\d)?$", "", o["master"]).strip()
    # the build year anchors the rest
    yi = next((j for j in range(i, len(c)) if c[j] and YEAR.fullmatch(c[j][0])), None)
    for j in range(i, yi if yi is not None else min(i + 4, len(c))):
        if c[j] and re.fullmatch(r"-?\d{2,5}(-\d{2,5})?", c[j][0].replace(" ", "")) and not DIM.match(c[j][0]):
            t = c[j][0].replace(" ", "")
            o["tons"] = t if t.isdigit() else ""; o["tons_other"] = " ".join(c[j][1:]) if t.isdigit() else t
            break
        m = re.match(r"(\d{2,5})\s", c[j][0]) if c[j] else None
        if m and fam == "b": o["tons"] = m.group(1); o["tons_other"] = " ".join(c[j]); break
    if fam == "c":
        f = next((j for j in range(i, min(i + 3, len(c))) if c[j] and re.fullmatch(FLAGS + r"|[A-Z][a-z']+(an|sh|ch|se|ek)\.?", c[j][0])), None)
        if f is not None and not o["flag"]: o["flag"] = c[f][0]
    if yi is None: return o
    o["built_year"] = c[yi][0]
    before = [" ".join(x) for x in c[i:yi]]; after = c[yi + 1:]; txt = [" ".join(x) for x in after]
    if fam in ("a", "s"):
        if fam == "s":
            if len(txt) >= 2: o["builder"], o["owners"] = txt[0], txt[1]
            if after and after[0]: o["built_where"] = re.sub(r"^.*(&|Co\.?|\(Lim\.\)|,)\s*", "", after[0][-1]) if len(after[0]) == 1 else after[0][-1]
        elif len(txt) >= 3: o["builder"], o["built_where"], o["owners"] = txt[0], txt[1], txt[2]
        for x in after[(2 if fam == "s" else 3):]:
            s = " ".join(x)
            if DIM.match(s) or not re.search(r"[A-Za-z]{3}", s) or re.match(r"^[PQFHB]\d|^BK\d", s): continue
            m = re.search(r"\b(" + FLAGS + r")\b", s)
            if m: o["flag"] = m.group(1); s = s[:m.start()].strip()
            o["port"] = s; break
    elif fam == "b":
        w = c[yi - 1] if yi - 1 >= i else []
        if w and re.search(r"[A-Za-z]{3}", w[0]): o["built_where"] = w[0]; o["builder"] = " ".join(w[1:])
        if txt: o["owners"] = after[0][0] if after[0] else ""
        if len(txt) > 1: o["port"] = after[1][0] if after[1] else ""
    else:
        if before and re.search(r"[A-Za-z]{3}", before[-1]): o["built_where"] = before[-1]
        rest = [t for t in txt if t and not re.fullmatch(r"[A-Z]? ?\d{1,2}[.,]\d{2}", t)]
        if rest: o["port"] = rest[-1]
        if len(rest) >= 2: o["owners"] = rest[-2]
        if len(rest) >= 3: o["builder"] = rest[0]
    return o
COLS = ["volume", "year", "chunk", "table", "no", "official_no", "signal", "name", "master", "material_rig", "tons", "tons_other", "tons_gross", "tons_basis", "built_year", "builder", "built_where", "owners", "port", "flag", "cells", "name_cell", "name_mark", "master_cell"]

# Dropped ditto dash (2026-12-13). The register prints a dash for "same name as above"; in the 1890s sailing books
# Chandra often drops it (1893 most of all), so the row's name cell opens with the master ("Mikulich", "F. Torp 82-84",
# "C. Martens -86"), or is empty and the rig is read as the name ("WoodBk"). Such a row is carried when its name is out
# of alphabetical order with its neighbours (not on a longest in-order run of the 10 rows either side, or a first
# letter fewer than a quarter of those rows share) and looks like a
# master: initials, dates, "ex", a number, a note word, or a single word. Out-of-order names that look like ship names
# ("Annie Reed") are left as printed.
TRK = str.maketrans("öäåøüéèêàç", "oaaoueeeac")
def _k(s): return re.sub(r"[^a-z]", "", s.lower().replace("æ", "ae").translate(TRK))
MASTERISH = re.compile(r"^[A-Z][a-zé]{0,3}\.\s?[A-Z]|\b\d\d-\d\d\b|\s-\d\d\b|\(ex|\bF?&?YM\b|\bss\b|\d|^(?:Cont|Lost|Wrecked|Now|\(?CONDEMNED|\(?BROKEN)|^[A-ZÄÖÜÅØÉ][\w'éèøåäöü-]+$")
def _on_run(keys, W=10):
    ok = []
    for i in range(len(keys)):
        lo = max(0, i - W); ks = keys[lo:i + W + 1]; m = len(ks); f = [1] * m; b = [1] * m
        for a in range(m):
            for c in range(a):
                if ks[c] <= ks[a] and f[c] + 1 > f[a]: f[a] = f[c] + 1
        for a in range(m - 1, -1, -1):
            for c in range(a + 1, m):
                if ks[a] <= ks[c] and b[c] + 1 > b[a]: b[a] = b[c] + 1
        ok.append(f[i - lo] + b[i - lo] - 1 == max(f))
    return ok
def dashless(names, cells=None, initials_only=False):
    """For each name: "rig" (empty name cell), "master" (dash dropped) or "". `cells`: (name_cell, name_mark) of each row.
    A first line in bold, or one with the master on the line under it ("Elis | A. Mattsson"), is a name wherever it
    stands in the alphabet (2026-12-21): single-word names on out-of-order pages were being taken for masters."""
    out = []
    for n, x in enumerate(names):
        cell, mk = cells[n] if cells else ("", "")
        under = cell.split(" | ")[1:2]
        named = not RIG_A.fullmatch(x.strip()) and not INITM.fullmatch(x.strip()) and (mk == "b" or (mk != "i" and under and MASTER_LINE.match(under[0]) and not RIG_A.match(under[0])))
        out.append("" if named or re.fullmatch(r"[—–\-. ]+", x) or not re.search(r"[A-Za-z]{2}", x) else ("rig" if RIG_A.fullmatch(x.strip()) else None))
    idx = [i for i, c in enumerate(out) if c is None]
    keys = [_k(names[i]) for i in idx]
    # a name whose first letter is not one that at least a quarter of its 20 neighbours share is out of place too
    # (several masters in a row can themselves be in alphabetical order)
    for j, (i, ok) in enumerate(zip(idx, _on_run(keys))):
        near = collections.Counter(k[:1] for k in keys[max(0, j - 10):j + 11])
        if ok and near[keys[j][:1]] * 4 >= sum(near.values()): out[i] = ""
        else: out[i] = "master" if (INITM.fullmatch(names[i].strip()) if initials_only else MASTERISH.search(names[i].strip())) else ""
    return out

if __name__ == "__main__":
    FROM_SHIPS = "--from-ships" in sys.argv
    only = [a for a in sys.argv[1:] if not a.startswith("--")]
    for vol, year, book, fam in VOLS:
        key = f"{year}{book}"
        if only and key not in only: continue
        out = []; st = collections.Counter()
        if FROM_SHIPS:      # rebuild the entries from a saved ships_late_<key>.tsv, without the OCR
            out = list(csv.DictReader(open(f"ships_late_{key}.tsv", encoding="utf-8"), delimiter="\t"))
        for f in ([] if FROM_SHIPS else sorted(glob.glob(f"{vol}/p*/*/*.md"))):
            chunk = f.split("/")[1]
            for nt, (pos, head, rows) in enumerate(tables(open(f, encoding="utf-8").read())):
                if invented(head, rows): st["invented_tables_left_out"] += 1; st["invented_rows_left_out"] += len(rows); continue
                for r in rows:
                    o = parse_row(r, fam)
                    if o is None or not o["name"]: continue
                    tonnage(o, fam)
                    o.update(volume=vol, year=year, chunk=chunk, table=nt, cells=len(r)); out.append(o)
                    for k in COLS[4:20]:
                        if o[k]: st[k] += 1
        if not FROM_SHIPS:
            with open(f"ships_late_{key}.tsv", "w", encoding="utf-8", newline="") as fh:
                w = csv.DictWriter(fh, COLS, delimiter="\t"); w.writeheader(); w.writerows(out)
        # entries for the linker: a dash for a name means the name above
        E = []; prev = ""
        dl = dashless([o["name"] for o in out], [(o.get("name_cell", ""), o.get("name_mark", "")) for o in out], fam == "s") if fam in ("a", "s") else [""] * len(out)
        # Chandra's loops and stuck names (not_names.py, 2026-12-19); entry ids keep counting the rows left out
        marks = run_marks(out, lambda o: o["name"].strip(), lambda o: o["master"], lambda o: o["no"], lambda o: (o["chunk"], str(o["table"])))
        for n, o in enumerate(out):
            if marks[n] in ("list", "loop"): st[marks[n] + "_row_left_out"] += 1; continue
            nm = o["name"]; basis = "printed"
            nm = re.sub(r"^\d{1,4}\.\s+(?=[A-ZÆØÅÄÖÜ])", "", nm)                                # "13. Karames": the entry number read into the name
            # a note, a class column or a bare rig read where the name should be: the name is not known
            code = (fam == "c" and re.fullmatch(r"\*?[A-Z]{2}", nm.strip())) or re.fullmatch(r"\*?BT ?[.,]? ?\d[\d.,]*", nm.strip())      # a class code; a Board of Trade date ("BT.58")
            rigonly = RIG_A.fullmatch(nm.strip()) or BARE_RIG.fullmatch(nm.strip())
            mk = o.get("name_mark", "")
            if mk in ("master", "blank", "leaders") and prev and marks[n] != "stuck":     # the dash was not read (2026-12-21)
                nm, basis = prev, "carried_no_dash"
            elif marks[n] == "stuck" or note_only(nm) or mk == "notes" or code or (rigonly and fam == "c"):
                if rigonly and not o["material_rig"]: o["material_rig"] = nm.strip()
                # a row with a tonnage or a build year is a real entry whose name was not read: it keeps what was read in
                # the name's place, marked "note_as_name", so the linker can still join it by its facts (most are joined
                # so already) but the text is never carried down nor counted as the ship's name. A stuck name is a
                # wrong name and tonnage, and a row with no facts is no entry: both are left without a name.
                if marks[n] != "stuck" and (o["tons"] or o["built_year"]): st["note_as_name"] += 1; basis = "note_as_name"
                else: st["name_not_known"] += 1; nm, basis = "", "none"
            elif rigonly and fam in ("s", "b") and prev and basis == "printed":       # the steamer and 1888-89 books: as the sailing books below
                if not o["material_rig"]: o["material_rig"] = nm.strip()
                nm, basis = prev, "carried_no_dash"
            elif re.fullmatch(r"[—–\-. ]+", nm) or not re.search(r"[A-Za-z]{2}", nm): nm, basis = prev, ("carried" if prev else "none")
            elif dl[n] and prev:
                if dl[n] == "rig" and not o["material_rig"]: o["material_rig"] = nm
                if dl[n] == "master" and not o["master"]: o["master"] = re.sub(r"\s*(\d\d)?-\d\d(-\d\d)?\b.*$|\s*\(ex.*$|\s+\d\d\b.*$", "", nm).strip()
                nm, basis = prev, "carried_no_dash"
            else: prev = nm
            E.append({"entry_id": f"{key}_{n:05d}", "vol": key, "year": year, "book": "lloyds_register", "chunk": o["chunk"], "no_as_printed": o["no"], "ship_name": nm, "name_basis": basis,
                      "rig": o["material_rig"], "master": o["master"], "tons": o["tons"], "tons_basis": o["tons_basis"], "tons_gross": o["tons_gross"], "built_where": o["built_where"], "built_when": o["built_year"], "owners": o["owners"],
                      "port_belonging_to": o["port"], "survey_port": "", "destined_voyage": "", "official_no": o["official_no"], "signal": o["signal"], "flag": o["flag"]})
        with open(f"entries_{key}.tsv", "w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, list(E[0]), delimiter="\t"); w.writeheader(); w.writerows(E)
        print(key, f"{len(E):,} entries |", {k: st[k] for k in ("list_row_left_out", "loop_row_left_out", "name_not_known", "note_as_name") if st[k]}, "|") if FROM_SHIPS else print(key, f"{len(out):,} entries |", " ".join(f"{k} {100*st[k]//len(out)}%" for k in ("official_no", "signal", "master", "material_rig", "tons", "built_year", "built_where", "owners", "port", "flag")),
              "| invented tables left out", st["invented_tables_left_out"], "rows", st["invented_rows_left_out"])
