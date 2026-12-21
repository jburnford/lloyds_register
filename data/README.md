# Data

Run 25 (2026-12-21): run 24 with the names of the 1886-1900 books read anew (`parse_late.py`). A name now ends
where the master's dates, a note, a bracket or the rig begins; a master standing alone is a ditto row and takes the
name above; a blank name cell no longer takes the builder or owner for the name. 3,320 rows of 1888 and 1889 that
were left out (the name cell opening with the rig) are kept, so the entry ids of those two volumes changed.
`renamings.tsv.gz` has 11,000 more former names, read from the whole name cell. 235,419 ships (242,634 in run 24),
112,408 of them in one volume (119,145); 90.2% of entries linked (89.6%); 3,973 registry ids minted, 9,160 merged
into another. By kind of link, the share of linked pairs whose official numbers differ is unchanged (9.9% for
same-name links in both runs). The Heritage Centre match is not rerun. See `LINK_REVIEW_2026-12-19_one_volume.md`.

Run 24 (2026-12-20): run 23 with one rule added to the order pass of the linker. Where two or more entries carry a
name in both of two neighbouring books, a same-name pair is no longer joined when all that agrees is a tonnage near
but not the same figure, or a build year, place built or port alone, or the name alone. The rig column, which the
linker does not use, agreed in 40% of such joins to 1875 against 96% of sound ones: most merged two ships of one
name. 1,308 order joins of run 23 are gone and 80 new ones made; 242,634 ships (241,409 in run 23), 123,489 of them
in two or more volumes; 1,234 registry ids minted for the ships split off. The 400 joins refused in the books from
1876 could not be checked by rig. Common names joined on an equal tonnage are still joined. See
`LINK_REVIEW_2026-12-19_one_volume.md`.

Run 23 (2026-12-20): the linking of run 22 unchanged; the registry step corrected. Each ship now has its own id
(until run 22, ships whose entries shared a registry key shared an id in `entry_ids.tsv.gz`, and about a thousand new
ids were minted on every rerun), and ids that no ship holds are marked `retired_in_run`. Only `ship_registry`,
`ship_registry_entries` and `entry_ids` changed.

Run 22 (2026-12-20): run 21 with 173 more pairs of ships joined on one Heritage Centre Vessel ID, tonnages agreeing
(split candidates of `match_lrf.py` on run 21; 660 joins placed in all, 553 before). Run 21 (2026-12-19): run 20 with tonnages no longer taken for official numbers in the 1872-1885 books
(`official_no()` in `ships_split.py`; 9,848 readings left out). Run 20 (2026-12-19): run 19 with rows that are not ship entries left out (lists of subscribers, rows the OCR
repeated), notes no longer taken for names, copies of an entry within one volume joined, and the build and owner
cells of 1834-1885 put back in their columns (`not_names.py`, `slipped.py`, `link_ships.py`; see
`LINK_REVIEW_2026-12-19_one_volume.md`). Run 19 (2026-12-19): run 18 with names compared without the rig and material marks the OCR ran into them
("Syrian Scw", "Aconcagua I Bk") and with ligatures written out (`shipname.py`). Run 18 (2026-12-18): run 17 plus
the order-based gap fill and joins from the Lloyd's Register Foundation Heritage Centre catalogue (see
`link_ships.py`). Tab-separated UTF-8; the large files are gzipped. Everything here is machine-read and
provisional: read the review notes in the repository root before relying on a figure.

## volumes.tsv

One row per volume.

| column | meaning |
|---|---|
| `vol` | the key used in every other file (`1830S`, `1834`, `1888UR`, `1892SV`, `1892St`…) |
| `year`, `publication`, `book` | `S`/`U` in 1830-33 are the Shipowners' and Underwriters' books; `SV` sailing vessels, `St` steamers (1892-1900); `UR` and the 1886, 1887, 1890 books are the *Universal Register* |
| `archive_id`, `archive_url` | the scan on the Internet Archive |
| `entries` | ship entries read |
| `entries_linked_pct` | share of those entries linked to an entry in another volume |

## entries/entries_&lt;vol&gt;.tsv.gz

