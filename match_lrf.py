"""Match our ships to the Lloyd's Register Foundation Heritage Centre vessel catalogue (Vessel IDs).

The catalogue (heritage.lrfoundation.org.uk/collections/vessel/<ID>) lists ships whose survey papers the Heritage Centre
holds: name, builder, place built and build year, plus former names. It is downloaded under the Centre's educational
licence and kept outside this repository; only the Vessel IDs, as links, may enter our tables. See the README in the
download folder.

The catalogue gives no tonnage and no official number, so a match rests on three things:
  name   one of the ship's printed names (any entry, or a former name noted in the books or in the catalogue) equals one
         of the catalogue names after normalising ("same"); or reads alike at 0.85 with the same first two letters, names of 5 letters or more ("alike")
  year   the ship's build year (the most common in its entries) within 1 of the catalogue's; 2 only with the place agreeing
  place  the catalogue's place of build agrees with a place our entries print (Sndrld / Sunderland: one a contraction of
         the other); disagreeing places refuse the match; a place missing on either side is no evidence either way
         (2026-12-19) a place agrees also when one word of the catalogue's place does (Gemmell Hull / Hull), or when
         the two lie in one shipbuilding district of place_districts.tsv (Wallsend / Newcastle, Govan / Glasgow,
         St John New Brunswick / N Brns); a built_where holding a class mark or figure (A&CP) is no place
Names (2026-12-19) are compared through shipname.name_key (rig marks off, ligatures written out); in the 1890s steamer
books a name with the master's run into it (Hornsea A.G. Mason) also offers the name without him, as an alike name.
Tiers:  A  same name, year within 1, place agrees
        B  same name, year within 1, place missing on one side; or alike name, year within 1, place agrees
        C  same name, year 2 apart, place agrees; or same name, year within 1, places differing, but the only ship of
           that name and year on each side; or same name and place, our build year unread, and the ship first in the
           books within five years of the catalogue's build year
A pair is kept only at the best tier either side has. Then:
  one_to_one       the ship and the Vessel ID have only each other at that tier
  split_candidate  two or more of our ships, never in the same volume, have one Vessel ID: probably one ship we left in parts
  same_name_ships  two or more of our ships that share a volume have one Vessel ID: other ships, or one of ours is wrong
  catalogue_records_of_one_ship  one of our ships has two or more Vessel IDs whose records agree with each other (same
                   name, year within 1, places and builders not disagreeing): the catalogue holds several records of one ship
  catalogue_records_of_one_renamed_ship  (2026-12-20) as the last, but the records carry different names, each of
                   them a name of our ship (Sultana, later Saltram): the catalogue holds a record under each name
  merge_candidate  one of our ships, in two or more volumes, has two or more Vessel IDs that disagree with each other:
                   two ships we joined, or other ships of one name and year
  ambiguous        one of our ships, in one volume only, has two or more such Vessel IDs: nothing to choose between them
Writes <out>/lrf_matches.tsv (one row per pair kept) and <out>/lrf_match_summary.txt.

usage: python3 match_lrf.py --lrf /path/to/lrf_heritage/vessels --out /path/to/lrf_heritage/matches [--data data]
"""
import argparse, collections, csv, difflib, functools, glob, gzip, os, re, statistics, sys

ap = argparse.ArgumentParser()
ap.add_argument("--lrf", required=True); ap.add_argument("--out", required=True); ap.add_argument("--data", default="data")
A = ap.parse_args()
csv.field_size_limit(10**9)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shipname import name_key, plain

def nk(s): return name_key(re.sub(r"XX$", "", s or ""))            # XX: a catalogue artefact (VerulamXX)
def pk(s): return re.sub(r"[^a-z]", "", plain(s).lower())
def contr(a, b, r=0.85):
    """One place name a contraction of the other (Sndrld / Sunderland), or alike."""
    if not a or not b: return None
    if a == b: return True
    if a[0] != b[0]: return False
    s, l = sorted((a, b), key=len); it = iter(l)
    if len(s) >= 3 and all(ch in it for ch in s): return True
    return difflib.SequenceMatcher(None, a, b).ratio() >= r

