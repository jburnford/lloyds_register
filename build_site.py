#!/usr/bin/env python3
"""The data of the ships site (site/): every ship found in two or more volumes, where it was built, and its entries.

  python3 build_site.py --gazetteer PATH/TO/port_gazetteer.tsv [--data data] [--out site/data]

The port gazetteer lives in the Global Ghost Acres repository (ports/port_gazetteer.tsv); give its path.

Where a ship was built: each entry's built_where, as printed, is looked up in data/places/lloyds_register_places.tsv.gz
(role built_where). Forms linked to a port or a Wikidata item vote; the place with the most entries wins, and a tie
is reported as split and not mapped. Coordinates come from the gazetteer, then from data/places/site_place_coords.tsv
(Wikidata snapshot coordinates for linked items, and a few gazetteer ports grounded by name). Places linked only to a
region or a country (curated_region, curated_country) are listed, not mapped: a point would claim more than the
register says. Nothing is corrected: names, masters and places are shown as read.

Every name an entry prints goes into ships.json (other_names), so a ship can be found by a former name or
a misreading. first_name is the name at construction when it differs from the name shown (name_at_construction): the
build-place lists use it. A place named in any entry outweighs a region or country named in others.

Writes: places.json (mapped places, regions, unlinked forms), ships.json (one row per ship), volumes.json,
e/NNN.json (each ship's entries, in 512 files by registry number), summary.json.
"""
import argparse, collections, csv, difflib, gzip, json, os, re, sys, unicodedata

FACTS = {"tons", "built_year", "built_where", "master", "owner", "home_port", "official_no"}
NAMED = {"same", "one_letter_apart", "renamed"}
REGION = {"curated_region", "curated_country"}
SHARDS = 512


def tier(name_match, evidence):  # as link_tiers.py
    f = evidence & FACTS; name = name_match in NAMED
    if name and "built_year" in f and f & {"tons", "built_where", "official_no"} and len(f) >= 3: return "strong"
    if (name and len(f) >= 2) or len(f) >= 4: return "good"
    return "weak"


def rows(path):
    op = gzip.open if path.endswith(".gz") else open
    with op(path, "rt", encoding="utf-8", newline="") as f:
        yield from csv.DictReader(f, delimiter="\t")


def nkey(s):
    s = unicodedata.normalize("NFD", s.lower()); s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", "", s)).strip()


def same_name(a, b):  # one name read two ways ("D. Lawrence", "William D. Lawrence"; "Comerciante", "Commerciant")
    if not a or not b: return False
    if (len(a) >= 4 and a in b) or (len(b) >= 4 and b in a): return True
    return difflib.SequenceMatcher(None, a, b).ratio() >= 0.75


def name_at_construction(es, former):
    """The ship's first name, from the register's own evidence; None when it cannot tell.

    If the first entry prints one former name ("ex X"), the ship was renamed before the register met it: X.
    Otherwise the name of the first entry, if two or more entries carry it or a later entry names it as former;
    its spelling is the one a later "ex" note prints, else the commonest. A first name read once and named nowhere
    else (a rig or a master read as the name) is not taken."""
    k0 = nkey(es[0]["ship_name"])
    ex0 = [x for x in former.get(es[0]["entry_id"], ()) if nkey(x) and not same_name(nkey(x), k0)]
    if len(ex0) == 1: return ex0[0]
    if not k0: return None
    fam = [e["ship_name"].strip() for e in es if same_name(nkey(e["ship_name"]), k0)]
    exs = {nkey(x) for e in es for x in former.get(e["entry_id"], ())}
    conf = [f for f in fam if nkey(f) in exs]
    if len(fam) < 2 and not conf: return None
    c = collections.Counter(conf or fam)
    return " ".join(max(c, key=lambda s: (c[s], len(s))).split())


def num(x):
    try: return int(x)
    except (TypeError, ValueError): return None


ap = argparse.ArgumentParser()
ap.add_argument("--data", default="data")
ap.add_argument("--gazetteer", required=True)
ap.add_argument("--out", default="site/data")
a = ap.parse_args()
D = lambda *p: os.path.join(a.data, *p)

# ---- places ----
gaz = {r["port_id"]: r for r in rows(a.gazetteer)}
extra = {r["key"]: r for r in rows(D("places", "site_place_coords.tsv"))}
for k in extra:
    if k.startswith("oep:") and k not in gaz: sys.exit(f"site_place_coords.tsv: {k} is not in the gazetteer")
