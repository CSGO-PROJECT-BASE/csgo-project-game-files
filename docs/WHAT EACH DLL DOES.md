# What each DLL does

CS:GO is one small program and a lot of DLLs. We had no source code for this build, so everything here comes from reading the DLLs themselves, running tests, and reading crash files. This page says for each one what it does, what we found in it, and what our code does with it.

The build is the last CS:GO: version 1575 in steam.inf, October 2023, 32-bit, DirectX 9. The places at the end of this page are for that build only.

**How the changes are made.** Only two DLLs are changed on disk, and only by a few bytes (see the folder "dll limits"). Everything else is done while the game runs: our own DLL, the GC, is loaded first and changes things in memory. Nothing of that is saved. When a DLL is not the build we expect, our code leaves it alone and says so in gc_log.txt.

The file names in the "Where" lines are in the GC repository.

---

## The game itself

### client.dll

**What it does.** The player's half of the game: what you see, the HUD, your gun, the menus' connection to the game, the scoreboard, the inventory.

**What we found**

- The menus ask it which operation is running, and in this last build the answer is fixed: none. That one answer is why no operation page can open. Changing the answer brings every operation page back to life.
- Its list of your items is searched from the top for every single item that comes in. With 385 items that takes a fifth of a second. With 5,585 items it took 42 seconds, a black screen at the start of the game.
- The two functions that turn angles into rotations are its busiest ones, and nearly all of their time goes into one very old processor instruction for sines and cosines.
- It looks for a player under your crosshair on every single frame, only to show a name.
- The picture of a sniper scope is cut to a frame that is measured once, when the HUD loads. If the size was wrong at that moment, part of the scope is missing until the HUD is loaded again.
- The "Newest" order in the inventory goes by item number, not by when you got the item.
- While a recording plays, it stops smoothing movement when it has heard nothing from the server for half a second of real time. That is why slow filming flickers.
- The win chance graph at the end of a round is still complete. Only the message that fills it was never sent any more.
- The limits of the settings for moving your gun, viewmodel_fov and viewmodel_offset, are plain numbers in the code. Raising them needs no other change.
- It reads each player's rank from a value the server sends. Our servers send nothing there, so our own rating can be put in its place.

**What we do with it.** On disk: the gun limits. While it runs: the operation answer, a quick look-up table for items, faster sines and cosines, the name check less often, the scope frame, the inventory order, smooth filming, the win chance graph, ratings on the scoreboard, stickers in any place, charms, the film layers.

**Where.** client_operation, client_so_index, client_fast_sincos, client_playerid, client_scope_size, client_inventory_order, client_film_smoothing, client_winchance, client_progress, client_stickers, client_movie_layers, client_stats_look, cs2_items.

### server.dll

**What it does.** The rules of the match: buying, damage, rounds, bots, grenades. It runs on the match server. It also runs on your own PC when you play offline.

**What we found**

- A grenade that you let go leaves your hand a tenth of a second later. Changing weapon inside that moment cancels the throw, without the game telling you.
- It keeps what each player bought in fixed lists by item number, so new item numbers need those lists to be stretched.
- The code that worked out the win chance on Valve's own servers is an empty shell in this build.
- The place of every value, such as a player's money or armour, can be read from the game's own network tables. That is safer than fixed numbers, and it works the same on Windows and Linux.

**What we do with it.** Refunds in the buy menu, picking up guns from the buy menu, the silent reload, the grenade fix, the jumping kill icon, the numbers for new guns.

**Where.** refund and its parts, silent_reload, grenade_swap, cs2_items. On Linux the same code runs inside server.so.

**A mistake we made, so you don't have to.** Our own shipped client.dll and server.dll had more changes than they needed. Somebody raised the gun limits by replacing the numbers 2 and 2.5 everywhere they looked right, and that also hit things like sparks, blood, bubbles, water splashes and the timing of bots. Nobody noticed, but none of it was wanted. The tool in "dll limits" changes only the places that really are the gun limits. server.dll needs no change on disk at all.

---

## The engine

### engine.dll

**What it does.** The heart: it loads maps, talks to the server, plays recordings, keeps the console settings, plays sound, and runs one frame after the other.

**What we found**