# places (2026-12-19): the catalogue often names the yard's district (Wallsend, Govan, Thornaby) where the books print
# the port (Newcastle, Glasgow, Stockton), or a long form (St John, New Brunswick) of the books' short one (N Brns).
DIST = {r["place"]: r["district"] for r in csv.DictReader(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
        "place_districts.tsv"), encoding="utf-8"), delimiter="\t")}
def not_a_place(raw):
    """Our built_where holding something else: a class mark (A&CP), a figure, the register's name."""
    return bool(re.search(r"\d|A ?& ?C ?P|Lloyd", raw or ""))
def lrf_place_keys(raw):
    """The catalogue's place: the whole, each word, and each two words run together (Bill Quay, New Brunswick)."""
    w = [pk(t) for t in re.split(r"[\s,;/()]+", plain(raw or "")) if pk(t)]
    keys = {pk(raw)} | {t for t in w if len(t) >= 3} | {a + b for a, b in zip(w, w[1:])}
    return {k for k in keys if k}
@functools.lru_cache(maxsize=None)
def district_of(k):
    """District of a place key, read exactly or (for the books' contractions, Nwcstl) as a contraction of one key."""
    if k in DIST: return DIST[k]
    if len(k) < 4: return None
    ds = {d for p, d in DIST.items() if len(p) >= 4 and contr(k, p, 1.01)}
    return ds.pop() if len(ds) == 1 else None
def place_agrees(lkeys, ours):
    """True: a catalogue place word and one of ours read alike, or lie in one district. False: none do."""
    for o in ours:
        for k in lkeys:
            if contr(k, o, 0.8): return True
        do = district_of(o)
        if do and any(district_of(k) == do for k in lkeys): return True
    return False

# ---------------------------------------------------------------- the catalogue
lrf = {}                                                    # id -> dict(names, years, place, builder, title)
for f in sorted(glob.glob(os.path.join(A.lrf, "*.csv"))):
    y = int(os.path.basename(f)[:4])
    for r in csv.DictReader(open(f, encoding="utf-8-sig")):
        v = lrf.setdefault(r["ID"], {"names": set(), "years": set(), "place": "", "builder": "", "title": r["Title"]})
        v["years"].add(y)
        for n in [r.get("Ship name") or r["Title"]] + re.split(r"\s*[;|]\s*", r.get("Previous names") or ""):
            if nk(n): v["names"].add(nk(n))
        if r.get("Place of build"): v["place"] = r["Place of build"]
        if r.get("Ship builder"): v["builder"] = r["Ship builder"]
print(f"catalogue: {len(lrf):,} vessels")

# ---------------------------------------------------------------- our ships
reg = {}
for r in csv.DictReader(gzip.open(os.path.join(A.data, "ship_registry.tsv.gz"), "rt", encoding="utf-8"), delimiter="\t"):
    if not r["merged_into"] and not r.get("retired_in_run"): reg[r["id"]] = r
e2r = {}
for r in csv.DictReader(gzip.open(os.path.join(A.data, "entry_ids.tsv.gz"), "rt", encoding="utf-8"), delimiter="\t"):
    e2r[r["entry_id"]] = r["registry_id"]
names = collections.defaultdict(set); years = collections.defaultdict(collections.Counter)
places = collections.defaultdict(collections.Counter); vols = collections.defaultdict(set)
masterless = collections.defaultdict(set)     # 1890s steamer books: a name with the master's run into it (Hornsea A.G. Mason)
for r in csv.DictReader(gzip.open(os.path.join(A.data, "ship_entries_linked.tsv.gz"), "rt", encoding="utf-8"), delimiter="\t"):
    s = e2r.get(r["entry_id"])
    if not s or s not in reg: continue
    if nk(r["ship_name"]): names[s].add(nk(r["ship_name"]))
    if r["built_year"].isdigit(): years[s][int(r["built_year"])] += 1
    if len(pk(r["built_where"])) > 2 and not not_a_place(r["built_where"]): places[s][pk(r["built_where"])] += 1
    m = re.fullmatch(r"(.+?)\s+(?:[A-Z]\.\s?){1,3}[A-Z][a-z]+", r["ship_name"].strip())
    if m and r["vol"].endswith("St") and nk(m.group(1)) and len(nk(m.group(1))) >= 4: masterless[s].add(nk(m.group(1)))
    vols[s].add(r["vol"])
