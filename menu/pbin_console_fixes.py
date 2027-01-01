#!/usr/bin/env python3
"""
Fixes the game's own files behind lines the in-game console printed at every
start (14 Nov 2026).

    python3 pbin_console_fixes.py <path/to/code.pbin> [--check]
    cs-game-tools.exe console "<path/to/code.pbin>"

    <path/to/code.pbin> is csgo/panorama/code.pbin in the game folder; the
    other files are found from there.
    --check     work everything out and print it, but write nothing

WHAT IT FIXES (each line is what the console used to say)

  Resource materials\\panorama\\images\\icons\\ui\\globe.svg failed to load.
    panorama\\layout\\mainmenu_news.xml (in code.pbin) has a Perfect World
    logo, hidden everywhere else, whose picture is not in this game. The
    picture is taken off the hidden logo, so nothing tries to load it. Its
    original is kept inside code.pbin under panorama\\_cs_console_orig\\ and a
    second run starts from it.

  Unknown command "cl_teamid_min" / "cl_teamid_max" / "cl_teamid_overhead"
  Can't use cheat cvar cl_teamid_overhead_maxdist in multiplayer ...
    csgo/cfg/default.cfg, the first file the game runs, still set four
    settings this version of the game no longer has (they set the old
    overhead team names). The four lines and their heading are taken out;
    the view bob and view model lines above them stay as they are.

  **** Unable to localize '#matchdraft_phase_action_wait' ...
  **** Unable to localize '#Panorama_CSGO_Spray_Cursor_Hint' ...
  **** Unable to localize '#GenericConfirmText_Label' ...
    Three words the game's menus ask for were never in the language file.
    They are added to csgo/resource/csgo_english.txt (other languages fall
    back to English for a word they do not have):
      matchdraft_phase_action_wait      "Waiting For Opponent" (the map
                                        draft shows this until it knows
                                        which pick or ban it is waiting for)
      Panorama_CSGO_Spray_Cursor_Hint   the graffiti wheel's "Enable Cursor"
                                        hint, the same text as the game's own
                                        Panorama_CSGO_Spray_EnableMouse
      GenericConfirmText_Label          "Type it here to confirm:" (the label
                                        over the box in a popup that asks you
                                        to type something to confirm)
    The file is read and written as UTF-16 the way lang_case_watch.py
    does it, every other key and value is checked to be unchanged, and a
    copy is kept first.

  --- Missing Vgui material vgui/store/store_item_bg (and 20 more)
    The old CS:GO store screens (not used, but still loaded at start-up)
    name 16 pictures that are not in this game. Each gets a small material
    that draws nothing, in csgo/materials/vgui/store/ (and
    csgo/materials/vgui/btn_econ_blue.vmt).

THE OTHER CONSOLE LINES are fixed elsewhere: the launcher's start-up file
(launcher/src/game_launch.cpp), the GC (client_console_tidy.cpp and the Steam
stats in steam_hook.cpp) and the Battle Pass picture (pbin_operation.py).

NEW GAME FILES. The .vmt files are new and default.cfg and csgo_english.txt
change, so they go out to players through the update manifest with
code.pbin.

Running it again is safe: anything already done is left alone.
"""

import argparse
import datetime
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pbin_item_floats import ENVELOPE_HEAD, read_entries, write_zip  # noqa: E402
from lang_case_watch import parse_tokens_block, read_utf16  # noqa: E402

BACKUP_PREFIX = b'panorama\\_cs_console_orig\\'
NEWS_TARGET = b'panorama\\layout\\mainmenu_news.xml'
GLOBE_SRC = ' src="file://{images}/icons/ui/globe.svg"'
GLOBE_LINE_MARK = 'news-panel-navbar-pwglobal'

TEAMID_LINES = [
    '//teamid vars',
    'cl_teamid_min 100',
    'cl_teamid_max 400',
    'cl_teamid_overhead 1',
    'cl_teamid_overhead_maxdist 3000',
]

NEW_TOKENS = [
    ('matchdraft_phase_action_wait', 'Waiting For Opponent'),
    ('Panorama_CSGO_Spray_Cursor_Hint', '<b>[{g:csgo_key:spray_mouse_enable}]</b> Enable Cursor'),
    ('GenericConfirmText_Label', 'Type it here to confirm:'),
]

MISSING_VGUI = [
    'vgui/store/store_item_bg',
    'vgui/store/store_item_bg_highlight',
    'vgui/store/store_item_sel_bg',
    'vgui/store/store_item_pickup_bg',
    'vgui/store/store_preview_bg',
    'vgui/store/store_bottom_bar_button_bg',
    'vgui/store/store_bottom_bar_button_highlight_bg',
    'vgui/store/store_default_dialog',
    'vgui/store/store_backpack_bg',
    'vgui/store/store_backpack_bg_highlight',
    'vgui/store/store_discount_corner',
    'vgui/store/store_tooltip_bg',
    'vgui/store/store_tab_selected',
    'vgui/store/store_tab_unselected',
    'vgui/store/button_econ_blue_over',
    'vgui/btn_econ_blue',
]

