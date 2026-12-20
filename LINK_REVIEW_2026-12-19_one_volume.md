# Why so many ships are in one volume only (2026-12-19)

Run 20. In run 19, 138,982 of 263,323 ships (53%) were in one volume only. The counts of ships in 2, 3 and 4
volumes are 19,729, 15,039 and 14,721, so a true one-volume count is nearer 20,000-25,000: most of the tail is
entries that failed to link. This review sorted the one-volume ships of run 19 by what stood in the way, and
fixed three of the causes. No page images were checked; samples of changed rows were read against the parsed
cells and, for a few, the raw OCR.

## What stood in the way (run 19, rules run over the tables, first that applies)

| Cause | Ships | Share |
|---|---|---|
| The name is not a ship's name (rig mark, repair note, firm, month, digits) | 22,906 | 16.5% |
| A same-name entry of the same tonnage in the same volume | 15,320 | 11.0% |
| Notes or figures in the place, master or owner column | 31,088 | 22.4% |
| No build year or tonnage read, columns otherwise clean | 26,496 | 19.1% |
| Clean, and a match is in a nearby volume | 6,595 | 4.7% |
| Clean, same name nearby, year or tons disagrees | 15,605 | 11.2% |
| Clean, same name nearby, year and tons both differ | 7,306 | 5.3% |
| Clean, name not seen within five years | 13,666 | 9.8% |

The second row overstates copies: more than half of those pairs have different masters and are different ships
of a common name, or slipped rows. True copies were about 3,000.

## What was changed

1. **Rows that are not entries, and notes read as names** (`not_names.py`, in `ships_split.py` and
   `parse_late.py`).
   - Lists of subscribers in the 1874-1885 books, read as ships (about 5,400 rows): left out.
   - Rows Chandra repeated down a page, some counting as they go (about 5,400 rows): the first is kept.
   - A name, master and tonnage repeated down the left of a table while the right is read row by row: kept
     without a name.
   - A note in the place of the name ("YM.", "(Iron)", "LOST", "Well deck", a month, a class code). It was
     also being carried down to the dashes below it; about 14,000 entries now carry the name above instead.
   - In the Universal Register a class code often stands where the name should be, on an entry with all its
     facts. Such an entry keeps the text as read with `name_basis` `note_as_name`: it can still be linked by its
     facts, and the text hardly counts toward the ship's name.
   - A fate posted on an entry, "(WRECKED 6,91)", is passed over by the name key (`shipname.py`).
2. **Copies of an entry in one volume** (`link_ships.py`). The rule joined copies only within one 100-page
   block and with a build year on both. It now also joins, on the same name key and tonnage: full copies
   anywhere in the volume (1,136: pages read twice where two blocks overlap, 1873 above all, and the steamers
   the 1839-1854 books print again at the back); a copy without a build year under the same printed number
   (1,113, mostly 1886); and the line of notes under an entry read as an entry of its own (829).
3. **Build and owner cells out of their columns, 1834-1885** (`slipped.py`, in `ships_split.py`). A repair
   note read in the "Built" columns was taken for the place, and a second note pushed owners and port one
   column along (about 41,000 rows with a note for the place, 10,700 of them with the owners moved). Rows of
   the 1870s-80s that lost their number column had engine or dimension cells taken for the place (4,900). A
   note is never kept as a place, year or owner.

Entries were rebuilt from the saved parse tables (`ships_<year>_<book>.tsv`, `ships_late_<key>.tsv`), not from
the OCR; `parse_late.py --from-ships` does this for 1886-1900. Entry ids did not shift.

## Figures

| | Run 19 | + names | + copies | Run 20 (+ columns) |
|---|---|---|---|---|
| Entries with a name | 1,182,195 | 1,170,291 | 1,170,291 | 1,170,291 |
| Ships | 263,323 | 250,991 | 248,127 | 242,259 |
| In one volume only | 138,982 (53%) | 126,772 | 124,281 | 118,757 (49%) |
| In two or more volumes | 124,341 | 124,219 | 123,846 | 123,502 |
| Entries linked to another volume | 88.0% | 89.0% | 89.1% | 89.6% |
| Held-out official numbers that differ | 13.23% | 13.24% | 13.26% | 13.35% |
| Ships with a build year more than 2 off | 6.22% | 6.22% | 6.24% | 6.64% |
| Entries off on both year and tons | 734 | 734 | 733 | 817 |
| Same-volume repeats left | 1,285 | 1,239 | 273 | 274 |

