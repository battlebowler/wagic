# Native headless Wagic TestSuite (fast card-validation loop)

Runs the Wagic TestSuite as a native Windows exe — **no emulator/adb/APK**. Full card-DB load + a
test batch in **~7 seconds**. The exe reads `projects/mtg/bin/Res/sets/EOE/_cards.dat` **directly**,
so `gen.py` → build-once → iterate tests needs no asset copy.

## Build
```
build_pc.bat            # Release (default); pass "Debug" for a debug build
```
Builds `projects/mtg/bin/Wagic.exe` via MSVC (VS "18" toolset **v145**). A C++ change rebuilds
incrementally in seconds. Needs the fork-portability source fixes already in the tree
(`GameStateOptions.cpp` small→smallFont, `WParsedInt.cpp` C1061 branch-move). `compat_msvc.cpp`
(the `__iob_func` UCRT shim) is compiled + linked automatically by the script.

## Run tests
1. Put test `.txt` files in `projects/mtg/bin/Res/test/`.
2. Create `projects/mtg/bin/Res/test/_tests.txt` listing them (one per line; `#` comments ok) and an
   empty `projects/mtg/bin/Res/test/autorun.flag`.
3. `powershell -File run_pc.ps1 -TimeoutSec 90`
Results print to the console and land in `projects/mtg/bin/User/test/results.html`.

## Notes
- Edicts ("opponent sacrifices…") can't be verified here: the scripted harness can't drive the
  interactive "choose a creature to sacrifice" prompt (stock Fleshbag/Cruel Edict fail/hang too).
  Those cards are faithfully scripted, just not harness-verifiable. Keep edict/choice tests out of
  batches or they eat the timeout.
- See also the `memory/native-headless-testsuite.md` note for the full build-flag rationale.