# Draws nothing: no picture, colour black, fully see-through.
EMPTY_VMT = (
    '// CS:GO Project (menu/pbin_console_fixes.py, 14 Nov 2026): the old\r\n'
    '// CS:GO store screens name this picture and it is not in this game. This\r\n'
    '// material draws nothing; it is only here so the console stops saying\r\n'
    '// "Missing Vgui material" at every start.\r\n'
    '"UnlitGeneric"\r\n'
    '{\r\n'
    '\t"$color" "[0 0 0]"\r\n'
    '\t"$alpha" "0"\r\n'
    '\t"$translucent" "1"\r\n'
    '\t"$vertexcolor" "1"\r\n'
    '\t"$vertexalpha" "1"\r\n'
    '\t"$ignorez" "1"\r\n'
    '}\r\n'
)


def stamp():
    return datetime.datetime.now().strftime('%Y%m%d_%H%M%S')


def backup_file(game, path):
    """Copies path aside before it changes: to <game>/.dev/backups when that
    folder exists (it never ships to players), otherwise next to the file."""
    folder = os.path.join(game, '.dev', 'backups')
    name = os.path.basename(path) + '.bak_pre_console_fixes_' + stamp()
    backup = os.path.join(folder, name) if os.path.isdir(folder) else path + '.bak_pre_console_fixes_' + stamp()
    shutil.copyfile(path, backup)
    if open(backup, 'rb').read() != open(path, 'rb').read():
        raise SystemExit('the backup of %s did not come out the same; nothing written' % path)
    return backup


def write_checked(game, path, old, new, check):
    if new == old:
        print('  already done')
        return
    if check:
        print('  would write (--check)')
        return
    backup = backup_file(game, path)
    open(path, 'wb').write(new)
    if open(path, 'rb').read() != new:
        raise SystemExit('%s did not read back the same; put back %s' % (path, backup))
    print('  written; the old file is kept as %s' % backup)


# --- code.pbin ----------------------------------------------------------------

def patch_news(xml):
    lines = xml.split('\n')
    hits = [i for i, line in enumerate(lines) if GLOBE_LINE_MARK in line and GLOBE_SRC in line]
    if len(hits) != 1:
        raise SystemExit('mainmenu_news.xml: the hidden Perfect World globe logo was not found exactly once')
    lines[hits[0]] = lines[hits[0]].replace(GLOBE_SRC, '')
    return '\n'.join(lines)


# Changes the menu files in code.pbin.
def fix_pbin(pbin, game, check):
    print(pbin)
    blob = open(pbin, 'rb').read()
    if blob[:4] != b'PAN\x02':
        raise SystemExit('%s does not start with PAN\\x02; not a code.pbin' % pbin)
    head = blob[:ENVELOPE_HEAD]
    trailer = blob[-1:]
    entries, comment = read_entries(blob[ENVELOPE_HEAD:-1])
    names = [e[0] for e in entries]
    for name in names:
        if name.endswith(b'\\' + NEWS_TARGET) and not name.startswith(BACKUP_PREFIX):
            raise SystemExit('%s is also changed by another tool (%s); stopping' % (NEWS_TARGET.decode(), name.decode()))
    if NEWS_TARGET not in names:
        raise SystemExit('%s is not in the archive' % NEWS_TARGET.decode())
    index = names.index(NEWS_TARGET)
    backup_name = BACKUP_PREFIX + NEWS_TARGET
    if backup_name in names:
        original = entries[names.index(backup_name)][1]
    else:
        original = entries[index][1]
        if GLOBE_SRC.encode() not in original:
            raise SystemExit('%s has no globe picture and no kept original; run this on a code.pbin '
                             'from a backup' % NEWS_TARGET.decode())
        e = entries[index]
        entries.append((backup_name, original, e[2], e[3], e[4]))
    text = original.decode('utf-8')
    crlf = '\r\n' in text
    work = text.replace('\r\n', '\n') if crlf else text
    work = patch_news(work)
    if crlf:
        work = work.replace('\n', '\r\n')
    e = entries[index]
    entries[index] = (e[0], work.encode('utf-8'), e[2], e[3], e[4])
    print('  %s: the hidden globe logo no longer loads a missing picture' % NEWS_TARGET.decode())

    out = head + write_zip(entries, comment) + trailer
    if out == blob:
        print('  code.pbin already has this; nothing written')
        return
    if check:
        print('  would write code.pbin (--check)')
        return
    dev_backups = os.path.join(game, '.dev', 'backups')
    if os.path.isdir(dev_backups):
        backup = os.path.join(dev_backups, 'code.pbin.bak_pre_console_fixes_' + stamp())
    else:
        backup = pbin + '.bak_pre_console_fixes_' + stamp()
    open(backup, 'wb').write(blob)
    open(pbin, 'wb').write(out)
    print('  patched code.pbin in place; original kept as %s' % backup)


