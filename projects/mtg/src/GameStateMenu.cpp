/*
 * GameStateMenu.cpp
 * Main Menu and Loading screen
 */

#include "PrecompiledHeader.h"

#include <math.h>
#ifdef ANDROID
#include <android/log.h>
#endif

#include "GameStateMenu.h"
#include "DeckManager.h"
#include "MenuItem.h"
#include "GameApp.h"
#include "MTGCard.h"
#include "Translate.h"
#include "DeckStats.h"
#include "PlayerData.h"
#include "Tasks.h"
#include "InteractiveButton.h"
#include "utils.h"
#include "WFont.h"
#include <JLogger.h>
#include "Rules.h"
#include "ModRules.h"
#include "Credits.h"
#include "AIPlayer.h"
#include "DeckDataWrapper.h"

#ifdef NETWORK_SUPPORT
#include <JNetwork.h>
#endif//NETWORK_SUPPORT

static const char* GAME_VERSION = "WTH?! " WAGIC_VERSION_STRING " - wololo.net";

enum ENUM_MENU_STATE_MAJOR
{
    MENU_STATE_MAJOR_MAINMENU = 0x01,
    MENU_STATE_MAJOR_SUBMENU = 0x02,
    MENU_STATE_MAJOR_LOADING_MENU = 0x03,
    MENU_STATE_MAJOR_LOADING_CARDS = 0x04,
    MENU_STATE_MAJOR_FIRST_TIME = 0x05,
    MENU_STATE_MAJOR_DUEL = 0x06,
    MENU_STATE_MAJOR_LANG = 0x07,
#ifdef NETWORK_SUPPORT
    MENU_STATE_NETWORK_DEFINE = 0x08,
    MENU_STATE_NETWORK_WAIT = 0x09,
#endif //NETWORK_SUPPORT
    MENU_STATE_MAJOR = 0xFF
};

enum ENUM_MENU_STATE_MINOR
{
    MENU_STATE_MINOR_NONE = 0,
    MENU_STATE_MINOR_SUBMENU_CLOSING = 0x100,
    MENU_STATE_MINOR_FADEIN = 0x200,
    MENU_STATE_MINOR = 0xF00
};

GameStateMenu::GameStateMenu(GameApp* parent) :
        GameState(parent, "menu")
{
    mGuiController = NULL;
    subMenuController = NULL;
    gameTypeMenu = NULL;
    //bgMusic = NULL;
    timeIndex = 0;
    mVolume = 0;
    scroller = NULL;
    mTaskBoard = NULL;
    mTaskBoardBack = NULL;
    langChoices = false;
    primitivesLoadCounter = -1;
    bgTexture = NULL;
}

GameStateMenu::~GameStateMenu()
{
}

void GameStateMenu::Create()
{
    mGuiController = NULL;
    mReadConf = 0;

    //load all the icon images. Menu icons are managed, so we can do this here.
    int n = 0;
    char buf[512];

    for (int i = 0; i < 5; i++)
    {
        for (int j = 0; j < 2; j++)
        {
#if defined (PSP)
            sprintf(buf, "menuicons%d%d", i, j);
            mIcons[n] = WResourceManager::Instance()->RetrieveQuad("menuicons.png", 2 + i * 36.0f, 2.0f + j * 36.0f, 32.0f, 32.0f, buf);
#else
            sprintf(buf, "miconslarge%d%d", i, j);
            mIcons[n] = WResourceManager::Instance()->RetrieveQuad("miconslarge.png", 4 + i * 72.0f, 4.0f + j * 72.0f, 72.0f, 72.0f, buf);
#endif
            if (mIcons[n])
            {
                mIcons[n]->mHeight = 36.f;
                mIcons[n]->mWidth = 36.f;
                mIcons[n]->SetHotSpot(16, 16);
            }
            n++;
        }
    }

    currentState = MENU_STATE_MAJOR_LOADING_CARDS;
#ifdef TESTSUITE
    // Headless set-validation: the first-run language picker blocks before card loading even starts,
    // so the autorun hook (at load-complete) would never fire. Force English for the autorun build.
    if (options[Options::LANG].str.size() == 0 && JFileSystem::GetInstance()->FileExists("test/autorun.flag"))
        options[Options::LANG].str = "en";
#endif
    bool langChosen = false;
    string lang = options[Options::LANG].str;
    if (lang.size())
    {
        string langpath = "lang/";
        langpath.append(lang);
        langpath.append(".txt");
        if (JFileSystem::GetInstance()->FileExists(langpath))
            langChosen = true;
    }
    if (!langChosen)
    {
        currentState = MENU_STATE_MAJOR_LANG | MENU_STATE_MINOR_NONE;
    }
    scroller = NEW TextScroller(Fonts::MAIN_FONT, SCREEN_WIDTH / 2 + 65, 5, SCREEN_WIDTH / 2 - 65);
    scrollerSet = 0;
    splashTex = NULL;

    JFileSystem::GetInstance()->scanfolder("sets/", setFolders);
    mCurrentSetFolderIndex = 0;
}

void GameStateMenu::Destroy()
{
    SAFE_DELETE(mGuiController);
    SAFE_DELETE(subMenuController);
    SAFE_DELETE(gameTypeMenu);
    WResourceManager::Instance()->Release(bgTexture);
    SAFE_DELETE(scroller);
    SAFE_DELETE(mTaskBoard);
    SAFE_DELETE(mTaskBoardBack);
}