Registry after run 20: 391,231 ids, 298,638 live; 237,375 ships found again by their entries, 107 by their
facts, 4,777 minted, 11,895 ids merged into another. 57,423 live ids belong to no entry of this run (44,788 in
run 19): the registry never retires an id, and the rows left out here had ids.

## What the checks say, and do not

- Ships in two or more volumes fall a little at each step: lists of subscribers had linked to each other across
  years, and joining two copies joins the two chains they were in.
- The rise in differing official numbers comes from the 1870s-80s rows whose year was found further along. Seven
  sampled disagreements were all right links (Sharon, Devonia, Mecca, Peruvian, Surat, Saint Simon, John
  Elder): the row lost its number column, and `official_no()` took a tonnage from the notes as the number.
- The rise in year and tonnage conflicts is real and not traced to single links. Rows that had a note for the
  place show a build year more than 2 off their ship's median 7.4% of the time, against 1.1% for untouched
  rows; the note used to block a link, and an empty place does not. Some of the roughly 5,500 links added by
  step 3 are likely wrong.

## Run 21: tonnages read as official numbers

From 1874 the small type under a name gives the gross and net tons. Where a ship has no official number (foreign
ships) or the cell was lost, `official_no()` in `ships_split.py` took the tonnage as the number: "292 257",
"Iron 2499 2317", "502". It now leaves a figure out when a second figure follows that could be its net tons,
when it stands in such a pair further along the notes, or (from 1874, with no pair and no signal letters) when
it lies between 0.6 and 2 times the register tons.

- 9,848 of the 140,262 numbers of 1872-1885 are dropped; no other column changes. Of the 6,710 dropped numbers
  whose ship has two or more numbers left, 6,650 differ from the ship's usual number.
- Run 21 (spark `linkrun21`): 241,516 ships, 118,204 in one volume only
  (49%), 89.7% of entries linked. Held-out official numbers that differ fall from 13.35% to 11.71%. Entries off
  on both year and tons 817 -> 819; build years more than 2 off 6.64% -> 6.65%.
- Registry: 240,405 ships found by their entries, 19 by facts, 1,092 ids minted, 807 merged; 392,323 ids, 298,923
  live (123,640 in two or more volumes; 84,078 with an official number, 85,639 before).
- Not touched: numbers misread by a digit or cut short ("5875" for 85875) stay as read; `offno_1870s.py`, which
  already refused pairs for 1877-1885, is unchanged.

## Run 22: Heritage Centre match on run 21, and its split candidates

- `match_lrf.py` on run 21: 49,068 of the catalogue's 55,582 Vessel IDs match one or more of our ships (48,988 in
  run 19); one-to-one at tier A 33,074 (32,797); split candidates at tier A 2,610 (2,797); merge candidates at tier
  A 6,789 (6,679, not looked at).
