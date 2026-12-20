#!/usr/bin/env python3
"""Evidence tiers of the links between volumes, and of each ship by its best link (the README's tier table).

  strong  the same name, the same build year, and the same tonnage, place built or official number; three facts or more
  good    the name and two facts, or four facts without the name
  weak    less than that

The name counts when name_match is same, one_letter_apart or renamed. The facts are those the linker lists as
agreeing in ship_links.tsv: tons, built_year, built_where, master, owner, home_port, official_no. Copies of one
entry inside a volume (same_volume_repeat) are not links between volumes and are left out.

  python3 link_tiers.py [--data data]
"""
import argparse, collections, csv, gzip, os

FACTS = {"tons", "built_year", "built_where", "master", "owner", "home_port", "official_no"}
NAMED = {"same", "one_letter_apart", "renamed"}
TIERS = ("strong", "good", "weak")

def tier(name_match, evidence):
    f = evidence & FACTS; name = name_match in NAMED
    if name and "built_year" in f and f & {"tons", "built_where", "official_no"} and len(f) >= 3: return "strong"
    if (name and len(f) >= 2) or len(f) >= 4: return "good"
    return "weak"

def line(label, c):
    n = sum(c.values())
    return f"{label}: {n:,}  " + "  ".join(f"{t} {c[t]:,} ({100 * c[t] / n:.1f}%)" for t in TIERS)

ap = argparse.ArgumentParser(); ap.add_argument("--data", default="data"); a = ap.parse_args()
ship, vols = {}, collections.defaultdict(set)
for r in csv.DictReader(gzip.open(os.path.join(a.data, "ship_entries_linked.tsv.gz"), "rt"), delimiter="\t"):
    ship[r["entry_id"]] = r["ship_id"]; vols[r["ship_id"]].add(r["vol"])
links, best, weak_rule, weak_two = collections.Counter(), {}, collections.Counter(), {}
for r in csv.DictReader(gzip.open(os.path.join(a.data, "ship_links.tsv.gz"), "rt"), delimiter="\t"):
    e = set(r["evidence"].split())
    if "same_volume_repeat" in e: continue
    t = tier(r["name_match"], e); links[t] += 1
    rule = " ".join(sorted(e - FACTS)) or ("official number alone" if r["name_match"] == "official_number" else "scored")
    if t == "weak": weak_rule[rule] += 1
    s = ship[r["entry_a"]]
    if TIERS.index(t) < TIERS.index(best.get(s, "weak")) or s not in best: best[s] = t; weak_two[s] = rule
print(line("links between volumes", links))
print("weak links by the rule that made them: " + ", ".join(f"{k} {v:,}" for k, v in weak_rule.most_common()))
for label, test in (("ships in two or more volumes", lambda n: n >= 2), ("ships in exactly two volumes", lambda n: n == 2),
                    ("ships in three or more volumes", lambda n: n >= 3)):
    print(line(label, collections.Counter(best[s] for s, v in vols.items() if test(len(v)))))
c = collections.Counter(weak_two[s] for s, v in vols.items() if len(v) == 2 and best[s] == "weak")
print("ships in exactly two volumes with a weak link, by rule: " + ", ".join(f"{k} {v:,}" for k, v in c.most_common()))
