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


## Order joins among two-volume ships (2026-12-20)

The 1,813 two-volume ships whose only link is weak and made by the order rule, read from the entries (no pages).

- What agrees: same name and tons only 850; same name, nothing else (the name occurs once on each side of the
  window) 177; same name and master 138, home port 88, build year 70, number 21; names alike with one to three facts
  the rest. In 126 no field at all is read on both sides and in 636 only one: these are mostly entries whose columns the
  OCR lost or shifted, which is what the rule was made for.
- Where: 1834-1836 (296, the supplements with name, tons and port only), 1886-1890 (306) and the 1892-1900 books.
- Random sample of 60: 56 read as one ship (the same rare name and tonnage, or a row whose other columns slipped);
  4 doubtful, none provably wrong: Bellona 1850/1851 (302 and 293 tons, other rig and master), Success 1836/1837 (96
  tons, other master and port), Sarah 1837/1838 (152 tons, nothing else), Astræa 1859/1860 (85 and 111 tons).
  That is about 7%, roughly 50 to 250 of the 1,813.
- Before 1876, where columns can be compared (926 ships): master, owner and port read on both sides and not
  agreeing: none of them in 466, one in 302, two in 123, three in 35. Of the first 40 with two or three, 9 are doubtful
  (Ada, Albion, Brothers, Ceres, Ceylon, Commerce, Dove, Elizabeth, Asia): a common name, the tonnage alone agreeing,
  and another master and port. The rest carry a rare name or show a slipped row (Dromo, Correo de Teneriffe,
  Coriolanus, Celaeno).
- The doubtful joins share one pattern: a name that many ships carry, joined on tonnage alone while master and port
  are read on both sides and differ. Nothing changed in the linker.

## Order joins: a rule tested against the rig column (2026-12-20)

The rig column is not used by the linker, so it is an outside check: in same-name links scored on tons, build year
and place, the rigs agree in 96% where both are read; between two arbitrary entries to 1875 they agree in 20%. The
share of rigs agreeing in a group of order links therefore estimates how many are one ship. Only the books to 1875 can
be judged this way (5,937 same-name order links); in the later books too few of these rows have a rig read.

| Order links, same name, to 1875 | Links | Rig same | Est. wrong | Est. right |
|---|---|---|---|---|
| A. first idea: tons only, name 5+ in the volume, master and port both differ | 174 | 40% of 72 | 128 | 46 |
| B. tons within 10% but not equal, name 2+ in the volume | 743 | 40% of 132 | 549 | 194 |
| B'. tons within 10% but not equal, name once | 267 | 75% of 24 | 74 | 193 |
| C. name alone, or build year, place built or port alone; name 2+ | 174 | 43% of 74 | 122 | 52 |
| D. tons equal, name 5+ | 552 | 54% of 169 | 304 | 248 |
| E. tons equal, name 2-4 | 398 | 79% of 97 | 88 | 310 |
| F. tons equal, name once | 593 | 95% of 125 | 6 | 587 |
| G. master alone | 866 | 98% of 487 | 0 | 866 |
| H. two or more facts | 2,246 | 96% of 1,523 | 2 | 2,244 |

- The first idea (A) is the wrong cut. Whether master and port differ hardly matters (40% against 59% for the other
  common-name links on equal tons); what matters is how many ships carry the name and whether the tonnage is the
  same figure or only near. The books are alphabetical, so the window between two anchors holds every unplaced Mary or
  Jean, and one of them within 10% is easy to find.
- About 1,100 of the 5,937 links look wrong, far more than the reading of two-volume ships suggested: most of them
  join longer chains (two ships of one name merged), not two-volume ships.
- B and C together would refuse 917 links, about 660 wrong and 250 right. Adding D: 1,469 refused, about 950 wrong
  and 520 right. A master agreeing, or two facts, is sound.
- Samples read agree: near-tonnage joins of Jean (75/73, Banff and Greenock), Mars, Victory, Isabella (built 1846
  and 1848) are other ships; equal-tonnage joins are mixed (Grace 157, Iris 288, Celia 208 one ship; Nancy 48, Anne 91,
  Maria 50 doubtful).