void GameStateMenu::Start()
{
    LOG("GameStateMenu::Start");
    JRenderer::GetInstance()->EnableVSync(true);
    subMenuController = NULL;
    SAFE_DELETE(mGuiController);

#if defined (PSP)
    GameApp::playMusic("Track0.mp3");
#else
    // Now it's possibile to randomly use up to 20 new sound tracks for main menu (if random index is 20, it will be played the default "Track0.mp3").
    char temp[4096];
    string musicFilename = "";
    sprintf(temp, "MainMenu/TrackMenu%i.mp3", std::rand() % 21);
    musicFilename.assign(temp);
    musicFilename = WResourceManager::Instance()->musicFile(musicFilename);
    if (musicFilename.length() < 1 || !FileExists(musicFilename))
        musicFilename = "Track0.mp3";
    GameApp::playMusic(musicFilename);
#endif

    hasChosenGameType = false;
    mParent->gameType = GAME_TYPE_CLASSIC;

    //Manual clean up of some cache Data. Ideally those should clean themselves up, so this is kind of a hack for now
    WResourceManager::Instance()->ClearUnlocked();

#if defined (PSP)
    bgTexture = WResourceManager::Instance()->RetrieveTexture("pspmenutitle.png", RETRIEVE_LOCK);
    mBg = WResourceManager::Instance()->RetrieveQuad("pspmenutitle.png", 0, 0, 0, 0); // Create background quad for rendering.
#else
    bgTexture = WResourceManager::Instance()->RetrieveTexture("menutitle.png", RETRIEVE_LOCK);
    mBg = WResourceManager::Instance()->RetrieveQuad("menutitle.png", 0, 0, 0, 0); // Create background quad for rendering.
#endif

    if (mBg)
    {
        mBg->SetHotSpot(mBg->mWidth/2, 0);
        // Trim the bottom edge texels so the title quad's lower boundary doesn't render as a
        // faint horizontal line beneath the logo (edge bleed on some theme title images).
        float tqx, tqy, tqw, tqh;
        mBg->GetTextureRect(&tqx, &tqy, &tqw, &tqh);
        mBg->SetTextureRect(tqx, tqy, tqw, tqh - 2.0f);
    }

    if (MENU_STATE_MAJOR_MAINMENU == currentState)
        currentState = currentState | MENU_STATE_MINOR_FADEIN;

    wallpaper = "";
    scrollerSet = 0; // This will force-update the scroller text
    mPercentComplete = 0;
}

void GameStateMenu::genNbCardsStr()
{
    //How many cards total ?
    PlayerData * playerdata = NEW PlayerData(MTGCollection());
    size_t totalUnique =  MTGCollection()->primitives.size();
    size_t totalPrints = MTGCollection()->totalCards();

    if (totalUnique != totalPrints)
    {
        if (playerdata && !options[Options::ACTIVE_PROFILE].isDefault())
            sprintf(GameApp::mynbcardsStr, _("%s: %i cards (%i) (%i unique)").c_str(), options[Options::ACTIVE_PROFILE].str.c_str(),
                    playerdata->collection->totalCards(), totalPrints,totalUnique);
        else
            sprintf(GameApp::mynbcardsStr, _("%i cards (%i unique)").c_str(),totalPrints,totalUnique);
    }
    else
    {
        if (playerdata && !options[Options::ACTIVE_PROFILE].isDefault())
            sprintf(GameApp::mynbcardsStr, _("%s: %i cards (%i)").c_str(), options[Options::ACTIVE_PROFILE].str.c_str(),
                    playerdata->collection->totalCards(), totalPrints);
        else
            sprintf(GameApp::mynbcardsStr, _("%i cards").c_str(),totalPrints);
    }

    if(playerdata)
    {
        if(playerdata->credits > 0)
            GameApp::mycredits = playerdata->credits;
    }

    SAFE_DELETE(playerdata);
}

void GameStateMenu::fillScroller()
{
    scroller->Reset();

    // Home-screen ticker now shows the player's active task-board tasks (was: unlock teasers / set
    // counts). TaskList() with no filename loads the current profile's tasks.dat.
    TaskList tl;
    int added = 0;
    for (vector<Task*>::iterator it = tl.tasks.begin(); it != tl.tasks.end(); ++it)
    {
        if (!*it) continue;
        string d = (*it)->getDesc();          // full task description (not just the short title)
        if (d.size()) { scroller->Add(d); added++; }
    }
    if (added == 0)
        scroller->Add(_("No active tasks currently."));

    scrollerSet = 1;
    scroller->setRandom();
}

int GameStateMenu::gamePercentComplete() {
    if (mPercentComplete)
        return mPercentComplete;

    // Fractional so a set can contribute a partial score (its collection depth), not just 0/1.
    float done = 0.0f;
    float total = 0.0f;

    total++;
    if (options[Options::DIFFICULTY_MODE_UNLOCKED].number)
        done++;

    for (map<string, Unlockable *>::iterator it = Unlockable::unlockables.begin(); it !=  Unlockable::unlockables.end(); ++it) {
        total++;
        if (it->second->isUnlocked())
            done++;
    }

    total++;
    if (options[Options::RANDOMDECK_MODE_UNLOCKED].number)
        done++;

    total++;
    if (options[Options::EVILTWIN_MODE_UNLOCKED].number)
        done++;

    total++;
    if (options[Options::COMMANDER_MODE_UNLOCKED].number)
        done++;

    // Sets: each set is worth 1 point, but scored by COLLECTION DEPTH (cards owned / cards in set)
    // instead of a binary unlock. Foils count per the Trophy Room rule: for foil-era sets
    // (year >= 1999) an owned foil is a second copy and the set's target doubles.
    {
        std::map<int, int> ownedPerSet; // setId -> owned copies (incl. foils)
        PlayerData * pd = NEW PlayerData(MTGCollection());
        DeckDataWrapper * view = NEW DeckDataWrapper(pd->collection);
        for (int t = 0; t < view->Size(); t++)
        {
            MTGCard * c = view->getCard(t);
            if (!c) continue;
            ownedPerSet[c->setId]++;                                   // the regular copy
            MTGSetInfo * si = setlist.getInfo(c->setId);
            if (si && si->year >= 1999 && pd->collection->getFoilCount(c->getId()) > 0)
                ownedPerSet[c->setId]++;                               // plus an owned foil copy
        }
        SAFE_DELETE(view);
        SAFE_DELETE(pd);

        for (int i = 0; i < setlist.size(); i++)
        {
            total++;
            if (1 == options[Options::optionSet(i)].number)
            {
                MTGSetInfo * si = setlist.getInfo(i);
                int setTotal = si ? si->totalCards() : 0;
                if (si && si->year >= 1999) setTotal *= 2;             // foil-era target doubles
                std::map<int, int>::iterator it = ownedPerSet.find(i);
                int have = (it != ownedPerSet.end()) ? it->second : 0;
                if (setTotal > 0) done += MIN(1.0f, (float) have / (float) setTotal);
            }
        }
    }

    //unlocked AI decks
    int currentlyUnlocked = options[Options::AIDECKS_UNLOCKED].number;
    int totalAIDecks = AIPlayer::getTotalAIDecks();
    int reallyUnlocked = MIN(currentlyUnlocked, totalAIDecks);
    total+= totalAIDecks / 10;
    done+= reallyUnlocked / 10;

    mPercentComplete = (int) (100.0f * done / total);
    return mPercentComplete;
}

