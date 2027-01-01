# -*- coding: utf-8 -*-
# Edge of Eternities: Stellar Sights (EOS) generator. Same pipeline as tools/eoe + tools/eoc.
# EOS is a "masterpiece" bonus sheet: 180 prints -> 45 unique cards, ALL nonbasic-land reprints.
# Card data from Scryfall (set "eos"). IDs = 9052000 + collector number.
#
# 42 of the 45 lands already exist as proven primitives (sets/primitives/mtg.txt + borderline.txt)
# -> emitted as one-line primitive= refs (free, fully-working rules). The 3 that do NOT are scripted
# inline below (keyed by collector number):
#   - #33 Plaza of Heroes   (restricted legendary mana + exile->hexproof/indestructible)
#   - #41 Sunken Citadel     (enters tapped, choose a color, tap for chosen color)
#   - #31 Nesting Grounds    (move-a-counter ability is BLOCKED, same as EOC #67 / EOE Mindslaver —
#                             needs a two-target selector the engine lacks; only its {T}: add {C} is scripted)
import json, io, re, os, glob

SP = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(SP, "..", "..", "bin", "Res", "sets", "EOS", "_cards.dat"))
PRIM = os.path.normpath(os.path.join(SP, "..", "..", "bin", "Res", "sets", "primitives"))
cards = [json.loads(l) for l in io.open(os.path.join(SP, 'all_raw.jsonl'), encoding='utf-8')]

KW_MAP = {
    'flying':'flying','trample':'trample','vigilance':'vigilance','lifelink':'lifelink',
    'deathtouch':'deathtouch','haste':'haste','reach':'reach','first strike':'first strike',
    'double strike':'double strike','defender':'defender','indestructible':'indestructible',
    'flash':'flash','menace':'menace','ward':'ward',
}
EVERGREEN = set(KW_MAP.values())

def clean_mana(mc):
    if not mc: return ''
    out=[]
    for sym in re.findall(r'\{[^}]*\}', mc):
        inner=sym[1:-1].replace('/','')
        if inner=='C': inner='c'
        out.append('{'+inner+'}')
    return ''.join(out)

def split_type(tl):
    tl=tl.split('//')[0].strip()
    if '\u2014' in tl:
        left,right = tl.split('\u2014',1)
        return left.strip(), right.strip()
    return tl.strip(), ''

def num(v):
    if v is None: return None
    m=re.match(r'-?\d+', str(v))
    return m.group(0) if m else '0'

def rarity_letter(c):
    return {'common':'C','uncommon':'U','rare':'R','mythic':'M'}.get(c.get('rarity'),'R')

def oracle_text(c):
    t=c.get('oracle_text','') or ''
    return t.replace('\r','').replace('\n',' -- ')

# Auto-classify reprints against the GOOD primitives DBs only (mtg.txt + borderline.txt) — never
# unsupported.txt, whose entries are broken stubs (e.g. Nesting Grounds' move-counter is stubbed there).
def db_names(fn):
    s=set()
    p=os.path.join(PRIM, fn)
    if os.path.exists(p):
        for line in io.open(p, encoding='utf-8', errors='ignore'):
            line=line.strip()
            if line.startswith('name='): s.add(line[5:].strip().lower())
    return s
GOOD = db_names('mtg.txt') | db_names('borderline.txt')

