#!/usr/bin/env python3
"""
Patches csgo/panorama/code.pbin so the kill feed shows a jumping icon on a
kill made while the killer was in the air (the CS2 "in air" icon), and puts
the icon's picture into the game folder.

    python3 pbin_killfeed.py <path/to/code.pbin> [--out <file>] [--no-icon]

HOW IT WORKS. CS:GO's kill feed is drawn by the game's own code, which only
knows the icons in huddeathnotice.xml and switches each one on from a field
of the player_death event. There is no "in air" field, so the GC (the "CS2 extras"
section of refund.cpp) borrows "revenge", which competitive play
never uses: it sets revenge on an in-air kill and clears it on every other.
This tool makes the picture match: the Revenge image now points at
inair_kill.svg and sits just before the weapon, where CS2 shows it.

Only huddeathnotice.xml changes. Its original is kept INSIDE the archive
under panorama\\_cs_killfeed_orig\\ so running the tool again starts from the
original (a re-run on a patched file gives the same bytes). It does not touch
anything pbin_item_floats.py or pbin_watermark.py patch, and those tools and
the launcher's watermark step leave this one's entries alone, so they can be
run in any order.

THE PICTURE. killfeed_assets/inair_kill.svg is copied to
csgo/panorama/images/inair_kill.svg in the
code.pbin's game folder (skipped with --out or --no-icon). It is a new game
file, so it has to go out through the manifest with code.pbin.
"""

import argparse
import datetime
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pbin_item_floats import ENVELOPE_HEAD, read_entries, write_zip  # noqa: E402

TARGET = b'panorama\\layout\\hud\\huddeathnotice.xml'
STYLE_TARGET = b'panorama\\styles\\hud\\huddeathnotice.css'
BACKUP_PREFIX = b'panorama\\_cs_killfeed_orig\\'
ICON_NAME = 'inair_kill.svg'
ICON_SOURCE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'killfeed_assets', ICON_NAME)

OLD_REVENGE = ('<Image id="Revenge" class="DeathNoticeIcon" '
               'src="file://{images}/hud/deathnotice/revenge.svg" '
               'scaling="stretch-to-fit-preserve-aspect" />')
NEW_INAIR = ('<Image id="Revenge" class="DeathNoticeIcon" '
             'src="file://{resources}/images/' + ICON_NAME + '" '
             'scaling="stretch-to-fit-preserve-aspect" />')
WEAPON_ANCHOR = '<Image id="Weapon" class="DeathNoticeIcon"'


def patch_xml(xml):
    if xml.count(OLD_REVENGE) != 1:
        raise SystemExit('huddeathnotice.xml: the Revenge icon line was not found exactly once')
    if xml.count(WEAPON_ANCHOR) != 1:
        raise SystemExit('huddeathnotice.xml: the Weapon icon line was not found exactly once')
    # Take the icon out of its old place (first in the row) ...
    xml = xml.replace(OLD_REVENGE, '')
    # ... and put it just before the weapon, keeping the weapon line's indent.
    at = xml.index(WEAPON_ANCHOR)
    line_start = xml.rfind('\n', 0, at) + 1
    indent = xml[line_start:at]
    return xml[:at] + NEW_INAIR + '\n' + indent + xml[at:]


# The icon is one wing, drawn to sit on the back of the weapon icon that
# follows it. It is small (15px against the weapon's 24), raised above the
# row and only just touches the weapon, so it rises from the top of the
# weapon's rear end instead of covering it. The first version was as tall as
# the weapon and overlapped it by 9px, which hid the stock and read as a
# blob. The weapon is drawn after the wing, so it is on top.
STYLE_RULE = """

/* CS:GO Project: the in-air wing sits on the back of the weapon icon */
#Revenge
{
	height: 15px;
	vertical-align: top;
	margin: -5px -3px 0px 2px;
}
"""


def patch_css(css):
    return css.rstrip('\r\n') + STYLE_RULE


# Adds the jumping kill icon to the kill feed.
def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('pbin', help='path to csgo/panorama/code.pbin')
    parser.add_argument('--out', help='write the patched archive here instead of in place')
    parser.add_argument('--no-icon', action='store_true', help='do not copy the icon into the game folder')
    args = parser.parse_args()

    blob = open(args.pbin, 'rb').read()
    if blob[:4] != b'PAN\x02':
        raise SystemExit('%s does not start with PAN\\x02; not a code.pbin' % args.pbin)
    head = blob[:ENVELOPE_HEAD]
    trailer = blob[-1:]
    entries, comment = read_entries(blob[ENVELOPE_HEAD:-1])

    for target, patch, marker in ((TARGET, patch_xml, ICON_NAME.encode()),
                                  (STYLE_TARGET, patch_css, b'in-air wing')):
        names = [e[0] for e in entries]
        if target not in names:
            raise SystemExit('%s is not in the archive' % target.decode())
        index = names.index(target)
        backup_name = BACKUP_PREFIX + target

        if backup_name in names:
            # Patched before: start again from the original kept in the archive.
            original = entries[names.index(backup_name)][1]
        else:
            original = entries[index][1]
            if marker in original:
                raise SystemExit('%s is already patched but its original is not in the archive; '
                                 'run this on a code.pbin from a backup' % target.decode())
            entry = entries[index]
            entries.append((backup_name, original, entry[2], entry[3], entry[4]))

        text = original.decode('utf-8')
        crlf = '\r\n' in text
        work = text.replace('\r\n', '\n') if crlf else text
        work = patch(work)
        if crlf:
            work = work.replace('\n', '\r\n')
        entry = entries[index]
        entries[index] = (entry[0], work.encode('utf-8'), entry[2], entry[3], entry[4])
        print('patched %s (%d -> %d bytes)' % (target.decode(), len(original), len(entries[index][1])))

    out_blob = head + write_zip(entries, comment) + trailer
    if args.out:
        open(args.out, 'wb').write(out_blob)
        print('wrote %s (%d bytes)' % (args.out, len(out_blob)))
        return 0

    if out_blob == blob:
        print('code.pbin already has this patch; nothing written')
    else:
        stamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
        # Backups go in the game's .dev\\backups folder when it has one, so they
        # stay out of the list of files that ship to players.
        game = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(args.pbin))))
        dev_backups = os.path.join(game, '.dev', 'backups')
        if os.path.isdir(dev_backups):
            backup = os.path.join(dev_backups, 'code.pbin.bak_pre_killfeed_' + stamp)
        else:
            backup = args.pbin + '.bak_pre_killfeed_' + stamp
        open(backup, 'wb').write(blob)
        open(args.pbin, 'wb').write(out_blob)
        print('patched %s in place; original kept as %s' % (args.pbin, backup))

    if not args.no_icon:
        csgo = os.path.dirname(os.path.dirname(os.path.abspath(args.pbin)))
        # csgo/panorama/images ({resources}/images): this build cannot read
        # loose pictures under csgo/materials/panorama/images.
        folder = os.path.join(csgo, 'panorama', 'images')
        os.makedirs(folder, exist_ok=True)
        shutil.copyfile(ICON_SOURCE, os.path.join(folder, ICON_NAME))
        print('copied the icon to %s' % os.path.join(folder, ICON_NAME))
    return 0


if __name__ == '__main__':
    sys.exit(main())