int GameStateMenu::nextSetFolder(const string & root, const string & file)
{
    bool found = false;
    while (!found && (mCurrentSetFolderIndex < setFolders.size()))
    {
        vector<string> folders;
        folders.push_back(root);
        folders.push_back(setFolders[mCurrentSetFolderIndex]);
        mCurrentSetFileName = buildFilePath(folders, file);

        if (JFileSystem::GetInstance()->FileExists(mCurrentSetFileName))
        {
            mCurrentSetName = setFolders[mCurrentSetFolderIndex];
            if (mCurrentSetName.length() && (mCurrentSetName[mCurrentSetName.length() - 1] == '/'))
                mCurrentSetName.resize(mCurrentSetName.length() - 1);
            found = true;
        }
        mCurrentSetFolderIndex++;
    }

    return found;
}

void GameStateMenu::End()
{
    JRenderer::GetInstance()->EnableVSync(false);

    WResourceManager::Instance()->Release(bgTexture);
    SAFE_DELETE(mGuiController);
}

string GameStateMenu::loadRandomWallpaper()
{
    if (wallpaper.size())
        return wallpaper;

    vector<string> wallpapers;
    izfstream file;
    if (! JFileSystem::GetInstance()->openForRead(file, "themes/" + options[Options::ACTIVE_THEME].str + "/wallpapers.txt")) // Added to search wallpaers in theme folder before default folder.
        if (! JFileSystem::GetInstance()->openForRead(file, "graphics/wallpapers.txt"))
            return wallpaper;

    string s;
    while (std::getline(file, s))
    {
        if (!s.size())
            continue;
        if (s[s.size() - 1] == '\r')
            s.erase(s.size() - 1); //Handle DOS files
        wallpapers.push_back(s);
    }
    file.close();

    int rnd = rand() % (wallpapers.size());
    wallpaper = wallpapers[rnd];
    return wallpaper;

}

string GameStateMenu::getLang(string s)
{
    if (!s.size())
        return "";
    if (s[s.size() - 1] == '\r')
        s.erase(s.size() - 1); //Handle DOS files
    size_t found = s.find("#LANG:");
    if (found != 0)
        return "";
    return s.substr(6);
}

void GameStateMenu::setLang(int id)
{
    if(id != kCancelMenuID)
    {
        options[Options::LANG].str = langs[id - 1];
    }
    options.save();
}

void GameStateMenu::loadLangMenu()
{
    LOG("GameStateMenu::loadLangMenu");
    subMenuController = NEW SimpleMenu(JGE::GetInstance(), WResourceManager::Instance(), MENU_LANGUAGE_SELECTION, this, Fonts::MENU_FONT, 150, 60);
    if (!subMenuController)
        return;

    vector<string> langFiles = JFileSystem::GetInstance()->scanfolder("lang/");
    for (size_t i = 0; i < langFiles.size(); ++i)
    {
        izfstream file;
        string filePath = "lang/";
        filePath.append(langFiles[i]);
        if (! JFileSystem::GetInstance()->openForRead(file, filePath))
            continue;

        string s;
        string lang;

        if (std::getline(file, s))
        {
            lang = getLang(s);
        }

        file.close();

        if (lang.size())
        {
            langChoices = true;
            string filen = langFiles[i];
            langs.push_back(filen.substr(0, filen.size() - 4));
            subMenuController->Add(langs.size(), lang.c_str());
        }
    }
    LOG("GameStateMenu::loadLangMenu - Done");
}

void GameStateMenu::listPrimitives()
{
    LOG("GameStateMenu::listPrimitives");
    vector<string> primitiveFiles = JFileSystem::GetInstance()->scanfolder("sets/primitives/");

    if (!primitiveFiles.size())
    {
        DebugTrace("GameStateMenu.cpp:WARNING:Primitives folder is missing");
        primitivesLoadCounter = 0;
        return;
    }

    for (size_t i = 0; i < primitiveFiles.size(); ++i)
    {
        string filename = "sets/primitives/";
        filename.append(primitiveFiles[i]);

        if (! JFileSystem::GetInstance()->FileExists(filename))
            continue;
        primitives.push_back(filename);
    }
    primitivesLoadCounter = 0;
    LOG("GameStateMenu::listPrimitives - Done");
}

void GameStateMenu::ensureMGuiController()
{
    if (!mGuiController)
    {
        mGuiController = NEW JGuiController(JGE::GetInstance(), 100, this);
        if (mGuiController)
        {
            WFont * mFont = WResourceManager::Instance()->GetWFont(Fonts::MENU_FONT);
            mFont->SetColor(ARGB(255,255,255,255));
            vector<ModRulesMainMenuItem *>items = gModRules.menu.main;

            int numItems = (int)items.size();
            float startX = 80.f;
            float totalSize = SCREEN_WIDTH_F - (2 * startX);
            float space = 0;
            if (numItems < 2)
                startX = SCREEN_WIDTH_F/2;
            else
                space = totalSize/(numItems - 1);

            for (size_t i = 0; i < items.size(); ++i) {
                ModRulesMainMenuItem * item = items[i];
                int iconId = (item->mIconId - 1) * 2;
                MenuItem * menuItem = NEW MenuItem(
                        item->mActionId,
                        mFont, item->mDisplayName,
                        startX + (i * space), 40 + SCREEN_HEIGHT / 2,
                        mIcons[iconId].get(), mIcons[iconId + 1].get(),
                        item->mParticleFile.c_str(), WResourceManager::Instance()->GetQuad("particles").get(),
                        // No default focus: touch is one-tap, so nothing should sit pre-focused
                        // (that left Play enlarged, with the big ghost icon + white label).
                        false);
                // Row-select: a tap anywhere in the icon row engages the horizontally
                // nearest icon in one tap (no dead zones at the row ends, no wrong-neighbour
                // hits between icons).
                menuItem->setRowSelect(true);
                mGuiController->Add(menuItem);
            }

            JQuadPtr jq = WResourceManager::Instance()->RetrieveTempQuad("button_shoulder.png");//I set this transparent, don't remove button_shoulder.png
            if (!jq.get()) return;
            jq->SetHFlip(false);
            jq->mWidth = 64.f;
            jq->mHeight = 32.f;
            jq->SetColor(ARGB(abs(255),255,255,255));
            mFont = WResourceManager::Instance()->GetWFont(Fonts::OPTION_FONT);
            vector<ModRulesOtherMenuItem *>otherItems = gModRules.menu.other;
            if (otherItems.size()) {
                mGuiController->Add(NEW OtherMenuItem(
                        otherItems[0]->mActionId,
                        mFont, otherItems[0]->mDisplayName,
                        SCREEN_WIDTH - 64, SCREEN_HEIGHT_F-26.f,
                        jq.get(), jq.get(), otherItems[0]->mKey, false
                ));
            }
        }
    }
}

