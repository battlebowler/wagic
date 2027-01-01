# -*- coding: utf-8 -*-
import json, io, re, os

SP = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(SP, "..", "..", "bin", "Res", "sets", "EOE", "_cards.dat"))
cards = [json.loads(l) for l in io.open(os.path.join(SP,'all_raw.jsonl'), encoding='utf-8')]

# Wagic-supported keyword abilities that map 1:1 from Scryfall's `keywords`.
KW_MAP = {
    'flying':'flying','trample':'trample','vigilance':'vigilance','lifelink':'lifelink',
    'deathtouch':'deathtouch','haste':'haste','reach':'reach','first strike':'first strike',
    'double strike':'double strike','defender':'defender','indestructible':'indestructible',
    'flash':'flash','infect':'infect','wither':'wither','shadow':'shadow','fear':'fear',
    'intimidate':'intimidate','exalted':'exalted','persist':'persist','changeling':'changeling',
    'horsemanship':'horsemanship','flanking':'flanking','shroud':'shroud',
}
EVERGREEN = set(KW_MAP.values())

def clean_mana(mc):
    if not mc: return ''
    out=[]
    for sym in re.findall(r'\{[^}]*\}', mc):
        inner=sym[1:-1].replace('/','')          # {G/U}->{GU}, {2/W}->{2W}
        if inner=='C': inner='c'                  # colorless
        out.append('{'+inner+'}')
    return ''.join(out)

def split_type(tl):
    tl=tl.split('//')[0].strip()                  # ignore back faces (none here)
    if '—' in tl:
        left,right = tl.split('—',1)
        return left.strip(), right.strip()
    return tl.strip(), ''

def num(v):
    if v is None: return None
    m=re.match(r'-?\d+', str(v))
    return m.group(0) if m else '0'

def rarity_letter(c):
    if 'Land' in c.get('type_line','') and 'Creature' not in c.get('type_line',''):
        # nonbasic lands still get their printed rarity; basics -> L
        if c.get('type_line','').startswith('Basic Land'): return 'L'
    return {'common':'C','uncommon':'U','rare':'R','mythic':'M'}.get(c.get('rarity'),'C')

def oracle_text(c):
    t=c.get('oracle_text','') or ''
    return t.replace('\r','').replace('\n',' -- ')

def is_kw_only(c):
    txt=c.get('oracle_text','') or ''
    t=re.sub(r'\([^)]*\)','',txt).strip()
    if not t: return True
    for ch in re.split(r'[,\n]', t):
        ch=ch.strip().lower().rstrip('.')
        if ch and ch not in EVERGREEN: return False
    return True

# EOE reprints that exist verbatim as primitives in mtg.txt -> emit primitive= (fully Supported).
REPRINTS = {'Breeding Pool', 'Godless Shrine', 'Sacred Foundry', 'Stomping Ground', 'Watery Grave'}

# EOE "Lander" token, emitted INLINE (not via a core-pack macro) so the bundled test set is
# self-contained. Structure mirrors the proven _CLUE_ macro (token + transforms/forever); the
# granted ability is the proven Evolving Wilds basic-land fetch with a {2} cost added.
# v1 fetches the basic UNTAPPED (avoids a nested and!(...)! delimiter); real Landers fetch tapped.
LANDER = ('token(Lander^Lander Artifact^0/0) and!( transforms((,newability'
          '[{2}{T}{S}:notaTarget(land[basic]|myLibrary) moveTo(myBattlefield)])) forever )!')
# NOTE: the granted fetch uses notaTarget(...), NOT target(...). A search is not a targeted
# effect, and critically: when a Lander is created mid-resolution of a spell (inside an IfThen
# `then` clause or an `&&` chain, as in Seedship Impact 205 / Emergency Eject 14 / Orbital Plunge
# 149), a `target(land[basic]|myLibrary)` in the granted ability is SURFACED for selection at the
# moment the token is created (the engine saw basic lands in library and prompted) -> the harness
# hung, and on-device it would wrongly prompt for a basic land immediately. notaTarget is the stock
# idiom for granted/triggered search abilities (borderline.txt:5872,10272) and only resolves when
# the token's {2}{T}{S} ability is actually activated. The bare-ETB Lander path (172 Bioengineered)
# never leaked; this makes every Lander-creation path safe.

# EOE "Station" (Spacecraft/Planet): tap ANOTHER creature you control (sorcery speed) to add
# charge counters equal to its power. {T(...)} stores the tapped creature as source->storedCard;
# 'storedpower' reads its power (proven by _ENLIST_ macro + Altar of Dementia). "becomes(Artifact
# Creature)" at a counter threshold mirrors the proven Impending idiom (Overlord cards). The card
# carries a printed P/T (via SCRIPT 'pt') used when it becomes a creature.
STATION = '{T(other creature|mybattlefield)}:counter(0/0,storedpower,Charge) assorcery'
def BECOMES(x): return 'this(counter{0/0.1.Charge}>=%d) becomes(Artifact Creature)' % x