form = {}  # built_where as printed -> (target key, kind)
target = {}  # key -> dict(name, qid, port, lat, lon, kind)
prows = [r for r in rows(D("places", "lloyds_register_places.tsv.gz")) if r["role"] == "built_where"]
# a region is one target whatever its printed form: "N. Scot" (no QID on the row) and "Nova Scotia" (Q98931415) alike
region_qid = {r["linked_name"]: r["wikidata_qid"] for r in prows
              if r["link_basis"] in REGION and r["linked_name"] and r["wikidata_qid"]}
for r in prows:
    pid, qid = r["gazetteer_port_id"], r["wikidata_qid"]
    if r["link_basis"] in REGION and r["linked_name"]:
        name = r["linked_name"]; qid = region_qid.get(name, "")
        key, kind, lat, lon, pid = qid or "region:" + name, "region", None, None, ""
    elif pid:
        g = gaz.get(pid, {})
        lat, lon = g.get("lat"), g.get("lon")
        qid = g.get("wikidata_qid") or qid
        name = g.get("port_name") or r["linked_name"]
        if not lat:
            x = extra.get(pid) or extra.get(qid)
            if x: lat, lon, qid = x["lat"], x["lon"], qid or x["wikidata_qid"]
        key, kind = pid, ("point" if lat else "nocoord")
    elif qid:
        lat, lon = r["lat"], r["lon"]
        if not lat and qid in extra: lat, lon = extra[qid]["lat"], extra[qid]["lon"]
        key, name = qid, r["linked_name"]
        kind = "region" if r["link_basis"] in REGION else ("point" if lat else "nocoord")
    else:
        continue
    form[r["place_as_printed"]] = key
    t = target.setdefault(key, {"name": name, "qid": qid or "", "port": pid or "", "lat": lat, "lon": lon, "kind": kind})
    if kind == "region": t["kind"] = "region"

# ---- volumes ----
vols = {r["vol"]: r for r in rows(D("volumes.tsv"))}

# ---- entries of ships in two or more volumes ----
regid = {r["entry_id"]: r["registry_id"] for r in rows(D("entry_ids.tsv.gz"))}
former = collections.defaultdict(list)
for r in rows(D("renamings.tsv.gz")):
    if r["kind"] == "former" and r["other_name"].strip(): former[r["entry_id"]].append(r["other_name"].strip())
ents = collections.defaultdict(list)
for r in rows(D("ship_entries_linked.tsv.gz")):
    if num(r["volumes_in_ship"]) and int(r["volumes_in_ship"]) >= 2:
        ents[r["ship_id"]].append(r)
ship_of = {e["entry_id"]: s for s, es in ents.items() for e in es}
best = {}
RANK = {"strong": 0, "good": 1, "weak": 2}
for r in rows(D("ship_links.tsv.gz")):
    ev = set(r["evidence"].split())
    if "same_volume_repeat" in ev: continue
    s = ship_of.get(r["entry_a"])
    if s is None or ship_of.get(r["entry_b"]) != s: continue
    t = tier(r["name_match"], ev)
    if s not in best or RANK[t] < RANK[best[s]]: best[s] = t
reg = {}
for r in rows(D("ship_registry.tsv.gz")):
    if not r["merged_into"] and not r["retired_in_run"]: reg[r["id"]] = r