# Inline scripts for the 3 lands not in the good DB, keyed by collector number.
LEGMANA = ['this(variable{type:legendary:myrestrictedcastingzone}>0) {T}:add{%s}' % col for col in 'wubrg']
SCRIPT = {
    # #33 Plaza of Heroes: {T}: Add {C}. / {T}: any color, spend only to cast a legendary spell
    # (Ally-Encampment restricted-casting-zone idiom, one gated ability per color). / {T}: any color
    # "among legendary permanents you control" (approximated as any-color gated on controlling a
    # legendary permanent — the exact color-set-of-your-legends isn't expressible). / {3},{T}, exile
    # this: target legendary creature gains hexproof + indestructible ueot (exile modeled at resolution).
    '33': dict(grade='Borderline', auto=['{T}:add{c}'] + LEGMANA + [
        'this(variable{type:legendary:mybattlefield}>0) {T}:_MANAOFANYCOLOR_',
        '{3}{T}:target(legendary creature) transforms((,hexproof,indestructible)) ueot && moveto(exile) all(this)']),
    # #41 Sunken Citadel: enters tapped; "as it enters choose a color" + "tap for the chosen color" is
    # modeled as choose-at-tap (activatechooseacolor), one or two mana. The "spend the double mana only
    # to activate land abilities" restriction is not expressible and is dropped (documented).
    '41': dict(grade='Borderline', auto=['tap(noevent)',
        '{T}:activatechooseacolor add{chosencolor} activatechooseend',
        '{T}:activatechooseacolor add{chosencolor} add{chosencolor} activatechooseend']),
    # #31 Nesting Grounds: {T}: Add {C} is scripted; the "{1},{T}: move a counter from target permanent
    # onto a second target permanent" is BLOCKED — identical two-target move-counter mechanic to EOC #67
    # (the engine has no two-target selector and wipes counters on leave). Documented, not faked.
    '31': dict(grade='Borderline', auto=['{T}:add{c}']),
}

def gen_card(c):
    cn = re.sub(r'\D','', c.get('collector_number','')) or '0'
    nm = c.get('name')
    sc = SCRIPT.get(cn)
    if nm.lower() in GOOD and not sc:
        return '\n'.join(['[card]', 'primitive=%s' % nm,
                          'id=%d' % (9052000+int(cn)), 'rarity=%s' % rarity_letter(c), '[/card]'])
    typ, sub = split_type(c.get('type_line',''))
    lines=['[card]', 'id=%d' % (9052000+int(cn)), 'name=%s' % nm, 'rarity=%s' % rarity_letter(c)]
    mc=clean_mana(c.get('mana_cost',''))
    if mc: lines.append('mana=%s' % mc)
    lines.append('type=%s' % typ)
    if sub: lines.append('subtype=%s' % sub)
    ot=oracle_text(c)
    if ot: lines.append('text=%s' % ot)
    if sc:
        for a in sc.get('auto',[]): lines.append('auto=%s' % a)
        for l in sc.get('lines',[]): lines.append(l)
        grade=sc['grade']
    else:
        grade='Unsupported'
    lines.append('grade=%s' % grade)
    lines.append('[/card]')
    return '\n'.join(lines)

def cn_key(c):
    return int(re.sub(r'\D','', c.get('collector_number','')) or '0')
cards.sort(key=cn_key)
seen=set(); uniq=[]
for c in cards:
    if c.get('name') in seen: continue
    seen.add(c.get('name')); uniq.append(c)
cards=uniq

hdr='''[meta]
name=Edge of Eternities: Stellar Sights
author=battlebowler
orderindex=EOS
year=2025-08-01
total=%d
[/meta]

# ============================================================================
# Edge of Eternities: Stellar Sights (EOS) for Wagic. Card data from Scryfall (set "eos").
# IDs = 9052000 + collector number. A masterpiece bonus sheet of 45 nonbasic-land reprints.
# 42 are referenced by primitive= (proven rules from the primitives DB); 3 are scripted inline.
# ============================================================================
''' % len(cards)

blocks=[gen_card(c) for c in cards]
with io.open(OUT,'w',encoding='utf-8',newline='\n') as f:
    f.write(hdr+'\n'+'\n\n'.join(blocks)+'\n')

from collections import Counter
g=Counter()
for c in cards:
    b=gen_card(c)
    if 'primitive=' in b: g['Supported(primitive)']+=1
    else:
        m=re.search(r'grade=(\w+)', b); g[m.group(1) if m else '?']+=1
print('wrote', len(blocks), 'cards to', OUT)
print('grades:', dict(g))