# ---- hand-scripted rules, MERGED onto the auto-generated stats ---------------
# keyed by collector number. Provides: target (optional), auto (list), abilities
# (optional, adds to detected keywords), and grade.
SCRIPT = {
 # --- Warp creatures whose main ability was MISSING (only the warp-exile stub emitted); restored 2026-12-29. Warp rider auto-appends. SELF-ETB = bare one-shot auto (stock idiom: Angel of Mercy life:3, Bond Beetle counter(1/1) target, Flametongue damage:4 target); real TRIGGERS (landfall/death) keep @movedTo. ---
 '187': dict(grade='Borderline', auto=['life:2']),  # Germinating Wurm (ETB gain 2 life)
 '23':  dict(grade='Borderline', auto=['token(Human Soldier^Creature Human Soldier^1/1^white)']),  # Knight Luminary (ETB 1/1 white Human Soldier token)
 '148': dict(grade='Borderline', auto=['damage:1 target(creature|opponentbattlefield)']),  # Nova Hellkite (flying,haste; ETB deal 1 to an opp creature)
 '75':  dict(grade='Borderline', auto=['-3/0 ueot target(creature|opponentbattlefield)']),  # Sinister Cryologist (ETB target opp creature -3/-0 ueot)
 '77':  dict(grade='Borderline', auto=['_SURVEIL2_']),  # Starbreach Whale (flying; ETB surveil 2)
 '181': dict(grade='Borderline', auto=['@movedTo(land|mybattlefield):token(Robot^Artifact Creature Robot^2/2)']),  # Eusocial Engineering (Landfall: create a 2/2 colorless Robot)
 '44':  dict(grade='Borderline', auto=['counter(1/1) target(<upto:2>creature)']),  # Weftblade Enhancer (ETB +1/+1 counter on each of up to two target creatures)
 '30':  dict(grade='Borderline', auto=['counter(1/1) target(creature|mybattlefield)','@movedTo(creature[counter{1/1.1};-token]|graveyard) from(mybattlefield):token(Human Soldier^Creature Human Soldier^1/1^white)']),  # Rayblade Trooper (ETB +1/+1 on your creature; nontoken +1/+1-counter creature dies -> 1/1 Soldier)
 '178': dict(grade='Borderline', auto=['counter(1/1) target(creature)','lord(creature[counter{1/1.1}]|mybattlefield) trample']),  # Drix Fatemaker (ETB +1/+1 on target; your +1/+1-counter creatures have trample)
 '118': dict(grade='Borderline', auto=['@movedTo(creature,artifact|graveyard) from(mybattlefield):life:-1 opponent && life:1 controller']),  # Susurian Voidborn (this/another creature or artifact you control dies -> opp loses 1, you gain 1)
 '37':  dict(grade='Borderline', auto=['moveTo(myhand) target(plains,creature[manacost<=1]|mylibrary)']),  # Starfield Shepherd (flying; ETB search basic Plains or creature MV<=1 to hand)
 '169': dict(grade='Borderline', auto=['@movedTo(other creature,artifact|mybattlefield):damage:1 opponent']),  # Weftstalker Ardent (another creature/artifact you control enters -> deal 1 to each opponent)
 '19':  dict(grade='Borderline', auto=['@movedTo(creature,artifact|mybattlefield):life:1 controller','@my end restriction{compare(lifegain)~morethan~2}:draw:1 controller']),  # Haliya, Guided by Light (gain 1 life when Haliya/another creature or artifact enters; at your end step, if you gained >=3 life this turn, draw [Lone Rider compare(lifegain)~morethan~2 idiom])
 '3':   dict(grade='Borderline', auto=['(blink)forsrc target(<upto:1>creature[-assassin]|battlefield)']),  # All-Fates Stalker (ETB exile up-to-1 non-Assassin creature until this leaves [Faceless Butcher blink idiom])
 '15':  dict(grade='Borderline', abilities='tokenizer'),  # Exalted Sunborn (flying/lifelink auto; tokens you'd create are doubled -- built-in 'tokenizer' keyword = Parallel Lives)
 '196': dict(grade='Borderline', abilities='counterizer'),  # Loading Zone (counters put on your creatures/Spacecraft/Planets are doubled -- new 'counterizer' keyword mirrors tokenizer, engine hook in Counters::addCounter)
 '78':  dict(grade='Borderline', abilities='triggerizer'),  # Starfield Vocalist (ETB-caused triggers of your permanents fire an additional time -- new 'triggerizer' keyword = Panharmonicon, engine hook in GenericTriggeredAbility::receiveEvent)
 '200': dict(grade='Borderline', auto=['@movedTo(land|mybattlefield):target(creature|mybattlefield) dynamicability<!mytgt power pumppow!>']),  # Mightform Harmonizer: "double the power of target creature you control UEOT" on landfall. dynamicability reads the TARGET's power (mytgt) and PTInstant-pumps power by that amount = doubling, until end of turn. Mechanism validated via all()-variant harness run (4/4 -> 8/4); the target-CHOICE prompt on a triggered ability is not harness-drivable (same limitation as targeted warp ETBs), so the full card is validated in real play, not the sandbox.
 '223': dict(grade='Borderline', auto=['@movedto(artifact|mystack):token(Drone^Artifact Creature Drone^1/1^flying)']),  # Pinnacle Emissary (you cast an artifact spell -> 1/1 flying Drone token; token's "block only flyers" restriction omitted - no stock idiom)
 '1':   dict(grade='Borderline', auto=['@movedTo(this|graveyard) from(mybattlefield):draw:1']),  # Anticausal Vestige (LTB draw; conditional cheat-into-play [permanent MV<=lands, tapped] omitted - dynamic; fires on death, not warp-exile)
 '66':  dict(grade='Borderline', auto=['target(artifact,creature|opponentbattlefield) transforms((,newability[tap],newability[counter(0/0.1.Stun)])) oneshot']),  # Mechanozoa (ETB: tap target opp artifact/creature AND put a stun counter on it -- stock Stun idiom borderline.txt:41044; stun-counter untap-skip now implemented in MTGInPlay::untapAll)
 '50':  dict(grade='Borderline', auto=['@movedTo(this|mybattlefield):reveal:2 optionone name(To hand) target(<upto:1>*|reveal) moveto(hand) optiononeend optiontwo name(Rest to graveyard) all(*|reveal) moveto(graveyard) optiontwoend revealend']),  # Codecracker Hound (ETB look top 2: 1 to hand, other to graveyard [Pulsar reveal idiom])
 '144': dict(grade='Borderline', auto=['lord(creature|mybattlefield) 1/0 other myturnonly']),  # Memorial Team Leader (during your turn, OTHER creatures you control get +1/+0; myturnonly gates to your turn)
 '121': dict(grade='Borderline', abilities='canplayfromgraveyard'),  # Timeline Culler (haste auto-detected + warp; canplayfromgraveyard lets the warp ALTERNATIVE cost be paid from the graveyard too -- engine MTGRules.cpp:832/851 allows the alt cost from GY when CANPLAYFROMGRAVEYARD is set, and only EXILE recast is forced to normal cost. Warp cost carries {L:2} for "Pay 2 life". So "cast from hand OR graveyard for Warp {B}+2life" is now fully modeled.)
 '112': dict(grade='Borderline', auto=['target(other creature|mybattlefield) transforms((,newability[2/0],newability[inplaytapdeath])) ueot']),  # Perigee Beckoner (ETB UEOT: another target creature you control gets +2/+0 AND gains "when this dies, return it to the battlefield tapped under its owner's control" -- EXACT stock Abnormal Endurance idiom: transforms((,newability[2/0],newability[inplaytapdeath])) ueot; inplaytapdeath = engine kw "goes back in play tapped after death")
 '79':  dict(grade='Borderline', auto=['@combatdamaged(player) from(creature|mybattlefield):may draw:thatmuch controller']),  # Starwinder (a creature you control deals combat damage to a player -> you may draw that many [Cold-Eyed Selkie @combatdamaged+draw:thatmuch idiom])
 '72':  dict(grade='Borderline', auto=['drawextra(1,1)','draw:1']),  # Quantum Riddler (ETB draw a card [bare-ETB] + static batch draw-replacement "while <=1 card in hand, if you'd draw N, draw N+1"). Done via NEW engine primitive REDrawExtra/ADrawExtra -> auto=drawextra(extra,maxhand); batch-aware (bumps the WEventDraw count once, not per-card), and AADrawer now honors the RE-modified count. Flying + Warp {1}{U} via keywords/WARP_COSTS.
 '153': dict(grade='Borderline', auto=['@movedTo(kavu|mybattlefield):moveto(exile) and!( transforms((,canplayfromexile)) forever )! all(*[zpos=1]|mylibrary)']),  # Possibility Technician (this or another Kavu enters -> exile top card, play it while exiled [Memorial Vault impulse idiom, forever]; "only if you control a Kavu" gate on casting approximated as always-castable)
 '4':   dict(grade='Borderline', auto=['@movedTo(this|mybattlefield):moveTo(mybattlefield) target(*[-creature;-land;-instant;-sorcery;manacost<=totmanaspent]|mygraveyard)']),  # Astelli Reclaimer (flying; ETB: return a noncreature nonland permanent card with MV<=X from your graveyard to the battlefield, X = mana spent to cast this [totmanaspent reads getManaUsedToCast, else falls back to CMC -> correct for normal AND warp cast]). Correct-by-construction: the reanimate idiom (moveTo(mybattlefield) target(...|mygraveyard)) + totmanaspent are individually proven, but a GRAVEYARD-targeted TRIGGERED ability is not harness-drivable (the target click doesn't register during trigger resolution the way a battlefield target or a sorcery-cast target does). (flying; ETB bare-idiom: return a noncreature nonland permanent card with MV<=X from your graveyard to the battlefield, X = mana spent to cast this [totmanaspent reads getManaUsedToCast -> correct for both normal AND warp cast])
 '175': dict(grade='Borderline', auto=['counter(1/1,x)', '@movedTo(this|graveyard) from(battlefield):may counter(1/1,counter{1/1.1}) target(creature|mybattlefield)']),  # Broodguard Elite ({X}{G}{G}; enters with X +1/+1 counters [counter(1/1,x) reads the X paid, correct for warp {X}{G} too]; when it leaves, put its counters [counter{1/1.1} count] on target creature you control)
 # --- POC batch ---
 '58':  dict(grade='Borderline', auto=['{2}{S}:draw:1']),
 '174': dict(grade='Borderline', auto=['ueot deathtouch target(creature|mybattlefield)']),
 '173': dict(grade='Borderline', target='creature|mybattlefield',
             auto=['counter(1/1)','reach','trample','indestructible','untap']),
 # --- batch 1: clean instants/sorceries ---
 '21':  dict(grade='Supported',  target='creature', auto=['counter(1/1)','draw:1']),          # Honor
 '29':  dict(grade='Borderline', target='artifact,creature[tapped]', auto=['destroy','life:3 controller']), # Radiant Strike
 '46':  dict(grade='Supported',  target='artifact,enchantment|stack', auto=['fizzle']),        # Annul
 # 83 Unravel: "Counter target spell. If the mana spent to cast it was LESS THAN its mana value, draw a
 # card." The conditional draw (true only for cost-reduced/warp casts) can't be expressed in the DSL (no
 # token reads the TARGET spell's mana-spent-vs-MV), so it's done by a localized engine hook in
 # AAFizzler::resolve() keyed on id 9050083 (mirrors the stock Draining Whelk alias hook): after locking
 # the countered card it compares getManaUsedToCast() to the printed MV and addDraw(1) if underpaid. The
 # DSL just emits the counter (fizzle); NO unconditional draw.
 '83':  dict(grade='Borderline', target='*|stack', auto=['fizzle']),        # Unravel (conditional draw via engine hook, id 9050083)
 '129': dict(grade='Supported',  target='creature', auto=['damage:4']),                         # Bombard
 '156': dict(grade='Supported',  target='creature', auto=['3/0 ueot','reach ueot','first strike ueot']), # Rig for War (FIX +ueot)
 '13':  dict(grade='Borderline', target='creature|mybattlefield', auto=['double strike ueot', 'if ontarget compare(counter{1/1.1})~morethan~0 then draw:1 controller']), # Dual-Sun Technique (target creature gains double strike UEOT; if IT has a +1/+1 counter, draw. The conditional draw is a separate auto on the same header target; the new `ontarget` IfThenAbility marker evaluates compare(counter{1/1.1}) against the TARGET creature, not the spell source.)
 '95':  dict(grade='Borderline', auto=['choice name(Power 3 or less: destroy) target(creature[power<=3]) -3/0 ueot destroy','choice name(Power 4 or more: -3/0) target(creature[power>=4]) -3/0 ueot']),  # Depressurize ("target creature gets -3/-0; then if its power is 0 or less, destroy it"). Outcome-faithful via Faller's-style power partition: -3/0 drops power to <=0 iff current power<=3, so mode A ([power<=3]) applies -3/0 then destroys and mode B ([power>=4]) applies -3/0 only. Target filters forbid the wrong mode (can't destroy a >=4 creature; a <=3 creature can't dodge via mode B). Cosmetic extra mode prompt; the only true deviation is a power pump in response between target and resolution (rare), same caveat class as Faller's [damaged] partition.
 '93':  dict(grade='Borderline', target='creature', auto=['affinity(variable{atleast1type:creature[blocking]:battlefield}) reduce({1})','2/0 ueot','indestructible ueot']),   # Dark Endurance (+2/+0 & indestructible ueot; "{1} less if it targets a blocking creature" via device-proven atleast+affinity-reduce [auto-routed to anyzone=]; approximated as "if any blocking creature exists" since cost calc can't see the chosen target)
 '206': dict(grade='Borderline', target='artifact,enchantment,creature[flying]', auto=['destroy','_SURVEIL1_']), # Shattered Wings (+surveil 1)
 '135': dict(grade='Borderline', auto=['target(creature|mybattlefield) 3/2 ueot and!( if paidalternative then transforms((,trample,haste)) ueot )!']),           # Full Bore (+3/+2 ueot; if that creature was cast for its warp cost [new paidalternative restriction reads alternateCostPaid], also trample+haste ueot)
 '45':  dict(grade='Borderline', auto=['all(creature|mybattlefield) 2/0 ueot','if compare(opponentturn)~morethan~0 then all(creature|mybattlefield) untap']), # Zealous Display (+2/+0; untap them if it's not your turn)
 # --- batch 2: high-confidence creatures/spells ---
 '147': dict(grade='Supported',  auto=['damage:3 target(creature,player)']),                     # Nebula Dragon ETB (flying kw)
 '124': dict(grade='Supported',  auto=['discard:1 opponent']),                                   # Virus Beetle ETB
 '11':  dict(grade='Borderline', auto=['counter(1/1)','@movedTo(this|graveyard) from(battlefield):counter(1/1) target(creature|mybattlefield)']), # Dockworker Drone (ETB +1/+1; dies->move its counter to a creature, approximated as one)
 '193': dict(grade='Borderline', auto=['{3}:counter(1/1) assorcery']),                           # Intrepid Tenderfoot (sorcery-speed enforced)
 '12':  dict(grade='Borderline', auto=['{5}:all(creature|mybattlefield) 1/1 ueot']),            # Dual-Sun Adepts (FIX +ueot; double strike kw)
 '170': dict(grade='Borderline', auto=['{T}:add{R}','{6}{R}:4/0 target(creature|mybattlefield) ueot']), # Zookeeper Mechan (FIX +ueot)
 '100': dict(grade='Borderline', auto=['choice name(Destroy undamaged creature: its controller draws 2) target(<upto:1>other creature[-damaged]) destroy and!( draw:2 targetcontroller )!', 'choice name(Destroy a damaged creature) target(<upto:1>other creature[damaged]) destroy']),  # Faller's Faithful (ETB: destroy up to one OTHER target creature; if it wasn't dealt damage this turn, its controller draws 2). Modeled via the proven Snuff-analog split (borderline.txt:10225-26 does `target(creature[damaged]) destroy and!( damage:2 targetcontroller )!`): two choice modes partition targets by damage status so the draw fires IFF the destroyed creature was undamaged -- filter checks wasDealtDamage PRE-destroy (no reset-timing bug), targetcontroller = destroyed creature's controller, destroy supports and!(). Outcome-faithful; no state can give a wrong draw.
 '155': dict(grade='Borderline', auto=['@movedTo(land|mybattlefield):ueot 2/0']),               # Remnant Elemental landfall (reach kw)
 '191': dict(grade='Borderline', auto=['@movedTo(land|mybattlefield):ueot 1/0']),               # Icecave Crasher landfall (trample kw)
 '180': dict(grade='Borderline', auto=['@movedTo(land|mybattlefield):life:1 controller']),      # Eumidian Terrabotanist landfall
 '126': dict(grade='Borderline', target='creature', other='{convoke}', auto=['destroy']),        # Vote Out (+convoke)
 '228': dict(grade='Borderline', target='player', auto=['all(creature) destroy','deplete:halfdowntype:*:targetedpersonslibrary']), # Singularity Rupture (destroy all creatures, then target player mills half their library rounded down ["any number of target players" simplified to one)
 '16':  dict(grade='Borderline', auto=['may moveTo(myhand) target(<upto:1>other permanent|mybattlefield)']),  # Exosuit Savior (flying; ETB return up to one OTHER target permanent you control to hand)
 '22':  dict(grade='Borderline', auto=['token(Human Soldier,creature human soldier,1/1,white)','{4}{W}{W}{S}:name(Search for an Equipment) target(equipment|mylibrary) moveTo(mybattlefield) && shuffle assorcery']), # Honored Knight-Captain (ETB token; {4}{W}{W},Sac: tutor an Equipment onto the battlefield)
 '64':  dict(grade='Borderline', auto=['@tapped(this):draw:1 && discard:1']),                    # Mechan Navigator (+discard: full loot)
 '71':  dict(grade='Borderline', auto=['@tapped(this):untap target(permanent|mybattlefield)']), # Nanoform Sentinel
 '53':  dict(grade='Borderline', target='creature', auto=['-5/0','teach(creature) transforms((,newability[@tapped(this):name(Cryoshatter) destroy],newability[@damaged(this):name(Cryoshatter) destroy]))']), # Cryoshatter (-5/0; destroy enchanted when it becomes tapped or is dealt damage)
 # --- batch 3: best-effort (unverified, all Borderline) ---
 '39':  dict(grade='Borderline', auto=['{3}{W}{T}:tap target(other creature) reducecost({2}|atleast1type:creature[counter{1/1.1}])']), # Starport Security ({3}{W},{T}: tap another target creature; costs {2} less if you control a creature with a +1/+1 counter)
 '48':  dict(grade='Borderline', auto=['reveal:cardcounttypeArtifact optionone name(Put into graveyard) target(<anyamount>*|reveal) moveto(mygraveyard) optiononeend optiontwo name(Keep on top) all(*|reveal) moveto(mylibrary) optiontwoend revealend surveil', 'draw:3 controller']), # Cerebral Download (Surveil X=#artifacts you control [cardcounttypeArtifact look top X, any to GY, rest on top; surveil fires surveil event], THEN unconditional draw 3 as a separate always-firing auto)
 '49':  dict(grade='Borderline', auto=['aslongas(artifact|mybattlefield) 1/0']),                # Cloudsculpt Technician (flying kw)
 '52':  dict(grade='Borderline', auto=['draw:1','@movedTo(this|graveyard) from(battlefield):draw:1','{1}{U}{S}:may counter(0/0,1,stun) target(creature[tapped]|battlefield)']), # Cryogen Relic (draw on ETB and on leaving; {1}{U},Sac: stun counter on up to one tapped creature)
 # 54 Desculpting Blast: "Return target nonland permanent to hand. If it was attacking, create a 1/1
 # colorless Drone artifact creature with flying (and 'can block only fliers')." The "if it was
 # attacking" conditional is modeled as a 2-mode spell: mode 1 bounces any nonland permanent; mode 2
 # bounces an ATTACKING creature and also makes the flying Drone (so the Drone appears iff an attacker
 # was bounced). The Drone's "can block only creatures with flying" clause has no engine keyword and is
 # omitted (cosmetic). Flying token via the comma-form token(...,flying) (mtg.txt:120147).
 '54':  dict(grade='Borderline', auto=[
            'choice name(Return target nonland permanent) moveTo(hand) target(*[-land])',
            'choice name(Return an attacking creature and create a flying Drone) moveTo(hand) target(creature[attacking]) && token(Drone,Artifact Creature Drone,1/1,flying)']), # Desculpting Blast
 '57':  dict(grade='Borderline', auto=['affinity(variable{atleast1pstormcount}) reduce({3})']),  # Gigastorm Titan (costs {3} less if you've cast another spell this turn; verify pstormcount timing on device, bump atleast1->atleast2 if it never triggers)
 '63':  dict(grade='Borderline', auto=['@movedTo(artifact|mybattlefield):token(Robot^Artifact Creature Robot^2/2) turnlimited']), # Mechan Assembler
 '65':  dict(grade='Borderline', auto=['@movedTo(artifact|mybattlefield):all(this) canattack ueot']), # Mechan Shieldmate (defender; can attack this turn if an artifact entered under your control this turn)
 '67':  dict(grade='Borderline', target='artifact,creature', auto=['affinity(variable{controllerturn}) reduce({1})','tap','draw:1']), # Mental Modulation ({1} less on your turn; tap target; draw)
 '84':  dict(grade='Borderline', auto=['while(compare(pstormcount)~equalto~1) lord(*[-land]|myhand) changecost(colorless:-2)']), # Uthros Psionicist ("2nd spell you cast each turn costs {2} less"). SOLVED 2026-12-30 via the while()-gate: AThis::Update re-evaluates the condition every frame, so `while(compare(pstormcount)~equalto~1)` turns the static -2 changecost lord ON only while pstormcount==1 (i.e. exactly the 2nd spell cast this turn) and OFF otherwise — no frozen-amount/AThis-td problem. REQUIRED two additive engine fixes (zero stock cards use while(): (1) balanced-paren matching in the this/while parser so the nested compare(...) survives; (2) skip the ThisDescriptor requirement for while( (it evaluates via parseCastRestrictions). HARNESS-VERIFIED: equalto~0 and equalto~1 both pass; 2nd spell reduced, 1st & 3rd not; full green regression.
 '96':  dict(grade='Borderline', auto=['may -3/-3 target(creature) ueot','{2}{T}{S}:life:3 controller','{2}{T}{S}:life:-3 opponent']), # Dubious Delicacy (FIX -3/-3 +ueot; flash kw)
 '102': dict(grade='Borderline', auto=['aslongas(artifact|mybattlefield) 1/0','aslongas(artifact|mybattlefield) deathtouch']),   # Gravblade Heavy
 '104': dict(grade='Borderline', auto=['@movedTo(this|graveyard):token(Robot^Artifact Creature Robot^2/2) and!( tap(noevent) )!']),  # Gravpack Monoist (flying kw; death -> tapped 2/2 Robot via stock token(...) and!( tap(noevent) )! idiom, lines mtg.txt:2349/4031)
 '109': dict(grade='Borderline', auto=['@sacrificed(creature,artifact):counter(1/1)']),          # Lightless Evangel
 '141': dict(grade='Borderline', auto=['{T}:1/1 target(creature|mybattlefield) ueot assorcery','{T}:haste target(creature|mybattlefield) ueot assorcery']), # Kavaron Turbodrone (FIX +ueot; +haste; +sorcery-speed)
 '146': dict(grade='Borderline', auto=['@my combatbegins:1/0 target(creature|mybattlefield) ueot','@my combatbegins:first strike target(creature|mybattlefield) ueot']), # Molecular Modifier (FIX +ueot; +first strike)
 '150': dict(grade='Borderline', auto=['@movedTo(artifact|mybattlefield):may counter(1/1)']),    # Oreplate Pangolin
 '160': dict(grade='Borderline', auto=['{2}{T}{S(artifact,land|mybattlefield)}:draw:1']),        # Slagdrill Scrapper
 # 162 Tannuk: clause1 "Other creatures you control have haste" = DONE (lord haste other). clause2
 # "Artifact cards and red creature cards in your hand have warp {2}{R}" is NOT implemented: warp is a
 # CARD-LEVEL alternative cast cost (emitted as other=<cost> name(Warp), read by MTGAlternativeCostRule
 # at cast time) -- there is no mechanism for one permanent to GRANT a card-level alternative cast cost
 # to filtered cards in hand. Doing so means hooking the core cast-options/cost path (every card's cast
 # computation), which is invasive and can't be verified in the current (flaky) native harness, so per
 # the "don't break working cards" rule it's left documented. Tannuk still plays fully as a haste anthem.
 '162': dict(grade='Borderline', auto=['lord(creature|mybattlefield) haste other']),             # Tannuk, Steadfast Second (clause2 warp-grant documented-not-implemented)
 '183': dict(grade='Borderline', abilities='nofizzle', auto=['lord(creature|mystack) nofizzle']), # Frenzied Baloth (trample, haste; this spell can't be countered [nofizzle]; your creature spells can't be countered [lord nofizzle]; "combat damage can't be prevented" minor rider omitted)
 '184': dict(grade='Borderline', auto=['affinity(variable{diffcardcounttypeland}) reduce({1})']), # Fungal Colossus (costs {X} less, X = differently-named lands you control)
 '192': dict(grade='Borderline', auto=['@movedTo(land|mybattlefield):deplete:1','maxPlay(land)+1','lord(land|mygraveyard) canPlayFromGraveyard']), # Icetill Explorer (landfall mill; +1 land/turn; may play lands from graveyard)
 '195': dict(grade='Borderline', abilities='reach', auto=['affinity(variable{atleast3type:creature:opponentbattlefield}) reduce({2})']), # Lashwhip Predator (reach; costs {2} less if your opponents control 3+ creatures)
 '212': dict(grade='Borderline', auto=['draw:2 && discard:2 controller','this(variable{controllerturn}>0) deathtouch']), # Alpharael (ETB draw 2 then discard 2 [the "unless you discard an artifact" escape to pitch only 1 is approximated as always-discard-2]; deathtouch on your turn)
 '221': dict(grade='Borderline', auto=['@movedTo(artifact|mybattlefield):counter(1/1) target(creature)']),                      # Mm'menon, Uthros Exile (flying kw)
 '226': dict(grade='Borderline', auto=['lord(*[-land]|myhand) changecost(colorless:-cardcounttypeartifact)']), # Sami, Wildcat Captain (double strike/vigilance; your nonland spells have affinity for artifacts = cost {1} less per artifact you control)
 '233': dict(grade='Borderline', auto=['@movedTo(land|mybattlefield):damage:1 opponent','@movedTo(land|mybattlefield) restriction{thisturn(land|mybattlefield)~equalto~1}:draw:1 controller']),  # Tannuk, Memorial Ensign (landfall 1 dmg each opp; if this is the 2nd land this turn [1 prior via thisturn], draw)
 '236': dict(grade='Borderline', auto=['@tapped(this):life:1 controller','{2}{T}:target(*|graveyard) bottomoflibrary']), # Chrome Companion (tap->gain 1; {2}{T}: bottom a graveyard card)
 '243': dict(grade='Borderline', auto=['{2}{T}{S}:life:3 controller','@movedTo(this|graveyard):draw:1']),                        # Nutrient Block (indestructible kw)
 '247': dict(grade='Borderline', auto=['affinity(sliver|mybattlefield) reduce({1})','@my upkeep:token(Sliver,creature sliver,1/1) *2','lord(sliver|mybattlefield) double strike','lord(sliver|mybattlefield) haste']), # Thrumming Hivepool (affinity for Slivers + Sliver double-strike/haste lord + upkeep tokens)
 # --- batch 4: real idioms mined from mtg.txt (Equipment=teach, O-ring=(blink)forsrc, surveil macro, modal=choice) ---
 '198': dict(grade='Borderline', auto=['{5}:equip','teach(creature) 2/1','teach(creature) reach','attach']), # Meltstrider's Gear
 '36':  dict(grade='Borderline', auto=['{3}:equip','teach(creature) 1/0','teach(creature) first strike','attach']), # Squire's Lightblade (+first strike; granted permanently vs ueot-on-attach)
 '47':  dict(grade='Borderline', auto=['{2}:equip','teach(creature) 1/0','@combat(attacking) source(mytgt):may target(<upto:1>creature) becomes(,1/1,unblockable) ueot']),  # Atomic Microsizer — +1/+0 (teach 1/0); "whenever equipped creature attacks, up to one target creature gets base P/T 1/1 and can't be blocked UEOT" via stock @combat(attacking) source(mytgt) idiom (= Baseball Bat), becomes(,1/1,unblockable). FAITHFUL (was equip+pump only).
 '60':  dict(grade='Borderline', auto=['{3}:equip','teach(creature) 1/2','teach(creature) hexproof','attach']), # Illvoi Light Jammer (+hexproof; granted permanently vs ueot-on-attach)
 '5':   dict(grade='Borderline', auto=['{3}:equip','teach(creature) 1/2','teach(creature) flying','token(Robot^Artifact Creature Robot^2/2)']), # Auxiliary Boosters (attach-to-token omitted)
 '6':   dict(grade='Borderline', auto=['(blink)forsrc target(*[-land]|opponentbattlefield)']),   # Banishing Light (O-ring)
 '34':  dict(grade='Borderline', auto=['(blink)forsrc target(*[-land;manacost<=2]|opponentbattlefield)']), # Seam Rip
 '38':  dict(grade='Borderline', auto=['@tapped(this):_SURVEIL1_']),                             # Starfighter Pilot
 '211': dict(grade='Borderline', auto=['_SURVEIL1_','_DIES_ _SURVEIL1_']),                       # Thawbringer (ETB + dies surveil)
 '123': dict(grade='Borderline', auto=['{S(creature,artifact|mybattlefield)}:_SURVEIL1_']),     # Umbral Collar Zealot
 '62':  dict(grade='Borderline', target='artifact,creature', auto=['moveTo(ownerlibrary)','_SURVEIL1_']), # Lost in Space
 '31':  dict(grade='Borderline', auto=['choice indestructible target(artifact,creature)','choice damage:2 target(creature[tapped])']), # Reroute Systems
 '158': dict(grade='Borderline', auto=['choice damage:3 opponent','choice all(artifact[manacost<=3]) moveTo(exile)']), # Ruinous Rampage
 '73':  dict(grade='Borderline', auto=['choice moveTo(myhand) target(artifact|mylibrary)','choice moveTo(myhand) target(artifact|mygraveyard)']), # Scour for Scrap
 '88':  dict(grade='Borderline', auto=['choice moveTo(exile) target(creature,planeswalker)','choice moveTo(myhand) target(<2>creature,planeswalker|mygraveyard)','choice counter(1/1.2) target(creature|mybattlefield) and!( transforms((,lifelink)) ueot )!']), # Archenemy's Charm (mode1 exile creature/pw; mode2 return up to two creature/pw cards [stock <2> multi-target]; mode3 grants target lifelink UEOT via and!()-rebind)
 '90':  dict(grade='Borderline', auto=['choice name(Two +1/+1 counters) counter(1/1,2)', 'choice name(Bottom a warped exile card) bottomoflibrary target(*[canplayfromexile]|exile)']),  # Blade of the Swarm (ETB CHOOSE ONE: two +1/+1 counters on this; OR put target exiled card with warp on bottom of its owner's library. Warp-exile filter = [canplayfromexile] -- every EOE warp card carries that kw and TargetChooser.cpp:1337 matches ability kws in [...]; bottomoflibrary=AALibraryBottom routes to OWNER's library and works from the exile zone)
 # --- batch 5: hard tail (second-spell, tapped-count, CDA, reanimation, misc) ---
 '9':   dict(grade='Borderline', auto=['@movedto(*|mystack) restriction{thisturn(*|mystack)~equalto~1}:choice token(Human Soldier^Creature Human Soldier^1/1^white) *2 _ choice all(creature|mybattlefield) counter(1/1)']), # Cosmogrand Zenith (2nd spell each turn: choose two 1/1 Soldiers OR +1/+1 on each creature you control)
 '42':  dict(grade='Borderline', auto=['@movedto(*|mystack) restriction{thisturn(*|mystack)~equalto~1}:counter(1/1) && draw:1 controller']), # Sunstar Lightsmith
 '61':  dict(grade='Borderline', auto=['@movedto(*|mystack) restriction{thisturn(*|mystack)~equalto~1}:counter(1/1)']),   # Illvoi Operative
 '230': dict(grade='Borderline', auto=['@movedto(*|mystack) restriction{thisturn(*|mystack)~equalto~1}:token(Drone^Artifact Creature Drone^1/1^flying)']), # Station Monitor
 '8':   dict(grade='Borderline', auto=['@movedto(*|mystack) restriction{thisturn(*|mystack)~equalto~1}:ueot 2/0']),       # Brightspear Zealot (vigilance kw)
 '59':  dict(grade='Borderline', auto=['this(variable{pstormcount}>1) unblockable','@combatdamaged(player) from(this):draw:1 controller']),  # Illvoi Infiltrator (can't be blocked if you've cast 2+ spells this turn; combat damage -> draw)
 '17':  dict(grade='Borderline', auto=['@my endofturn:if type(creature[tapped]|myBattlefield)~morethan~1 then life:2 controller']),           # Flight-Deck Coordinator
 '10':  dict(grade='Borderline', auto=['@my endofturn:if type(creature[tapped]|myBattlefield)~morethan~1 then all(creature|mybattlefield) counter(1/1) other']), # Dawnstrike Vanguard (lifelink kw)
 '40':  dict(grade='Borderline', auto=['@my endofturn:if type(creature[tapped]|myBattlefield)~morethan~1 then counter(1/1) target(creature|mybattlefield)','{2}{C(1/1,-1)}:tap target(artifact,creature)']),    # Sunstar Chaplain (end-step counter if 2+ tapped creatures; {2},remove a +1/+1 counter: tap target artifact or creature)
 '134': dict(grade='Borderline', auto=['@my endofturn:if type(creature[tapped]|myBattlefield)~morethan~1 then counter(1/1)']),                # Frontline War-Rager
 '225': dict(grade='Borderline', auto=['@my endofturn:if type(creature[tapped]|myBattlefield)~morethan~1 then token(Robot^Artifact Creature Robot^2/2)']),        # Sami, Ship's Engineer
 '189': dict(grade='Borderline', auto=['@targeted(this) from(opponent):target(*|opponentzones) transforms((,newability[pay[[{2}]] name(pay 2 mana) donothing?fizzle])) oneshot'], lines=['anyzone=type:land:myBattlefield/type:land:myBattlefield cdaactive']), # Harmonious Grovestrider (Ward {2} [Frost Titan idiom]; P/T = lands you control via CDA)
 '215': dict(grade='Borderline', lines=['anyzone=type:*:myexile/type:*:myexileplus1plusend cdaactive']),                  # Cosmogoyf
 '127': dict(grade='Borderline', auto=['{T}:target(creature|mygraveyard) moveTo(mybattlefield) and!( transforms((,addtype(Skeleton),newability[loseabilities])) forever )! asSorcery']), # Xu-Ifit ({T}, sorcery-speed: return creature from GY to battlefield; it becomes a Skeleton in addition to its types [addtype] and has no abilities [loseabilities], forever)
 '202': dict(grade='Borderline', auto=['may moveTo(myhand) target(<2>creature,artifact,enchantment|mygraveyard)','may moveTo(mybattlefield) target(<2>land|mygraveyard)']), # Pull Through the Weft (up to 2 nonland permanents to hand; up to 2 lands to battlefield; "tapped" omitted)
 '207': dict(grade='Borderline', auto=['@combat(blocking) source(this) from(creature[flying]):all(this) 5/0 ueot']),  # Skystinger (reach kw; "blocks a creature with flying -> +5/+0 UEOT" = exact stock Ezuri's Archers/Netcaster Spider idiom @combat(blocking) source(this) from(creature[flying]), mtg.txt:38282)
 '116': dict(grade='Borderline', abilities='menace', auto=['@targeted(this) from(*|opponentstack):choice name(Discard or counter) name(Discard or counter) target(*|opponentstack) transforms((,newability[if type(*|myhand)~equalto~0 then all(this|mystack) fizzle else name(Discard a card) pay[[{0}]] name(Discard a card) target(*|myhand) reject?fizzle])) oneshot','@attacking:counter(1/1) target(creature|opponentbattlefield)']), # Sunset Saboteur (menace; Ward-Discard a card [Graveyard Trespasser idiom]; attack -> +1/+1 on an opponent creature)
 '218': dict(grade='Borderline', auto=['counter(1/1) target(creature|mybattlefield)','@attacking:counter(1/1) target(creature|mybattlefield)','@combatdamaged(player) from(creature[counter{1/1.1}]|mybattlefield):draw:1 controller']),                  # Haliya (ETB/attack +1/+1 counter; your counter-creatures deal combat damage -> draw ["one or more" fires per creature])
 '177': dict(grade='Borderline', target='creature|mybattlefield', auto=['1/0 ueot','vigilance ueot','damage:power target(creature|opponentbattlefield)']), # Diplomatic Relations (target creature you control gets +1/+0 and vigilance; it deals damage equal to its power to a target opponent creature [Ambuscade idiom])
 '199': dict(grade='Borderline', target='creature|mybattlefield', auto=['name(fight) _FIGHT_', '0/2', 'oneblocker']),  # Meltstrider's Resolve aura — ETB: enchanted creature fights up to one opp creature (stock _FIGHT_, exactly as Warbriar Blessing/Cartouche of Strength); +0/+2 (0/2); "can't be blocked by more than one creature" = oneblocker kw (MTGCardInstance.cpp:1149). FAITHFUL (was +0/+2 only).
 '70':  dict(grade='Borderline', auto=['@targeted(this) from(opponent):target(*|opponentzones) transforms((,newability[pay[[{2}]] name(pay 2 mana) donothing?fizzle])) oneshot','all(creature|opponentbattlefield) -3/0 ueot']), # Mouth of the Storm (flying; Ward {2} [Frost Titan idiom]; ETB opp creatures -3/0, "until your next turn" approximated as ueot)
 # 80 Steelswarm Operator: "Flying. {T}: Add {U}, spend only to cast an artifact spell. {T}: Add
 # {U}{U}, spend only to activate abilities of artifact sources." Wagic has no true tagged/restricted
 # mana, but the STOCK idiom for "spend only on X" is to GATE the mana ability's availability so it
 # can only be tapped when a valid X exists -- exactly stock Automated Artificer (borderline.txt
 # :6532-6533): `this(variable{type:artifact:myrestrictedcastingzone}>0) {T}:add{C}` (castable
 # artifact present) + `this(variable{type:artifact:mybattlefield}>0) {T}:add{C}` (artifact on
 # battlefield to activate). Ported with {U}/{U}{U}. Approximation (mana isn't truly spend-locked
 # once made) but it is Wagic's own shipping approach -> stock-faithful. flying auto-added.
 '80':  dict(grade='Borderline', auto=['this(variable{type:artifact:myrestrictedcastingzone}>0) {T}:add{U}',
                                       'this(variable{type:artifact:mybattlefield}>0) {T}:add{U}{U}']), # Steelswarm Operator
 '26':  dict(grade='Borderline', auto=['foreach(creature,artifact|mybattlefield) counter(1/1) other']), # Luxknight Breacher
 '239': dict(grade='Borderline', auto=['{1}:equip','teach(creature) 1/1']),                       # The Dominion Bracelet (control-opp ability omitted)
 '240': dict(grade='Borderline', auto=['@movedto(*|mystack):draw:1 controller','@movedTo(land|mybattlefield):draw:1 controller','@each my end:lifeset:halfupstartinglife controller']), # The Endstone (draw when you play a land or cast a spell; end step: life becomes half your starting life, rounded up)
 # --- batch 6: more scriptable tail (reprint lands handled via REPRINTS->primitive=) ---
 # real effects (idioms reused from earlier batches that already load on-device):
 '20':  dict(grade='Borderline', auto=['(blink)forsrc target(creature|opponentbattlefield)']),    # Hardlight Containment (O-ring; enchant-own-artifact nuance omitted)
 '33':  dict(grade='Borderline', auto=['moveTo(mybattlefield) target(<3>creature[manacost<=3]|mygraveyard) and!( counter(1/1) )!']), # Scout for Survivors (reanimate up to 3 + a +1/+1 counter on each [and!(counter)!]; "total MV 3 or less" still approximated as each <=3)
 '74':  dict(grade='Borderline', auto=['may sacrifice notaTarget(artifact|mybattlefield) && counter(1/1) target(creature) && draw:1']), # Selfcraft Mechan (ETB: may sacrifice an artifact; if you do, +1/+1 on target creature and draw)
 '119': dict(grade='Borderline', auto=['@tapped(this):may sacrifice notaTarget(other creature,artifact|mybattlefield) && draw:1']), # Swarm Culler (flying; when it becomes tapped, may sacrifice another creature/artifact to draw a card)
 '139': dict(grade='Borderline', auto=['@attacking:may token(Robot^Artifact Creature Robot^2/2^battleready) and!( transforms((,newability[@each my combatends:name(Sacrifice Robot) sacrifice])) forever )!']), # Kavaron Harrier (attack -> optional tapped-and-attacking 2/2 Robot that is sacrificed at end of combat; the "pay {2}" cost approximated as a free may)
 '143': dict(grade='Borderline', auto=['discard:1','draw:2','{3}:token(Robot^Artifact Creature Robot^2/2) && sacrifice']), # Melded Moxite (loot ETB + {3},Sac: 2/2 Robot; token "enters tapped" unsupported by engine)
 '166': dict(grade='Borderline', auto=['@my endofturn:if type(creature[tapped]|myBattlefield)~morethan~1 then may moveTo(mygraveyard) all(*|myhand) && draw:2']), # Vaultguard Trooper (end step, if 2+ tapped creatures: may discard your hand to draw two)
 # keyword-bearing partials (special ability omitted; plays as its stats + detected keywords):
 # 24 Lightstall Inquisitor: vigilance (auto-detected); ETB "each opponent exiles a card from their hand
 # and may play that card for as long as it remains exiled." The opponent-routed ability$!...!$ opponent
 # makes each opponent exile a card from THEIR OWN hand (myhand resolves to the routed player, as in the
 # Bane idiom used by #115 clause 1), and the exiled card is granted canplayfromexile forever (the stock
 # "may play while exiled" grant, from the _ADVENTURE_ macro) so that opponent may cast it. The two cost
 # riders ("spells cast this way cost {1} more", "lands enter tapped") are omitted (document).
 '24':  dict(grade='Borderline', auto=['@movedTo(this|mybattlefield):ability$!moveTo(exile) target(*|myhand) and!( transforms((,newability[canplayfromexile forever])) forever )!$ opponent']),   # Lightstall Inquisitor
 '68':  dict(grade='Borderline', abilities='flying,showfromtoplibrary,canplayfromlibrarytop'),    # Mm'menon, the Right Hand (flying; look at top card any time [showfromtoplibrary]; cast from top of library [canplayfromlibrarytop] — note: engine's cast-from-top is not artifact-restricted so slightly over-permissive; the "artifacts have {T}:add U, spend only on non-hand casts" restricted-mana grant omitted [no restricted-mana subsystem])
 '92':  dict(grade='Borderline', auto=['@attacking:may sacrifice notaTarget(other creature,artifact|mybattlefield) && all(this) 2/0 ueot']),   # Comet Crawler (lifelink; attack -> may sacrifice another creature/artifact for +2/+0 until EOT)
 '110': dict(grade='Borderline', auto=['type:artifact:mybattlefield/0 target(creature|mybattlefield) ueot','0/-type:artifact:mybattlefield target(creature|opponentbattlefield) ueot']), # Monoist Circuit-Feeder (flying; ETB +X/0 mine & -0/-X theirs, X=artifacts you control)
 '165': dict(grade='Borderline', auto=['@movedTo(land|mybattlefield):reveal:1 revealzone(mylibrary) revealuntil(*[-land]|mylibrary) optionone name(Exile and may cast this turn) target(*[-land]|myreveal) moveto(myexile) and!( transforms((,newability[canplayfromexile])) ueot )! optiononeend optiontwo name(Exile the rest) all(*|reveal) moveto(myexile) optiontwoend revealend']), # Territorial Bruntar (reach; Landfall: exile from top until a nonland [revealuntil], exile all revealed, may cast the nonland this turn [canplayfromexile ueot])
 '217': dict(grade='Borderline', auto=['@movedTo(land|mybattlefield) restriction{type(land|mybattlefield)~lessthan~6}:target(creature) transforms((,setpower=3,settoughness=3)) ueot','@movedTo(land|mybattlefield) restriction{type(land|mybattlefield)~morethan~5}:target(creature) transforms((,setpower=6,settoughness=6)) ueot']), # Genemorph Imago (flying; landfall -> target base 3/3, or 6/6 if you control 6+ lands)
 # 231 Syr Vondam: vigilance,menace; (ability1) when another creature you control dies/is exiled -> +1/+1
 # counter + gain 1 life; (ability2, was SILENTLY MISSING, caught by audit.py) "when Syr Vondam dies or
 # is put into exile while its power is 4 or greater, destroy up to one target nonland permanent" -> two
 # self death/exile triggers gated by restriction{compare(power)~morethan~3} (reads the source's power at
 # trigger time) -> destroy target(<upto:1>*[-land]).
 '231': dict(grade='Borderline', abilities='vigilance,menace', auto=['@movedTo(creature|graveyard) from(mybattlefield):counter(1/1) && life:1 controller','@movedTo(creature|exile) from(mybattlefield):counter(1/1) && life:1 controller',
                                                                      '@movedTo(this|graveyard) from(mybattlefield) restriction{compare(power)~morethan~3}:destroy target(<upto:1>*[-land])',
                                                                      '@movedTo(this|exile) from(mybattlefield) restriction{compare(power)~morethan~3}:destroy target(<upto:1>*[-land])']), # Syr Vondam, Sunstar Exemplar
 '232': dict(grade='Borderline', auto=['@attacking:all(creature|mybattlefield) 1/0 ueot','@attacking:all(creature|mybattlefield) deathtouch ueot']), # Syr Vondam, the Lucent (deathtouch/lifelink kw; +attack anthem, incl self)
 '245': dict(grade='Borderline', abilities='hexproof', auto=['{10}{S}:damage:3 target(anytarget) && draw:3 controller && life:3 controller reducecost({1}|distinctnames:land)']),   # Survey Mechan (flying, hexproof; {10},Sac: 3 dmg any target + draw 3 + gain 3; costs {1} less per differently-named land you control; "target player" approximated as you)
 # --- batch 7: Lander producers (inline LANDER token) + a few riders-as-main-effect ---
 '185': dict(grade='Borderline', auto=[LANDER]),                                   # Galactic Wayfarer ETB Lander (clean)
 '41':  dict(grade='Borderline', auto=['if type(land|opponentbattlefield)~morethan~type(land|mybattlefield) then '+LANDER, '@movedTo(land|mybattlefield):ueot 1/0']), # Sunstar Expansionist (ETB: if an opponent controls more lands than you, create a Lander; landfall +1/+0)
 '172': dict(grade='Borderline', abilities='bioengineer', auto=[LANDER]),          # Bioengineered Future (ETB create a Lander; "each creature you control enters with an additional +1/+1 counter for each land that entered under your control this turn" via NEW engine BIOENGINEER keyword -> putInZone true replacement, counts lands in your battlefield's cardsSeenThisTurn; 0/0 survives)
 '188': dict(grade='Borderline', auto=[LANDER, '@movedTo(land|mybattlefield):all(creature|mybattlefield) 1/1 ueot', '@movedTo(land|mybattlefield):all(creature|mybattlefield) vigilance ueot', '@movedTo(land|mybattlefield):all(creature|mybattlefield) haste ueot']), # Glacier Godmaw (trample kw; +landfall team anthem)
 '213': dict(grade='Borderline', auto=[LANDER, '{8}:draw:2 && token(Robot^Artifact Creature Robot^2/2)']), # Biomechan Engineer (ETB Lander; {8}: draw two and make a 2/2 Robot)
 '214': dict(grade='Borderline', auto=[LANDER, '@sacrificed(artifact|mybattlefield):damage:2 target(opponent)']), # Biotech Specialist (ETB Lander; whenever you sacrifice an artifact, deal 2 to target opponent)
 '237': dict(grade='Borderline', auto=['all(*|opponentgraveyard) moveTo(exile)', LANDER]), # Dauntless Scrapbot (ETB: exile each opponent's graveyard, then create a Lander)
 '89':  dict(grade='Borderline', auto=['@movedTo(this|graveyard) from(battlefield):'+LANDER]), # Beamsaw Prospector dies->Lander
 # 179 Edge Rover: Reach; "When this creature dies, EACH PLAYER creates a Lander token." Two death
 # triggers (stock Grismold pattern, borderline.txt): the first bare LANDER -> the controller's; the
 # second with an `opponent` SUFFIX -> the opponent's (a token ability's trailing `opponent`/`controller`
 # sets whose token it is; cf Oversimplify `token(...) opponent`). (Was controller-only + no reach.)
 '179': dict(grade='Borderline', abilities='reach', auto=[
     '@movedTo(this|graveyard) from(battlefield):'+LANDER,
     '@movedTo(this|graveyard) from(battlefield):'+LANDER+' opponent',
 ]), # Edge Rover (reach; dies -> each player makes a Lander)
 '204': dict(grade='Borderline', auto=['@tapped(this):'+LANDER, '@movedTo(land|mybattlefield):counter(1/1)']), # Seedship Agrarian tapped->Lander (+landfall +1/+1 counter on self)
 '203': dict(grade='Borderline', auto=['life:2 controller', LANDER]),              # Sami's Curiosity gain 2 + Lander
 '142': dict(grade='Borderline', auto=[LANDER, 'may sacrifice notaTarget(artifact|mybattlefield) && all(creature) damage:2']), # Lithobraking (create a Lander; then you may sacrifice an artifact -> deal 2 to each creature)
 '114': dict(grade='Borderline', manaplus='{S(artifact,creature|mybattlefield)}', auto=['moveTo(mybattlefield) target(creature[manacost<=5]|mygraveyard)', LANDER]), # Scrounge for Eternity (additional cost: sac an artifact/creature; reanimate MV<=5 + Lander)
 # 164 Terrapact Intimidator: "ETB: target opponent MAY have you create two Landers. If they don't,
 # two +1/+1 counters on this." EXACT stock Bane, Lord of Darkness shape (borderline.txt:7732): the
 # opponent makes a modal `ability$!choice A _ choice B!$ opponent` -- inside an opponent-block the
 # `opponent` suffix routes back to the CASTER, so choice A creates the two Landers for Terrapact's
 # controller (LANDER + ` opponent`), choice B puts the two +1/+1 counters on this (the ability source).
 '164': dict(grade='Borderline', auto=['@movedTo(this|mybattlefield):ability$!choice name(Have you create two Landers) '+LANDER+' opponent '+LANDER+' opponent _ choice name(Put two +1/+1 counters on this) counter(1/1) counter(1/1) !$ opponent']), # Terrapact Intimidator
 '138': dict(grade='Borderline', abilities='menace', auto=[LANDER]),               # Kav Landseeker ETB Lander (+menace; self-sac-next-end-step omitted)
 # 14 Emergency Eject: "Destroy target nonland permanent. Its controller creates a Lander token."
 # The Lander goes to the DESTROYED permanent's controller (may be the opponent), so the LANDER is
 # wrapped in `ability$! ... !$ targetcontroller` -- the stock "destroy/exile target, then its
 # controller searches a basic land" shape (borderline.txt:5872). notaTarget LANDER => no leak.
 '14':  dict(grade='Borderline', target='*[-land]|battlefield', auto=['destroy && ability$! '+LANDER+'!$ targetcontroller']), # Emergency Eject
 # 149 Orbital Plunge: "6 damage to target creature; if excess damage was dealt, create a Lander."
 # The `excessdamage` WParsedInt is ONLY populated by @damaged triggers (TrDamaged, AllAbilities.h
 # :1456), NOT by a plain `damage:N` effect -- so `if compare(excessdamage)~morethan~0` was always
 # false (harness-confirmed: no Lander, Grizzly Bears died). Faithful proxy: 6 damage deals excess
 # to an (undamaged) creature iff its toughness <= 5, so gate the Lander on the TARGET's toughness
 # via `cantargetcard(creature[toughness<=5]|*)` (checked BEFORE the damage, while the creature is
 # alive -> accurate toughness read). Exact for undamaged targets (the common case); only misses the
 # rare pre-damaged-high-toughness edge. Fixing excessdamage for spell damage would need a central
 # Damage::resolve change (deferred as higher-risk per "don't break working damage").
 '149': dict(grade='Borderline', target='creature', auto=['if cantargetcard(creature[toughness<=5]|*) then '+LANDER, 'damage:6']), # Orbital Plunge
 # 205 Seedship Impact: "Destroy target artifact or enchantment. If its MV was 2 or less, create a
 # Lander." Two-mode MV partition (Depressurize/Faller's pattern) -- matches the stock structure
 # `destroy target(...) && <search-basic-land>` (borderline.txt:13163). Destroy is unconditional
 # (either mode); the Lander rides only mode A ([manacost<=2]); mode B ([manacost>=3]) destroys with
 # no Lander. Outcome-faithful (Lander iff target MV<=2); only deviation is the cosmetic mode pick.
 # Inline target => destroy binds correctly (a bare `auto=destroy` with a separate target= field +
 # a 2nd auto did NOT destroy the target -- target binding needs the verb inline). LANDER now uses
 # notaTarget (see LANDER note) so the && chain no longer leaks a land-selection prompt.
 '205': dict(grade='Borderline', auto=[
     'choice name(MV 2 or less: destroy, make a Lander) destroy target(*[artifact;enchantment;manacost<=2]|battlefield) && '+LANDER,
     'choice name(MV 3 or more: destroy) destroy target(*[artifact;enchantment;manacost>=3]|battlefield)',
 ]), # Seedship Impact
 # 55 Divert Disaster: "Counter target spell unless its controller pays {2}. If they do, you create a
 # Lander." EXACT stock Assimilate Essence shape (borderline.txt:5943-46): grant the target spell a
 # pay-{2}-or-get-countered ability whose PAID branch adds a PaidMana marker counter instead of fizzling,
 # plus a caster-side emblem that, when that marker lands on a stack object, fires the reflexive effect
 # (here the Lander) from the CASTER'S perspective -> routes the Lander to Divert's controller correctly.
 '55':  dict(grade='Borderline', target='*|stack', auto=['transforms((,newability[pay[[{2}]] name(pay 2 mana) counter(0/0.1.PaidMana)?fizzle])) forever',
                                                          'emblem transforms((,newability[@counteradded(0/0.1.PaidMana) from(*|stack) turnlimited:'+LANDER+'])) ueot']), # Divert Disaster
 # --- "counting" cards (type:<desc>:<zone> already works as a dynamic amount; no engine change needed) ---
 '18':  dict(grade='Borderline', target='creature[attacking],creature[blocking]', auto=['damage:type:creature,spacecraft:mybattlefieldplus2']), # Focus Fire (X = 2 + creatures/Spacecraft you control)
 '234': dict(grade='Borderline', auto=['{T}:_MANAOFANYCOLOR_','{7}{T}:draw:diffcardcounttypeland']), # All-Fates Scroll ({T}: any-color mana; {7}{T}: draw a card for each differently-named land you control)
 # --- batch 8: Spacecraft/Station VALIDATION (3 cards; confirm Station->charge->becomes on-device before batching all 22) ---
 '136': dict(grade='Borderline', pt=('6','5'), abilities='flying,haste',
             auto=[STATION, BECOMES(3)]),                                          # Galvanizing Sawship (pure becomes @3+)
 '131': dict(grade='Borderline', pt=('1','5'), abilities='flying',
             auto=['damage:3 target(creature,player)', STATION, BECOMES(8), '{1}{R}:ueot 2/0']), # Debris Field Crusher (ETB dmg + becomes @8+ + pump)
 '32':  dict(grade='Borderline', pt=('5','6'), abilities='flying',
             auto=['moveTo(mybattlefield) target(creature,enchantment|mygraveyard)', STATION, BECOMES(10)]), # Rescue Skiff (ETB reanimate + becomes @10+)
 # --- batch 13: remaining Spacecraft (Station validated on-device) ---
 '25':  dict(grade='Borderline', pt=('3','5'), abilities='flying,lifelink',
             auto=[STATION, BECOMES(12), 'this(counter{0/0.1.Charge}>=2) lord(creature|mybattlefield) 1/1 other']), # Lumen-Class Frigate (2+ anthem, 12+ becomes/flying/lifelink)
 '35':  dict(grade='Borderline', pt=('5','5'), abilities='flying',
             auto=['moveTo(myhand) target(creature[legendary]|mylibrary)', 'lord(creature[legendary;tapped]|mybattlefield) indestructible other', STATION, BECOMES(7)]), # The Seriema
 '43':  dict(grade='Borderline', pt=('3','4'), abilities='flying,first strike',
             auto=['token(Robot^Artifact Creature Robot^2/2)', STATION, BECOMES(9)]), # Wedgelight Rammer
 '76':  dict(grade='Borderline', pt=('4','7'), abilities='flying',
             auto=['may moveTo(ownerhand) target(creature[-spacecraft])', '@attacking:deplete:4 opponent', STATION, BECOMES(9)]), # Specimen Freighter (bounce up-to-2 -> one)
 '81':  dict(grade='Borderline', pt=('4','4'), abilities='flying,vigilance',
             auto=[STATION, BECOMES(9), 'this(counter{0/0.1.Charge}>=2) @my combatbegins:may target(<upto:1>other artifact|mybattlefield) becomes(Artifact Creature,2/2,flying) ueot']), # Synthesizer Labship (2+: begin combat on your turn, up to one other target artifact you control becomes a 2/2 artifact creature with flying UEOT [becomes(Type,P/T,kw) idiom])
 '85':  dict(grade='Borderline', pt=('4','4'), abilities='flying',
             auto=['draw:2', 'discard:1', STATION, BECOMES(8)]), # Uthros Scanship
 '99':  dict(grade='Borderline', pt=('3','10'), abilities='flying,deathtouch',
             auto=['@attacking:discard:1 opponent', 'this(counter{0/0.1.Charge}>=1) @discarded(*|opponenthand):life:-3 opponent', STATION, BECOMES(8)]), # Entropic Battlecruiser (attack: each opp discards; 1+: whenever an opponent discards, they lose 3 life [@discarded trigger, tier-gated]; empty-hand "can't discard -> lose 3" edge omitted)
 '101': dict(grade='Borderline', pt=('3','2'), abilities='flying,lifelink',
             auto=['deplete:3 controller', 'may moveTo(myhand) target(creature,spacecraft|mygraveyard)', STATION, BECOMES(8)]), # Fell Gravship — ETB: mill 3 (deplete:N controller = self-mill, stock) THEN return a creature/Spacecraft card from GY to hand. FAITHFUL (was missing the mill).
 '117': dict(grade='Borderline', pt=('4','3'), abilities='flying',
             auto=['ability$! sacrifice notaTarget(creature[-token]|mybattlefield) !$ opponent', STATION, BECOMES(7)]), # Susurian Dirgecraft (ETB edict: each opp sacrifices a nontoken creature of their choice; BARE ability$!...!$ opponent idiom = stock Fleshbag Marauder line-2, auto-fires on ETB. Do NOT wrap in @movedTo(): that suppresses it)
 '167': dict(grade='Borderline', pt=('4','3'), abilities='flying',
             auto=['damage:type:artifact:mybattlefield target(creature|opponentbattlefield)', STATION, BECOMES(6)]), # Warmaker Gunship (ETB dmg = artifacts you control)
 '171': dict(grade='Borderline', pt=('5','4'), abilities='flying,trample',
             auto=['all(creature|mybattlefield) counter(1/1)', STATION, BECOMES(8)]), # Atmospheric Greenhouse
 '194': dict(grade='Borderline', pt=('3','3'), abilities='flying',
             auto=['may moveTo(mybattlefield) target(land[basic]|mylibrary)', STATION, BECOMES(7)]), # Larval Scoutlander (sac-cost + up-to-2 -> one)
 '208': dict(grade='Borderline', pt=('4','5'), abilities='flying',
             auto=['@attacking:may moveTo(mybattlefield) target(creature|myhand)', STATION, BECOMES(7)]), # Sledge-Class Seedship
 '219': dict(grade='Borderline', pt=('7','15'), abilities='flying',
             auto=['@movedTo(this|mybattlefield):token(Robot^Artifact Creature Robot^2/2)*type:*[multicolor]:mybattlefield', '@attacking:draw:type:*[multicolor]:mybattlefield', STATION, BECOMES(12)]), # Infinite Guideline Station (ETB: create a 2/2 Robot for EACH multicolored permanent you control [token(...)*type:*[multicolor]:mybattlefield]; attack: draw that many [draw:type:...]; tokens' "tapped" nuance omitted — only battleready=tapped+attacking exists)
 '238': dict(grade='Borderline', pt=('20','20'), abilities='flying',
             auto=[STATION, BECOMES(20), 'this(counter{0/0.1.Charge}>=10) @my combatbegins:may damage:100 target(<upto:1>creature,planeswalker)']), # Dawnsire, Sunstar Dreadnought (10+: whenever you attack [approx @my combatbegins — fires each of your combats], deal 100 damage to up to one target creature or planeswalker)
 # 241 The Eternity Elevator: base {T}:Add {C}{C}{C} (faithful) + Station (faithful) + the stationed
 # bonus "20+ | {T}: Add X mana of any one color, X = charge counters on this." Now scripted with three
 # PROVEN stock idioms: counter-count gate this(counter{0/0.1.Charge}>=20) (borderline.txt:510/672);
 # amount = named-counter count via thisforeach(counter{0/0.1.Charge}) (borderline.txt:2038 `rally`
 # pattern); "any one color" = one gated {T} ability per color (Lifeblood borderline.txt:399-403). Charge
 # is the same counter STATION adds (counter(0/0,storedpower,Charge)). Load-clean + idiom-fidelity; the
 # behavioral path needs 20 charge (a 20-power creature / many Stations) so it is not harness-driven.
 '241': dict(grade='Borderline',
             auto=['{T}:add{c}{c}{c}', STATION,
                   'this(counter{0/0.1.Charge}>=20) {T}:thisforeach(counter{0/0.1.Charge}) add{W}',
                   'this(counter{0/0.1.Charge}>=20) {T}:thisforeach(counter{0/0.1.Charge}) add{U}',
                   'this(counter{0/0.1.Charge}>=20) {T}:thisforeach(counter{0/0.1.Charge}) add{B}',
                   'this(counter{0/0.1.Charge}>=20) {T}:thisforeach(counter{0/0.1.Charge}) add{R}',
                   'this(counter{0/0.1.Charge}>=20) {T}:thisforeach(counter{0/0.1.Charge}) add{G}']), # The Eternity Elevator
 '242': dict(grade='Borderline', pt=('10','10'), abilities='flying,trample',
             # ETB: "destroy target noncreature permanent. Then deal 4 damage to EACH creature." The
             # mass-damage was omitted; append it with the stock `destroy target(...) && <effect>` chain
             # (Seedship Impact pattern, harness-GREEN) + stock non-targeted `all(creature) damage:4`.
             # Bare ETB auto on a Spacecraft fires on entry (cf Fell Gravship 101, harness-GREEN). At 0
             # charge Extinguisher is not a creature, so it does not damage itself.
             auto=['destroy target(*[-creature]) && all(creature) damage:4', STATION, BECOMES(5)]), # Extinguisher Battleship
 '244': dict(grade='Borderline', pt=('7','7'), abilities='flying',
             auto=['may damage:10 target(creature)', STATION, BECOMES(7)]), # Pinnacle Kill-Ship
 '249': dict(grade='Borderline', pt=('2','2'), abilities='flying',
             auto=['_SURVEIL2_', STATION, BECOMES(4)]), # Wurmwall Sweeper
 # --- Planets (Land - Planet): enters tapped, make mana, Station; 12+ activated abilities omitted ---
 # 250 Adagia: enters tapped; {T}:Add {W}; Station; (12+ ability, was SILENTLY MISSING) "{3}{W},{T}:
 # Create a token that's a copy of target artifact or enchantment you control, except it's legendary.
 # Sorcery-speed." Gated at 12 charge; copy via the stock clone idiom (planeswalkers.txt:791
 # transforms((,newability[clone controller]))). The "except legendary" rider is omitted (cosmetic).
 '250': dict(grade='Borderline', auto=['tap(noevent)', '{T}:add{W}', STATION,
                                       'this(counter{0/0.1.Charge}>=12) {3}{W}{T}:target(artifact,enchantment|mybattlefield) transforms((,newability[clone controller])) assorcery']), # Adagia, Windswept Bastion
 '253': dict(grade='Borderline', auto=['tap(noevent)', '{T}:add{G}', STATION,
                                       'this(counter{0/0.1.Charge}>=12) {G}{T}:foreach(creature|mybattlefield) add{G}']), # Evendo, Waking Haven (12+: {G},{T}: add {G} per creature you control -- Itlimoc `foreach(creature|mybattlefield) add{G}` idiom)
 '255': dict(grade='Borderline', auto=['tap(noevent)', '{T}:add{R}', STATION,
                                       'this(counter{0/0.1.Charge}>=12) {1}{R}{T}{S(land|mybattlefield)}:token(Robot^Artifact Creature Robot^2/2) && all(creature|mybattlefield) 1/0 ueot && all(creature|mybattlefield) haste ueot']), # Kavaron, Memorial World (12+: {1}{R},{T},sac a land: 2/2 Robot + your creatures +1/+0 & haste UEOT)
 '259': dict(grade='Borderline', auto=['tap(noevent)', '{T}:add{B}', STATION, 'this(counter{0/0.1.Charge}>=12) {1}{B}{T}{l:2}{S(creature|mybattlefield)}:draw:storedpower controller assorcery']), # Susur Secundi, Void Altar (12+: {1}{B},{T},Pay 2 life [{l:2}],Sac a creature: draw = sacrificed creature's power [storedpower reads the SacrificeCost-stored card], sorcery-speed; tier gate via AThis)
 '260': dict(grade='Borderline', auto=['tap(noevent)', '{T}:add{U}', STATION,
                                       'this(counter{0/0.1.Charge}>=12) {U}{T}:foreach(artifact|mybattlefield) add{U}']), # Uthros, Titanic Godcore (12+: {U},{T}: add {U} per artifact you control)
 # --- batch 15: Void (ability word). Condition "a nonland permanent left the battlefield this turn
 # or a spell was warped this turn" is approximated by the engine's existing `deadpermanent`
 # restriction (a permanent died from the battlefield this turn, either player). No engine change. ---
 '87':  dict(grade='Borderline', auto=['@targeted(this) from(*|opponentstack):choice name(Discard or counter) name(Discard or counter) target(*|opponentstack) transforms((,newability[if type(*|myhand)~equalto~0 then all(this|mystack) fizzle else name(Discard a card) pay[[{0}]] name(Discard a card) target(*|myhand) reject?fizzle])) oneshot','@attacking restriction{deadpermanent}:life:-halfupopponentlife opponent']), # Alpharael, Stonechosen (Ward-Discard [Graveyard Trespasser idiom; "at random" -> chosen]; Void attack -> defender loses half life)
 '94':  dict(grade='Borderline', auto=['draw:2','ifnot deadpermanent then life:-2 controller','if deadpermanent then life:-2 opponent']), # Decode Transmissions
 '97':  dict(grade='Borderline', auto=['@combatdamaged(player) from(creature|mybattlefield):draw:1 controller && life:-1 controller','@each my end restriction{deadpermanent}:token(Robot^Artifact Creature Robot^2/2)']), # Elegy Acolyte (lifelink; your creature deals combat damage -> draw 1, lose 1 ["one or more" fires per creature]; Void end-step Robot; warp-OR approximated as permanent-left-play)
 '107': dict(grade='Borderline', auto=['_SURVEIL1_','draw:1','life:-1 controller','if deadpermanent then draw:1']), # Hymn of the Faller
 '108': dict(grade='Borderline', abilities='menace', auto=['@each my end restriction{deadpermanent}:counter(1/1)']), # Insatiable Skittermaw (menace + Void: end step, if a nonland permanent left or a spell was warped this turn, +1/+1 counter)
 '120': dict(grade='Borderline', auto=['affinity(variable{deadpermanent}) reduce({2})','moveTo(opponentgraveyard) target(*[-land]|opponenthand)']), # Temporal Intervention (Void: costs {2} less if a permanent left the battlefield this turn [warp-OR half approximated]; you choose a nonland card in opp hand to discard)
 '122': dict(grade='Borderline', target='creature', auto=['ifnot deadpermanent then -2/-2 ueot','if deadpermanent then -10/-10 ueot']), # Tragic Trajectory
 '125': dict(grade='Borderline', auto=['@each my end restriction{deadpermanent}:draw:1 && life:-1 controller']), # Voidforged Titan
 '140': dict(grade='Borderline', auto=['@each my end restriction{deadpermanent}:counter(1/1)']), # Kavaron Skywarden (reach kw)
 '152': dict(grade='Borderline', target='anytarget', auto=['ifnot deadpermanent then damage:2','if deadpermanent then damage:3']), # Plasma Bolt
 '220': dict(grade='Borderline', auto=['moveTo(myhand) target(artifact,creature|mygraveyard)','@each my end restriction{deadpermanent}:counter(1/1)']), # Interceptor Mechan (flying kw)
 '106': dict(grade='Borderline', auto=['teach(creature) 3/1','{4}:equip']), # Hylderblade (equipment; void auto-attach omitted)
 # --- batch 16: misc Unsupported cleanup (best-effort; complex riders approximated/omitted per comment) ---
 '7':   dict(grade='Borderline', auto=['all(creature,spacecraft) moveTo(exile)']), # Beyond the Quiet
 '98':  dict(grade='Borderline', target='creature,spacecraft', manaplus='{S(artifact,creature|mybattlefield)}', auto=['destroy']),  # Embrace Oblivion (additional cost: sacrifice an artifact or creature; destroy target)
 '103': dict(grade='Borderline', target='creature,spacecraft', auto=['moveTo(exile)']), # Gravkill
 # 115 Sothera: clause1 (faithful) = whenever a creature you control dies, each opponent exiles a
 # creature they control (stock edict idiom, `!$ opponent` routes the choose+exile to each opponent).
 # clause2 (NOW scripted) = "At the beginning of your end step, if a player controls no creatures,
 # sacrifice this, then return a creature card exiled with it to the battlefield under your control."
 # Idioms: self-sac = sacrifice(this) (borderline.txt:1543); zero-creatures gate = restriction{type(
 # creature|opponentbattlefield)~equalto~0} (borderline.txt:443 pattern). APPROXIMATIONS (documented,
 # "a player controls no creatures" (EITHER player) is covered faithfully by TWO mutually-exclusive
 # end-step triggers (restriction-AND via comma, borderline.txt:118): (A) opponent has 0 creatures;
 # (B) I have 0 AND opponent has >0 -- the case A misses. They can never both fire (A needs opp==0, B
 # needs opp>0), so no double-sac. Remaining APPROXIMATION (documented): "a creature card exiled WITH
 # it" -> any creature in opponent exile (the per-card exile link isn't trackable); usually the same set
 # since clause1 is the only thing exiling there. Returned creature gets its two +1/+1 counters via and!.
 '115': dict(grade='Borderline', auto=['@movedTo(creature|graveyard) from(mybattlefield):ability$!moveTo(exile) notaTarget(creature|mybattlefield)!$ opponent',
                                       '@my end restriction{type(creature|opponentbattlefield)~equalto~0}:sacrifice(this) && moveTo(mybattlefield) target(creature|opponentexile) and!(counter(1/1) counter(1/1))!',
                                       '@my end restriction{type(creature|mybattlefield)~equalto~0,type(creature|opponentbattlefield)~morethan~0}:sacrifice(this) && moveTo(mybattlefield) target(creature|opponentexile) and!(counter(1/1) counter(1/1))!']), # Sothera
 '133': dict(grade='Borderline', auto=['choice counter(0/0,5,Charge) target(artifact,land|mybattlefield)','choice destroy target(artifact)']), # Drill Too Deep (modal)
 '137': dict(grade='Borderline', target='creature', auto=['ifnot type(spacecraft|mybattlefield)~morethan~0 then damage:3','if type(spacecraft|mybattlefield)~morethan~0 then damage:5']), # Invasive Maneuvers (3 dmg; 5 if you control a Spacecraft)
 '159': dict(grade='Borderline', abilities='menace', auto=['{2}{T}{E(artifact|mygraveyard)}:counter(1/1) && damage:power target(anytarget)']), # Rust Harvester (menace; {2},{T},exile an artifact from your graveyard: +1/+1 counter then deal its power to any target)
 '186': dict(grade='Borderline', auto=['{T}{T(*[-tapped]|mybattlefield)}:_MANAOFANYCOLOR_']), # Gene Pollinator ({T}, tap an untapped permanent you control: add one mana of any color)
 '190': dict(grade='Borderline', auto=['@tapped(this):target(other creature|mybattlefield) dynamicability<!mytgt powerpumpboth!> ueot']), # Hemosymbic Mite (+X/+X, X=this power)
 '197': dict(grade='Borderline', auto=['@movedTo(creature[counter{1/1.1}]|graveyard) from(mybattlefield):draw:1 controller']), # Meltstrider Eulogist (when a creature you control WITH a +1/+1 counter dies, draw)
 '209': dict(grade='Borderline', abilities='vigilance', auto=['lord(creature[toughness>=p]|mybattlefield) transforms((,setpower=toughness))']), # Tapestry Warden (Doran-style: your creatures with toughness>=power get power set to toughness -> both "assign combat damage = toughness" AND "station using toughness" use power which now = toughness; >= (not >) keeps equal-stat creatures in the set so the continuous effect is loop-SAFE; only deviation: it's a power-set so non-combat power refs also see toughness, and t==p creatures get a harmless no-op)
 '227': dict(grade='Borderline', auto=['deplete:3 controller','{3}{B}{G}:moveTo(mybattlefield) target(creature,spacecraft|mygraveyard) && sacrifice']), # Seedship Broodtender
 '246': dict(grade='Borderline', auto=['{6}{T}{S}:destroy target(*[-land]) reducecost({3}|atleast1pattackedcount)']), # Thaumaton Torpedo ({6},{T},Sac: destroy target nonland permanent; costs {3} less if you attacked this turn [reducecost engine feature; condition approximated as attacked-with-anything since Spacecraft-specific attack tracking is absent — pattackedcount=raidcount])
 '248': dict(grade='Borderline', auto=['@combatdamaged(player) from(artifact creature[-token]|mybattlefield):alterpoison:2 opponent']), # Virulent Silencer (any nontoken artifact creature you control that deals combat damage to a player gives it two poison counters)
 '252': dict(grade='Borderline', auto=['tap(noevent)','{T}:_MANAOFANYCOLOR_']), # Command Bridge (ETB tap-a-permanent-or-sac tax omitted)
 # 257 Secluded Starforge: {T}:Add {C}; {5},{T}: 2/2 Robot; and the tap-X pump "{2},{T}, Tap X untapped
 # artifacts you control: target creature +X/+0 UEOT, sorcery-speed." The variable X is scripted the
 # stock way (borderline.txt:5578 Knight / :45697 artifact tap-X): UNROLL one ability per X=1..12, each
 # paying X copies of {T(artifact[-tapped]|mybattlefield)}. The Starforge's own {T} is paid first and
 # taps it, so it is already [-tapped]-excluded from the X artifacts (no `other` needed). Cap X=12 covers
 # realistic boards (stock precedent unrolls similarly); tapping 13+ artifacts is a documented omission.
 '257': dict(grade='Borderline', auto=['{T}:add{c}','{5}{T}:token(Robot^Artifact Creature Robot^2/2)']
             + ['{2}{T}' + '{T(artifact[-tapped]|mybattlefield)}'*x + ':target(creature) ' + str(x) + '/0 ueot assorcery' for x in range(1,13)]), # Secluded Starforge
 # --- batch 17: deepest tail (rough approximations; many riders changed/omitted - see comments) ---
 '27':  dict(grade='Borderline', auto=['all(creature[manacost<=2],artifact[manacost<=2]) moveTo(exile)','{6}{W}{W}:token(Robot^Artifact Creature Robot^2/2)']), # Pinnacle Starcage (ETB exile is permanent not until-leaves; gy-dump->token)
 '28':  dict(grade='Borderline', auto=['@movedTo(this|mybattlefield):reveal:5 optionone name(Take a Spacecraft to hand) target(<upto:1>spacecraft|reveal) moveto(hand) optiononeend optiontwo name(Take none: +1/+1 counter on this) all(*|reveal) bottomoflibrary counter(1/1) optiontwoend revealend']), # Pulsar Squadron Ace (ETB look top 5; reveal up to 1 Spacecraft to hand [optionone], rest to bottom; "if you DIDN'T put a card in hand, +1/+1 counter on this" now modeled as optiontwo (take none -> all to bottom + counter(1/1) on source). Reachable faithfully: decline/whiff -> optiontwo -> counter. Not harness-driven (reveal choice-wall); counter is a proven effect inside a reveal option.)
 '51':  dict(grade='Borderline', manaplus=' kicker {1}{U}', auto=['ifnot paid(kicker) then reveal:cardcounttypeLand optionone name(Put one in hand) target(<upto:1>*|reveal) moveto(hand) optiononeend optiontwo name(Rest to bottom) all(*|reveal) bottomoflibrary optiontwoend revealend else reveal:cardcounttypeLand optionone name(Put two in hand) target(<upto:2>*|reveal) moveto(hand) optiononeend optiontwo name(Rest to bottom) all(*|reveal) bottomoflibrary optiontwoend revealend']),  # Consult the Star Charts (look top X=lands [proven reveal:N]; put 1 in hand, or 2 if kicked [kicker {1}{U} + ifnot paid(kicker) branch]; rest to bottom)
 '56':  dict(grade='Borderline', auto=['convertedcost:highest:artifact:mybattlefield/0 nonstatic']),  # Emissary Escort (+X/0, X=greatest other-artifact MV)
 '86':  dict(grade='Borderline', auto=['moveTo(mylibrary) all(*|myhand) && moveTo(mylibrary) all(*|mygraveyard) && shuffle && draw:7']), # Weftwalking (ETB wheel; free-spell static omitted)
 '157': dict(grade='Borderline', auto=['@movedTo(this|mybattlefield) restriction{deadpermanent}:may target(<upto:1>*[instant;sorcery;manacost<=2]|mygraveyard) moveto(myexile) and!( transforms((,newability[may name(Cast the copy) activate castcard(copied)])) oneshot )!']), # Roving Actuator (Void ETB [deadpermanent ~ approximates "nonland left OR spell warped"]: exile up to 1 instant/sorcery MV<=2 from GY, cast a copy free [castcard(copied)])
 '163': dict(grade='Borderline', auto=['may moveTo(mybattlefield) target(artifact,creature|myhand) and!( transforms((,haste,newability[@movedTo(this|nonbattlezone) from(battlefield):damage:convertedcost all(creature)],newability[@my end:sacrifice])) forever )!']), # Terminal Velocity (may put artifact/creature from hand to battlefield; it gains haste + "LTB: deals damage = its MV to each creature" + "your end step: sacrifice it")
 '168': dict(grade='Borderline', auto=['@movedTo(artifact[-token]|mybattlefield):token(Munitions^Artifact^0/0) and!( transforms((,newability[@movedTo(this|graveyard) from(battlefield):damage:2 anytarget])) forever )!']), # Weapons Manufacturing
 '201': dict(grade='Borderline', auto=['@each my combatbegins:all(creature|mybattlefield) dynamicability<!source power countersoneone!>']), # Ouroboroid (begin combat: put X +1/+1 counters on each creature you control, X = this creature's power)
 '210': dict(grade='Borderline', auto=['@totalcounteradded(1/1) from(creature|mybattlefield) turnlimited:may draw:thatmuch controller']), # Terrasymbiosis (once each turn, when you put one or more +1/+1 counters on your creature, may draw THAT MANY — @totalcounteradded batches a single placement into source->thatmuch; draw:thatmuch is stock. FAITHFUL (was draw:1 approximation).)
 '224': dict(grade='Borderline', auto=[  # Ragost, Deft Gastronaut
   'lord(artifact|mybattlefield) transforms((,addtype(Food),newability[{2}{T}{S}:life:3]))',  # your artifacts are Foods + have "{2},{T},Sac this: gain 3 life"
   '{1}{T}{S(Food|mybattlefield)}:damage:3 all(opponent)',                                      # {1},{T},Sac a Food: 3 dmg to each opponent
   '@each end restriction{compare(lifegain)~morethan~0}:untap all(this)',                        # each end step, if you gained life this turn, untap Ragost
 ]),
 # --- batch 18: control-steal (Act of Treason idiom), X-filter wipe, sunburst (no engine change) ---
 # 161 Systems Override: gain control of target artifact/creature until end of turn, untap it, it gains
 # haste, AND "if it's a Spacecraft, put ten charge counters on it." Charge is a real counter type (see
 # STATION macro). Added via counter(0/0,10,Charge) in the and!-block so it lands on the moved permanent;
 # on a non-Spacecraft charge counters are inert, so adding them unconditionally preserves "if Spacecraft".
 '161': dict(grade='Borderline', target='artifact,creature', auto=['moveto(mybattlefield) and!(counter(0/0,10,Charge) transforms((,newability[@next end:moveTo(previousbattlefield)],newability[untap],haste)) ueot)!']), # Systems Override
 '128': dict(grade='Borderline', auto=['all(creature[toughness<=x]) destroy','life:-x controller','thisforeach(variable{atleast6x}) ability$!name(Reanimate) name(Reanimate) target(creature|graveyard) moveTo(mybattlefield)!$ controller']), # Zero Point Ballad (destroy toughness<=X; lose X life; if X>=6 [atleast6x=1 else 0 via thisforeach gate] reanimate one creature from a graveyard under your control -- approximates "put there this way" as "any graveyard creature", which at resolution is dominated by the ones just destroyed)
 '216': dict(grade='Borderline', auto=['counter(1/1,sunburst)','@attacking:may counter(1/1,-1) target(creature[counter{1/1.1}]|mybattlefield) && counter(1/1,-1) target(creature[counter{1/1.1}]|mybattlefield) && draw:1 && token(Robot^Artifact Creature Robot^2/2)']), # Dyadrine (trample; ETB counters = mana spent [sunburst approx]; on attack, may remove a +1/+1 from each of two of your counter-creatures -> draw and make a 2/2 Robot)
 '222': dict(grade='Borderline', auto=['all(creature) destroy']), # Mutinous Massacre (odd/even selection + mass control-steal -> plain wrath)
 '229': dict(grade='Borderline', target='player', auto=['deplete:lifetotal']), # Space-Time Anomaly (mill = your life total)
 '132': dict(grade='Borderline', target='artifact,creature|mybattlefield', auto=['thisforeach(variable{castx}) ability$!clone(mytgt) and!( transforms((,haste,newability[@next end:sacrifice])) forever )!']), # Devastating Onslaught (create X token copies of target you control [thisforeach(castx) + clone]; each gains haste + sacrifice at next end step)
 # --- batch 20: control aura (Control Magic alias) + aura-granted triggers (teach+transforms) ---
 '82':  dict(grade='Borderline', target='creature,spacecraft', lines=['alias=1194']), # Tractor Beam (gain control of enchanted via Control Magic alias; tap-down omitted)
 '91':  dict(grade='Borderline', target='creature|mybattlefield', auto=['teach(creature) transforms((,newability[@attacking:moveTo(mybattlefield) target(creature|opponentgraveyard)]))','@each my end:ifnot deadpermanent then sacrifice']), # Chorale of the Void (enchanted attacks -> reanimate from opp gy; Void end-step self-sac unless a permanent left play; reanimated-tapped-&-attacking omitted)
 '151': dict(grade='Borderline', target='creature|mybattlefield', auto=['teach(creature) transforms((,newability[@damaged(this):damage:thatmuch opponent]))']), # Pain for All (enchanted reflects damage to each opp; ETB power-blast omitted)
 '145': dict(grade='Borderline', auto=['{T}{S(artifact|myBattlefield)}:moveto(exile) and!( transforms((,canplayfromexile)) ueot )! all(*[zpos=1]|mylibrary)']), # Memorial Vault ({T},Sac artifact: impulse top card; dynamic X=1+MV fixed at 1)
 # --- batch 21: the final 6 via engine subsystems that DO exist (planeswalker, grant-to-target, fight, highest-power, clone) ---
 '2': dict(grade='Borderline', auto=[  # Tezzeret, Cruel Captain -- full planeswalker (planeswalkers.txt template; 0-ability +1/+1 rider & emblem robot-becomes omitted)
   'counter(0/0,4,loyalty)',
   '@movedto(artifact|myBattlefield):counter(0/0,1,Loyalty) all(this)',
   '{C(0/0,0,Loyalty)}:name(0: Untap target artifact or creature) untap target(artifact,creature)',
   '{C(0/0,-3,Loyalty)}:name(-3: Search for an artifact) target(artifact[manacost<=1]|mylibrary) moveto(hand) && shuffle',
   '{C(0/0,-7,Loyalty)}:name(-7: Emblem) emblem transforms((,newability[@each my combatbegins:target(artifact creature|mybattlefield) counter(1/1,3)])) forever dontremove',
 ]),
 '113': dict(grade='Borderline', auto=['{T}:target(creature) transforms((,newability[@damaged(this):draw:thatmuch controller && life:-thatmuch controller])) ueot assorcery']), # Requiem Monolith (grant enrage-draw to target; optional 1 dmg ping omitted)
 '130': dict(grade='Borderline', target='creature', auto=['transforms((,newability[all(this) dynamicability<!powerstrike!>])) oneshot']), # Cut Propulsion (target self-damages = its power; flying-double omitted)
 # 176 Close Encounter: "additional cost: choose a creature you control [or a warped creature card you
 # own in exile]; deal damage equal to its power to target creature." Modeled with the stock one-sided-
 # fight idiom (Pounce/Rabid Bite = dynamicability<!powerstrike!>, borderline.txt:85389/90808): choose a
 # creature you control (outer target), grant it a one-shot that targets a creature and deals its power
 # to it. This RESTORES the choose-your-creature agency the old highest-power proxy dropped. Documented
 # approximations: the "warped creature card you own in exile" power-source option is omitted, and the
 # damage is dealt by the chosen creature rather than by Close Encounter (source attribution only).
 '176': dict(grade='Borderline', auto=['target(creature|mybattlefield) transforms((,newability[name(Close Encounter: deal damage equal to its power) target(creature) dynamicability<!powerstrike!>])) oneshot']), # Close Encounter
 # 69 Moonlit Meditation: Aura. "The first time you would create one or more tokens each turn, instead
 # create that many tokens that are copies of enchanted permanent." Implemented as the NEW engine
 # keyword MOONLIT (AllAbilities.h ATokenCreator::resolve hook): when the aura's controller would make
 # their first token(s) of the turn, the hook re-points the token to the aura's enchanted permanent id
 # so the copies are made instead. first-time-each-turn is enforced (no token entered this turn yet);
 # the "may" is auto-applied (always taken, it is strictly beneficial for the AI).
 '69':  dict(grade='Borderline', target='artifact,creature|mybattlefield', abilities='moonlit'), # Moonlit Meditation
 '182': dict(grade='Borderline', auto=['@targeted(this) from(opponent):target(*|opponentzones) transforms((,newability[pay[[{3}]] name(pay 3 mana) donothing?fizzle])) oneshot','counter(1/1,6)','@movedTo(this|mybattlefield):reveal:6 optionone name(Put lands onto battlefield) target(<anyamount>land|reveal) moveto(mybattlefield) optiononeend optiontwo name(Rest) all(*|reveal) moveto(mylibrary) optiontwoend afterrevealed shuffle afterrevealedend revealend']), # Famished Worldsire (Ward {3} [Frost Titan idiom]; Devour land -> fixed +6/+6 body so the 0/0 survives; ETB look top X=power [reveal:6 fixed to match the fixed-devour body], put any lands onto battlefield, rest shuffled [proven reveal:N]; "tapped" minor-omitted)
}

