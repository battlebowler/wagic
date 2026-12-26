#ifndef _GUIHAND_H_
#define _GUIHAND_H_

#include "GuiLayers.h"
#include "WEvent.h"
#include "MTGGameZones.h"
#include "CardGui.h"
#include "GuiHand.h"

class GuiHand;

struct HandLimitor : public Limitor
{
    GuiHand* hand;
    virtual bool select(Target*);
    virtual bool greyout(Target*);

    HandLimitor(GuiHand* hand);
    virtual ~HandLimitor(){};
};

class GuiHand : public GuiLayer
{
public:
    static const float ClosedRowX;
    static const float LeftRowX;
    static const float RightRowX;

    static const float OpenX;
    static const float ClosedX;
    static const float OpenY;
    static const float ClosedY;

protected:
    const MTGHand* hand;
    JQuadPtr back;
    vector<CardView*> cards;

public:
    GuiHand(GameObserver* observer, MTGHand* hand);
    ~GuiHand();
    void Update(float dt);
    bool isInHand(CardView*);

    friend struct HandLimitor;
};

class GuiHandOpponent : public GuiHand
{
public:
    GuiHandOpponent(GameObserver* observer, MTGHand* hand);
    virtual void Render();
    virtual int receiveEventPlus(WEvent* e);
    virtual int receiveEventMinus(WEvent* e);
};

class GuiHandSelf : public GuiHand
{
protected:
    typedef enum
    {
        Open,
        Closed
    } HandState;
    HandState state;
    Pos backpos;

public:
    GuiHandSelf(GameObserver* observer, MTGHand* hand);
    ~GuiHandSelf();
    virtual int receiveEventPlus(WEvent* e);
    virtual int receiveEventMinus(WEvent* e);

    void Repos();
    bool CheckUserInput(JButton key);
    virtual void Render();
    void Update(float dt);
    float LeftBoundary();

    HandState GetState()
    {
        return state;
    }

    // Touch: a persistent handle the player taps to collapse the hand off-screen (so the
    // cards in play behind it become reachable) and tap again to bring it back. No auto-hide.
    bool mHidden;
    // Vertical center of the hand-card row, sampled from a live card so the handle bar lines up
    // exactly with the cards' top/bottom (kept while collapsed, when the cards are parked away).
    float mRowCenterY;
    void ToggleHidden();
    // Fills the handle's screen rect; always available so the tap dispatcher can hit-test it.
    void getHandleRect(float& x, float& y, float& w, float& h) const;

    // Overflow panning: a very full hand (stacked draw spells) runs off the LEFT edge. mScrollX
    // shifts the whole open row right to reveal those hidden-left cards; mMaxScroll is how far it
    // can go (0 when the hand fits). Both are recomputed in Repos(). DragScroll() nudges mScrollX
    // when the dragging finger reaches a screen edge (left edge reveals, right edge returns) and
    // returns true while the finger is over the hand row so the caller knows the drag was a pan.
    float mScrollX;
    float mMaxScroll;
    bool DragScroll(float fingerX, float fingerY);

    HandLimitor* limitor;
};

#endif // _GUIHAND_H_
