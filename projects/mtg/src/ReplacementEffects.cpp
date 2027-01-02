#include "PrecompiledHeader.h"

#include "ReplacementEffects.h"
#include "MTGCardInstance.h"
#include "TargetChooser.h"
#include "AllAbilities.h"

REDamagePrevention::REDamagePrevention(MTGAbility * source, TargetChooser *tcSource, TargetChooser *tcTarget, int damage,
                bool oneShot, Damage::DamageType typeOfDamage, bool _reflect) :
    source(source), tcSource(tcSource), tcTarget(tcTarget), damage(damage), oneShot(oneShot), typeOfDamage(typeOfDamage), reflect(_reflect)
{
}

//Comeuppance: queue the prevented amount back at the damage's source. Creature source -> damage that creature;
//noncreature source -> damage the source's controller. Queued on the stack layer (not resolved synchronously)
//to avoid re-entering damage resolution from inside a replacement effect.
static void reflectPreventedDamage(MTGAbility * ab, Damage * d)
{
    if (!ab || !ab->source || !d || !d->source || d->damage <= 0) return;
    MTGCardInstance * src = d->source;
    Damageable * rt = src->isCreature() ? (Damageable *) src : (Damageable *) src->controller();
    if (!rt) return;
    GameObserver * g = ab->source->getObserver();
    if (g && g->mLayers && g->mLayers->stackLayer())
        g->mLayers->stackLayer()->addDamage(ab->source, rt, d->damage);
}

WEvent * REDamagePrevention::replace(WEvent *event)
{
    if (!event) return event;
    if (!damage) return event;
    WEventDamage * e = dynamic_cast<WEventDamage*> (event);
    if (!e) return event;
    Damage *d = e->damage;
    if (d->typeOfDamage != typeOfDamage && typeOfDamage != Damage::DAMAGE_ALL_TYPES) return event;
    if ((!tcSource || tcSource->canTarget(d->source)) && (!tcTarget || tcTarget->canTarget(d->target)))
    {
        if (damage == -1)
        {
            if (reflect) reflectPreventedDamage(source, d);// Comeuppance: deal the prevented amount back before zeroing it
            d->damage = 0;
            delete event;
            if (oneShot) damage = 0;
            return NULL;
        }
        if (damage >= d->damage)
        {
            damage -= d->damage;
            d->damage = 0;
            delete event;
            return NULL;
        }
        d->damage -= damage;
        damage = 0;
        delete event;
        WEventDamage* newEvent = NEW WEventDamage(d);
        return newEvent;
    }
    return event;
}
REDamagePrevention::~REDamagePrevention()
{
    SAFE_DELETE(tcSource);
    SAFE_DELETE(tcTarget);
}
//counters replacement effect///////////////////
RECountersPrevention::RECountersPrevention(MTGAbility * source, MTGCardInstance * cardSource,
    MTGCardInstance * cardTarget, TargetChooser * tc, Counter * counter) :
    source(source), cardSource(cardSource), cardTarget(cardTarget), tc(tc), counter(counter)
{
}

WEvent * RECountersPrevention::replace(WEvent *event)
{
    if (!event) return event;
    WEventCounters * e = dynamic_cast<WEventCounters*> (event);
    if (!e) return event;
    MTGCardInstance * target = e->targetCard;
    if (target)
    {
        if (target == cardSource || (tc && tc->canTarget(target)))
        {
            // counter == NULL means "any counter"
            if (!counter)
                return NULL;

            if (e->power == counter->power && e->toughness == counter->toughness && e->name == counter->name)
                return NULL;
        }
    }
    return event;
}

RECountersPrevention::~RECountersPrevention()
{
    SAFE_DELETE(tc);
}
////--draw replacement---------------------
REDrawReplacement::REDrawReplacement(MTGAbility * source, Player * Drawer, MTGAbility * replaceWith) :
    source(source), DrawerOfCard(Drawer),replacementAbility(replaceWith)
{
}

