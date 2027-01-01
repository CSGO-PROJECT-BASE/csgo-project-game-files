# CS:GO Project game files: code guide

Small Python tools and pages of text. Start with the read-me, then "docs/WHAT EACH DLL DOES.md".

Every file also says at the top what it does, and the bigger functions have a note above them. Three words in capitals have a fixed meaning in the code:

- **UNFINISHED** - not done. The code is commented out, and the note says what is missing.
- **NOT CONNECTED** - it works, but nothing in this release uses it. Most of it was called by our staff screens, which are not in here.
- **NOT USED** - old code that was replaced, kept because a test or another file still mentions it.

Dates in the notes are the day something was made or changed. "Review" means a second person read the change.

Some notes mention a file that is not in this release: our own plans (names in capitals that end in .md) and the scripts for our own servers. You don't need them.

## How it is built up

- **`menu/pbin_item_floats.py`** knows how to open and close code.pbin. Every other tool uses it.
- **`menu/cs_game_tools.py`** gives each tool a short name, for the .bat files.
- Each tool begins with a text that says what changes for the player and how it does it.

## Where to change common things

| You want to | Go to |
| --- | --- |
| The buttons and links on the main menu | `menu/pbin_menu.py` |
| Where the news comes from | `menu/pbin_news.py` |
| Names and colours of the ranks | `menu/pbin_ranks_xp.py` |
| The words in the game | `menu/lang_case_watch.py` |
| The small mark in the corner | `menu/watermark_assets` |
| The rings on the radar | `menu/radar_noise_assets` |
| The limits of the gun in your hands | `dll limits/dll_changes.py` |
| Add a menu change of your own | copy `menu/pbin_play_menu.py` |

## Every file

Pictures, fonts, other people's code and generated word lists are left out.

### dll limits

| File | What it does |
| --- | --- |
| Change-The-DLLs.bat | Puts our few changes into the game's own DLLs: a changed menu file may load, and the gun in your hands can be moved further. |
| dll_changes.py | The few bytes we change in Valve's own DLLs, with a check of your file first. |

### docs

| File | What it does |
| --- | --- |
| HOW THE MENU FILE WORKS.md | How code.pbin is built up and what the game checks. |
| HOW THE PACK FILES WORK.md | The rules for pack files (VPK). |
| WHAT EACH DLL DOES.md | What every DLL of the game does and what we found in it. |
| WHAT WE CHANGED.md | Every change to the game folder. |

### game folder files

| File | What it does |
| --- | --- |
| READ ME FIRST.txt | What the files in that folder are for. |

### menu