void GameStateMenu::Update(float dt)
{
#ifdef NETWORK_SUPPORT
    if (options.keypadActive())
    {
        options.keypadUpdate(dt);

        if (mParent->mServerAddress != "")
        {
            mParent->mServerAddress = options.keypadFinish();

            if (mParent->mServerAddress != "")
            {
                mParent->mpNetwork = new JNetwork();

                mParent->mpNetwork->connect(mParent->mServerAddress);
                // we let the server choose the game mode
                mParent->gameType = GAME_TYPE_SLAVE;
                // just to select one, the HOST is in control here.
                mParent->rules = Rules::getRulesByFilename("classic.txt");
                hasChosenGameType = true;
                subMenuController->Close();
                currentState = MENU_STATE_NETWORK_WAIT | MENU_STATE_MINOR_SUBMENU_CLOSING;
            }
            mParent->mServerAddress = "";
        }
        //Prevent screen from updating.
        return;
    }
#endif //NETWORK_SUPPORT

    timeIndex += dt * 2;

    // Task board opened from the home-screen ticker: modal overlay. While it's up, route input
    // only to it (tap Back or press Back/Cancel to close), and skip the rest of the menu update.
    if (mTaskBoard)
    {
        JGE * eng = JGE::GetInstance();
        if (mTaskBoardBack && mTaskBoardBack->ButtonPressed())
            mTaskBoard->End();
        else
        {
            JButton tb = eng->ReadButton();
            mTaskBoard->Update(dt);
            if (mTaskBoard->getState() != TaskList::TASKS_INACTIVE)
            {
                if (tb == JGE_BTN_SEC || tb == JGE_BTN_CANCEL || tb == JGE_BTN_PREV || tb == JGE_BTN_MENU)
                    mTaskBoard->End();
            }
        }
        if (mTaskBoard && mTaskBoard->getState() == TaskList::TASKS_INACTIVE)
        {
            SAFE_DELETE(mTaskBoard);
            SAFE_DELETE(mTaskBoardBack);
        }
        eng->ResetInput();
        return;
    }

    switch (MENU_STATE_MAJOR & currentState)
    {
        case MENU_STATE_MAJOR_LANG:
            if (MENU_STATE_MINOR_NONE == (currentState & MENU_STATE_MINOR))
            {
                if (!subMenuController)
                    loadLangMenu();
            }
            if (!langChoices)
            {
                currentState = MENU_STATE_MAJOR_LOADING_CARDS;
                SAFE_DELETE(subMenuController);
            }
            else
                subMenuController->Update(dt);
            break;
        case MENU_STATE_MAJOR_LOADING_CARDS:
            if (primitivesLoadCounter == -1)
            {
                listPrimitives();
            }
            if (primitivesLoadCounter < (int) (primitives.size()))
            {
#ifdef _DEBUG
                int startTime = JGEGetTime();
#endif
                MTGCollection()->load(primitives[primitivesLoadCounter].c_str());
#if _DEBUG
                int endTime = JGEGetTime();
            int elapsedTime = (endTime - startTime);
            DebugTrace("Time elapsed while loading " << primitives[primitivesLoadCounter] << " : " << elapsedTime << " ms");
#endif

                primitivesLoadCounter++;
                break;
            }
            primitivesLoadCounter = primitives.size() + 1;
            if (mReadConf)
            {
                MTGCollection()->load(mCurrentSetFileName.c_str(), mCurrentSetName.c_str());
            }
            else
            {
                mReadConf = 1;
            }
            if (!nextSetFolder("sets/", "_cards.dat"))
            {
                //Reset LimitedCardsMap
                MTGCollection()->limitedCardsMap.clear();

                //Remove temporary translations
                Translator::GetInstance()->tempValues.clear();

                DebugTrace(std::endl << "==" << std::endl <<
                                     "Total MTGCards: " << MTGCollection()->collection.size() << std::endl <<
                                     "Total CardPrimitives: " << MTGCollection()->primitives.size() << std::endl << "==");

                //Force default, if necessary.
                if (options[Options::ACTIVE_PROFILE].str == "")
                    options[Options::ACTIVE_PROFILE].str = "Default";

                //Release splash texture
                WResourceManager::Instance()->Release(splashTex);
                splashTex = NULL;

#ifdef TESTSUITE
                // Headless set-validation autorun: now that primitives + every set are loaded into
                // MTGCollection(), if test/autorun.flag is present boot the TestSuite runner exactly
                // like the "Test Suite" submenu item does (both players = TestSuite AI). It plays every
                // case in test/_tests.txt, writes test/results.html, then we read it back over adb.
                if (JFileSystem::GetInstance()->FileExists("test/autorun.flag") && Rules::getRulesByFilename("testsuite.txt"))
                {
#ifdef ANDROID
                    __android_log_print(ANDROID_LOG_ERROR, "WagicEOE",
                        "autorun: collection loaded (MTGCards=%d), launching TestSuite duel",
                        (int)MTGCollection()->collection.size());
#endif
                    mParent->rules = Rules::getRulesByFilename("testsuite.txt");
                    hasChosenGameType = true;
                    mParent->gameType = GAME_TYPE_CLASSIC;
                    mParent->players[0] = PLAYER_TYPE_TESTSUITE;
                    mParent->players[1] = PLAYER_TYPE_TESTSUITE;
                    currentState = MENU_STATE_MAJOR_DUEL | MENU_STATE_MINOR_SUBMENU_CLOSING;
                }
                else
#endif
                //check for deleted collection / first-timer
                if (JFileSystem::GetInstance()->FileExists(options.profileFile(PLAYER_COLLECTION)))
                {
                    currentState = MENU_STATE_MAJOR_MAINMENU;
                }
                else
                {
                    currentState = MENU_STATE_MAJOR_FIRST_TIME;
                }

                //Reload list of unlocked sets, now that we know about the sets.
                options.reloadProfile();
                genNbCardsStr();
                //All major things have been loaded, resize the cache to use it as efficiently as possible
                WResourceManager::Instance()->ResetCacheLimits();
            }
            break;
        case MENU_STATE_MAJOR_FIRST_TIME:
            currentState &= MENU_STATE_MAJOR_MAINMENU;
            options.reloadProfile(); //Handles building a new deck, if needed.
            break;
        case MENU_STATE_MAJOR_MAINMENU:
        {
            if (!scrollerSet)
                fillScroller();
            // Tap the tasks ticker (top strip, right half) to open the task board.
            {
                int tX = -1, tY = -1;
                if (mEngine->GetLeftClickCoordinates(tX, tY) && tY <= 30 && tX >= SCREEN_WIDTH / 2 + 60)
                {
                    mEngine->LeftClickedProcessed();
                    while (mEngine->ReadButton()) {} // consume queued buttons from the tap
                    if (!mTaskBoard) { mTaskBoard = NEW TaskList(); mTaskBoard->Start(); }
                    if (!mTaskBoardBack)
                        mTaskBoardBack = NEW InteractiveButton(NULL, 1, Fonts::MAIN_FONT, "Back",
                            SCREEN_WIDTH_F - 150, SCREEN_HEIGHT_F - 20, JGE_BTN_SEC);
                    break;
                }
            }
            ensureMGuiController();
            if (mGuiController)
            {
                // Deterministic main-menu tap: map the tap to the nearest icon using each
                // item's ACTUAL stored position (getTopLeft), which is exactly what the
                // renderer draws — so the tap x and the icon x are always in the same space,
                // regardless of what screen width the layout was built with. (Recomputing the
                // anchors with the current SCREEN_WIDTH could disagree with the stored ones
                // and mis-hit the rightmost icon.) Only taps in the icon row's vertical band
                // count; anything else falls through to the normal handling below.
                int tapX = -1, tapY = -1;
                if (mEngine->GetLeftClickCoordinates(tapX, tapY) && tapY >= 120 && tapY <= 218)
                {
                    int best = -1;
                    float bestD = -1.f;
                    for (size_t i = 0; i < mGuiController->mObjects.size(); ++i)
                    {
                        JGuiObject* o = mGuiController->mObjects[i];
                        if (!o) continue;
                        float top = 0.f, left = 0.f;
                        if (!o->getTopLeft(top, left)) continue;
                        if (top < 120.f || top > 218.f) continue; // icon row only (skip bottom-corner item)
                        float dx = left - (float)tapX;
                        float d = dx * dx;
                        if (best < 0 || d < bestD) { bestD = d; best = (int)i; }
                    }
                    if (best >= 0)
                    {
                        mEngine->LeftClickedProcessed();
                        while (mEngine->ReadButton()) {} // consume any queued buttons from the tap
                        ButtonPressed(100, mGuiController->mObjects[best]->GetId());
                        break;
                    }
                }

                // The main-menu icons are selected by tapping, not by swiping. Drop any
                // directional (swipe) input so the icon row doesn't scroll on a swipe;
                // non-directional input is still dispatched, and taps (coordinates) are
                // handled by mGuiController->Update below. Submenus are a different state
                // and still scroll via swipe.
                JButton mkey;
                while ((mkey = mEngine->ReadButton()) != JGE_BTN_NONE)
                {
                    if (mkey == JGE_BTN_UP || mkey == JGE_BTN_DOWN ||
                        mkey == JGE_BTN_LEFT || mkey == JGE_BTN_RIGHT)
                        continue;
                    mGuiController->CheckUserInput(mkey);
                }
                mGuiController->Update(dt);
            }

            //Hook for Top Menu actions
            vector<ModRulesOtherMenuItem *>items = gModRules.menu.other;
            for (size_t i = 0; i < items.size(); ++i)
            {
                if (mEngine->GetButtonState(items[i]->mKey) && items[i]->getMatchingGameState())
                    mParent->DoTransition(TRANSITION_FADE, items[i]->getMatchingGameState()); //TODO: Add the transition as a parameter in the rules file
            }
            break;
        }
#ifdef NETWORK_SUPPORT
        case MENU_STATE_NETWORK_DEFINE:
            if(MENU_STATE_MINOR_NONE == (currentState & MENU_STATE_MINOR))
            {
                currentState = MENU_STATE_MAJOR_SUBMENU;
                subMenuController = NEW SimpleMenu(JGE::GetInstance(), WResourceManager::Instance(), MENU_FIRST_DUEL_SUBMENU, this, Fonts::MENU_FONT, 150, 60);
                if (subMenuController)
                {
                    subMenuController->Add(SUBMENUITEM_HOST_GAME, "Host a game");
                    subMenuController->Add(SUBMENUITEM_JOIN_GAME, "Join a game");
                    subMenuController->Add(SUBMENUITEM_CANCEL, "Cancel");
                }
            }
            break;
        case MENU_STATE_NETWORK_WAIT:
            if(MENU_STATE_MINOR_NONE == (currentState & MENU_STATE_MINOR))
            {
                if(mParent->mpNetwork->isConnected())
                {
                    if(subMenuController) subMenuController->Close();
                    currentState = MENU_STATE_MAJOR_DUEL | MENU_STATE_MINOR_SUBMENU_CLOSING;
                }
                else if(!subMenuController)
                {
                    string aString;
                    mParent->mpNetwork->getServerIp(aString);
                    aString = "Waiting for connection to " + aString;

                    subMenuController = NEW SimpleMenu(JGE::GetInstance(), WResourceManager::Instance(), MENU_FIRST_DUEL_SUBMENU, this, Fonts::MENU_FONT, 150, 60, aString.c_str());
                    if (subMenuController)
                    {
                        subMenuController->Add(SUBMENUITEM_CANCEL, "Cancel");
                    }
                }
                else{
                    if (subMenuController)
                        subMenuController->Update(dt);
                    ensureMGuiController();
                    mGuiController->Update(dt);
                    break;
                }
            }
            break;
#endif //NETWORK_SUPPORT
        case MENU_STATE_MAJOR_SUBMENU:
            if (subMenuController)
                subMenuController->Update(dt);
            // Do NOT update mGuiController while the popup is open: it was consuming input
            // (a swipe scrolled the icon selection -> ghost icon + Trophy Room highlight,
            // and a tap could be eaten). The icons still render as a static backdrop.
            ensureMGuiController();
            break;
        case MENU_STATE_MAJOR_DUEL:
            if (MENU_STATE_MINOR_NONE == (currentState & MENU_STATE_MINOR))
            {
                if (!hasChosenGameType)
                {
                    currentState = MENU_STATE_MAJOR_SUBMENU;
                    subMenuController = NEW SimpleMenu(JGE::GetInstance(), WResourceManager::Instance(), MENU_FIRST_DUEL_SUBMENU, this, Fonts::MENU_FONT, 150, 60);
                    if (subMenuController)
                    {
                        for (size_t i = 0; i < Rules::RulesList.size(); ++i)
                        {
                            Rules * rules = Rules::RulesList[i];
                            bool unlocked = rules->unlockOption == INVALID_OPTION
                                            ? (rules->mUnlockOptionString.size() == 0 ||  options[rules->mUnlockOptionString].number !=0)
                                            :  options[rules->unlockOption].number != 0;
                            if (!rules->hidden && (unlocked))
                            {
                                subMenuController->Add(SUBMENUITEM_END_OFFSET + i, rules->displayName.c_str());
                            }
                        }
                        subMenuController->Add(SUBMENUITEM_CANCEL, "Cancel");
                    }
                }
                else
                {
                    if (mParent->gameType == GAME_TYPE_STORY)
                        mParent->DoTransition(TRANSITION_FADE, GAME_STATE_STORY);
                    else
                        mParent->DoTransition(TRANSITION_FADE, GAME_STATE_DUEL);
                    currentState = MENU_STATE_MAJOR_MAINMENU;
                }
            }
    }

    switch (MENU_STATE_MINOR & currentState)
    {
        case MENU_STATE_MINOR_SUBMENU_CLOSING:
            if (!subMenuController)
            { //http://code.google.com/p/wagic/issues/detail?id=379
                currentState &= ~MENU_STATE_MINOR_SUBMENU_CLOSING;
                break;
            }
            if (subMenuController->isClosed())
            {
                SAFE_DELETE(subMenuController);
                currentState &= ~MENU_STATE_MINOR_SUBMENU_CLOSING;
            }
            else
                subMenuController->Update(dt);
            break;
        case MENU_STATE_MINOR_NONE:
            ;// Nothing to do.
    }

    scroller->Update(dt);
    if ((currentState & MENU_STATE_MINOR) == MENU_STATE_MINOR_FADEIN)
    {
        currentState = currentState ^ MENU_STATE_MINOR_FADEIN;
        mParent->DoAnimation(TRANSITION_FADE_IN, 0.15f);
    }
}

