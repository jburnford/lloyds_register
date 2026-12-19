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
Tiers:  A  same name, year within 1, place agrees
        B  same name, year within 1, place missing on one side; or alike name, year within 1, place agrees
        C  same name, year 2 apart, place agrees
A pair is kept only at the best tier either side has. Then:
  one_to_one       the ship and the Vessel ID have only each other at that tier
  split_candidate  two or more of our ships, never in the same volume, have one Vessel ID: probably one ship we left in parts
  same_name_ships  two or more of our ships that share a volume have one Vessel ID: other ships, or one of ours is wrong
  catalogue_records_of_one_ship  one of our ships has two or more Vessel IDs whose records agree with each other (same
                   name, year within 1, places and builders not disagreeing): the catalogue holds several records of one ship
  merge_candidate  one of our ships, in two or more volumes, has two or more Vessel IDs that disagree with each other:
                   two ships we joined, or other ships of one name and year
  ambiguous        one of our ships, in one volume only, has two or more such Vessel IDs: nothing to choose between them
Writes <out>/lrf_matches.tsv (one row per pair kept) and <out>/lrf_match_summary.txt.

usage: python3 match_lrf.py --lrf /path/to/lrf_heritage/vessels --out /path/to/lrf_heritage/matches [--data data]
"""
import argparse, collections, csv, difflib, glob, gzip, os, re, statistics

ap = argparse.ArgumentParser()
ap.add_argument("--lrf", required=True); ap.add_argument("--out", required=True); ap.add_argument("--data", default="data")
A = ap.parse_args()
csv.field_size_limit(10**9)

def nk(s):
    s = re.sub(r"XX$", "", s or "")                                   # a catalogue artefact (VerulamXX)
    s = re.sub(r"\b(the|of)\b", "", s.lower()).replace("&", "and")
    return re.sub(r"[^a-z]", "", s)
def pk(s): return re.sub(r"[^a-z]", "", (s or "").lower())
def contr(a, b):
    """One place name a contraction of the other (Sndrld / Sunderland), or alike."""
    if not a or not b: return None
    if a == b: return True
    if a[0] != b[0]: return False
    s, l = sorted((a, b), key=len); it = iter(l)
    if len(s) >= 3 and all(ch in it for ch in s): return True
    return difflib.SequenceMatcher(None, a, b).ratio() >= 0.85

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
    if not r["merged_into"]: reg[r["id"]] = r
e2r = {}
for r in csv.DictReader(gzip.open(os.path.join(A.data, "entry_ids.tsv.gz"), "rt", encoding="utf-8"), delimiter="\t"):
    e2r[r["entry_id"]] = r["registry_id"]
names = collections.defaultdict(set); years = collections.defaultdict(collections.Counter)
places = collections.defaultdict(collections.Counter); vols = collections.defaultdict(set)
for r in csv.DictReader(gzip.open(os.path.join(A.data, "ship_entries_linked.tsv.gz"), "rt", encoding="utf-8"), delimiter="\t"):
    s = e2r.get(r["entry_id"])
    if not s or s not in reg: continue
    if nk(r["ship_name"]): names[s].add(nk(r["ship_name"]))
    if r["built_year"].isdigit(): years[s][int(r["built_year"])] += 1
    if len(pk(r["built_where"])) > 2: places[s][pk(r["built_where"])] += 1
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

def judge(s, v):
    """(tier, evidence) for our ship s against catalogue vessel v, or None."""
    y = oy[s]
    if y is None: return None
    dy = min(abs(y - x) for x in v["years"])
    if dy > 2: return None
    lp = pk(v["place"]); ours = [p for p, k in places[s].most_common(3)]
    pa = None
    if lp and ours:
        pa = any(contr(lp, p) for p in ours)
        if not pa: return None
    same = bool(names[s] & v["names"])
    if dy <= 1:
        if same and pa: return "A", "name year place"
        if same: return "B", "name year (no place to compare)"
        if pa: return "B", "name_alike year place"
        return None
    if same and pa: return "C", "name place year_2_apart"
    return None

pairs = {}
for vid, v in lrf.items():
    cand = set()
    for n in v["names"]:
        cand |= by_name.get(n, set())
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
def one_ship(vids):
    """Do these catalogue records read as one ship (the catalogue often holds two or more records for a ship)?"""
    vs = [lrf[x] for x in vids]
    for a in vs:
        for b in vs:
            if a is b: continue
            if not (a["names"] & b["names"]): return False
            if min(abs(x - y) for x in a["years"] for y in b["years"]) > 1: return False
            if contr(pk(a["place"]), pk(b["place"])) is False: return False
            ta, tb = builder_words(a["builder"]), builder_words(b["builder"])
            if ta and tb and not any(contr(x, y) for x in ta for y in tb): return False
    return True
def status(s, vid):
    if len(of_s[s]) > 1:
        if one_ship(of_s[s]): return "catalogue_records_of_one_ship"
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
