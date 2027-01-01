# -*- coding: utf-8 -*-
# Edge of Eternities Commander (EOC) generator. Same pipeline as tools/eoe/gen.py.
# Card data from Scryfall (set "eoc"). IDs = 9051000 + collector number.
import json, io, re, os

SP = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(SP, "..", "..", "bin", "Res", "sets", "EOC", "_cards.dat"))
cards = [json.loads(l) for l in io.open(os.path.join(SP, 'all_raw.jsonl'), encoding='utf-8')]

# Wagic-supported keyword abilities that map 1:1 from Scryfall's `keywords`.
KW_MAP = {
    'flying':'flying','trample':'trample','vigilance':'vigilance','lifelink':'lifelink',
    'deathtouch':'deathtouch','haste':'haste','reach':'reach','first strike':'first strike',
    'double strike':'double strike','defender':'defender','indestructible':'indestructible',
    'flash':'flash','infect':'infect','wither':'wither','shadow':'shadow','fear':'fear',
    'intimidate':'intimidate','exalted':'exalted','persist':'persist','changeling':'changeling',
    'horsemanship':'horsemanship','flanking':'flanking','shroud':'shroud','menace':'menace',
    'ward':'ward','deathtouch':'deathtouch',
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
    tl=tl.split('//')[0].strip()                  # ignore back faces
    if '\u2014' in tl:
        left,right = tl.split('\u2014',1)
        return left.strip(), right.strip()
    return tl.strip(), ''

def num(v):
    if v is None: return None
    m=re.match(r'-?\d+', str(v))
    return m.group(0) if m else '0'

def rarity_letter(c):
    if 'Land' in c.get('type_line','') and 'Creature' not in c.get('type_line',''):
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

# EOC reprints that already exist as proven primitives in sets/primitives/mtg.txt or
# borderline.txt -> reference them directly (fully working rules) instead of rebuilding.
# (140 cards; auto-classified against the primitives DB. "Lux Artillery" exists only in
#  unsupported.txt so it is scripted inline below, not referenced here.)
REPRINTS = {
    'Adarkar Wastes', 'Aftermath Analyst', 'Alibou, Ancient Witness',
    'Ancient Den', 'Angel of the Ruins', 'Arcane Signet',
    'Astral Cornucopia', 'Augur of Autumn', 'Battlefield Forge',
    'Beast Within', 'Binding the Old Gods', 'Blasphemous Act',
    'Bojuka Bog', 'Buried Ruin', 'Cabaretti Courtyard',
    'Canyon Slough', 'Cascade Bluffs', 'Centaur Vinecrasher',
    'Chain Reaction', 'Chaos Warp', 'Chrome Host Seedshark',
    'Cinder Glade', 'Clifftop Retreat', 'Cloud Key',
    'Command Tower', 'Coretapper', 'Crystalline Crawler',
    'Cultivate', 'Cyberdrive Awakener', 'Dakmor Salvage',
    'Darksteel Reactor', 'Deepglow Skate', 'Dispatch',
    'Empowered Autogenerator', 'Emry, Lurker of the Loch', 'Enthusiastic Mechanaut',
    'Escape Tunnel', 'Escape to the Wilds', 'Etched Oracle',
    'Etherium Sculptor', 'Everflowing Chalice', 'Evolving Wilds',
    'Exotic Orchard', 'Experimental Augury', 'Fabled Passage',
    'Farseek', 'Formless Genesis', 'Fumigate',
    'Gaze of Granite', 'Glacial Fortress', 'God-Eternal Bontu',
    'Golem Foundry', 'Great Furnace', 'Groundskeeper',
    'Hammer of Purphoros', 'Hangarback Walker', 'Harrow',
    'Infernal Grasp', 'Irrigated Farmland', 'Jhoira, Weatherlight Captain',
    'Juri, Master of the Revue', 'Kappa Cannoneer', "Karn's Bastion",
    'Karplusan Forest', 'Korvold, Fae-Cursed King', 'Llanowar Wastes',
    'Lonely Sandbar', 'Lux Cannon', 'Maestros Theater',
    'Mayhem Devil', 'Mazirek, Kraul Death Priest', 'Mindless Automaton',
    'Moraug, Fury of Akoum', 'Mountain Valley', "Multani, Yavimaya's Avatar",
    'Myriad Landscape', 'Mystic Monastery', "Nature's Lore",
    "Night's Whisper", 'Omnath, Locus of Rage', 'Oracle of Mul Daya',
    'Organic Extinction', 'Pentad Prism', 'Pest Infestation',
    'Phyrexian Metamorph', 'Pull from Tomorrow', 'Putrefy',
    'Rakdos Charm', 'Rampaging Baloths', 'Razortide Bridge',
    'Riveteers Overlook', 'Rocky Tar Pit', 'Roiling Regrowth',
    'Rugged Prairie', 'Rustvale Bridge', 'Satyr Wayfinder',
    'Seat of the Synod', 'Secluded Steppe', 'Sheltered Thicket',
    'Shivan Reef', 'Silverbluff Bridge', 'Skycloud Expanse',
    'Skyshroud Claim', 'Smoldering Marsh', 'Sol Ring',
    'Soul of Windgrace', 'Soul-Guide Lantern', 'Spire of Industry',
    'Splendid Reclamation', 'Springbloom Druid', 'Sprouting Goblin',
    'Steel Overseer', 'Sulfur Falls', 'Sulfurous Springs',
    'Swan Song', 'Swords to Plowshares', 'Tear Asunder',
    'Tekuthal, Inquiry Dominus', 'Temple of Enlightenment', 'Temple of Epiphany',
    'Temple of Triumph', 'Terramorphic Expanse', "Tezzeret's Gambit",
    'The Gitrog Monster', 'The Mycosynth Gardens', 'Thirst for Knowledge',
    'Thought Monitor', 'Threefold Thunderhulk', 'Thrummingbird',
    'Tireless Tracker', 'Titan Forge', 'Titania, Protector of Argoth',
    'Twilight Mire', 'Universal Surveillance', 'Uurg, Spawn of Turg',
    'Viridescent Bog', 'Wake the Past', 'Wastes',
    "Windgrace's Judgment", 'World Breaker',
}

# --- Reusable EOE-mechanic idioms (the engine hooks already shipped with EOE) -----------------
# EOE "Lander" token (EOC has land-fetch landers too). Mirrors the proven _CLUE_ macro; the granted
# fetch uses notaTarget (a search is not targeted) so mid-resolution token creation never leaks a
# land-selection prompt. See tools/eoe/gen.py for the full rationale.
LANDER = ('token(Lander^Lander Artifact^0/0) and!( transforms((,newability'
          '[{2}{T}{S}:notaTarget(land[basic]|myLibrary) moveTo(myBattlefield)])) forever )!')

# EOE "Station" (Spacecraft): tap ANOTHER creature you control (sorcery speed) to add charge
# counters equal to its power; becomes an Artifact Creature at a charge threshold (Impending idiom).
STATION = '{T(other creature|mybattlefield)}:counter(0/0,storedpower,Charge) assorcery'
def BECOMES(x): return 'this(counter{0/0.1.Charge}>=%d) becomes(Artifact Creature)' % x

# ---- hand-scripted rules, MERGED onto the auto-generated stats ---------------
# keyed by collector number. Provides: target (optional), auto (list), abilities (optional,
# adds to detected keywords), manaplus (additional casting cost), pt (printed P/T for Spacecraft),
# lines (raw extra lines), and grade. Empty to start: every fresh card emits as a correct-stats
# SCAFFOLD (grade=Unsupported unless vanilla/keyword-only) until its rules are scripted.
SCRIPT = {
 # ===== Spacecraft (Station) — reuse the EOE STATION/BECOMES idioms =====
 # #1 Hearthhull, the Worldseed (6/7, becomes creature at 8+). 8+ keywords go in abilities= (inert
 # until it is a creature, which happens exactly at 8+). 2+ activated: {1},{T},Sac a land: draw two
 # (+ "play an additional land this turn" via maxPlay ueot). Sac-a-land -> each opp loses 2.
 '1': dict(grade='Borderline', pt=('6','7'), abilities='flying,vigilance,haste',
           auto=[STATION, BECOMES(8),
                 'this(counter{0/0.1.Charge}>=2) {1}{T}{S(land|mybattlefield)}:draw:2 && maxPlay(land)+1 ueot',
                 '@sacrificed(land|mybattlefield):life:-2 opponent']),
 # #2 Inspirit, Flagship Vessel (5/5, becomes at 8+). 1+ begin-combat: two charge counters on up to
 # one other target artifact (the "+1/+1 OR two charge" modal simplified to two charge — the charge
 # choice is what advances an artifacts/Spacecraft deck; +1/+1 only matters once it is a creature).
 # 8+ other artifacts you control gain indestructible + hexproof (lord-granted keywords).
 '2': dict(grade='Borderline', pt=('5','5'), abilities='flying',
           auto=[STATION, BECOMES(8),
                 'this(counter{0/0.1.Charge}>=1) @my combatbegins:may counter(0/0,2,Charge) target(<upto:1>other artifact|mybattlefield)',
                 'this(counter{0/0.1.Charge}>=8) lord(other artifact|mybattlefield) indestructible',
                 'this(counter{0/0.1.Charge}>=8) lord(other artifact|mybattlefield) hexproof']),
 # #7 Uthros Research Craft (0/8, becomes at 12+). 3+ cast an artifact spell -> draw + charge.
 # ("+1/+0 per artifact you control" self-pump omitted for now — documented.)
 '7': dict(grade='Borderline', pt=('0','8'), abilities='flying',
           auto=[STATION, BECOMES(12),
                 'this(counter{0/0.1.Charge}>=3) @movedTo(artifact|mystack):draw:1 && counter(0/0,1,Charge) all(this)']),
 # #14 Exploration Broodship (4/4, becomes at 8+). 3+ play an additional land each of your turns.
 # (8+ "once/turn cast a permanent from GY by sacrificing a land" omitted for now — documented.)
 '14': dict(grade='Borderline', pt=('4','4'), abilities='flying',
           auto=[STATION, BECOMES(8),
                 'this(counter{0/0.1.Charge}>=3) maxPlay(land)+1']),
 # ===== non-Spacecraft commanders =====
 # #3 Kilo, Apogee Mind (3/3, haste auto-detected): becomes tapped -> proliferate.
 '3': dict(grade='Borderline', auto=['@tapped(this):_PROLIFERATE_']),
 # #4 Szarel, Genesis Shepherd (2/5, flying auto): play lands from your graveyard; when you sacrifice
 # another nontoken permanent on your turn, put +1/+1 counters equal to Szarel's power on up to one
 # other target creature (dynamicability source power -> countersoneone, proven by EOE Ouroboroid).
 '4': dict(grade='Borderline', auto=[
           'lord(land|mygraveyard) canPlayFromGraveyard',
           '@sacrificed(*[-token]|mybattlefield) myturnonly:target(<upto:1>other creature|mybattlefield) dynamicability<!source power countersoneone!>']),
 # #19 Surge Conductor (3/2): whenever another nontoken artifact you control enters, proliferate.
 '19': dict(grade='Borderline', auto=['@movedTo(other artifact[-token]|mybattlefield):_PROLIFERATE_']),
 # ===== other new creatures/artifacts =====
 # #5 Patrolling Peacemaker (0/0): enters with two +1/+1 counters. (The "opponent commits a crime ->
 # proliferate" trigger is omitted — no stock "crime" idiom; documented.)
 '5':  dict(grade='Borderline', auto=['counter(1/1,2)']),
 # #13 Baloth Prime (10/10): enters tapped with six stun counters; when you sacrifice a land, create a
 # 4/4 green Beast and untap this (the token's "tapped" is omitted); {4}, Sac a land: gain 2 life.
 '13': dict(grade='Borderline', auto=['tap(noevent)', 'counter(0/0,6,Stun)',
            '@sacrificed(land|mybattlefield):token(Beast^Creature Beast^4/4^green) && untap all(this)',
            '{4}{S(land|mybattlefield)}:life:2 controller']),
 # #15 Horizon Explorer (2/4): whenever you attack a player, create a Lander. ("Lands you control
 # enter untapped" static omitted — most lands already enter untapped; documented.)
 '15': dict(grade='Borderline', auto=['@attacking:'+LANDER]),
 # #16 Scouring Swarm (1/1 flying): when you sacrifice a land, if 7+ land cards are in your graveyard
 # create a copy of this, otherwise a 1/1 black flying Insect. (The copy's "tapped" is omitted.)
 '16': dict(grade='Borderline', auto=['@sacrificed(land|mybattlefield):if type(land|mygraveyard)~morethan~6 then clone(this) else token(Insect^Creature Insect^1/1^black^flying)']),
 # ===== lands =====
 # #20 Eumidian Hatchery: {T}, Pay 1 life: add {B} + a hatchling counter; when it dies, make a 1/1
 # black flying Insect per hatchling counter.
 '20': dict(grade='Borderline', auto=['{T}{l:1}:add{B} && counter(0/0,1,hatchling) all(this)',
            '@movedTo(this|graveyard) from(mybattlefield):thisforeach(counter{0/0.1.hatchling}) token(Insect^Creature Insect^1/1^black^flying)']),
 # #21 Festering Thicket / #22 Glittering Massif: dual taplands (mana auto-derived from the basic land
 # subtype) with Cycling {2}. enters tapped = tap(noevent); cycling via autohand __CYCLING__.
 '21': dict(grade='Borderline', abilities='cycling', auto=['tap(noevent)'], lines=['autohand=__CYCLING__({2})']),
 '22': dict(grade='Borderline', abilities='cycling', auto=['tap(noevent)'], lines=['autohand=__CYCLING__({2})']),
 # #23 Radiant Summit / #24 Vernal Fen: dual lands that enter tapped unless you control 2+ basics
 # (stock Canopy Vista / Cinder Glade idiom).
 '23': dict(grade='Borderline', auto=['if type(land[basic]|mybattlefield)~lessthan~2 then tap(noevent)']),
 '24': dict(grade='Borderline', auto=['if type(land[basic]|mybattlefield)~lessthan~2 then tap(noevent)']),
 # #6 Insight Engine: {2},{T}: put a charge counter on this, then draw a card for each charge counter
 # on it (draw-per-counter via thisforeach, proven stock idiom).
 '6':  dict(grade='Borderline', auto=['{2}{T}:counter(0/0,1,Charge) all(this) && thisforeach(counter{0/0.1.Charge}) draw:1 controller']),
 # #18 Solar Array: {T}: add one mana of any color. (The "next artifact spell you cast this turn gains
 # sunburst" rider is omitted — no stock static-grant idiom for it; documented.)
 '18': dict(grade='Borderline', auto=['{T}:_MANAOFANYCOLOR_']),
}

# EOC has no Warp cards; machinery kept inert for structural parity with the EOE generator.
WARP_COSTS = {}
WARP_RIDER = 'alternative transforms((,newability[@next end:moveto(exile) all(this)])) forever'

def gen_card(c):
    cn = re.sub(r'\D','', c.get('collector_number','')) or '0'
    nm = c.get('name')
    # Reprints that already exist as proven primitives: reference them directly.
    if nm in REPRINTS:
        return '\n'.join(['[card]', 'primitive=%s' % nm,
                          'id=%d' % (9051000+int(cn)), 'rarity=%s' % rarity_letter(c), '[/card]'])
    typ, sub = split_type(c.get('type_line',''))
    is_creature = 'Creature' in typ
    is_basic = typ.startswith('Basic Land')
    lines=['[card]']
    lines.append('id=%d' % (9051000+int(cn)))
    lines.append('name=%s' % c.get('name'))
    lines.append('rarity=%s' % rarity_letter(c))
    mc=clean_mana(c.get('mana_cost',''))
    _sc_mana=SCRIPT.get(cn)
    if _sc_mana and _sc_mana.get('manaplus'): mc=(mc or '')+_sc_mana['manaplus']
    if mc: lines.append('mana=%s' % mc)
    lines.append('type=%s' % typ)
    if sub: lines.append('subtype=%s' % sub)
    sc=SCRIPT.get(cn)
    warp=WARP_COSTS.get(cn)
    if is_creature:
        lines.append('power=%s' % (num(c.get('power')) or '0'))
        lines.append('toughness=%s' % (num(c.get('toughness')) or '0'))
    elif sc and sc.get('pt'):   # Spacecraft: carry a printed P/T for when it becomes a creature
        lines.append('power=%s' % sc['pt'][0])
        lines.append('toughness=%s' % sc['pt'][1])
    kws=[KW_MAP[k.lower()] for k in c.get('keywords',[]) if k.lower() in KW_MAP]
    if sc and sc.get('abilities'): kws += sc['abilities'].split(',')
    if warp: kws.append('canplayfromexile')
    if kws: lines.append('abilities=%s' % ','.join(sorted(set(kws), key=kws.index)))
    ot=oracle_text(c)
    if ot: lines.append('text=%s' % ot)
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
        if not other_val: other_val='%s name(Warp)' % warp
        autos.append(WARP_RIDER)
        if grade=='Unsupported': grade='Borderline'
    if target_val: lines.append('target=%s' % target_val)
    if other_val: lines.append('other=%s' % other_val)
    for a in autos:
        if 'affinity(' in a and 'reduce(' in a:
            lines.append('anyzone=%s' % a)
        else:
            lines.append('auto=%s' % a)
    for l in raw_lines: lines.append(l)
    lines.append('grade=%s' % grade)
    lines.append('[/card]')
    return '\n'.join(lines)

# order by collector number, then dedupe by name (drops the 20 alt-art prints of the new cards,
# keeping the lowest collector number). 191 raw prints -> 171 unique playable cards.
def cn_key(c):
    m=re.sub(r'\D','', c.get('collector_number','')) or '0'
    return int(m)
cards.sort(key=cn_key)
seen=set(); uniq=[]
for c in cards:
    if c.get('name') in seen: continue
    seen.add(c.get('name')); uniq.append(c)
cards=uniq

hdr='''[meta]
name=Edge of Eternities Commander
author=battlebowler
orderindex=EOC
year=2025-08-01
total=%d
[/meta]

# ============================================================================
# Edge of Eternities Commander (EOC) for Wagic. Card data from Scryfall (set "eoc").
# IDs = 9051000 + collector number. Images (optional) go here as <id>.jpg
# (200x285) + thumbnails/<id>.jpg (45x64).
#
# 140 reprints are referenced by primitive= (proven rules from the primitives DB).
# 31 cards are EOC-exclusive or new-to-Wagic and are scripted inline below.
# grade=Supported/Borderline load by default; grade=Unsupported cards are
# SCAFFOLDS (correct stats + oracle text + engine-supported keywords, rules not
# yet scripted). EOC reuses the EOE engine mechanics (Station/Spacecraft, Landers).
# ============================================================================
''' % len(cards)

blocks=[gen_card(c) for c in cards]
with io.open(OUT,'w',encoding='utf-8',newline='\n') as f:
    f.write(hdr+'\n'+'\n\n'.join(blocks)+'\n')

from collections import Counter
g=Counter()
for c in cards:
    b=gen_card(c)
    m=re.search(r'grade=(\w+)', b); g[m.group(1) if m else 'Supported(primitive)']+=1
print('wrote', len(blocks), 'cards to', OUT)
print('grades:', dict(g))
