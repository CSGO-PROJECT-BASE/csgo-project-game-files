#!/usr/bin/env python3
"""
Adds the CS:GO Project watermark to the game's interface (28 Sep 2026).

Since 29 Sep 2026 THE LAUNCHER DOES THIS ITSELF before every game start
(launcher/src/game_watermark.cpp), so players never run this. It is kept for
the owner, to update the game folder the release file list is built from, and
it gives exactly the same bytes as the launcher.

    python3 pbin_watermark.py "<game folder>"        e.g. "C:\\CSGO Project"
    python3 pbin_watermark.py "<game folder>" --check

What it changes in the game folder:

  csgo/panorama/code.pbin
      layout\\hud\\hud.xml        the watermark panel in the HUD (top left)
      layout\\mainmenu.xml        the watermark panel in the menus
      scripts\\cs_watermark.js    new: reads the launcher's settings
      styles\\cs_watermark.css    new: the look
  csgo/panorama/fonts/fonts.conf  one line: <fontpattern>csgoproject</fontpattern>
  csgo/panorama/fonts/csgoproject-brand.ttf   new (Fraunces Soft, the wordmark)
  csgo/panorama/fonts/csgoproject-text.ttf    new (Fraunces Soft, the name)
  (the older csgoproject-wordmark.ttf and csgoproject-creato-bold.ttf
  are moved aside with the ending .removed_<date and time>)

The new files come from menu/watermark_assets, the same files the
launcher builds in. The launcher
already passes the settings (+setinfo cs_watermark 0|1|2 and
+setinfo cs_watermark_name <hex>), see launcher/src/game_launch.cpp.

Running it again is safe. The untouched hud.xml and mainmenu.xml are kept
inside the archive under panorama\\_cs_watermark_orig\\ and a re-run starts
from those, so edits to the .js/.css/layout text here replace the old ones
rather than stacking. It uses the same zip reader and writer as
pbin_item_floats.py and leaves that tool's changes alone.

Before writing, code.pbin and fonts.conf are copied to <game>/.dev/backups
(or beside themselves if that folder does not exist) with the ending
.bak_pre_watermark_<date and time>.
"""

import argparse
import datetime
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from pbin_item_floats import read_entries, write_zip, ENVELOPE_HEAD  # noqa: E402

ASSETS = os.path.join(HERE, 'watermark_assets')
BACKUP_PREFIX = b'panorama\\_cs_watermark_orig\\'
HUD = b'panorama\\layout\\hud\\hud.xml'
MENU = b'panorama\\layout\\mainmenu.xml'
SCRIPT = b'panorama\\scripts\\cs_watermark.js'
STYLE = b'panorama\\styles\\cs_watermark.css'
FONTS = ('csgoproject-brand.ttf', 'csgoproject-text.ttf')  # Fraunces Soft (29 Sep 2026)
# Font files earlier versions put in the game: an early test build's name, then
# the Groovello and Creato Display fonts used before Fraunces Soft.
OLD_FONTS = ('csgoproject-creatodisplay-bold.ttf', 'csgoproject-wordmark.ttf',
             'csgoproject-creato-bold.ttf')
FONT_PATTERN = '\t<fontpattern>csgoproject</fontpattern>'

STYLE_INCLUDE = '\t\t<include src="file://{resources}/styles/cs_watermark.css" />'
SCRIPT_INCLUDE = '\t\t<include src="file://{resources}/scripts/cs_watermark.js" />'


def panel(panel_id, extra_class, indent):
    """watermark_panel.xml, one indented line per line, then a blank line.
    The launcher's panel() makes the same text."""
    source = open(os.path.join(ASSETS, 'watermark_panel.xml'), 'rb').read().decode('utf-8')
    source = source.replace('\r\n', '\n').rstrip('\n')
    source = source.replace('%ID%', panel_id).replace('%CLASS%', extra_class)
    return ''.join(indent + line + '\n' for line in source.split('\n')) + '\n'


def replace_once(text, old, new, where):
    if text.count(old) != 1:
        raise SystemExit('%s: expected exactly one match for %r, found %d' % (where, old[:60], text.count(old)))
    return text.replace(old, new)


def patch_hud(t):
    old = '\t\t<include src="file://{resources}/styles/hud/hud.css" />\n\t</styles>\n'
    t = replace_once(t, old, old.replace('\t</styles>\n', STYLE_INCLUDE + '\n\t</styles>\n\t<scripts>\n' + SCRIPT_INCLUDE + '\n\t</scripts>\n'), 'hud.xml')
    anchor = '\t\t<CSGOHudTeamCounter id="HudTeamCounter"'
    return replace_once(t, anchor, panel('CsWatermarkHud', 'cs-watermark--hud', '\t\t') + anchor, 'hud.xml')


def patch_menu(t):
    old = '<include src="file://{resources}/styles/mainmenu.css" />'
    t = replace_once(t, old, old + '\n' + STYLE_INCLUDE, 'mainmenu.xml')
    old = '<include src="file://{resources}/scripts/mainmenu.js" />'
    t = replace_once(t, old, old + '\n' + SCRIPT_INCLUDE, 'mainmenu.xml')
    anchor = '\t\t<CSGOPopupManager id="PopupManager"'
    return replace_once(t, anchor, panel('CsWatermarkMenu', 'cs-watermark--menu', '\t\t') + anchor, 'mainmenu.xml')


