# CS:GO Project game files

CS:GO Project is CS:GO as if it had never stopped being worked on: our own launcher with matchmaking, our own game coordinator, a server plugin, a Discord bot and a website.

This part is what we did inside the game folder itself:

- **menu** - our changes to the game's menus and HUD, as small tools that put them into your own copy: the main menu, the buy menu as a grid with refunds, the sticker editor, the Armory and season pass, the case opening, the stats screen, ranks on the scoreboard, the replay bar, the radar rings, Case Watch and more.
- **dll limits** - the few bytes we change in two of Valve's DLLs, with a tool that checks your file first.
- **game folder files** - our own small files that go into the game folder as they are.
- **docs** - what we found out. Start with "WHAT EACH DLL DOES.md", a breakdown of every DLL we took apart. "HOW THE MENU FILE WORKS.md" and "HOW THE PACK FILES WORK.md" explain how to get the game to load changed files. "WHAT WE CHANGED.md" lists every change.

There are no Valve files in here. You need your own copy of the game, and the tools change that.

**New to the code? Start with CODE GUIDE.md.** It says how this part is built up, where to change the common things, and what every file does.

## Thank you

Whether you played one match with us or hundreds, thank you. We wanted to make CS:GO as if it had never stopped being worked on. For a few months, with you lot, we got to find out what that looks like.

- **Everyone who played.** You gave your evenings to a game that was still being built, and you told us what was broken.
- **Our staff, past and present.** You answered the tickets, read the appeals, tested things late at night, and got very little for it.
- **BreeL**, for making a video about us when nobody had asked and nobody had paid. Those were the busiest days we ever had. Спасибо, BreeL!
- **Everyone who donated.** You helped cover the costs and kept the servers on for everybody else.
- **The people whose work this stands on.** They are named further down this page.

If we ever let you down or upset you, sorry.

## If you use any of this code

You are welcome to use it. There are two things we ask for.

**1. Say where it came from.** If you use any of our code, your app, your game or your website must have a section that people can find, which says that it was used from [our GitHub](https://github.com/CSGO-PROJECT-BASE) and thanks Eibson and Diah for it. For example:

> Parts of this project come from the CS:GO Project GitHub. Thank you to Eibson and Diah.

Put this link next to it: https://github.com/CSGO-PROJECT-BASE

**2. One percent for veterans.** The code is free to use, and that includes using it commercially. If you receive payments or donations, you must donate 1% of the income that uses our code to any UK veterans charity. You pick the charity.

The full wording is in TERMS.md.

## What you need

- Your own copy of the last CS:GO, version 1575 (on Steam: CS2, Properties, Betas, csgo_legacy)
- Python 3.10 or newer. Nothing else has to be installed with it.
- For most of the changes to do anything: csgo-project-gc, because the menus show what the GC tells them

## Building it and setting it up

Work on a copy of the game folder, never on the one Steam keeps up to date.

1. `dll limits/Change-The-DLLs.bat` - lets the game load a changed menu file. Do this one first.
2. `menu/PUT EVERYTHING IN MY GAME.bat` - puts every menu change in. Or pick the ones you want from the `Apply` files.
3. Copy what is inside `game folder files` into your game folder.
4. Start the game with `-insecure`, or through your own launcher. Never use a changed game folder on Valve's servers.

Both tools keep the game's own files next to the changed ones, so you can always go back.

Before you give it to others, change the addresses. Look for `example.com` and `your-invite` in the menu folder.

## Other people's work in here

- The menus the tools change are Valve's. None of Valve's text is in here beyond the few lines a tool needs to find its place.
- The fonts are made from [Fraunces](https://github.com/undercasetype/Fraunces) and [Sofia Sans](https://github.com/lettersoup/Sofia-Sans), under the SIL Open Font License. The licences are beside the fonts

## What is not in here

- **Valve's files.** You need your own copy of CS:GO from Steam. No game files, maps, models, sounds or pictures from Valve are included.
- **Settings and passwords.** Everything that belonged to our own servers was taken out. Where you see `example.com`, `127.0.0.1`, `YOUR_SERVER_ID` or a number such as `100000000000000001`, put your own in.
- **Our pictures.** The logos and screenshots are plain placeholders with the same names and sizes. Swap in your own.
- **Some of our features.** A few things we worked hard on are held back. the play of the game, the team intro and winners screen, and the smarter bots

We are not looking after this code any more, so there is no support and there will be no updates.

## The other parts

Each part is its own project. Put them next to each other in one folder, with these names, because some of them look for each other.

| Part | What it is |
|---|---|
| [csgo-project](https://github.com/CSGO-PROJECT-BASE/csgo-project) | The front page |
| [csgo-project-launcher](https://github.com/CSGO-PROJECT-BASE/csgo-project-launcher) | The app players open, and the host program that runs the community |
| [csgo-project-gc](https://github.com/CSGO-PROJECT-BASE/csgo-project-gc) | The game coordinator: items, cases, skins, stickers, charms and most of the changes inside the game |
| [csgo-project-game-files](https://github.com/CSGO-PROJECT-BASE/csgo-project-game-files) | Our changes to the game folder: the menus, what each DLL does, and what we found out |
| [csgo-project-server-plugin](https://github.com/CSGO-PROJECT-BASE/csgo-project-server-plugin) | The game server plugin, with Honour Duels and Ghost Hunt |
| [csgo-project-website](https://github.com/CSGO-PROJECT-BASE/csgo-project-website) | The website |
| [csgo-project-discord-bot](https://github.com/CSGO-PROJECT-BASE/csgo-project-discord-bot) | The Discord bot |
| [csgo-project-installer](https://github.com/CSGO-PROJECT-BASE/csgo-project-installer) | The installer and updater |
| [csgo-project-manifest-builder](https://github.com/CSGO-PROJECT-BASE/csgo-project-manifest-builder) | The tool that puts a new update out |
| [csgo-project-rank-helper](https://github.com/CSGO-PROJECT-BASE/csgo-project-rank-helper) | The helper that reads a player's Premier rank for the Discord bot |
| [csgo-project-recording-reader](https://github.com/CSGO-PROJECT-BASE/csgo-project-recording-reader) | The tool that reads match recordings for the stats, clips and replays |