//Renders the "sub" menu with shoulder button links
void GameStateMenu::RenderTopMenu()
{
    float leftTextPos = 10;
    float rightTextPos = SCREEN_WIDTH - 10;
    JRenderer * renderer = JRenderer::GetInstance();

    vector<ModRulesOtherMenuItem *>items = gModRules.menu.other;
    for (size_t i = 0; i < items.size(); ++i)
    {
        switch(items[i]->mKey)
        {
            case JGE_BTN_PREV:
                leftTextPos += 64;
                break;
            case JGE_BTN_NEXT:
                rightTextPos -= 64;
                break;
            default:
                DebugTrace("not supported yet!");
                break;
        }
    }

    WFont * mFont = WResourceManager::Instance()->GetWFont(Fonts::MAIN_FONT);
    mFont->SetScale(DEFAULT_MAIN_FONT_SCALE);
    //mFont->SetColor(ARGB(128,255,255,255));
    mFont->SetColor(ARGB(220,255,255,255));
    /*//tooltip
    JQuadPtr tooltips;
    tooltips = WResourceManager::Instance()->RetrieveTempQuad("tooltips.png");//new graphics tooltips
    if (tooltips.get())
    {
        float xscale = (mFont->GetStringWidth(GAME_VERSION)+(mFont->GetStringWidth(GAME_VERSION)/18)) / tooltips->mWidth;
        float yscale = mFont->GetHeight() / tooltips->mHeight;
        tooltips->SetHotSpot(tooltips->mWidth / 2,0);
        JRenderer::GetInstance()->RenderQuad(tooltips.get(), SCREEN_WIDTH_F/2, SCREEN_HEIGHT_F-17,0,xscale,yscale);
    }
    //end tooltip*/
    mFont->DrawString(GAME_VERSION, (SCREEN_WIDTH_F/2) - (mFont->GetStringWidth(GAME_VERSION))/2, SCREEN_HEIGHT_F-17, JGETEXT_LEFT);
    mFont->SetColor(ARGB(128,255,255,255));//reset color
    mFont->DrawString(GameApp::mynbcardsStr, leftTextPos, 5);
    renderer->FillRect(leftTextPos, 26, 104, 8, ARGB(255, 100, 90, 60));
    renderer->FillRect(leftTextPos + 2, 28, (float)(gamePercentComplete()), 4, ARGB(255,220,200, 125));
    char buf[512];
    sprintf(buf, _("achieved: %i%%").c_str(), gamePercentComplete());
    mFont->DrawString(buf, (leftTextPos + 104) / 2, 35, JGETEXT_CENTER);
    mFont->SetScale(1.f);
    mFont->SetColor(ARGB(255,255,255,255));
}