One row per ship entry as printed. `entry_id` (`<vol>_<row>`) numbers the rows of one parse; it can change
when a volume is parsed again, so cite ships by registry id, not entry id.

| column | meaning |
|---|---|
| `chunk`, `no_as_printed` | the 100-page OCR chunk, and the entry number printed in the book (where there is one) |
| `ship_name`, `name_basis` | the name, and how it was got: `printed`, `carried` (a ditto mark: the name above), `carried_no_dash` (the ditto mark was lost in the OCR), `note_as_name` (the name was not read; a note, class mark or rig read in its place is kept so the entry can still be linked by its facts), `none` (no name), and others |
| `rig`, `master`, `tons` | `tons` is register (net) tonnage throughout; 1892-1900 also give `tons_gross` and `tons_basis` |
| `built_where`, `built_when` | as printed |
| `owners`, `port_belonging_to`, `survey_port`, `destined_voyage` | as printed, contracted as the books contract them |
| `official_no`, `signal`, `flag` | where the book prints them (from the 1870s) |

Columns vary a little by layout; a column a book does not print is empty or absent.

## ship_registry.tsv.gz

One row per registry id. A live id (both `merged_into` and `retired_in_run` empty) is held by exactly one ship of the
current linking. Ids of earlier runs stay in the table so that they still resolve: `merged_into` names the id that
replaced one; `retired_in_run` marks an id that no ship holds any longer and that nothing replaced (its ship was
redrawn by a later linking, or its rows turned out not to be entries). A retired id keeps the facts it last had.

| column | meaning |
|---|---|
| `id` | `LRS` + 7 digits; kept from run to run |
| `name`, `built_year`, `built_where_as_printed`, `tons`, `official_no`, `flag` | the ship's consensus facts across its entries |
| `official_no_agree` | entries carrying the consensus number / entries carrying any number |
| `first_volume`, `last_volume`, `volumes`, `entries` | how long the ship is followed |
| `facts_complete` | `yes` when name, build year, place built and tons are all known |
| `first_owner`, `first_home_port` | from the earliest entry that prints them |
| `minted_in_run`, `found_by` | when the id was made, and how this run found it again (`entries`, `facts`, `minted`) |
| `merged_into` | the id that replaced this one |
| `retired_in_run` | the run that first found the id held by no ship; 23 for every id left unheld by runs 1-22, which did not record it |

## entry_ids.tsv.gz

`entry_id`, `vol`, `registry_id`: the registry id of every entry. From run 23 the entries of one ship in
`ship_entries_linked.tsv.gz` all carry one id, and no id is shared by two ships.

## ship_registry_entries.tsv.gz

The registry's own key for each entry (`vol|chunk|number|name|tons|master`) and its id, with a few printed
fields and the `entry_id` of the current parse. `registry.py` uses it to find ids again after a reparse. One row
per entry: 879 keys are shared by entries of different ships (rows with little read), and those are told apart by
their order in the volume.

## ship_links.tsv.gz

Every link the linker made between two entries.

| column | meaning |
|---|---|
| `score`, `entry_a`, `entry_b` | |
| `evidence` | the facts that agree: `tons`, `built_year`, `built_where`, `owner`, `home_port`, `master`, `official_no`; or how the link was made: `renamed`, `gap_fill`, `order` (the order-based gap fill), `lrf_vessel_tons` (one Heritage Centre Vessel ID, tonnages agreeing), `same_volume_repeat` |
| `name_match` | `same`, `one_letter_apart`, `renamed`, `official_number` (joined on the number), `name_differs` |

## Others

- `ship_entries_linked.tsv.gz`: every entry with the linker's ship id for this run (`ship_id` is not stable; use
  `entry_ids.tsv.gz` for registry ids) and the ship's consensus name.
- `renamings.tsv.gz`: former and later names printed with an entry ("ex …", "late …", "Now named …").
- `official_nos_1870s.tsv.gz`: official numbers found in the notes of the 1872-1885 books, and where.
- `link_evaluation.txt`: the evaluation of this run (see `evaluate_links.py`).
