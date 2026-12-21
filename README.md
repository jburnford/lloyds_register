# Lloyd's Register: ships followed across volumes, 1830-1900

Ship entries read from 81 yearly volumes of *Lloyd's Register of Shipping* and the *Universal Register*,
1830-1900, and linked so that one ship can be followed from book to book. Each ship gets a registry id
(`LRS…`) that is kept from one run to the next.

This repository holds the code, the review notes, and the tables the code produces (`data/`). It began as
`lloyds_ships/` in [spark-drive-archive](https://github.com/jburnford/spark-drive-archive) (Global Ghost
Acres), whose history it keeps; new work happens here. The ports named in the registers are linked to that
repository's port gazetteer; a copy of that work is kept here (see *Places named in the registers* below).

**Map and ship pages:** [jimclifford.ca/lloyds_register](https://jimclifford.ca/lloyds_register/), every ship in two or more
volumes and where it was built. Built by `build_site.py` (sources in `site/`, coordinates added for the site in
`data/places/site_place_coords.tsv`); the built pages are on the `gh-pages` branch.

**Status: provisional.**
- The text is one machine reading (Chandra 2 OCR) of the page images, not checked by hand.
- Ids stand until the links behind them have been checked against the page images.
- Figures for every run, what was checked and what was not, are in the review notes.

## In numbers (run 25, 2026-12-21)

| | |
|---|---|
| Volumes | 81 (77 Lloyd's Register, 4 Universal Register) |
| Ship entries | 1,173,331 with a name (1,185,414 rows) |
| Ships (this linking) | 235,419; 48% in one volume only |
| Entries linked to another volume | 90.2% |
| Registry ids | 235,419 live, one for each ship (123,011 in two or more volumes; 66,654 with an official number); 102,697 merged into another id and 61,486 retired, kept so that old ids still resolve |

Evidence on the 923,511 links between volumes:

| Tier | Links | What it needs |
|---|---|---|
| Strong | 81% | the same name, the same build year, and the same tonnage, place built or official number; at least three facts in all |
| Good | 17% | the name and two facts, or four facts without the name |
| Weak | 3% | less than that |

By ship, taking each ship's best link (`link_tiers.py`): of the 123,011 ships in two or more volumes, 87.2% have a
strong link, 10.5% a good one and 2.3% only weak ones. Ships in exactly two volumes (18,066): 53% strong, 35% good,
12% weak, most of the weak ones joined by their order on the page (1,603 of 2,130).

Checks that do not depend on these tiers (`data/link_evaluation.txt`): among linked entries that both carry an
official number, 11.9% disagree (an upper bound on wrong links among numbered ships; in the 1880s mostly
misread numbers); in 6.8% of ships with two or more build years read, at least one lies more than 2 years
from the ship's median (misreadings and wrong links together).

Known weak spots: Lloyd's 1888 and 1889 (about 52% found again in the next book), 1892→1893 Sailing (52%),
1895 Steamers, 1899-1900, and 1862-63 (pages missing from the scan).

## Sources

Every volume is a scan on the Internet Archive, most uploaded by the Lloyd's Register Foundation Heritage &
Education Centre (`HECROS…`), two from Google's scans (`lloydsregisters28unkngoog`, `…29unkngoog`).
`data/volumes.tsv` gives each volume's archive id and link. The books are public domain; the scans and the
OCR text are not in this repository.

Runs 18, 19 and 22 also use the vessel catalogue of the Lloyd's Register Foundation Heritage & Education Centre
(heritage.lrfoundation.org.uk, Vessel IDs), under its educational licence: where two of our ships match one
Vessel ID on name, build year and place and their tonnages agree, the linker joins them (`match_lrf.py`). The
catalogue itself is not in this repository. In run 25, 49,134 of the catalogue's 55,582 Vessel IDs match one or
more of our ships, counting only ids a ship holds (49,026 in run 24; 49,019 in run 23; 49,068 in run 21, which also counted ids no ship held); run 22 added the joins the run 21 match gave. Of the rest, about half are names we hold only for other ships of that name, and some are
names misread on one side or the other, records that are not ships (boilers, machinery, unnamed yard numbers) or
ships built in 1900; about 2,000 are not found in the OCR text within four years of their building.

## Data (`data/`)

See `data/README.md` for every file and column. In short:

- `volumes.tsv`: the 81 volumes, their archive ids, entries and share linked.
- `entries/entries_<vol>.tsv.gz`: one row per ship entry as printed (name, rig, master, tons, where and when
  built, owners, port belonging to, destined voyage, official number…).
- `ship_registry.tsv.gz`: one row per registry id, with the ship's consensus facts and the volumes it spans.
- `ship_registry_entries.tsv.gz`: which entry belongs to which registry id.
- `ship_links.tsv.gz`: every link the linker made, with its evidence.
- `ship_entries_linked.tsv.gz`, `renamings.tsv.gz`, `official_nos_1870s.tsv.gz`, `link_evaluation.txt`.

## Pipeline

Run in a working folder that holds the Chandra output, one folder per volume, in this order:

| step | script | writes |
|---|---|---|
| 1 | `parse_1830s.py` | `ships_<year>_<book>.tsv` (1830-1885; layouts old / new / dim) |
| 2 | `ships_split.py .` | `entries_<vol>.tsv` |
| 3 | `parse_late.py [keys]` | `ships_late_<key>.tsv`, `entries_<key>.tsv` (1886-1900: a sailing, s steamers, b the 1888-89 Lloyd's books, c the Universal Register) |
| 4 | `offno_1870s.py` | official numbers for 1872-1885 |
| 5 | `renamings.py` | `renamings.tsv`, the former and later names ("ex …", "late …", "Now named …"); rerun after any reparse, because entry ids shift |
| 6 | `link_ships.py --workers N` | `ship_entries_linked.tsv`, `ship_links.tsv` |
| 7 | `evaluate_links.py ship_entries_linked.tsv "label"` | `link_evaluation.txt` |
| 8 | `registry.py`, then `make_entry_ids.py` | `ship_registry.tsv`, `ship_registry_entries.tsv`; `entry_ids.tsv` |
| (9) | `match_lrf.py --lrf DIR --out DIR` | matches to the Heritage Centre vessel catalogue (downloaded separately, kept outside the repository); uses `place_districts.tsv` |

`link_ships.py` and `match_lrf.py` compare names through `shipname.py` (rig and material marks the OCR ran into a
name taken off, ligatures written out); `registry.py` keeps its own name key, so entry keys do not change.

**Step 6, memory.** With 1.18 million entries the linker needs more than 21 GB with 3 workers. On a machine
with ~90 GB free, 8 workers take about five minutes.

**Step 8, back up first.** The registry recognises an entry partly by its tonnage and printed name. Back up
`ship_registry_entries.tsv` before reparsing, so ids can be recovered if a parsed field changes.

**A new volume** must be added to `VOLS` in `parse_1830s.py` or `parse_late.py`, `ALL_VOLS` and `SERIES` in
`link_ships.py`, `VOLS` and the groups in `evaluate_links.py`, and (for 1872-1885) `offno_1870s.py`. Check
its table headings against its neighbours' before choosing a layout.

`not_names.py` (used by `ships_split.py` and `parse_late.py`) leaves out rows that are not ship entries (the
lists of subscribers in the 1874-1885 books, rows Chandra repeated down a page) and recognises a note read in
the place of a name ("YM.", "(Iron)", "LOST", "Well deck"), so that it is not carried down to the dashes below.
`slipped.py` (used by `ships_split.py`, 1834-1885) puts the build and owner cells back in their columns where a
repair note read in the "Built" columns, or engine and dimension cells, pushed them one or two columns along; a
note is never kept as a place, a year or an owner.
`parse_late.py --from-ships [keys]` rebuilds `entries_<key>.tsv` from a saved `ships_late_<key>.tsv` without the OCR.

`parse_chandra.py` reads Chandra's table output; `invented_tables.py` leaves out tables Chandra invented on
blank pages. `check_sample.py` and `locate_entry.py` find entries on the page images for checking.
`diagnose_links.py`, `official_no_test.py` and `link_quebec.py` are checks and side studies. Some scripts
still carry absolute paths from the machine they were written on.

Continuity checks (why a ship in one year's book is not found in the next): `consecutive_pairs.py` (ships
found again in the next volume, before and after a change), `alignment_check.py` (whether
one-name-one-master ships carry the same facts in consecutive books), `easy_pairs.py`, `why_not_next.py`,
`trace_missing.py` and `drift_survey.py`. `realign.py` re-pairs drifted table halves; it was tried and is
switched off (`REALIGN` in `parse_1830s.py`).

## Tonnage

`tons` is register (net) tonnage throughout:
- **1830-1890:** the books print it first.
- **1892-1900:** the books print gross, under deck, then net. `parse_late.py` keeps net as `tons` and gross as
  `tons_gross`, and the linker compares gross with gross only between two 1890s entries that both print it.

See `LINK_REVIEW_2026-12-10_renamings.md`.

## Review notes

- `LINK_REVIEW_2026-12-09.md`: the independent review of the linking, its evaluation, the volumes added since, and the 1862-63 diagnosis.
- `LINK_REVIEW_2026-12-10_renamings.md`: the renaming pass, the 1889 row loss, and the tonnage fix, each with before and after figures.
- `LINK_REVIEW_2026-12-11_continuity.md`: why consecutive volumes link less than they should (columns slipping in Chandra's tables, numberless 1890s rows, the 1834 book), the table realignment that was tried, and the slips rule in the linker, with before and after figures.
- `LINK_REVIEW_2026-12-13_dashless.md`: 1879 and 1893 Sailing added, and the dropped ditto dash in the 1890s sailing books (masters read as ship names), with before and after figures.
- `LINK_REVIEW_2026-12-15_1880s_universal.md`: 1878, 1880, 1882, 1884, 1887, 1888, the 1888 Universal Register, 1897 and 1899 Steamers added, and the Universal Register given its own series, with before and after figures.
- `LINK_REVIEW_2026-12-19_one_volume.md`: why half the ships are in one volume only (names that are not names, copies within a volume, cells out of their columns), the three fixes of run 20, and what the checks say about them.

## Licence

Code, data and documentation are dedicated to the public domain under [CC0 1.0](LICENSE).

## Places named in the registers

Every place a ship entry names (port belonging to, destined voyage, where built), 1830-1900, linked to the port
gazetteer of [spark-drive-archive](https://github.com/jburnford/spark-drive-archive/tree/main/ports). The
gazetteer and the hand decisions are kept there; this repository keeps a copy, so the Lloyd's work can be read
in one place.

- `places_all.py` builds the table. It is the same script as that repository's `scripts/lloyds_places_all.py`,
  and needs that repository for the gazetteer and the hand decisions:
  `GHOST_ACRES_REPO=/path/to/spark-drive-archive python3 places_all.py data OUT_DIR`
- `data/places/lloyds_register_places.tsv.gz`: one row per role and printed name used three times or more (or
  decided by hand), with its link to a gazetteer port or Wikidata entry and the rule or decision behind it.
- `data/places/curated_lloyds_places.tsv`: the hand decisions (port, place within a port, place by Wikidata
  entry, region, country, sea, trade, not a place, undecided), each with its reason.
- `data/places/curated_lloyds_1830s_withdrawn.tsv`: six forms the earlier 1830s table had linked wrongly.

Copied from spark-drive-archive main e7b30976 (2026-12-18). Edit the hand decisions there, not here, and copy
again. Like everything here, the table is provisional: the rule links come from one OCR reading and have not
been checked against the page images.
