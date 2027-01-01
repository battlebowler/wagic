# Edge of Eternities (EOE) — set generator & faithfulness tooling

Everything needed to (re)build the EOE card database and validate the cards. Paths are relative,
so this works from any checkout.

## Files
- `gen.py` — the generator. Holds the per-card scripts (keyed by collector number) and emits the
  Wagic set database. Reads `all_raw.jsonl` (Scryfall raw data, beside it) and writes
  `../../bin/Res/sets/EOE/_cards.dat`. EOE ids are synthetic: `9050000 + collector#`.
- `all_raw.jsonl` — raw card data input for `gen.py` (one JSON object per line).
- `audit.py` — static faithfulness audit. Parses the generated `_cards.dat` and reports cards whose
  scripts look incomplete vs their text. Run with `-v` for per-card detail.
- `EOE-known-gaps.md` — detailed per-card gap analysis / status notes.
- `EOE-card-status.md` — high-level status summary.

## Regenerate the card database
```
python gen.py
```
Writes `projects/mtg/bin/Res/sets/EOE/_cards.dat`. That file is committed (like the 336 stock sets),
and is what gets packed into the GitHub core pack `Wagic-core-0255.zip`.

## Audit faithfulness
```
python audit.py        # summary
python audit.py -v      # per-card detail
```

## Run the card tests
The test cases live in `projects/mtg/bin/Res/test/eoe_*.txt` and are listed in that folder's
`_tests.txt`. To run them natively (no emulator) use the shared harness in `../pcbuild`:
```
..\pcbuild\build_pc.bat          # build projects/mtg/bin/Wagic.exe once (MSVC)
powershell -File ..\pcbuild\run_pc.ps1 -TimeoutSec 90
```
Note: edict / "choose a creature to sacrifice" cards can't be driven headlessly (stock
Fleshbag/Cruel Edict hang too); those tests are intentionally kept out of the `_tests.txt` run list.

## Adding a future set
1. Create a sibling folder `projects/mtg/tools/<set>/` with its own `gen.py` + raw data (copy this
   one as a starting point; point its output at `../../bin/Res/sets/<SET>/_cards.dat`).
2. `git add -f projects/mtg/bin/Res/sets/<SET>/_cards.dat` (the `bin/` tree is gitignored, so set
   data and tests must be force-added — that's how the stock sets/tests are tracked).
3. Put the set's test cases in `projects/mtg/bin/Res/test/` and list them in `_tests.txt`.
4. Reuse `../pcbuild` to build/run — it is set-agnostic.
5. Add the set to the in-app image downloader (`scryfallSetCode()` in `ImgDownloader.java`) and bake
   it into the core pack. See `memory`/`eoe-image-downloader` notes.