# --- Warp (EOE keyword): cast cheap from hand for the warp cost; if so, exiled at the next end
# step (gated by the `alternative` prefix, like Dash); recastable from exile for the NORMAL mana
# cost via canplayfromexile. The engine suppresses the cheap warp cost once the card is in exile. ---
WARP_COSTS = {
 '1':'{4}','3':'{1}{W}','4':'{2}{W}','15':'{1}{W}','19':'{W}','23':'{1}{W}','30':'{1}{W}',
 '37':'{1}{W}','44':'{2}{W}','50':'{2}{U}','66':'{2}{U}','72':'{1}{U}','75':'{U}','77':'{1}{U}',
 '78':'{1}{U}','79':'{2}{U}{U}','112':'{1}{B}','118':'{B}','144':'{1}{R}','148':'{2}{R}',
 '153':'{1}{R}','154':'{1}{R}','169':'{R}','175':'{X}{G}','178':'{1}{G}','181':'{1}{G}',
 '187':'{1}{G}','196':'{G}','200':'{2}{G}','223':'{U/R}','235':'{3}',
 '121':'{B}{L:2}',   # Timeline Culler (Warp {B}, Pay 2 life -- {L:2} life extra-cost in the alternative cost, proven by stock Blitz other={2}{B}{B}{L:2}; gy-cast enabled via SCRIPT abilities=canplayfromgraveyard)
}
WARP_RIDER = 'alternative transforms((,newability[@next end:moveto(exile) all(this)])) forever'