void GameStateMenu::Render()
{
    if ((currentState & MENU_STATE_MINOR) == MENU_STATE_MINOR_FADEIN)
        return;

    JRenderer * renderer = JRenderer::GetInstance();
    WFont * mFont = WResourceManager::Instance()->GetWFont(Fonts::MENU_FONT);
    if ((currentState & MENU_STATE_MAJOR) == MENU_STATE_MAJOR_LANG)
    {
    }
    else if ((currentState & MENU_STATE_MAJOR) == MENU_STATE_MAJOR_LOADING_CARDS)
    {
        string wp = loadRandomWallpaper();
        if (wp.size())
        {
            JTexture * wpTex = WResourceManager::Instance()->RetrieveTexture(wp);
            if (wpTex)
            {
                JQuadPtr wpQuad = WResourceManager::Instance()->RetrieveTempQuad(wp);
                float scaleX = SCREEN_WIDTH_F / wpQuad->mWidth;
                float scaleY = SCREEN_HEIGHT_F / wpQuad->mHeight;
                float scale = (scaleX > scaleY) ? scaleX : scaleY;
                float offsetX = (SCREEN_WIDTH_F - wpQuad->mWidth * scale) / 2.0f;
                float offsetY = (SCREEN_HEIGHT_F - wpQuad->mHeight * scale) / 2.0f;
                renderer->RenderQuad(wpQuad.get(), offsetX, offsetY, 0, scale, scale);
            }
        }

        char text[512];
        if (mCurrentSetName.size())
        {
            sprintf(text, _("LOADING SET: %s").c_str(), mCurrentSetName.c_str());
        }
        else
        {
            if (primitivesLoadCounter <= (int) (primitives.size()))
                sprintf(text, "%s", _("LOADING PRIMITIVES").c_str());
            else
                sprintf(text, "%s", _("LOADING...").c_str());
        }
#if !defined (PSP)
        //tooltip & overlay
        JQuadPtr menubar;
        menubar = WResourceManager::Instance()->RetrieveTempQuad("menubar.png");//new graphics menubar
        if (menubar.get())
        {
            float xscale = SCREEN_WIDTH / menubar->mWidth;
            float yscale = mFont->GetHeight() / menubar->mHeight;
            renderer->RenderQuad(menubar.get(), 0, (SCREEN_HEIGHT - menubar->mHeight) - 18,0,xscale,yscale);
        }
        else
        {
            //rectangle
            renderer->FillRect(0, SCREEN_HEIGHT - 50, SCREEN_WIDTH + 1.5f, mFont->GetHeight(),ARGB(225,5,5,5));;
            renderer->DrawRect(0, SCREEN_HEIGHT - 50, SCREEN_WIDTH + 1.5f, mFont->GetHeight(),ARGB(200, 204, 153, 0));
            //end
        }
#endif
        mFont->SetColor(ARGB(170,0,0,0));
        mFont->DrawString(text, SCREEN_WIDTH / 2 + 2, SCREEN_HEIGHT - 50 + 2, JGETEXT_CENTER);
        mFont->SetColor(ARGB(255,255,255,255));
        mFont->DrawString(text, SCREEN_WIDTH / 2, SCREEN_HEIGHT - 50, JGETEXT_CENTER);
    }
    else
    {
        PIXEL_TYPE colors[] = {

                ARGB(255,3,3,0), ARGB(255,8,8,0), ARGB(255,21,21,10), ARGB(255,50,50,30), };
        renderer->FillRect(0, 0, SCREEN_WIDTH, SCREEN_HEIGHT, colors);

        if (mGuiController)
            mGuiController->Render();

        renderer->FillRoundRect(SCREEN_WIDTH / 2 - 100, SCREEN_HEIGHT, 191, 6, 5, ARGB(100,10,5,0));
        scroller->Render();

        if (mBg.get())
            renderer->RenderQuad(mBg.get(), SCREEN_WIDTH_F/2, 2, 0, 256 / mBg->mWidth, 166 / mBg->mHeight);

        RenderTopMenu();

        //credits on lower left if available
        std::ostringstream streamC;
        streamC << "Credits: " << GameApp::mycredits;
        mFont = WResourceManager::Instance()->GetWFont(Fonts::MAIN_FONT);
        mFont->SetScale(0.9f);
        mFont->SetColor(ARGB(150,248,248,255));
        mFont->DrawString(streamC.str(), 12, SCREEN_HEIGHT - 16);
        mFont->SetColor(ARGB(255,255,255,255));
        mFont->SetScale(DEFAULT_MAIN_FONT_SCALE);
        mFont = WResourceManager::Instance()->GetWFont(Fonts::MENU_FONT);
        //end

    }
    if (subMenuController)
    {
        subMenuController->Render();
    }

    if (options.keypadActive()) options.keypadRender();

    // Task board overlay (opened from the ticker) draws on top of everything, with a Back button.
    if (mTaskBoard)
    {
        mTaskBoard->Render();
        if (mTaskBoardBack)
        {
            std::vector<InteractiveButton*> backRow;
            backRow.push_back(mTaskBoardBack);
            InteractiveButton::layoutRowRight(backRow, SCREEN_WIDTH_F - 10.0f, SCREEN_HEIGHT_F - 20.0f, 12.0f);
            mTaskBoardBack->Render();
        }
    }
}