# --- csgo/cfg/default.cfg -----------------------------------------------------

# Takes the lines that only gave console errors out of default.cfg.
def fix_default_cfg(game, check):
    path = os.path.join(game, 'csgo', 'cfg', 'default.cfg')
    print(path)
    if not os.path.isfile(path):
        print('  not found; skipped')
        return
    raw = open(path, 'rb').read()
    text = raw.decode('utf-8')
    newline = '\r\n' if '\r\n' in text else '\n'
    lines = text.split(newline)
    kept = [line for line in lines if line.strip() not in TEAMID_LINES]
    # No blank lines left hanging at the end where the block was.
    while len(kept) > 1 and kept[-1].strip() == '' and kept[-2].strip() == '':
        kept.pop()
    new_text = newline.join(kept)
    if not new_text.endswith(newline):
        new_text += newline
    if len(kept) == len(lines):
        print('  already has no cl_teamid lines')
        return
    print('  taking out %d cl_teamid line(s)' % (len(lines) - len(kept)))
    write_checked(game, path, raw, new_text.encode('utf-8'), check)


# --- csgo/resource/csgo_english.txt ------------------------------------------

# Adds the missing words to a language file and checks that nothing else
# changed.
def fix_language(game, check):
    path = os.path.join(game, 'csgo', 'resource', 'csgo_english.txt')
    print(path)
    old_bytes, text = read_utf16(path)
    entries, close = parse_tokens_block(text)
    present = {key.lower() for key, _ in entries}
    missing = [(k, v) for k, v in NEW_TOKENS if k.lower() not in present]
    if not missing:
        print('  already has the three words')
        return
    newline = '\r\n' if '\r\n' in text else '\n'
    block = ['', '\t\t// CS:GO Project: words the menus ask for that were never here (pbin_console_fixes.py)']
    for key, value in missing:
        block.append('\t\t"%s"\t\t"%s"' % (key, value))
    insert = newline.join(block) + newline
    line_start = text.rfind('\n', 0, close) + 1
    if text[line_start:close].strip() == '':
        new_text = text[:line_start] + insert.lstrip('\r\n') + text[line_start:]
    else:
        new_text = text[:close] + newline + insert + text[close:]

    # Every key and value that was there must still be there, unchanged, and
    # the only new ones are ours.
    old = [(k, text[a:b]) for k, (a, b) in parse_tokens_block(text)[0]]
    new = [(k, new_text[a:b]) for k, (a, b) in parse_tokens_block(new_text)[0]]
    if new[:len(old)] != old or new[len(old):] != missing:
        raise SystemExit('%s: the check after adding the words failed; nothing written' % path)
    new_bytes = b'\xff\xfe' + new_text.encode('utf-16-le')
    if new_bytes[2:].decode('utf-16-le') != new_text:
        raise SystemExit('%s: the new text does not survive UTF-16; nothing written' % path)
    print('  adding %s' % ', '.join(k for k, _ in missing))
    write_checked(game, path, old_bytes, new_bytes, check)


# --- csgo/materials/vgui ------------------------------------------------------

# Writes the small files the old menus ask for.
def fix_vgui(game, check):
    materials = os.path.join(game, 'csgo', 'materials')
    print(materials)
    data = EMPTY_VMT.encode('ascii')
    wrote = 0
    for name in MISSING_VGUI:
        path = os.path.join(materials, *name.split('/')) + '.vmt'
        if os.path.isfile(path) and open(path, 'rb').read() == data:
            continue
        if os.path.isfile(path):
            print('  %s already exists with other contents; left alone' % path)
            continue
        wrote += 1
        if not check:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            open(path, 'wb').write(data)
    if wrote == 0:
        print('  all %d materials already there' % len(MISSING_VGUI))
    else:
        print('  %s %d empty material(s)' % ('would write' if check else 'wrote', wrote))


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('pbin', help='path to csgo/panorama/code.pbin')
    parser.add_argument('--check', action='store_true', help='work everything out but write nothing')
    args = parser.parse_args()
    pbin = os.path.abspath(args.pbin)
    game = os.path.dirname(os.path.dirname(os.path.dirname(pbin)))
    if not os.path.isdir(os.path.join(game, 'csgo')):
        raise SystemExit('%s is not inside <game folder>\\csgo\\panorama' % pbin)
    fix_pbin(pbin, game, args.check)
    fix_default_cfg(game, args.check)
    fix_language(game, args.check)
    fix_vgui(game, args.check)
    print('done')
    return 0


if __name__ == '__main__':
    sys.exit(main())