- Limits: the estimate rests on the quarter of these links with both rigs read, and the 1834-1836 supplements print
  no rig. Nothing changed in the linker.

## Order joins: the rule tried in the linker (2026-12-20, test run, not a numbered run)

`link_ships.py`, order pass: for a name that two or more entries carry in both books, a same-name pair is refused when
all that agrees is a tonnage near but not the same figure, or a build year, place built or port alone, or nothing but
the name (`order_thin_common_name`; `--no-orderthin` turns it off). The pair still counts as a rival when the pass
asks whether each entry has only one partner. Test on spark, `order_test/`, same entries and joins as run 23.

| | Run 23 | Test |
|---|---|---|
| Entries placed by the order pass | 18,141 | 16,913 |
| Ships | 241,409 | 242,634 |
| Ships in two or more volumes | 123,257 | 123,489 |
| In one volume only | 118,152 | 119,145 |
| Entries linked to another volume | 89.7% | 89.6% |
| Ships with a build year more than 2 from the median | 7,121 (6.65%) | 7,082 (6.62%) |
| Ships with a tonnage more than 25% from the median | 13,759 (11.69%) | 13,736 (11.64%) |
| Same-name order links to 1875: rig the same | 89% of 2,678 | 93% of 2,486 |

- 1,308 order links of run 23 are gone (908 to 1875, 400 from 1876) and 80 are new: entries freed by a refused pair
  that then fit another. In 53 of the 1,308 the two entries are one ship anyway, by another route.
- The links refused to 1875 have the same rig in 40% of 207, the new ones in 93% of 15: the rule removes what the
  estimate said it would. The 400 refused from 1876 (name alone 168, port alone 91, tons 85, build year 49) cannot be
  checked by rig and were not read.
- The order links left stand at 93% against 96% for sound links: the common names joined on an equal tonnage
  (groups D and E above) are still in.
- The official-number section of the test's evaluation is not comparable with run 23's (39,109 links against 97,237):
  `evaluate_links.py` reads the entries files from its own folder, and the test folder had none.

## Run 24 (2026-12-20)

Run 23 with the rule above (spark `linkrun24`, `run24.sh`, `out24/`). The linking is the test's: 242,634 ships,
119,145 in one volume only, 89.6% of entries linked; order pass 16,913 entries (1,633 pairs refused as
`order_thin_common_name`). Evaluation against run 23: linked entries that both carry an official number and disagree
11.70% (11.71%); ships with a build year more than 2 from the median 7,082, 6.62% (7,121, 6.65%); a tonnage more than
25% from the median 13,736, 11.64% (13,759, 11.69%). Registry: 241,399 ships found by their entries, 1,234 ids
minted, 1 found by facts, 10 merged; 395,629 ids, 242,634 live, 93,537 merged, 59,458 retired. Tiers
(`link_tiers.py`): 913,486 links, strong 80.1%, good 17.2%, weak 2.7%; ships in two or more volumes 87.0 / 10.7 / 2.4;
exactly two volumes 53.2 / 34.9 / 11.9. The Heritage Centre match was not rerun on run 24.

## A sample of 100 one-volume entries (2026-12-21, run 24)

100 entries drawn at random (seed 24) from the 121,936 entries of run 24 whose ship is in one volume only. Each was
set beside Chandra's table row, our parsed row, and the same-name entries of the books within four years. For 23
the page scan was read as well (crop around the row); the other 77 were judged from Chandra's text against our
parse and the neighbouring books, with no page read. In every one of the 12 cases where a page was read to test a
suspected slip, the page confirmed it. Verdicts: `LINK_REVIEW_2026-12-21_one_volume_sample.tsv`.