# ---- one row per ship ----
VORD = {v: i for i, v in enumerate(sorted(vols, key=lambda v: (vols[v]["year"], v)))}
status = collections.Counter()
place_ships = collections.Counter()
place_forms = collections.defaultdict(collections.Counter)
place_decades = collections.defaultdict(collections.Counter)
unlinked = collections.defaultdict(lambda: [0, 0])  # form -> [ships, entries]
ships, shard = [], collections.defaultdict(dict)
for s, es in ents.items():
    es.sort(key=lambda e: (VORD.get(e["vol"], 999), e["entry_id"]))
    ids = collections.Counter(regid.get(e["entry_id"], "") for e in es)
    rid = ids.most_common(1)[0][0]
    if not rid: sys.exit(f"{s}: no registry id")
    g = reg.get(rid, {})
    votes, rvotes, printed, names = collections.Counter(), collections.Counter(), collections.Counter(), {}
    for e in es:
        nm = e["ship_name"].strip()
        if nm: names.setdefault(" ".join(nm.split()), None)
        bw = e["built_where"].strip()
        if not bw: continue
        printed[bw] += 1
        if bw in form: (rvotes if target[form[bw]]["kind"] == "region" else votes)[form[bw]] += 1
    # a place named in any entry outweighs a region: "Nova Scotia" in some books and "Maitland, N.S." in others
    # is one statement, not two. Regions vote only when no entry names a place.
    votes = votes or rvotes
    place = ""
    if votes:
        top = votes.most_common(2)
        if len(top) == 2 and top[0][1] == top[1][1]: st = "split"
        else:
            place = top[0][0]; st = {"point": "mapped", "region": "region", "nocoord": "nocoord"}[target[place]["kind"]]
    elif printed: st = "unlinked"
    else: st = "none"
    status[st] += 1
    pform = printed.most_common(1)[0][0] if printed else ""
    by = num(g.get("built_year")) or num(collections.Counter(e["built_year"] for e in es if e["built_year"]).most_common(1)[0][0] if any(e["built_year"] for e in es) else None)
    if place:
        place_ships[place] += 1
        for f in printed: place_forms[place][f] += 1
        if by: place_decades[place][by // 10 * 10] += 1
    if st == "unlinked":
        for f, n in printed.items(): unlinked[f][0] += 1; unlinked[f][1] += n
    years = [num(e["year"]) for e in es if num(e["year"])]
    nv = len({e["vol"] for e in es})
    name = g.get("name") or es[0]["ship_name_consensus"]
    tons = num(g.get("tons"))
    nk = name.casefold()
    first = name_at_construction(es, former)
    if first and same_name(nkey(first), nkey(name)): first = None  # empty when it is the name shown
    if first: names.setdefault(first, None)
    aka = "|".join(n for n in names if n.casefold() != nk)  # every other name as printed, for search
    ships.append([rid, name, by or 0, place, tons or 0, min(years), max(years), nv, best.get(s, "weak")[0], pform, st[0], aka,
                  first or ""])
    shard[int(rid[3:]) % SHARDS][rid] = {
        "name": name, "first_name": first or "", "built_year": by, "place": place, "place_printed": pform, "status": st,
        "tons": tons, "official_no": g.get("official_no", ""), "official_no_agree": g.get("official_no_agree", ""),
        "flag": g.get("flag", ""), "tier": best.get(s, "weak"), "first_owner": g.get("first_owner", ""),
        "first_home_port": g.get("first_home_port", ""),
        "entries": [[e["vol"], e["ship_name"], e["name_basis"], e["rig"], e["master"], e["tons"], e["built_where"],
                     e["built_when"], e["owners"], e["port_belonging_to"], e["destined_voyage"], e["entry_id"]] for e in es]}

# ---- write ----
os.makedirs(os.path.join(a.out, "e"), exist_ok=True)
def dump(obj, *p):
    with open(os.path.join(a.out, *p), "w", encoding="utf-8") as f: json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))
used = sorted(place_ships, key=lambda k: -place_ships[k])
P = []
for k in used:
    t = target[k]
    P.append({"k": k, "n": t["name"], "q": t["qid"], "p": t["port"], "kind": t["kind"],
              "lat": round(float(t["lat"]), 4) if t["lat"] else None, "lon": round(float(t["lon"]), 4) if t["lon"] else None,
              "s": place_ships[k], "f": place_forms[k].most_common(12),
              "d": sorted(place_decades[k].items())})
U = sorted(([f, n[0], n[1]] for f, n in unlinked.items()), key=lambda x: -x[1])
dump({"places": P, "unlinked": U}, "places.json")
ships.sort(key=lambda r: (r[1].lower(), r[2], r[0]))
dump({"cols": ["id", "name", "built", "place", "tons", "first", "last", "volumes", "tier", "printed", "status", "other_names", "first_name"], "rows": ships}, "ships.json")
dump({v: {"year": r["year"], "book": r["book"], "url": r["archive_url"], "entries": r["entries"]} for v, r in vols.items()}, "volumes.json")
for i, d in shard.items(): dump(d, "e", f"{i:03d}.json")
mapped_places = sum(1 for p in P if p["kind"] == "point")
summary = {"ships": len(ships), "status": dict(status), "places_mapped": mapped_places,
           "entries": sum(len(es) for es in ents.values()), "tiers": dict(collections.Counter(r[8] for r in ships))}
dump(summary, "summary.json")
print(json.dumps(summary, indent=1))
