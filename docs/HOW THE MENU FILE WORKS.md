# How the menu file works

Everything you see in the main menu, and most of the HUD, comes from one file: `csgo/panorama/code.pbin`. It holds 726 files: layouts (.xml), styles (.css) and scripts (.js).

## What is inside code.pbin

From front to back:

1. Four bytes: the letters PAN and the number 2.
2. 512 bytes: Valve's signature.
3. A zip file. Nothing in it is packed: every file is stored as it is.
4. One byte: the number 2.

## What the game checks

- **The signature.** With the game's own panorama.dll a changed file is refused, with the message "has invalid data". After the change of one byte in "dll limits" it is not. You don't have to make a signature: ours is 512 zeros in the game we shipped, and the tools here simply leave Valve's old one in place.
- **The check number of each file.** Every file in the zip has a check number (CRC32). It has to be right.
- **The size of each file.** The zip says how long each file is, in two places, and the game reads exactly that many bytes. A size that is not right gives you half a menu or none.
- **Not packed.** The game can't read packed files in there. Zip programs pack by default, so don't use one.
- **The note at the end of the zip.** It starts with "XZP1 0". Leave it.

The tools in the "menu" folder do all of this for you.

## How the tools work

Each tool makes one change. It opens your own code.pbin, looks for the exact lines it needs, changes them, and writes the file back. If a line is not there, or is there twice, it stops and changes nothing. The untouched files are kept inside code.pbin in a folder of their own, so a tool can be run again.

There is none of Valve's own files in this repository. You need your own copy of the game.

Double-click `menu/PUT EVERYTHING IN MY GAME.bat` for all of them, or an `Apply` file for one.

The order matters, because some tools change the same file: the buy menu first, then the stickers, and the Play menu last. `PUT EVERYTHING IN MY GAME.bat` has the right order.

## How to make your own change

1. Take a small tool as an example. `pbin_play_menu.py` is the shortest one.
2. To look inside code.pbin, use `read_entries` in `pbin_item_floats.py`. It gives you every file with its name.
3. Names in there have backslashes, such as `panorama\scripts\mainmenu.js`.
4. Many files have lines of only spaces. Those were Valve's comments, blanked out before release. Keep them, or line numbers in errors stop making sense.

## Things we learned about the menus

- Scripts and the game talk through console settings. `GameInterfaceAPI.GetSettingString` reads one and `ConsoleCommand` runs a command. That is how our DLL tells the menu something: it fills a setting, and the script looks at it a few times a second.
- A script that asks too often costs frames. Look only while your panel is on the screen.
- A setting that does not exist yet gives an error, so put the question in a try.
- An error in one script stops that whole file. Test with the console open.
- A new picture can be a loose file in `csgo/panorama/images`. SVG and PNG both work.
- A new font needs two things: the font file in `csgo/panorama/fonts`, and a line with the start of its name between fontpattern tags in `fonts.conf`.
- `ui-scale` in a style makes a whole panel smaller, which is handy for narrow screens.
- The old operation pages are all still there. They only need the game to say that an operation is running.
- The script engine is old. Newer JavaScript does not work.
