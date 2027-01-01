# -*- coding: utf-8 -*-
# Static faithfulness audit for EOE: compares each card's printed oracle text to its DSL
# (auto/abilities/target), flagging cards whose text implies a game mechanic the DSL does not
# implement. This is the metric we've been chasing. It catches MISSING mechanics (stubs, omitted
# clauses) with high confidence; it CANNOT catch subtly-wrong implementations, so the "faithful"
# number it prints is an UPPER BOUND on true word-for-word faithfulness (behavioral testing is the
# only way to confirm the rest). Durable location (generator dir), not scratchpad, so it survives.
#
# Usage: python audit.py          -> summary + flagged list with reasons
#        python audit.py -v        -> also print each flagged card's oracle text + DSL
import re, sys, os

DAT = os.path.join(os.path.dirname(__file__), "..", "..", "bin", "Res", "sets", "EOE", "_cards.dat")
# fall back to the absolute known path
if not os.path.exists(DAT):
    DAT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "bin", "Res", "sets", "EOE", "_cards.dat")

def load():
    cards=[]
    cur=None
    for raw in open(DAT, encoding="utf-8", errors="replace"):
        ln=raw.rstrip("\n")
        if ln.strip()=="[card]":
            cur={"auto":[]}; cards.append(cur); continue
        if cur is None: continue
        if "=" in ln:
            k,_,v=ln.partition("=")
            k=k.strip()
            if k=="auto": cur["auto"].append(v)
            else: cur[k.strip()]=v
    return [c for c in cards if c.get("id")]

def strip_reminder(t):
    # remove (parenthetical reminder text) which repeats mechanics and causes false matches
    return re.sub(r"\([^()]*\)", " ", t)

# Each check: (name, oracle-text regex that means "this mechanic is printed",
#              dsl-predicate that means "the DSL implements it").
# Only HIGH-SIGNAL mechanics (missing => card provably not faithful). Tuned to the prior audit.
def dsl_has(dsl, *subs): return any(s in dsl for s in subs)

# High-PRECISION checks: oracle names a mechanic, DSL has NO token/keyword that could implement it.
# Predicates accept every known implementation form (literal token, keyword, cost-syntax, condition,
# dynamicability, hook-keyword) so a present-but-non-literal implementation does NOT false-flag.
# The "trigger"/@ presence check is DELIBERATELY DROPPED (bare-ETB autos and keyword mechanics don't
# use @, so it was ~40 false positives); an omitted trigger is still caught via its missing EFFECT below.
CHECKS = [
    ("draw",        re.compile(r"\bdraws?\b[^.]*\bcards?\b"),              lambda d: dsl_has(d,"draw")),
    ("destroy",     re.compile(r"\bdestroys?\b"),                         lambda d: dsl_has(d,"destroy","moveto(exile","sacrifice")),
    ("exile",       re.compile(r"\bexiles?\b"),                           lambda d: dsl_has(d,"exile","{e(","forsrc","oblivion")),
    ("token",       re.compile(r"\bcreates?\b[^.]*\btoken|\btokens?\b"),  lambda d: dsl_has(d,"token(","clone","castcard","tokenizer","moonlit","_lander_","lander^","robot^","incubat","treasure","map^","clue")),
    ("damage",      re.compile(r"\bdeals?\b[^.]*\bdamage\b"),             lambda d: dsl_has(d,"damage","_fight_","powerstrike","fight")),
    ("lifegain",    re.compile(r"\bgains?\b[^.]*\blife\b"),               lambda d: dsl_has(d,"life:","lifeset","lifeloss")),
    ("lifeloss",    re.compile(r"\b(loses?|lose)\b[^.]*\blife\b"),        lambda d: dsl_has(d,"life:","lifeset")),
    ("mill",        re.compile(r"\bmills?\b|puts?[^.]*top[^.]*library[^.]*graveyard"), lambda d: dsl_has(d,"deplete")),
    ("counterspell",re.compile(r"\bcounter\b[^.]*\b(spell|ability)\b"),   lambda d: dsl_has(d,"fizzle","paidmana","counter(0/0.0")),
    ("placecounter",re.compile(r"\b(put|puts|with|enters? with|distribute|another)\b[^.]{0,45}?\+?1?/?\+?1? ?(counters?)\b|counters? equal to"),
                                                                           lambda d: dsl_has(d,"counter(","counterizer","bioengineer","countersoneone","dynamicability","counter{","counteradded")),
]

