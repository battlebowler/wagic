# Edge of Eternities — card status

All 266 cards **load and are playable**. The ~180 cards not listed below do exactly what the card says.
The cards below are the ones where at least one line of text isn't fully reproduced yet, sorted by how much it matters.

---

## 1. Plays clearly WEAKER than printed — the card's defining ability isn't in the engine yet

These are the ones to actually worry about. They play close to a plain creature/spell.

| Card | What works | What's missing |
|------|-----------|----------------|
| Pulsar Squadron Ace | a plain creature body | its card-dig ability — plays vanilla |
| Roving Actuator | a plain creature body | its "copy a spell and cast it" ability — plays vanilla |
| Ragost, Deft Gastronaut | a plain creature body | makes your artifacts into Food + the 3-damage ability |
| Mm'menon, the Right Hand | flying | casting artifacts from the top of your library |
| Tapestry Warden | vigilance | its "deal damage equal to toughness" rule |
| The Dominion Bracelet | gives +1/+1 | the "control an opponent's turn" ability |
| Atomic Microsizer | gives +1/+0 | the attack ability (make a creature unblockable + shrink it) |
| Cerebral Download | draws 3 cards | the "surveil" part |
| Terminal Velocity | puts the card onto the battlefield | the keywords it's supposed to gain (haste, etc.) |
| Auxiliary Boosters | makes the Robot token; you can equip manually for {3} | auto-attaching itself to that token |
| Close Encounter | deals damage using a creature's power | choosing the creature as a cost (+ the warp option) |
| Weftwalking | the enters-the-battlefield "wheel" (draw 7) | the free-spell static ability |
| Tezzeret, Cruel Captain | works as a planeswalker | one +1/+1 rider and the emblem |

---

## 2. Works fully — just costs full price (only a cost discount is missing)

These play correctly in every other way; they simply don't get cheaper.

- Uthros Psionicist (the "2nd spell each turn" discount affects *other* spells — not yet possible)
- Dark Endurance (discount depends on what you target — not yet possible)
- Starport Security (its tap ability still works, just no discount) — *activated-ability discount*
- Thaumaton Torpedo (its destroy ability still works, just no discount) — *activated-ability discount*
- Secluded Starforge (its other two abilities work; the "tap X artifacts" pump is missing)
- Systems Override (steals a permanent; the "+10 charge" part missing)

**FIXED this session (engine update):** Gigastorm Titan, Lashwhip Predator, Temporal Intervention now get their conditional discounts. Sunstar Expansionist now makes its Lander only when an opponent has more lands than you.

---

## 3. Works — but one smaller detail is off

The main effect is correct; a secondary clause is missing or simplified.

| Card | Note |
|------|------|
| Dockworker Drone | moves 1 counter on death (fine unless it somehow had more) |
| Emergency Eject | destroys the permanent; doesn't also give its controller a Lander |
| Hardlight Containment | exiles a creature; the "enchant your own artifact" nuance is off |
| Lightstall Inquisitor | vigilance; the ETB "each opponent exiles from hand" is missing |
| Scout for Survivors | reanimates up to 3 (each MV ≤3); doesn't put +1/+1 counters on them |
| Sunstar Chaplain | the end-step counter works; the 2nd activated ability is missing |
| Sunstar Expansionist | makes the Lander + landfall; always makes it (ignores "only if opponent has more lands") |
| Consult the Star Charts | draws 1 (should look at X = your lands) |
| Desculpting Blast | bounces the permanent; no token if it was attacking |
| Divert Disaster | counters unless they pay {2}; no Lander if they do pay |
| Mouth of the Storm | Ward + the -3/0; "until your next turn" is shortened to end of turn |
| Steelswarm Operator | flying + makes blue; the "spend this mana only on X" restriction is off |
| Tractor Beam | steals the creature; doesn't also keep it tapped down |
| Blade of the Swarm | makes the 2 counters; the alternate "bottom a warped card" mode is off |
| Chorale of the Void | reanimates + sacrifices-unless-a-permanent-died; warp half off, reanimated not tapped+attacking |
| Depressurize | -3/0; no "destroy it if its power is 0" |
| Elegy Acolyte | lifelink + combat draw + Void robot; the draw fires per creature (should be once) |
| Faller's Faithful | destroys a creature; no "draw if it wasn't damaged" |
| Gravpack Monoist | flies; the token doesn't enter tapped |
| Hylderblade | the +3/+1 equip; the Void "auto-attach" is off |
| Requiem Monolith | grants the damage→draw ability; the optional 1-damage ping is off |
| Sothera, the Supervoid | exiles an opponent creature when yours dies; end-step return off; "opponent chooses" is "you target" |
| Timeline Culler | haste; the warp-from-graveyard extras are off |
| Xu-Ifit, Osteoharmonist | reanimates; "becomes a Skeleton with no abilities" is off |
| Zero Point Ballad | destroys toughness ≤X + you lose X life; no "if X≥6, reanimate one" |
| Cut Propulsion | self-damage = its power; the flying "twice as much" is off |
| Devastating Onslaught | one copy + haste + sacrifice (should be X copies) |
| Full Bore | the buff; the warp rider is off |
| Kav Landseeker | menace + Lander; the token's next-turn self-sacrifice is off |
| Kavaron Harrier | makes the tapped-and-attacking Robot for free (should cost {2}) |
| Pain for All | the damage-reflection; the ETB power-blast is off |
| Terrapact Intimidator | makes 2 Landers (should be the opponent's choice: Landers or counters on it) |
| Territorial Bruntar | reach; the landfall impulse-draw is off |
| Bioengineered Future | makes the Lander; "your creatures enter with extra counters" is off |
| Edge Rover | dies → a Lander for you (should be for each player) |
| Famished Worldsire | Ward + fixed 6/6 body; the top-X land dig is off |
| Frenzied Baloth | trample/haste; the "can't be countered" + "damage can't be prevented" are off |
| Meltstrider's Resolve | the +0/+2 aura; the "enchanted fights" is off |
| Ouroboroid | +1/+1 on each creature (should be X = its own power, so usually more) |
| Pull Through the Weft | returns up to 2 cards + 2 lands; the lands don't enter tapped |
| Seedship Impact | destroys the artifact/enchantment; no Lander if its value was ≤2 |
| Skystinger | +5/0 when it blocks anything (should be only when blocking a flyer) |
| Terrasymbiosis | once/turn draw when you add counters (draws 1; should be "that many") |
| Alpharael, Dreaming Acolyte | draw 2, discard 2, + deathtouch; always discards 2 (ignores the "unless you pitch an artifact" escape) |
| Singularity Rupture | destroy all creatures + one player mills half (should be any number of players) |
| Tannuk, Memorial Ensign | landfall ping; the "2nd time this turn = draw" is off |
| Survey Mechan | the 3-damage/draw/gain ability works; "target player" is you, and no cost discount |
| Command Bridge | taps for any color; the ETB "tap a permanent or sacrifice" tax is off |