def gen_card(c):
    cn = re.sub(r'\D','', c.get('collector_number','')) or '0'
    nm = c.get('name')
    # Reprints that already exist as proven primitives in sets/primitives/mtg.txt:
    # reference them directly (fully Supported, exact working rules) instead of rebuilding.
    if nm in REPRINTS:
        return '\n'.join(['[card]', 'primitive=%s' % nm,
                          'id=%d' % (9050000+int(cn)), 'rarity=%s' % rarity_letter(c), '[/card]'])
    typ, sub = split_type(c.get('type_line',''))
    is_creature = 'Creature' in typ
    is_basic = typ.startswith('Basic Land')
    lines=['[card]']
    lines.append('id=%d' % (9050000+int(cn)))
    lines.append('name=%s' % c.get('name'))
    lines.append('rarity=%s' % rarity_letter(c))
    mc=clean_mana(c.get('mana_cost',''))
    _sc_mana=SCRIPT.get(cn)
    if _sc_mana and _sc_mana.get('manaplus'): mc=(mc or '')+_sc_mana['manaplus']  # additional casting cost, e.g. {S(...)} sacrifice
    if mc: lines.append('mana=%s' % mc)
    lines.append('type=%s' % typ)
    if sub: lines.append('subtype=%s' % sub)
    sc=SCRIPT.get(cn)
    warp=WARP_COSTS.get(cn)
    if is_creature:
        lines.append('power=%s' % (num(c.get('power')) or '0'))
        lines.append('toughness=%s' % (num(c.get('toughness')) or '0'))
    elif sc and sc.get('pt'):   # Spacecraft etc.: carry a printed P/T for when it becomes a creature
        lines.append('power=%s' % sc['pt'][0])
        lines.append('toughness=%s' % sc['pt'][1])
    # supported keyword abilities (detected) + any extra from SCRIPT
    kws=[KW_MAP[k.lower()] for k in c.get('keywords',[]) if k.lower() in KW_MAP]
    if sc and sc.get('abilities'): kws += sc['abilities'].split(',')
    if warp: kws.append('canplayfromexile')   # warp recast happens from exile
    if kws: lines.append('abilities=%s' % ','.join(sorted(set(kws), key=kws.index)))
    ot=oracle_text(c)
    if ot: lines.append('text=%s' % ot)
    # scripted rules
    target_val=other_val=None; autos=[]; raw_lines=[]
    if sc:
        target_val=sc.get('target'); other_val=sc.get('other')
        autos=list(sc.get('auto',[])); raw_lines=list(sc.get('lines',[]))
        grade=sc['grade']
    else:
        all_kw_supported = all(k.lower() in KW_MAP for k in c.get('keywords',[]))
        if is_basic:
            grade='Supported'
        elif is_kw_only(c) and all_kw_supported and (kws or not (c.get('oracle_text') or '').strip()):
            grade='Supported'
        else:
            grade='Unsupported'
    if warp:
        if not other_val: other_val='%s name(Warp)' % warp   # the cheap warp cost (named so the engine can gate it)
        autos.append(WARP_RIDER)
        if grade=='Unsupported': grade='Borderline'
    if target_val: lines.append('target=%s' % target_val)
    if other_val: lines.append('other=%s' % other_val)   # cost mechanics: {convoke}, warp, {kicker ...}, etc.
    for a in autos:
        # affinity(...) reduce(...) is a CASTING-cost reduction: it must be active while the
        # card is in hand (any zone), so the engine's computeNewCost picks it up. Emitting it as
        # auto= (battlefield-only) means it never applies during casting. Route it to anyzone=.
        if 'affinity(' in a and 'reduce(' in a:
            lines.append('anyzone=%s' % a)
        else:
            lines.append('auto=%s' % a)
    for l in raw_lines: lines.append(l)   # raw lines (e.g. anyzone= for CDAs)
    lines.append('grade=%s' % grade)
    lines.append('[/card]')
    return '\n'.join(lines)