- Split candidates, tiers A and B: 1,422 pairs of our ships under one Vessel ID. In 1,093 the tonnages differ by more
  than 3% (and more than 2 tons) and in 28 a tonnage is unread: left apart. 124 were in the run 18 file. 173 new
  pairs were added to it (the 3% rule is this run's; the rule behind the run 18 file was not recorded).
- Linker with the 1,282 pairs: 660 placed (553 before), 388 already joined, 201 refused on differing official
  numbers, 33 because two entries of one volume would share a ship. 241,409 ships, 118,152 in one volume only;
  held-out official numbers that differ 11.71%, entries off on both year and tons 819: both unchanged.
- Registry: 1,036 ids minted and 117 merged for a change of 107 ships; 299,842 live. Each rerun mints about a
  thousand ids whatever the size of the change (1,092 in run 21): traced in run 23, below.

## Run 23: registry ids

- Traced on run 22: 1,032 of its 1,036 new ids went to ships whose entries share a registry key (volume, block,
  printed number, name, tons, master) with an entry of another ship: 879 keys, 2,411 ships, mostly rows with tons or
  master blank (1899 Steamers 207 keys, 1873 130, 1890 85, 1886 57). The entries file kept one id for each key, so
  all those ships voted for one id, one kept it and the others were given new ids, on every rerun.
- Also found: 58,433 of the 299,842 ids counted as live were held by no ship of run 22. An id was only retired when
  merged into another; an id whose ship was redrawn stayed. The live figures of runs 1-22 therefore overcount.
- `registry.py` now writes one row for each entry (with its entry id) and tells entries under one key apart by
  their order in the volume; ids no ship holds get `retired_in_run`. `make_entry_ids.py` (new in the repository)
  reads the id of each entry from that file.
- Run 23 (linking unchanged): 1,036 ids minted once more, since the run 22 file could not say which ship had which
  id; 10 merged; 59,459 retired. 394,395 ids: 241,409 live (123,257 in two or more volumes; 68,596 with an official
  number), 93,527 merged, 59,459 retired. Every ship has one id and no id is on two ships (run 22: 240,367 ids for
  241,409 ships in `entry_ids.tsv`).
- Checked locally: a second run of the step on the same linking finds all 241,409 ships by their entries, mints,
  merges and retires nothing, and writes the same `entry_ids.tsv`.
- Not done: retired ids are not traced to the ships that now hold their entries. After a reparse that drops or adds
  one of several like rows, the ids of those rows can move among them.

## Heritage Centre match on run 23: merge candidates

- `match_lrf.py` on run 23: 49,019 Vessel IDs matched (ids no ship holds no longer count); one-to-one at tier A
  33,154; split candidates at tier A 2,393.
- Merge candidates at tier A were 6,793 rows, 2,816 of our ships. In 2,339 of them our entries show one tonnage and
  one official number: the catalogue holds several records (a record under each name of a renamed ship; records of
  one ship with the builder or place spelt differently; or other ships of one name, year and port, which the books
  before the 1880s cannot tell apart, having no builder). 477 show two tonnages or numbers.
- New status `catalogue_records_of_one_renamed_ship`: the records differ in name only, and our ship carries each
  name. 670 of our ships (1,346 rows at tier A, 121 at B); merge candidates at tier A fall to 5,457 rows, 2,194 ships.
- The 102 ships whose two tonnages or numbers alternate between volumes, read from the entries (not the pages): in
  79 the smaller side has the name and the owner or master of the larger, so one ship with a tonnage read
  differently in a few volumes. About 10 to 15 look like two ships (City of Manchester 496 and 1,310 tons; Jason,
  Archangelsk and Union). The links between the sides are ordinary scored links; no rule was changed.
- The pass that links differently named entries on one official number: 19,233 links, 1,155 of them with tonnages
  more than 25% apart, accepted on the place built. Owners agree on those about as often as on links with tonnage
  within 10%, so most are one ship (gross and net tonnage of steamers, misread figures). Perhaps 50 to 100 are
  wrong: a number slipped a row (Darja, Darpa, Dartford, Darra, 1892-1893) or misread into another ship's number
  (Godavari and Melville Island). Not changed.

## Not done

- Build ages printed as "7mo." are not read as a year.
- 1886-1900 columns: the same signs are as common among linked ships there, so nothing was changed.
- Masters run into the name in the 1899-1900 steamer books.
- `parse_dim` in `parse_1830s.py` still passes over 1877-1885 dash rows without a number; `slipped.py` repairs
  them afterwards.
- About 9,500 one-volume ships are rows where a note replaced the place and nothing else is wrong.
- Some tables that are not ships remain (an 1848 list of ports, an 1839 table of "Python | Port Royal").

## Evidence tiers on run 23 (2026-12-20)

`link_tiers.py` (new) recomputes the README's tier table from `ship_links.tsv` and `ship_entries_linked.tsv`. The
definition was fixed by reproducing the run 17 figures (79 / 19 / 2 on 883,400 links): the name counts when
`name_match` is `same`, `one_letter_apart` or `renamed`, and copies inside one volume are left out.

- Links between volumes, 914,711: strong 731,367 (80.0%), good 157,109 (17.2%), weak 26,235 (2.9%). The README's
  80 / 17 / 3 stands.
- Weak links by the rule that made them: order on the page 13,294; official number alone 5,380; scored 5,249;
  gap fill 1,652; Heritage Centre joins (`lrf_vessel_tons`) 660. A weak tier here means few printed facts agree, not
  that the link is doubtful: the number-alone and order links rest on evidence the tiers do not count.
- Ships by their best link. Two or more volumes, 123,257: strong 107,361 (87.1%), good 12,834 (10.4%), weak 3,062
  (2.5%). Exactly two volumes, 18,796: strong 10,036 (53.4%), good 6,416 (34.1%), weak 2,344 (12.5%). Three or more,
  104,461: strong 97,325 (93.2%), good 6,418 (6.1%), weak 718 (0.7%).
- The two-volume ships with only a weak link: order 1,813, scored 420, number alone 98, Heritage Centre joins 13.
  On 2026-12-11 the two-volume split was 57 / 39 / 4; the weak share has tripled because the order rule (runs
  since then) joins pairs that were two one-volume ships before. Not checked against pages here.