| File | What it does |
| --- | --- |
| Apply-Buy-Menu-To-Game.bat | The buy menu as a grid with refunds and guns on the ground, the float on items, and sorting by float in the inventory and trade-ups. |
| Apply-Case-Watch-Language-To-Game.bat | The words for Case Watch, XP and Prestige in every language, and the names of the Prestige medals. |
| Apply-Case-Watch-Panel-To-Game.bat | Case Watch in the Watch tab, and the message in the main menu when a case is ready. |
| Apply-Console-Fixes-To-Game.bat | Puts right the game files behind errors in the console at every start. |
| Apply-Duel-Buttons-To-Game.bat | Two buttons in the player menu: challenge to an honour duel, and accept one. |
| Apply-Kill-Feed-Icon-To-Game.bat | The jumping kill icon in the kill feed, with its picture. |
| Apply-Menu-Changes-To-Game.bat | The main menu: the Discord, Website and Help card, the News column moved, the blue HUD colour, and better first settings for new players. |
| Apply-News-To-Game.bat | Your website's news in the main menu instead of the old CS:GO blog. |
| Apply-Operation-To-Game.bat | The Armory shop, the season pass and the case opening, built on the pages of the last operation. |
| Apply-Play-Menu-To-Game.bat | The Play menu without the parts that need Valve's servers, and set-up maps in place of Danger Zone. |
| Apply-Radar-Rings-To-Game.bat | Rings on the radar that show how far your own noise carries. |
| Apply-Ranks-And-Names-To-Game.bat | Our ratings, tiers and levels on the scoreboard, player card, end of match and lobby. |
| Apply-Replay-Controls-To-Game.bat | The control bar for recordings: speeds, ten seconds back and forward, rounds, and a timeline to click on. |
| Apply-Stats-Screen-To-Game.bat | Opens the game's own stats screen for everyone, without a subscription. |
| Apply-Sticker-UI-To-Game.bat | The sticker editor: ten places for stickers, moving, turning and resizing. |
| Apply-Watermark-To-Game.bat | The small mark in the corner of the screen and its fonts. |
| cs_game_tools.py | CS:GO Project game file tools in one program. |
| lang_case_watch.py | Changes the game's words for CS:GO Project: Overwatch becomes Case Watch, the XP lines say what the GC now sends, service medals become Prestige medals and the old skill group words become rating words. |
| pbin_buymenu_base.py | The first step of the refund in the buy menu, for a code.pbin that never had it. |
| pbin_console_fixes.py | Fixes the game's own files behind lines the in-game console printed at every start. |
| pbin_demo_ui.py | Patches csgo/panorama/code.pbin so watching a replay (demo) has a proper control bar along the bottom of the screen, also in Case Watch (Overwatch) case replays. |
| pbin_duel.py | Honour duel buttons in the game's player menu. |
| pbin_item_floats.py | Patches csgo/panorama/code.pbin so the in-game inventory can write each skin's float on its tile (and in the item tooltip), gated on a client cvar the launcher sets at start-up. |
| pbin_killfeed.py | Patches csgo/panorama/code.pbin so the kill feed shows a jumping icon on a kill made while the killer was in the air (the CS2 "in air" icon), and puts the icon's picture into the game folder. |
| pbin_menu.py | CS:GO Project main menu changes. |
| pbin_news.py | Puts our own website news in the game's main menu News column. |
| pbin_operation.py | Patches csgo/panorama/code.pbin so the game's operation shop page (Operation Riptide's, season 10) is the CS2 Ports operation shop, the Armory: players spend Stars on a rarity tier or a collection and get one random skin ... |
| pbin_operation_battle_pass.py | The Battle Pass page (operation_tiers). |
| pbin_operation_edit.py | The small text replacement helpers every page of pbin_operation.py uses. |
| pbin_operation_inspect.py | The Armory's inspect and buy popup (operation_store_inspect), and the glove pictures it shows. |
| pbin_operation_menu_buttons.py | The Armory and Battle Pass buttons on the main menu, and their pictures. |
| pbin_operation_shared_js.py | Operation_util.js: what the Armory, the Battle Pass and the menu buttons all share. |
| pbin_operation_store.py | The Armory shop page (operation_store), and the old Store tab banner. |
| pbin_play_menu.py | The Play menu for a game without Valve's servers. |
| pbin_radar_noise.py | CS:GO Project,: patches csgo/panorama/code.pbin so the radar shows CS2's noise ring (a ring round you the size of how far your footstep or landing carries). |
| pbin_ranks_xp.py | Patches csgo/panorama/code.pbin so the game shows CS:GO Project ratings and tiers instead of CS:GO skill groups, shows the XP rank on the player card, and says Case Watch where the menus had Overwatch words in the layout itself. |
| pbin_stats.py | Patches csgo/panorama/code.pbin so the game's stats screen is CS:GO Project Stats instead of the CS:GO 360 Stats subscription. |
| pbin_sticker_ui.py | Patches csgo/panorama/code.pbin for ten-slot sticker crafts and the free sticker placement editor (csgo_gc client_stickers.cpp):. |
| pbin_watch.py | Case Watch in the game's Watch tab, and its pop-up on the main menu. |
| pbin_watermark.py | Adds the CS:GO Project watermark to the game's interface. |
| PUT EVERYTHING IN MY GAME.bat | Puts every menu change in, one after the other, in the order that works. |

### menu/radar_noise_assets

| File | What it does |
| --- | --- |
| cs_radar_noise.js | CS:GO Project, more sounds: the CS2 noise ring on the radar. |

### menu/watch_assets

| File | What it does |
| --- | --- |
| cs_watch_common.js | CS:GO Project: helpers shared by the Case Watch panel and the main menu pop-up, menu/pbin_watch.py). |
| cs_watch_panel.css | CS:GO Project: the Watch tab's Case Watch and Your Matches panels, menu/pbin_watch.py). |
| cs_watch_panel.js | CS:GO Project: the Watch tab's Case Watch and Your Matches panels, menu/pbin_watch.py). |
| cs_watch_popup.css | CS:GO Project: the Case Watch pop-up at the top of the main menu, menu/pbin_watch.py). |
| cs_watch_popup.js | CS:GO Project: the Case Watch pop-up at the top of the main menu, menu/pbin_watch.py). |

### menu/watermark_assets

| File | What it does |
| --- | --- |
| cs_watermark.css | CS:GO Project: the watermark in the top left of the game. |
| cs_watermark.js | CS:GO Project: the watermark in the top left of the game. |
| make_fonts.py | Makes the two fonts of the small mark. |
| watermark_panel.xml | The layout of the small mark. |