PATCHES = {HUD: patch_hud, MENU: patch_menu}


def edit_text(data, fn):
    text = data.decode('utf-8')
    crlf = '\r\n' in text
    work = text.replace('\r\n', '\n') if crlf else text
    work = fn(work)
    if crlf:
        work = work.replace('\n', '\r\n')
    return work.encode('utf-8')


def asset(name, crlf=False):
    data = open(os.path.join(ASSETS, name), 'rb').read()
    if crlf:
        data = data.replace(b'\r\n', b'\n').replace(b'\n', b'\r\n')
    return data


# Puts the small mark in the corner into the menu files.
def build_pbin(blob):
    if blob[:4] != b'PAN\x02':
        raise SystemExit('code.pbin does not start with PAN\\x02')
    head, trailer, zb = blob[:ENVELOPE_HEAD], blob[-1:], blob[ENVELOPE_HEAD:-1]
    entries, comment = read_entries(zb)

    # Start again from the untouched layouts if an earlier run kept them.
    backups = {n[len(BACKUP_PREFIX):]: d for n, d, *_r in entries if n.startswith(BACKUP_PREFIX)}
    kept = []
    for e in entries:
        if e[0].startswith(BACKUP_PREFIX) or e[0] in (SCRIPT, STYLE):
            continue
        if e[0] in backups:
            e = (e[0], backups[e[0]]) + tuple(e[2:])
        kept.append(e)
    entries = kept
    by_name = {e[0]: i for i, e in enumerate(entries)}
    for name in PATCHES:
        if name not in by_name:
            raise SystemExit('%s is not in the archive' % name.decode())
        if b'CsWatermark' in entries[by_name[name]][1]:
            raise SystemExit('%s already has a watermark but no kept original; '
                             'restore an older code.pbin first' % name.decode())

    for name in PATCHES:
        e = entries[by_name[name]]
        entries.append((BACKUP_PREFIX + name, e[1], e[2], e[3], e[4]))
    for name, fn in PATCHES.items():
        i = by_name[name]
        e = entries[i]
        entries[i] = (e[0], edit_text(e[1], fn), e[2], e[3], e[4])

    stamp = entries[by_name[HUD]]
    entries.append((SCRIPT, asset('cs_watermark.js', crlf=True), stamp[2], stamp[3], stamp[4]))
    entries.append((STYLE, asset('cs_watermark.css', crlf=True), stamp[2], stamp[3], stamp[4]))
    return head + write_zip(entries, comment) + trailer, len(backups)


def build_fonts_conf(text):
    if FONT_PATTERN.strip() in text:
        return text
    anchor = '\t<fontpattern>notomono-regular</fontpattern>'
    nl = '\r\n' if '\r\n' in text else '\n'
    return replace_once(text, anchor, anchor + nl + FONT_PATTERN, 'fonts.conf')


# Reads code.pbin, keeps a copy of the old one and writes the new one.
def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('game', help='the game folder, the one holding CSGO Project.exe')
    parser.add_argument('--check', action='store_true', help='build everything but write nothing')
    args = parser.parse_args()

    pan = os.path.join(args.game, 'csgo', 'panorama')
    pbin_path = os.path.join(pan, 'code.pbin')
    conf_path = os.path.join(pan, 'fonts', 'fonts.conf')
    for p in (pbin_path, conf_path):
        if not os.path.isfile(p):
            raise SystemExit('not found: %s' % p)

    blob = open(pbin_path, 'rb').read()
    new_blob, restored = build_pbin(blob)
    conf = open(conf_path, 'rb').read().decode('utf-8')
    new_conf = build_fonts_conf(conf)

    print('code.pbin: %d -> %d bytes%s' % (len(blob), len(new_blob),
          ' (started from the originals an earlier run kept)' if restored else ''))
    print('fonts.conf: %s' % ('already has the pattern' if new_conf == conf else 'adds <fontpattern>csgoproject</fontpattern>'))
    if args.check:
        print('check only, nothing written')
        return 0

    # Backups go in <game>\.dev\backups when it exists, which keeps them out
    # of the release file list; otherwise beside the originals.
    backup_dir = os.path.join(args.game, '.dev', 'backups')
    if not os.path.isdir(backup_dir):
        backup_dir = None
    def backup_path(path):
        return os.path.join(backup_dir or os.path.dirname(path), os.path.basename(path))
    stamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    while os.path.exists(backup_path(pbin_path) + '.bak_pre_watermark_' + stamp):
        stamp += '_again'
    shutil.copy2(pbin_path, backup_path(pbin_path) + '.bak_pre_watermark_' + stamp)
    open(pbin_path, 'wb').write(new_blob)
    if new_conf != conf:
        shutil.copy2(conf_path, backup_path(conf_path) + '.bak_pre_watermark_' + stamp)
        open(conf_path, 'wb').write(new_conf.encode('utf-8'))
    for f in FONTS:
        shutil.copyfile(os.path.join(ASSETS, f), os.path.join(pan, 'fonts', f))
    for name in OLD_FONTS:
        old = os.path.join(pan, 'fonts', name)
        if os.path.exists(old):
            shutil.move(old, backup_path(old) + '.removed_' + stamp)
    print('done; backups end in .bak_pre_watermark_%s' % stamp)
    return 0


if __name__ == '__main__':
    sys.exit(main())