- **steam.inf.** At the start it reads five lines from it: PatchVersion, ClientVersion, ServerVersion, ProductName and AppID. If one is missing you get "Unable to load version from steam.inf", and nothing else causes that message.
- **The sound cache can lock the game up.** To throw out an old sound, it stops that sound's file from being read and waits for that, while holding the lock the file read needs. With the normal 256 MB this almost never happens. With a smaller cache the game froze for good as soon as it was full. The cure is to never pick a sound that is still loading. After that the cache can be 64 MB.
- **Every model is loaded with the map.** Three hidden settings force about 2,200 models in on Dust 2. With them off, a model is loaded when it is first seen, which saves 200 to 400 MB.
- **Clearing memory breaks some models.** The console command r_flushlod reads the header of every model again. At the main menu the map file is already closed, so models that live inside a map file can't be read, and they become red ERROR boxes the next time.
- **Sound stays on the old device.** Windows tells it when you plug in a headset, but the functions that should listen are empty. It does have a complete restart for its sound, which runs when a certain number is set to 1.
- **A refused player leaves a server running.** When a map on your own PC refuses you, its server keeps running, and the next map loads for ever.
- **Recordings without kills crawl.** It read the whole recording again for highlights on every step.
- Its console settings can be found by name through one of its interfaces, also the hidden ones. That is how our code and the menus talk to each other.
- When it can't go on it writes one line with the severity "error" and then ends the game. Catching that line tells you why a game closed. The crash file only names tier0.dll.

**Where.** client_cache_limits and its parts, client_model_error_repair, client_sound_device, client_leftover_server, client_held_map, client_tidy_and_highlights, client_error_note, client_clean_exit, appid.

### tier0.dll

**What it does.** The floor everything stands on: memory, threads, the log and timing.

**What we found**

- A game that runs out of memory always ends in here, with the Windows code 0xC0000409. So "it crashed in tier0" mostly means "out of memory".
- The game is a 32-bit program, so it can never use more than 4 GB. At about 3,900 MB in use the next big picture ends it.
- Small pieces of memory come from one store of 224 MB. When it is full it is tidied, and that tidying needs more room than some helper threads have. Starting to record at such a moment closed the game.

**Where.** client_error_note, client_tidy_and_highlights, client_memory_map.

### vstdlib.dll

**What it does.** Small shared helpers. The console settings and the random numbers live here.

**What we found.** The random numbers are the well-known "minimal standard" generator. With the same start number it always gives the same row, which is why the pattern of a skin can be worked out outside the game.

**Where.** launcher repository, source_assets, for the 3D view of a skin.

### datacache.dll

**What it does.** Keeps loaded models, up to 1024 MB.

**What we found**

- A smaller limit does not help. The engine keeps using a model after asking for it once, so throwing models out during a match crashed the game. The only safe moment is the main menu.
- When a model can't be read it gets a mark and is never tried again, also when the file is there later. That is the red ERROR box. Taking the mark off and asking again repairs it.

**Where.** client_cache_limits_find_and_model_limit, client_cache_limits_menu_flush, client_model_error_repair.

### filesystem_stdio.dll

**What it does.** Reads files, from folders and from pack files.

**What we found.** Packs are searched first. A loose file with the same name as one in a pack is never seen. Once any pack is loaded, loose shader files are refused, whatever folder they are in. "HOW THE PACK FILES WORK.md" has the rest.

**Where.** client_stickers_pack_files, which adds a pack while the game runs.

### launcher.dll

**What it does.** The small DLL that csgo.exe starts. It reads the start options, loads the other DLLs and starts the engine.

**What we found.** After a restart with the console command _restart it runs the engine again inside the same program. The exe itself does nothing but load this DLL, so you can write your own exe. Ours loads the GC first and then hands over.

**Where.** launcher/launcher_win in the GC repository.

---

## Drawing

### materialsystem.dll

**What it does.** Decides what every surface looks like. It also paints the skins.

**What we found**