# Warp/alternative-cost cards: the printed warp ability is the set mechanic; the card ALSO has its
# normal rules text. If the DSL's only non-structural content is the warp stub, the real abilities
# are missing (the exact systematic gap the prior audit found). Detect: card has warp alt-cost but
# its auto lines are empty or every auto is a warp-structural token.
WARP_STRUCT = ("alternative","canplayfromexile","canplayfromgraveyard","warp","moveto(exile) all(this)")
def warp_stub(c, dsl):
    text=strip_reminder(c.get("text","")).lower()
    is_warp = ("warp" in c.get("abilities","").lower()) or ("warp" in text and "warp" in dsl)
    if not is_warp: return False
    # does the oracle have an ability beyond "warp {cost}" and vanilla keywords?
    # crude: remove the word 'warp' + a following cost, and any plain keyword list; is there a verb left?
    body = re.sub(r"warp\s*\{[^}]*\}", " ", text)
    has_real_ability = bool(re.search(r"\b(when|whenever|at the beginning|draw|destroy|exile|create|deals?|gains?|loses?|target|sacrifice|return|counter|\{[^}]*\}\s*:)\b", body))
    if not has_real_ability: return False  # legit vanilla+warp
    # is there a non-warp-structural auto token?
    real_auto=False
    for a in c["auto"]:
        al=a.lower()
        stripped=al
        for w in WARP_STRUCT: stripped=stripped.replace(w," ")
        if re.search(r"[a-z]", re.sub(r"[\s{}().,|^*:/\d+\-]", "", stripped)):
            real_auto=True; break
    return not real_auto

def main():
    verbose = "-v" in sys.argv
    cards=load()
    flagged={}  # id -> list of reasons
    for c in cards:
        cid=c["id"]; name=c.get("name","?")
        text=strip_reminder(c.get("text","")).lower()
        # DSL = every non-metadata field (auto lines + abilities/target/manaplus + raw anyzone/lines emits
        # like cdaactive dynamic P/T), so cards scripted via raw emits don't false-flag.
        META={"id","name","rarity","mana","type","subtype","grade","text","power","toughness","setid","color","primitive"}
        dsl=(" ".join(c["auto"])+" "+" ".join(str(v) for k,v in c.items() if k not in META and k!="auto")).lower()
        reasons=[]
        # vanilla / keyword-only cards match none of the CHECKS below, so they correctly pass.
        for nm,rx,pred in CHECKS:
            if rx.search(text) and not pred(dsl):
                reasons.append(nm)
        if warp_stub(c,dsl):
            reasons.append("warp-stub(real abilities missing)")
        if reasons:
            flagged[cid]=(name,reasons)
    total=len(cards)
    nf=len(flagged)
    print("EOE static faithfulness audit")
    print("  cards in _cards.dat:            ", total)
    print("  FLAGGED (missing a printed mechanic):", nf)
    print("  passes static audit (upper bound on faithful):", total-nf)
    print()
    for cid in sorted(flagged, key=lambda x:int(x)-9050000 if x.isdigit() else 0):
        name,reasons=flagged[cid]
        coll=int(cid)-9050000 if cid.isdigit() else cid
        print(f"  #{coll:<3} {name:<34} -> {', '.join(reasons)}")
        if verbose:
            c=[x for x in cards if x['id']==cid][0]
            print("        text:", c.get("text","")[:200])
            print("        dsl :", (" | ".join(c['auto']) or "(no auto)")[:200], "| ab=",c.get("abilities",""))

if __name__=="__main__":
    main()
