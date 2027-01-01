# What we changed in the game folder

We compared our finished game folder with a clean copy of the last CS:GO. 63 files were different and about 7,300 were new. This page lists what we changed ourselves, and where to find it here.

## The menus and the HUD (code.pbin)

Each line is one tool in the "menu" folder. The top of each .py file says exactly what it changes and why.

| Tool | What the player sees |
| --- | --- |
| Apply-Buy-Menu | The buy menu as a grid. Click a tile again to sell it back. Guns on the ground near you have their own list. The float on every item, and sorting by float in the inventory and trade-ups |
| Apply-Sticker-UI | Ten places for stickers, and a panel for moving, turning and resizing one before you put it on |
| Apply-Kill-Feed-Icon | A small jumping icon for a kill in the air |
| Apply-Stats-Screen | The stats screen that used to cost money, open for everyone and filled with your own server's numbers |
| Apply-Duel-Buttons | Challenge a player to an honour duel from their menu |
| Apply-Ranks-And-Names | Your own rating, tier, level and Prestige on the scoreboard, the player card and the end of the match |
| Apply-Menu-Changes | A card with three buttons on the main menu, the News column moved, a new HUD colour, better first settings |
| Apply-Console-Fixes | No more errors in the console at the start |
| Apply-News | Your website's news on the main menu |
| Apply-Operation | The Armory shop, the season pass and the case opening, built on the pages of Operation Riptide |
| Apply-Replay-Controls | A bar under a recording: speeds, ten seconds back and forward, rounds, and a timeline with the kills and the bomb |
| Apply-Radar-Rings | A ring on the radar that shows how far your shots, steps, jumps and reloads can be heard |
| Apply-Case-Watch-Panel | Case Watch, our Overwatch, in the Watch tab |
| Apply-Play-Menu | No buttons for things that need Valve's servers, and set-up maps in place of Danger Zone |
| Apply-Watermark | The small mark in the corner, which also shows the warm-up mode's scores |
| Apply-Case-Watch-Language | The new words, in every language |

**Tested like this:** all of them were put into a clean code.pbin, one after the other, in the order of `PUT EVERYTHING IN MY GAME.bat`. Every one found its place, every changed script passes a syntax check, and the result was compared with the menu file we really shipped. It has not been started in the game again since the name was changed to CS:GO Project, so look at each screen once.

## The DLLs

Two files and a few bytes. See "WHAT EACH DLL DOES.md" and the folder "dll limits".

## Settings files

- **default.cfg** - four old settings taken out that this build does not know. Apply-Console-Fixes does it.
- **config_default.cfg** - better first settings. The game runs this file only for a player who has no config.cfg yet, so nobody's own settings change. Apply-Menu-Changes does it.
- **gamemode_competitive.cfg and gamemode_competitive2v2.cfg** - `bot_defer_to_human_goals` from 1 to 0. Bots then plant and defuse by themselves and don't wait for a player to do it.
- **steam.inf** - only the app number. The GC does that by itself at the start (appid.cpp).
- **gameinfo.txt** - only the name of the game on the loading screen, the two lines "title" and "title2".

## Our set-up maps

The Play menu can start maps for setting up a crosshair, a config or your aim. The maps are made by other people, so get them from the Steam Workshop and put them in `csgo/maps`. Then change two places in `csgo/gamemodes.txt`:

1. In the list of map groups for Danger Zone (look for `mg_dz_sirocco`), put your own names:

```
"mg_setup_config"     "0"
"mg_setup_aim"        "1"
```

2. In the block "mapgroups", add one for each:

```
"mg_setup_config"
{
    "imagename"         ""
    "nameID"            "#SFUI_Mapgroup_setup_config"
    "name"              "mg_setup_config"
    "grouptype"         "reserves"
    "icon_image_path"   "map_icons/map_icon_NONE"
    "maps"
    {
        "the_name_of_the_map"   ""
    }
}
```

The word after `nameID` goes in `csgo/resource/csgo_english.txt` with the text the player should see.

## What is not in here

- Guns, knives, gloves, maps, models, sounds and pictures. They are Valve's, or came from CS2, or were made by other people.
- `items_game.txt` and the language files. The tools change your own copies.
- The play of the game, the team intro and the winners screen, and the files for the smarter bots. We are keeping those.