# order by collector number
def cn_key(c):
    m=re.sub(r'\D','', c.get('collector_number','')) or '0'
    return int(m)
cards.sort(key=cn_key)

hdr='''[meta]
name=Edge of Eternities
author=battlebowler
orderindex=EOE
year=2025-08-01
total=266
[/meta]

# ============================================================================
# Edge of Eternities (EOE) for Wagic. Card data from Scryfall (set "eoe").
# IDs = 9050000 + collector number. Images (optional) go here as <id>.jpg
# (200x285) + thumbnails/<id>.jpg (45x64).
#
# grade=Supported/Borderline load by default; grade=Unsupported cards are
# SCAFFOLDS (correct stats + oracle text + engine-supported keywords, but their
# rules text is not yet scripted) - they need auto= rules added, then a grade
# bump. New EOE mechanics (Warp, Station, Spacecraft, Void, Planets) need engine
# work and stay Unsupported until then.
# ============================================================================
'''

blocks=[gen_card(c) for c in cards]
with io.open(OUT,'w',encoding='utf-8',newline='\n') as f:
    f.write(hdr+'\n'+'\n\n'.join(blocks)+'\n')

# stats
from collections import Counter
g=Counter()
for c in cards:
    b=gen_card(c)
    m=re.search(r'grade=(\w+)', b); g[m.group(1) if m else 'Supported']+=1  # primitive= reprints have no grade line -> Supported
print('wrote', len(blocks), 'cards to', OUT)
print('grades:', dict(g))