for r in csv.DictReader(gzip.open(os.path.join(A.data, "renamings.tsv.gz"), "rt", encoding="utf-8"), delimiter="\t"):
    s = e2r.get(r["entry_id"])
    if s in reg and nk(r["other_name"]): names[s].add(nk(r["other_name"]))
for s, r in reg.items():
    if nk(r["name"]): names[s].add(nk(r["name"]))
def year_of(s):
    c = years[s]
    if not c: return int(reg[s]["built_year"]) if reg[s]["built_year"].isdigit() else None
    top = max(c.values()); return int(statistics.median(sorted(y for y, k in c.items() if k == top)))
oy = {s: year_of(s) for s in reg}
print(f"our ships: {len(reg):,}")

# ---------------------------------------------------------------- candidates
by_name = collections.defaultdict(set)
for s, ns in names.items():
    for n in ns: by_name[n].add(s)
by_first = collections.defaultdict(list)                   # for the alike pass: names by first letter and length
for n in by_name: by_first[(n[:2], len(n))].append(n)

by_mless = collections.defaultdict(set)
for s, ns in masterless.items():
    for n in ns: by_mless[n].add(s)
first_year = {s: min(int(v[:4]) for v in vols[s]) if vols[s] else None for s in reg}
ours_ny = collections.Counter((n, oy[s]) for s, ns in names.items() if oy.get(s) for n in ns)
lrf_ny = collections.Counter((n, y) for v in lrf.values() for n in v["names"] for y in v["years"])
for v in lrf.values(): v["pkeys"] = lrf_place_keys(v["place"])
def unique(n, y_ours, ys_lrf):
    """Only one of our ships of this name built within a year of the catalogue's, and only one catalogue vessel of this
    name built within a year of ours."""
    return (sum(ours_ny[(n, y + d)] for y in ys_lrf for d in (-1, 0, 1)) == 1 and
            sum(lrf_ny[(n, y_ours + d)] for d in (-1, 0, 1)) == 1)

def judge(s, v):
    """(tier, evidence) for our ship s against catalogue vessel v, or None."""
    y = oy[s]
    ours = [p for p, k in places[s].most_common(3)]
    pa = place_agrees(v["pkeys"], ours) if v["pkeys"] and ours else None
    same = names[s] & v["names"]
    if y is None:                                  # our build year unread: the name and place, and the ship first in
        fy = first_year[s]                         # the books within five years of its building
        if same and pa and fy and any(0 <= fy - x <= 5 for x in v["years"]): return "C", "name place first_listed (our build year unread)"
        return None
    dy = min(abs(y - x) for x in v["years"])
    if dy > 2: return None
    if pa is False:
        if dy <= 1 and any(unique(n, y, v["years"]) for n in same): return "C", "name year, places differ (the only ship of that name and year either side)"
        return None
    if dy <= 1:
        if same and pa: return "A", "name year place"
        if same: return "B", "name year (no place to compare)"
        if pa and masterless[s] & v["names"]: return "B", "name (master run into it) year place"
        if pa: return "B", "name_alike year place"
        return None
    if same and pa: return "C", "name place year_2_apart"
    return None

pairs = {}
for vid, v in lrf.items():
    cand = set()
    for n in v["names"]:
        cand |= by_name.get(n, set()) | by_mless.get(n, set())
        for L in range(len(n) - 1, len(n) + 2):
            if len(n) < 5: continue
            for m in by_first.get((n[:2], L), ()):
                if m == n: continue
                sm = difflib.SequenceMatcher(None, n, m)
                if sm.real_quick_ratio() >= 0.85 and sm.quick_ratio() >= 0.85 and sm.ratio() >= 0.85: cand |= by_name[m]
    for s in cand:
        j = judge(s, v)
        if j: pairs[(s, vid)] = j