WEvent * REDrawReplacement::replace(WEvent *event)
{
    if (!event) return event;
    WEventDraw * e = dynamic_cast<WEventDraw*> (event);
    if (!e) return event;
    if (DrawerOfCard != e->player) return event;
    if(!replacementAbility) return event;
    //check for dredge
    TargetChooserFactory tf(e->player->getObserver());
    TargetChooser * tcb = NULL;
    tcb = tf.createTargetChooser("dredgeable",source->source);
    tcb->targetter = NULL;
    if(tcb->validTargetsExist())
    {
        if(e->player == DrawerOfCard && e->player == source->source->controller())
        {
            SAFE_DELETE(tcb);
            return event;
        }
    }
    SAFE_DELETE(tcb);

    vector<MTGAbility*>selection;
    //look for other draw replacement effects
    list<ReplacementEffect *>::iterator it;
    GameObserver * game = source->source->getObserver();
    if(replacementAbility->source->controller() == DrawerOfCard)
    for (it = game->replacementEffects->modifiers.begin(); it != game->replacementEffects->modifiers.end(); it++)
    {
        if(REDrawReplacement * DR = dynamic_cast<REDrawReplacement *>(*it))
        {
            MTGAbility * otherA = NULL;
            if(DR->DrawerOfCard == e->player)
            {
                if(DR->replacementAbility->oneShot)
                    selection.push_back(DR->replacementAbility->clone());
                else
                {
                    otherA = NEW GenericAddToGame(game, game->mLayers->actionLayer()->getMaxId(), source->source,NULL,DR->replacementAbility->clone());
                    selection.push_back(otherA);
                }
            }
        }
    }

    
    for(int j = 0; j < e->nb_cards; j++)
    {
        if(e->player != DrawerOfCard || selection.size() < 2)
        {
            MTGAbility * toResolve = replacementAbility->clone();
            if(replacementAbility->oneShot)
                toResolve->resolve();
            else
                toResolve->addToGame();
        }
        else
        {
            MTGAbility * menuChoice = NEW MenuAbility(game, 1, source->source, source->source,true,selection,NULL,"Choose Draw Replacement");
            menuChoice->addToGame();
        }
    }

    delete event;
    event = NULL;
    return event;
}
REDrawReplacement::~REDrawReplacement()
{
}
////--extra-draw (batch +N) replacement-------------------
REDrawExtra::REDrawExtra(MTGAbility * _source, Player * _drawer, int _extra, int _maxHand) :
    source(_source), drawer(_drawer), extra(_extra), maxHand(_maxHand)
{
}

WEvent * REDrawExtra::replace(WEvent *event)
{
    if (!event) return event;
    WEventDraw * e = dynamic_cast<WEventDraw*> (event);
    if (!e) return event;
    if (drawer != e->player) return event;
    if (e->nb_cards < 1) return event; // only "draw one or more"
    if (maxHand >= 0 && e->player->game->hand->nb_cards > maxHand) return event;
    e->nb_cards += extra; // batch bump, once per draw event; same pointer => no recursion
    return event;
}

REDrawExtra::~REDrawExtra()
{
}
//////////////////////////////////////////////
ReplacementEffects::ReplacementEffects()
{
}

WEvent * ReplacementEffects::replace(WEvent *e)
{
    list<ReplacementEffect *>::iterator it;

    for (it = modifiers.begin(); it != modifiers.end(); it++)
    {
        ReplacementEffect *re = *it;
        WEvent * newEvent = re->replace(e);
        if (!newEvent) return NULL;
        if (newEvent != e) return replace(newEvent);
    }
    return e;
}

int ReplacementEffects::add(ReplacementEffect * re)
{
    modifiers.push_back(re);
    return 1;
}

int ReplacementEffects::remove(ReplacementEffect *re)
{
    modifiers.remove(re);
    return 1;
}

ReplacementEffects::~ReplacementEffects()
{
    list<ReplacementEffect *>::iterator it;
    for (it = modifiers.begin(); it != modifiers.end(); it++)
    {
        ReplacementEffect *re = *it;
        delete (re);
    }
    modifiers.clear();
}
