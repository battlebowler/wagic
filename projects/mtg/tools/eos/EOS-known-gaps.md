# EOS — card fidelity status (honest gap record)

Edge of Eternities: Stellar Sights, a "masterpiece" bonus sheet. Scryfall `eos` = 180 prints →
**45 unique cards, all nonbasic-land reprints** (180 = 45 lands × premium-art variants; 0 new cards).

- **42 of 45** already exist as proven primitives (mtg.txt / borderline.txt) → emitted as `primitive=`
  refs (fully-working rules, fully faithful).
- **3** are not in the good DB and are scripted inline (`tools/eos/gen.py`). IDs = 9052000 + collector #.

Legend: **FAITHFUL** = every clause scripted; **GAP** = a clause approximated; **BLOCKED** = needs new engine code.

## The 3 scripted lands

- **#33 Plaza of Heroes** — GAP. Scripted: `{T}: Add {C}`; "{T}: any color, spend only to cast a
  legendary spell" via the Ally-Encampment restricted-casting-zone idiom (one color-gated ability each,
  `this(variable{type:legendary:myrestrictedcastingzone}>0) {T}:add{W/U/B/R/G}`); "{3},{T}, exile this:
  target legendary creature gains hexproof + indestructible ueot" (exile modeled at resolution).
  **Residual:** "{T}: add one mana of any color *among legendary permanents you control*" is approximated
  as any-color gated on controlling a legendary permanent — the exact color-set of your legends isn't
  expressible. The restricted-mana gate is load-verified; its behaviour is on-device-pending (harness
  can't drive mana payment).

- **#41 Sunken Citadel** — GAP. Scripted: enters tapped; "choose a color / {T}: add the chosen color"
  modeled as choose-at-tap (`{T}:activatechooseacolor add{chosencolor} activatechooseend`), with a
  one-mana and a two-mana ability. **Residuals:** the color is chosen each tap rather than fixed once as
  the land enters (no per-permanent persisted-color store), and the double-mana's "spend only to activate
  abilities of land sources" restriction is not expressible and is dropped.

- **#31 Nesting Grounds** — BLOCKED. `{T}: Add {C}` is scripted. The "{1},{T}: move a counter from
  target permanent onto a *second* target permanent" is the **identical two-target move-counter mechanic
  as EOC #67 Resourceful Defense** — the engine has no two-target selector and wipes counters on leave.
  Agreed blocked (same class as EOE's Mindslaver); only the mana ability is scripted.

## Honest count
45 cards: **42 fully faithful (reprints) + 3 not 100%** (Plaza of Heroes & Sunken Citadel: mana-restriction
approximations; Nesting Grounds: move-counter BLOCKED like #67). The 3 scripted lands load clean (no parse
errors); the two restricted-mana lands need on-device behaviour confirmation.