void GameStateMenu::ButtonPressed(int controllerId, int controlId)
{
    DebugTrace("GameStateMenu: controllerId " << controllerId << " selected");
    switch (controllerId)
    {
        case MENU_LANGUAGE_SELECTION:
            if ( controlId == kInfoMenuID )
                break;
            setLang(controlId);
            WResourceManager::Instance()->ReloadWFonts(); // Fix for choosing Chinese language at first time.
            subMenuController->Close();
            currentState = MENU_STATE_MAJOR_LOADING_CARDS | MENU_STATE_MINOR_SUBMENU_CLOSING;
            break;
        case 101:
            options.createUsersFirstDeck(controlId);
            currentState = MENU_STATE_MAJOR_MAINMENU | MENU_STATE_MINOR_NONE;
            break;
        default:
            switch (controlId)
            {
                case MENUITEM_PLAY:
                    subMenuController = NEW SimpleMenu(JGE::GetInstance(), WResourceManager::Instance(), MENU_FIRST_DUEL_SUBMENU, this, Fonts::MENU_FONT, 150, 60);
                    if (subMenuController)
                    {
#ifdef NETWORK_SUPPORT
                        subMenuController->Add(SUBMENUITEM_1PLAYER, "1 Player");
#else
                        subMenuController->Add(SUBMENUITEM_1PLAYER, _("Play Game").c_str());
#endif
                        // TODO Put 2 players mode back
                        // This requires to fix the hand (to accept 2 players) OR to implement network game
#ifdef NETWORK_SUPPORT
                        subMenuController->Add(SUBMENUITEM_2PLAYERS, "2 Players");
#endif //NETWORK_SUPPORT
                        subMenuController->Add(SUBMENUITEM_DEMO, _("Demo").c_str());
                        subMenuController->Add(SUBMENUITEM_CANCEL, _("Cancel").c_str());
#ifdef TESTSUITE
                        if (Rules::getRulesByFilename("testsuite.txt"))
                    subMenuController->Add(SUBMENUITEM_TESTSUITE, "Test Suite");
#endif

#ifdef AI_CHANGE_TESTING
                        subMenuController->Add(SUBMENUITEM_TESTAI, "AI A/B Testing");
#endif
                        currentState = MENU_STATE_MAJOR_SUBMENU | MENU_STATE_MINOR_NONE;
                    }
                    break;

                case MENUITEM_DECKEDITOR:
                case MENUITEM_SHOP:
                case MENUITEM_OPTIONS:
                case MENUITEM_TROPHIES:
                    mParent->DoTransition(TRANSITION_FADE,  ModRulesMenuItem::getMatchingGameState(controlId));
                    break;

                case MENUITEM_EXIT:
                    mEngine->End();
                    break;
                case SUBMENUITEM_1PLAYER:
                    mParent->players[0] = PLAYER_TYPE_HUMAN;
                    mParent->players[1] = PLAYER_TYPE_CPU;
                    subMenuController->Close();
                    currentState = MENU_STATE_MAJOR_DUEL | MENU_STATE_MINOR_SUBMENU_CLOSING;
                    break;
#ifdef NETWORK_SUPPORT
                case SUBMENUITEM_2PLAYERS:
                    mParent->players[0] = PLAYER_TYPE_HUMAN;
                    mParent->players[1] = PLAYER_TYPE_HUMAN;
                    subMenuController->Close();
                    currentState = MENU_STATE_NETWORK_DEFINE | MENU_STATE_MINOR_SUBMENU_CLOSING;
                    break;
                case SUBMENUITEM_HOST_GAME:
                {
                    if(!mParent->mpNetwork)
                    {
                        mParent->mpNetwork = new JNetwork();
                    }
                    mParent->mpNetwork->connect();
                    subMenuController->Close();
                    currentState = MENU_STATE_NETWORK_WAIT | MENU_STATE_MINOR_SUBMENU_CLOSING;
                    break;
                }
                case SUBMENUITEM_JOIN_GAME:
                {
                    if(!mParent->mpNetwork)
                    {
                        options.keypadStart("127.0.0.1", &(mParent->mServerAddress), true, true);
                        options.keypadTitle("Enter device address to connect");
                    }
                    break;
                }
#endif //NETWORK_SUPPORT
                case SUBMENUITEM_DEMO:
                    mParent->players[0] = PLAYER_TYPE_CPU;
                    mParent->players[1] = PLAYER_TYPE_CPU;
                    mParent->gameType = GAME_TYPE_DEMO;
                    subMenuController->Close();
                    currentState = MENU_STATE_MAJOR_DUEL | MENU_STATE_MINOR_SUBMENU_CLOSING;
                    break;
                case SUBMENUITEM_CANCEL:
                case kInfoMenuID: // Triangle button
                    if (subMenuController != NULL)
                    {
                        subMenuController->Close();
                    }
#ifdef NETWORK_SUPPORT
                    SAFE_DELETE(mParent->mpNetwork);
#endif //NETWORK_SUPPORT
                    currentState = MENU_STATE_MAJOR_MAINMENU | MENU_STATE_MINOR_SUBMENU_CLOSING;
                    break;
#ifdef AI_CHANGE_TESTING
                    case SUBMENUITEM_TESTAI:
             options[Options::AIDECKS_UNLOCKED].number = 5000; //hack to force-test all decks
            mParent->players[0] = PLAYER_TYPE_CPU_TEST;
            mParent->players[1] = PLAYER_TYPE_CPU_TEST;
            mParent->gameType = GAME_TYPE_DEMO;
            subMenuController->Close();
            currentState = MENU_STATE_MAJOR_DUEL | MENU_STATE_MINOR_SUBMENU_CLOSING;
            break;
#endif
#ifdef TESTSUITE
                    case SUBMENUITEM_TESTSUITE:
            mParent->rules = Rules::getRulesByFilename("testsuite.txt");
            this->hasChosenGameType = true;
            mParent->gameType = GAME_TYPE_CLASSIC;
            mParent->players[0] = PLAYER_TYPE_TESTSUITE;
            mParent->players[1] = PLAYER_TYPE_TESTSUITE;
            subMenuController->Close();
            currentState = MENU_STATE_MAJOR_DUEL | MENU_STATE_MINOR_SUBMENU_CLOSING;
            break;
#endif
                default: //Game modes
                    this->hasChosenGameType = true;
                    mParent->rules = Rules::RulesList[controlId - SUBMENUITEM_END_OFFSET];
                    mParent->gameType = (mParent->rules->gamemode); //TODO can we get rid of gameType in the long run, since it is also stored in the rules object ?
                    subMenuController->Close();
                    currentState = MENU_STATE_MAJOR_DUEL | MENU_STATE_MINOR_SUBMENU_CLOSING;
                    break;
            }
            break;
    }
}

ostream& GameStateMenu::toString(ostream& out) const
{
    return out << "GameStateMenu ::: scroller : " << scroller
               << " ; scrollerSet : " << scrollerSet
               << " ; mGuiController : " << mGuiController
               << " ; subMenuController : " << subMenuController
               << " ; gameTypeMenu : " << gameTypeMenu
               << " ; hasChosenGameType : " << hasChosenGameType
               << " ; mIcons : " << mIcons
               << " ; bgTexture : " << bgTexture
               << " ; mBg : " << mBg
               << " ; mCreditsYPos : " << mCreditsYPos
               << " ; currentState : " << currentState
               << " ; mVolume : " << mVolume
               << " ; mCurrentSetName : " << mCurrentSetName
               << " ; mCurrentSetFileName : " << mCurrentSetFileName
               << " ; mReadConf : " << mReadConf
               << " ; timeIndex : " << timeIndex;
}