print(f"pairs before the best-tier rule: {len(pairs):,}")

best_s = {}; best_v = {}
for (s, vid), (t, ev) in pairs.items():
    best_s[s] = min(best_s.get(s, "Z"), t); best_v[vid] = min(best_v.get(vid, "Z"), t)
kept = {(s, vid): te for (s, vid), te in pairs.items() if te[0] == best_s[s] == best_v[vid]}
of_s = collections.defaultdict(set); of_v = collections.defaultdict(set)
for s, vid in kept: of_s[s].add(vid); of_v[vid].add(s)

def builder_words(b):
    """The names in a builder's style (T S Russell & Co, Scott Russell: russell)."""
    return {pk(w) for w in re.findall(r"[A-Za-z]+", b or "") if len(w) > 2 and w.lower() not in
            ("and", "son", "sons", "bros", "brothers", "ltd", "the", "company", "jnr", "snr", "shipbuilding", "iron", "works", "yard")}
def one_ship(vids, ours=None):
    """Do these catalogue records read as one ship (the catalogue often holds two or more records for a ship)?
    With ours (the names of our ship), two records may carry different names when our ship has both."""
    vs = [lrf[x] for x in vids]
    for a in vs:
        for b in vs:
            if a is b: continue
            if not (a["names"] & b["names"]) and not (ours and a["names"] & ours and b["names"] & ours): return False
            if min(abs(x - y) for x in a["years"] for y in b["years"]) > 1: return False
            if contr(pk(a["place"]), pk(b["place"])) is False: return False
            ta, tb = builder_words(a["builder"]), builder_words(b["builder"])
            if ta and tb and not any(contr(x, y) for x in ta for y in tb): return False
    return True
def status(s, vid):
    if len(of_s[s]) > 1:
        if one_ship(of_s[s]): return "catalogue_records_of_one_ship"
        if one_ship(of_s[s], names[s]): return "catalogue_records_of_one_renamed_ship"
        return "merge_candidate" if len(vols[s]) > 1 else "ambiguous"
    if len(of_v[vid]) > 1:
        group = of_v[vid]
        if any(vols[a] & vols[b] for a in group for b in group if a < b): return "same_name_ships"
        return "split_candidate"
    return "one_to_one"

os.makedirs(A.out, exist_ok=True)
summ = collections.Counter()
with open(os.path.join(A.out, "lrf_matches.tsv"), "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh, delimiter="\t", lineterminator="\n")
    w.writerow(["registry_id", "lrf_vessel_id", "lrf_url", "tier", "evidence", "status", "our_name", "our_built_year",
                "our_place", "our_volumes", "lrf_title", "lrf_build_year", "lrf_place", "lrf_builder"])
    for (s, vid), (t, ev) in sorted(kept.items()):
        st = status(s, vid); summ[(t, st)] += 1
        v = lrf[vid]; r = reg[s]
        w.writerow([s, vid, f"https://heritage.lrfoundation.org.uk/collections/vessel/{vid}", t, ev, st, r["name"], oy[s],
                    r["built_where_as_printed"], len(vols[s]) or r["volumes"], v["title"], "/".join(map(str, sorted(v["years"]))),
                    v["place"], v["builder"]])
with open(os.path.join(A.out, "lrf_match_summary.txt"), "w") as fh:
    dated = sum(1 for s in reg if oy[s])
    lines = [f"catalogue vessels {len(lrf):,}; our ships {len(reg):,} ({dated:,} with a build year)",
             f"pairs kept {len(kept):,}: our ships matched {len(of_s):,}; Vessel IDs matched {len(of_v):,}",
             "by tier and status:"] + [f"  {t} {st}: {k:,}" for (t, st), k in sorted(summ.items())]
    fh.write("\n".join(lines) + "\n"); print("\n".join(lines))
