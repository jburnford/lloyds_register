"""entry_ids.tsv: the registry id of every entry of the current linking, and vol_counts.json (entries and % linked by volume).
Run after registry.py, which writes the entry id beside each entry's key."""
import csv, collections, json
csv.field_size_limit(10**9)
ent = {r["entry_id"]: r["id"] for r in csv.DictReader(open("ship_registry_entries.tsv", encoding="utf-8"), delimiter="\t")}
n = miss = 0; per = collections.Counter(); linked = collections.Counter()
with open("entry_ids.tsv", "w", encoding="utf-8") as fh:
    fh.write("entry_id\tvol\tregistry_id\n")
    for r in csv.DictReader(open("ship_entries_linked.tsv", encoding="utf-8"), delimiter="\t"):
        i = ent.get(r["entry_id"], "")
        if not i: miss += 1
        fh.write("\t".join([r["entry_id"], r["vol"], i]) + "\n"); n += 1
        per[r["vol"]] += 1; linked[r["vol"]] += int(r["volumes_in_ship"]) > 1
print(n, "entries", miss, "without an id")
json.dump({v: [per[v], round(100 * linked[v] / per[v])] for v in per}, open("vol_counts.json", "w"))