| Cause | Entries |
|---|---|
| Chandra moved, repeated or merged cells between rows (build details of the row above, a sub-line's figures, a name two rows off its facts) | 42 |
| Our parser: name handling (15) or columns one out (7) | 22 |
| Not an entry of its own: a note line or fragment read as a row (8), or a second reading or listing of a ship already linked in that volume (7) | 15 |
| Read cleanly, no partner found by name or by facts (one built 1899, in the 1900 book) | 7 |
| The scan clips the first letters of the name column | 5 |
| Entry printed with name and tonnage only | 3 |
| Linker did not join two clean entries | 3 |
| Unclear (page not found, or the dash carried from different names in two books) | 3 |

So about seven in a hundred are plausibly ships that are in one book; the rest are entries of ships held elsewhere,
or not entries. The 42 are the OCR limit as it stands: the text is on the page and Chandra read the words, but put
them on the wrong row. The 22 are ours to fix, and the 15 should not count as ships at all.

Parser faults seen more than once, with a rough count over all entries (pattern counts, upper bounds):

- the name cell of the 1886-1900 books not split into name, master and rig ("Moss Rose (ABANDONED) Crosbie -87 W
  Bk", "Saint Ronans I Sc4mBk 2Dks", "Pickwick J.C. Balmanno"): about 10,500 entries with a rig left in the name
  (1,800 one-volume) and 2,600 with master dates or notes (1,300);
- late sailing-vessel books: where a ship has no official number the name is missed and the name above is carried
  (Elis read as Eagle Crag, Antjelina as Alice);
- a Board of Trade date ("BT.58") taken as the name: 1,207 entries (495); "Scw"/"Stm" as the name: 1,962 (296);
  "B. Hds": 198; "See Supplement": 101;
- 1834-1885: where Chandra drops the dash of a ditto row, the master is taken for the ship's name and carried down
  ("J. Palmer", "T. Spence", "C. Stephns"): up to 15,300 entries have an initial and surname as the name (5,200
  one-volume), some of them real ship names;
- late steamer books: Chandra merges or drops a cell and every column after it is one out (built year 1802, 1822:
  the gross tonnage): 5,000 entries of 1890-1900 have a built year outside 1750-1900 (1,100 one-volume);
- a name broken by a hyphen over two lines or rows not rejoined; a prefix carried from the wrong name; the note
  "sD" kept in the build place (240 entries).

Linker: 1832S and 1833S each hold "Mary, Sp, Peake, 84, Lyme, 1826, Curtis & C", identical, and both are
one-volume. Not looked into.

## Names in the 1886-1900 books (2026-12-21, run 25)

`parse_late.py` now ends a ship's name where the master's dates, a survey or deck note, a bracket or the rig begins,
and no longer takes a master for a name where the ditto dash was lost. Measured on the 22 late volumes as parsed for
run 24 and parsed again:

| | run 24 parse | new parse |
|---|---|---|
| printed names with the rig left in | 12,652 | 1,750 |
| printed names with the master's dates or a note left in | 2,814 | 73 |
| printed names with a bracket ("(ex ...)", "(WRECKED)") left in | 9,526 | 436 |
| names carried down where the dash was not read | 28,158 | 38,146 |
| entries whose name is the name most other volumes print for the same official number | 96,146 of 141,558 | 100,870 of 143,354 |

The last row is the check: of the entries with an official number that another late volume also prints, 4,724 more
now carry the name the other volumes give (sailing books 72.6% to 74.0%, steamer books 61.5% to 65.4%, Universal
Register 67.1% to 70.2%). The ceiling is well under 100%, because the official number itself is often a neighbouring
row's. About 37% of entries have a number to check by.

What changed:

- **One-line name cells** (all books). "Coriolanus J. Gitting 91-91 ssLon. No. 3-3,89 1BH Cem 2Dks" is Coriolanus,
  master J. Gitting. Dates follow a master, never a name, so "D. Garziano -95" with nothing before it is a ditto row
  whose dash was lost and takes the name above (`carried_no_dash`).
- **Universal Register** (1886, 1887, 1888UR, 1890). Dates in square brackets were never recognised
  ("Darling Downs Keen [82-81]"); former names and fates in brackets stayed in the name and in its key
  ("Karl Magnus (ex Wilhelmina Brodersen)"); all before such a bracket is now the name and what follows the master.
- **A blank or dotted name cell** (sailing and steamer books). The search for the name ran on to the right and took the
  builder or the owner ("W. Robertson", "H. Fellows &"). It now stops at the tonnage: the row is a ditto row.
- **One-word names out of alphabetical order** (sailing books) were taken for masters and given the name above
  (Elis became Eagle Crag, Antjelina became Alice). A first line with the master on the line under it, or in bold, is
  now a name wherever it stands.
- **Steamer books**: initials and a surname standing alone and out of alphabetical order ("T. Waterbury" among the
  A's) are a master under a lost dash. Tested by official number: 443 names gained for 151 real names lost; the wider
  rule the sailing books use (any single word) gained 811 for 290 lost and was not adopted.
- **1888 and 1889**: 3,320 rows whose name cell opens with the rig ("ScwStm Iron | Bg", the dash lost) were being left
  out altogether. They are entries with a number, a tonnage and a build year, and are now kept under the name above
  (66% agree by official number, against 72% for the printed names of those books). The rows of these two volumes are
  renumbered; `entry_id_remap_1888_1889_2026-12-21.tsv` (in the working folder, not the repository) maps run 24's ids
  to the new ones, for `lrf_joins.tsv` (29 rows) at the next run. No other volume gains or loses a row.
- A Board of Trade date ("BT.58") or the signal letters read as the name are no longer names.

Of the 12 late-book parser faults in the sample of 100 above, five are mended (Moss Rose, Elis, Antjelina, Raphael,
Hannah); "BT.58" is no longer a name; four are column faults, not name faults; "Pickwick J.C. Balmanno" (a master
with no dates on the name's line) and "Saint Ronans I Sc4mBk 2Dks" (see below) are not.

Not done, and seen while testing:

- **Entries split over two or three rows** in the steamer books (number and name on one row, official number and
  master on the next, signal letters and decks on a third). The second and third rows are still entries of their own,
  now under the right name but as copies.
- **Names carried under a dash are right only about half the time** in the sailing and steamer books (60% and 50% by
  official number, 72% in 1888-89): a wrong name above, or an official number repeated down the page, is carried too.
- In the Universal Register 486 rows that the old parser left out for want of a name (the whole line in italics:
  "Ikhsan Huda Mehemed WBg Turkish") stay out, so that the rows of those four volumes keep their numbers.
- In the Universal Register, with the italics lost, the last word before the rig is still taken for the master, so a
  two-word name printed without a master loses its second word ("Saint Ronans I Sc4mBk" becomes Saint, master Ronans).
- Registry keys hold the name, so ships whose every entry is renamed here will get new registry ids at the next run.

### Run 25

| | run 24 | run 25 |
|---|---|---|
| entries with a name | 1,170,291 | 1,173,331 |
| ships | 242,634 | 235,419 |
| ships in one volume | 119,145 (49%) | 112,408 (48%) |
| entries in one-volume ships | 121,936 | 115,227 |
| ships in two or more volumes | 123,489 | 123,011 |
| entries linked to another volume | 89.6% | 90.2% |
| links between volumes | 913,486 | 923,511 |
| linked pairs with official numbers that differ (held-out half) | 11.70% | 11.91% |
| ships with an entry off on build year and tonnage at once | 818 | 842 |

By volume the share of entries linked rose two to four points in the steamer books (1900 steamers 66% to 70%, 1899
74% to 77%, 1892 86% to 89%), two in the Universal Register and one or two in the sailing books. The ships in two or
more volumes fell by 478 because pieces of one ship were joined: 9,160 registry ids were merged into another.

Is the new linking sound? By kind of link, counting pairs where both entries carry an official number: same-name
links differ on the number in 9.9% of pairs in both runs (18,272 of 185,071; 18,916 of 190,670); names one letter
apart 14.3% and 14.2%; links without the name 24.3% and 23.1%. What moved is the mix: links on the
official number alone fell from 19,233 to 17,296 and links without the name from 90,116 to 87,191, while same-name
links rose by 15,153 (796,723 to 811,876). The overall figure rose from
11.70% to 11.91% because there are more links, not because any kind got worse. The 11,055 more former names in
`renamings.tsv` made almost no new links (4,425 renamed links before, 4,446 now), and the renamed links that can be
checked by number are few and no better (61 of 198 differ before, 82 of 214 now).

`registry.py` now also finds an entry by its entry id when its key has changed, if the row on file stands in the
same block of the same volume with the same printed number or tonnage (`entry_id_remap.tsv` for 1888 and 1889).
3,973 ids were minted and 2,049 retired.