- A skin is painted while you play: pattern, wear and masks go into one picture, on a thread of its own. The picture is then packed small, quickly and not very well, and its smaller sizes are made by a simple average. That is why a skin looks softer in the hand than in the inspect view.
- That thread could paint a skin that was already thrown away, for example after changing a video setting during a match. That closed the game.
- After painting, the picture is thrown away. When all textures are loaded again, every skin has to be painted afresh, and your gun is black for a second or two.
- It sets four drawing buffers of 16 MB aside, of which less than 1 MB each is ever used.
- Closing the game sometimes crashed in its clean-up, about one time in seven when a map had just loaded.

**What we do with it.** Better packing and sharper smaller sizes, a guard for thrown away skins, a copy of each finished skin on disk, smaller buffers, and leaving the game before the clean-up that crashes.

**Where.** skin_quality, composite_mips, composite_fix, skin_refill, client_queued_buffers, client_clean_exit. The long story is in the GC repository, docs/SKIN_QUALITY.md.

### shaderapidx9.dll

**What it does.** Talks to DirectX 9 and through it to the graphics card.

**What we found**

- It waits for the graphics card with a nap of one thousandth of a second. That nap is about 3.5 percent of the frame.
- Loading every texture again while a map is loaded takes 1 to 1.6 GB in two seconds, because a spare copy is made of each upload. That can run the game out of memory. At the main menu it costs nothing.
- It never sets the sharpness of textures. "docs/LOD_BIAS.md" in the GC repository says how that could be used for skins only.
- Its picture format called RGBA8888 is really stored as blue, green, red, alpha.

**Where.** client_texture_reload_room, client_first_shot_ready, skin_quality.

### studiorender.dll

**What it does.** Draws models, and wraps stickers and marks onto them.

**What we found.** It has a fixed limit for how many triangles stickers may use. Raise it without care and you pass the limit of the drawing call after it, which ends the game with "too many indices for index buffer". Both have to be guarded.

**Where.** client_stickers_decal_rules.

### stdshader_dx9.dll

**What it does.** Holds the game's own shaders, the small programs that run on the graphics card.

**What we found.** It has a hidden shader called DebugDepth, which draws everything by its distance. Our depth layer for films is that one. The graphics driver builds each shader the first time something is drawn with it, and that is the small freeze at the first shot of a game.

**Where.** client_movie_layers, client_first_shot_ready.

---

## Menus and HUD

### panorama.dll

**What it does.** Draws the menus and most of the HUD. It works like a web browser: layout files, style files and scripts.

**What we found**

- All of the menu's files are in one file, code.pbin, with Valve's signature at the front. When the signature is not right it says "has invalid data" and stops. The check ends in one jump. Changing one byte there makes the game load any code.pbin, and with that every menu can be changed. "HOW THE MENU FILE WORKS.md" says the rest.
- It has settings for its own frame limit, but they are hidden in this build.
- Drawing the HUD takes about 10 percent of the main thread. The scripts are less than half a percent of it, so making scripts faster gains nothing. Fewer panels that change their look does.
- It can fetch things from the web, but nothing in the game uses that.

**Where.** "dll limits" here for the one byte, client_panorama_fps in the GC repository.

### panoramauiclient.dll

**What it does.** The part of Panorama that opens windows and passes on the mouse and keyboard. We only looked at it for memory and change nothing.

### v8.dll

**What it does.** Runs the menu's scripts. It is Google's own JavaScript engine, version 5.8 from 2017. Arrow functions, let and const work. Anything newer, such as optional chaining with a question mark and a dot, does not.

**What we do with it.** Nothing.

### vgui2.dll and vguimatsurface.dll

**What they do.** The menus from before Panorama. The console, the scope, the crosshair names and some old HUD parts still use them.

**What we found.** One of them asks Windows for the keyboard layout on every frame, a small waste. The numbers of the functions in a vgui panel are different from the ones in Valve's public source, so count them again before you call one.

**Where.** client_scope_size.

### serverbrowser.dll

**What it does.** The old server browser. We never use it: the launcher has its own server list.

---

## Sound, input and movement

### soundsystem.dll, phonon.dll and XAudio2_7.dll

**What they do.** The first holds a small part of the sound code (most of it is in engine.dll), the second is the 3D sound, Steam Audio, and the third is Microsoft's sound output.

**What we found.** The 3D sound holds 30 to 45 MB. We change nothing in them. All sound fixes are in engine.dll.

