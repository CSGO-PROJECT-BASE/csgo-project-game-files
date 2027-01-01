# How the pack files work

Most of the game's files are in packs: `csgo/pak01_dir.vpk` is the list, and `pak01_000.vpk` and up hold the files.

## The rules

- **A pack wins.** When a file is in a pack and also loose in a folder, the game takes the one in the pack. To replace a file that is in a pack, it has to be in a pack too.
- **New files can be loose.** A name that is in no pack is found in the folder. Shader files are the exception: once a pack is loaded, loose ones are never read.
- **The list knows the exact size and place of every file.** For each file it holds a check number, which pack it is in, where it starts and how long it is. The game reads exactly that many bytes. If you put a file in a pack, all four have to be right.
- **Don't write in the old packs.** Put your new files in a new pack with the next free number, and change only `pak01_dir.vpk`. Then an update is small, and the old game still works until you swap that one file.
- **The server checks the list too.** With sv_pure on, the server compares packs in pieces of 1 MB with its own list. If the players have a newer `pak01_dir.vpk` than the server, players hang or are thrown out while joining. Give the servers the same `pak01_dir.vpk` first.
- **Packs can be added while the game runs.** Our sticker code writes its own small pack and tells the file system about it. That is in the GC repository, client_stickers_pack_files.

## Making a game smaller

We rewrote 21 packs of our own skin pictures with better packing, 4,164 MB to 2,329 MB. The pictures were the same and maps loaded as fast or faster. We gave the new packs new numbers, so that swapping `pak01_dir.vpk` was the only step that changed the game.

## Models

- A new gun model that players hold in third person needs its own four IK chains, the bones that place the hands. When it borrows them from another model the game crashes.
- The game keeps models in memory from map to map. The only safe moment to throw them out is the main menu.
