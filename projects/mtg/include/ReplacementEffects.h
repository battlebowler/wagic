#ifndef _REPLACEMENT_EFFECTS_H_
#define _REPLACEMENT_EFFECTS_H_

#include <list>
using namespace std;
#include "Damage.h"
#include "WEvent.h"
#include "Counters.h"

class TargetChooser;
class MTGAbility;

class ReplacementEffect
{
public:
    virtual WEvent * replace(WEvent * e)
    {
        return e;
    }
    ;
    virtual ~ReplacementEffect() {}
};

class REDamagePrevention: public ReplacementEffect
{
protected:
    MTGAbility * source;
    TargetChooser * tcSource;
    TargetChooser * tcTarget;
    int damage;
    bool oneShot;
    Damage::DamageType typeOfDamage;
    bool reflect;// Comeuppance: when prevention fires, deal the prevented amount back to the source (creature) or the source's controller (noncreature)
public:
    REDamagePrevention(MTGAbility * _source, TargetChooser *_tcSource = NULL, TargetChooser *_tcTarget = NULL,
                       int _damage = -1, bool _oneShot = true, Damage::DamageType typeOfDamage = Damage::DAMAGE_ALL_TYPES, bool _reflect = false);
    WEvent * replace(WEvent *e);
    ~REDamagePrevention();
};

class RECountersPrevention: public ReplacementEffect
{
protected:
    MTGAbility * source;
    MTGCardInstance * cardSource;
    MTGCardInstance * cardTarget;
    TargetChooser * tc;
    Counter * counter;
public:
    RECountersPrevention(MTGAbility * _source, MTGCardInstance * cardSource = NULL,
        MTGCardInstance * cardTarget = NULL, TargetChooser * tc = NULL, Counter * counter = NULL);
    WEvent * replace(WEvent *e);
    ~RECountersPrevention();
};

class REDrawReplacement: public ReplacementEffect
{
protected:
    MTGAbility * source;

public:
    Player * DrawerOfCard;
    MTGAbility * replacementAbility;
    REDrawReplacement(MTGAbility * _source, Player * Drawer = NULL, MTGAbility * replaceWith = NULL);
    WEvent * replace(WEvent *e);
    ~REDrawReplacement();
};
// Batch-aware extra-draw replacement (e.g. Quantum Riddler: "if you would draw one
// or more cards, you draw that many cards plus one instead", gated on hand size).
// Unlike REDrawReplacement this does NOT replace the whole draw; it bumps the event's
// card count by 'extra' once per draw event, so a 3-card draw becomes 3+extra, not doubled.
class REDrawExtra: public ReplacementEffect
{
protected:
    MTGAbility * source;
    Player * drawer;
    int extra;
    int maxHand; // only applies while drawer's hand size <= maxHand; -1 means always
public:
    REDrawExtra(MTGAbility * _source, Player * _drawer, int _extra = 1, int _maxHand = -1);
    WEvent * replace(WEvent *e);
    ~REDrawExtra();
};

class ReplacementEffects
{
public:
    list<ReplacementEffect *> modifiers;
    ReplacementEffects();
    WEvent * replace(WEvent *e);
    int add(ReplacementEffect * re);
    int remove(ReplacementEffect * re);
    ~ReplacementEffects();
};

#endif