### inputsystem.dll

**What it does.** Mouse, keyboard and controller. We change nothing.

### vphysics.dll

**What it does.** Falling props and guns. We change nothing.

---

## Scripts, words and the rest

### vscript.dll

**What it does.** Runs scripts inside a map, in a language called Squirrel. The files end in .nut.

**What we found.** A script can do a lot more than maps ever used: move bots, give guns, draw lines, read the round. Our whole warm-up mode is one. It can't read numbers written with an exponent, such as 1e9, and a file with one in it does not start at all.

**Where.** launcher repository, assets/game_routine.

### localize.dll

**What it does.** Reads the words of the game from `csgo/resource/csgo_english.txt` and the files of the other languages. Those are saved as UTF-16. Save one as something else and every word in the game turns into its code name.

**Where.** menu/lang_case_watch here.

### matchmaking.dll

**What it does.** Valve's own matchmaking, lobbies and the list of map groups from `gamemodes.txt`. We don't use its matchmaking. The set-up maps in the Play menu come from its map groups.

### steamnetworkingsockets.dll

**What it does.** Steam's newer way for two programs to talk to each other. Our GC on a player's PC and the one on the match server use the same way, through Steam, to swap items.

**Where.** networking_client and networking_server.

### DLLs we never touched

mdllib, scenefilecache, soundemittersystem, imemanager, video, valve_avi, the libav files (video), the cairo, pango, glib and freetype files (text in the menus), vaudio (voice), sixense and xinput (controllers), and adminserver.

---

## Steam

### steam_api.dll and steamclient.dll

**What they do.** The first is in the game folder and is the door to Steam. The second belongs to Steam itself.

**What we found**

- The game asks for its game coordinator through steam_api.dll. Our GC sits exactly there and answers in Valve's place. That is the idea of csgo_gc, which this is built on.
- About one start in 25 hung for good. steamclient.dll asked Windows for random numbers while it was being loaded, and another thread asked for the same at that moment. Each waited for the other. Asking once ourselves, before anything else, cured it: no hang in 300 starts.
- Steam's addresses change with every update of Steam, so never write one down.

**Where.** steam_hook, crypto_warmup, networking_client, networking_server.

---

## The places, for people who want to look themselves

The numbers count from where the DLL starts in memory.

| DLL | Place | What is there |
| --- | --- | --- |
| panorama.dll | 0x140507 | the jump after the signature check of code.pbin |
| panorama.dll | 0x83BB0 | drawing one panel and everything inside it |
| client.dll | 0x419F30 | the limits of viewmodel_fov; the offsets follow it |
| client.dll | 0x1E99B0 | the half second guard that stops the smoothing |
| client.dll | 0x4BDB10 | setting the frame of the scope |
| client.dll | 0x2F1120 | the step every HUD part makes each frame |
| client.dll | 0x532180 | the crosshair and the names over heads |
| engine.dll | 0x1436B0 | the command r_flushlod |
| engine.dll | 0x1505A0 | reading every model's header again |
| datacache.dll | 0xAFFD | putting the ERROR mark on a model |
| tier0.dll | 0x29314 | where the game ends itself |
| tier0.dll | 0xC110 | tidying the store for small pieces |
| materialsystem.dll | 0x3FABF, 0x3ED5F, 0x3F11B, 0x3F0A1 | how a finished skin is packed and made smaller |
| shaderapidx9.dll | 0x17A5B | the nap while waiting for the graphics card |
| shaderapidx9.dll | 0x2A550 | the spare copy of every texture upload |
| filesystem_stdio.dll | 0x4BB1, 0x4371 | refusing loose shader files |
| filesystem_stdio.dll | 0x8EB5 | searching the packs first |
| launcher.dll | 0x4A1A | running the engine again after a restart |

## How to find a place in another build

1. Look for a text the code uses, such as "has invalid data". Any program that takes DLLs apart (Ghidra is free) shows which code uses a text.
2. Take the bytes round the place, and leave out the ones that are addresses, because those move.
3. Search for those bytes in the other build. Only trust it when they are there exactly once. All our code does the same: no match, or two matches, and it does nothing.
4. Check that what you change is what you think it is. See our mistake under server.dll.
