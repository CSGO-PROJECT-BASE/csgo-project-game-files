#!/usr/bin/env python3
"""
The Play menu for a game without Valve's servers.

    python3 pbin_play_menu.py <path/to/code.pbin> [--out <file>]

WHAT CHANGES FOR THE PLAYER
  - "Workshop maps" and "Community servers" are gone from the list at the top
    of the Play menu: both only work with Valve's own services.
  - The Danger Zone button starts a set-up map on the player's own PC, such as
    a config, crosshair or aim map. The map groups it lists come from
    gamemodes.txt: "OUR SET-UP MAPS" in docs/WHAT WE CHANGED.md shows the
    lines to add. Without them the button does nothing.

HOW
  Two files inside code.pbin change, kept first under
  panorama\\_cs_play_orig\\ so running this again starts from the original:
    panorama\\layout\\mainmenu_play.xml
    panorama\\scripts\\mainmenu_play.js
"""

import argparse
import datetime
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pbin_item_floats import read_entries, write_zip, replace_once, ENVELOPE_HEAD  # noqa: E402

BACKUP_PREFIX = b'panorama\\_cs_play_orig\\'

START_SETUP_MAP = """\t\tif ( m_gameModeSetting === 'survival' )
\t\t{
\t\t\t// CS:GO Project: a set-up map, started on this PC
\t\t\tvar elMaps = m_mapSelectionButtonContainers[ _GetMapGroupPanelID() ];
\t\t\tvar groupName = '';
\t\t\tif ( elMaps )
\t\t\t\telMaps.Children().forEach( function( tile ) { if ( tile.checked ) groupName = tile.GetAttributeString( 'mapname', '' ); } );
\t\t\tvar group = groupName ? GetMGDetails( groupName ) : null;
\t\t\tvar mapName = group ? Object.keys( group.maps )[ 0 ] : '';
\t\t\tif ( mapName )
\t\t\t\tGameInterfaceAPI.ConsoleCommand( 'game_type 0; game_mode 0; map ' + mapName );
\t\t\t$( '#StartMatchBtn' ).RemoveClass( 'pressed' );
\t\t\treturn;
\t\t}
\t\telse if ( m_isWorkshop )
"""


# Takes the two buttons out that need Valve's services.
def patch_layout(xml):
    for button in ('PlayWorkshop', 'PlayCommunity'):
        xml, count = re.subn(r'\n[ \t]*<Label [^\n]*id="%s"[^\n]*/>' % button, '', xml)
        if count != 1:
            raise SystemExit('mainmenu_play.xml: expected one button %s, found %d' % (button, count))
    return xml


# Lets the Danger Zone button start a set-up map, online or not.
def patch_script(js):
    js = replace_once(js, "\t\tif ( m_isWorkshop )\n\t\t{\n\t\t\t_DisplayWorkshopModePopup();\n",
                      START_SETUP_MAP + "\t\t{\n\t\t\t_DisplayWorkshopModePopup();\n", 'mainmenu_play.js')
    return replace_once(js, "\t\t\tisAvailable = _IsValveOfficialServer( serverType );\n"
                            "\t\t\t_SetGameModeRadioButtonAvailableTooltip( gameMode, isAvailable, '#PlayMenu_dangerzone_onlineonly' );\n",
                        "\t\t\tisAvailable = true;   // CS:GO Project: set-up maps, started on this PC\n"
                        "\t\t\t_SetGameModeRadioButtonAvailableTooltip( gameMode, isAvailable, '#PlayMenu_dangerzone_onlineonly' );\n",
                        'mainmenu_play.js')


PATCHES = {
    b'panorama\\layout\\mainmenu_play.xml': patch_layout,
    b'panorama\\scripts\\mainmenu_play.js': patch_script,
}


# Puts the originals back when there are any, keeps them, and changes the files.
def patch_entries(entries):
    kept = {name[len(BACKUP_PREFIX):]: data for name, data, *_rest in entries if name.startswith(BACKUP_PREFIX)}
    entries[:] = [e for e in entries if not e[0].startswith(BACKUP_PREFIX)]
    where = {name: index for index, (name, *_rest) in enumerate(entries)}
    for name, patch in PATCHES.items():
        if name not in where:
            raise SystemExit('%s is not in the archive' % name.decode())
        entry = entries[where[name]]
        original = kept.get(name, entry[1])
        text = original.decode('utf-8')
        crlf = '\r\n' in text
        text = patch(text.replace('\r\n', '\n'))
        data = (text.replace('\n', '\r\n') if crlf else text).encode('utf-8')
        entries.append((BACKUP_PREFIX + name, original, entry[2], entry[3], entry[4]))
        entries[where[name]] = (name, data, entry[2], entry[3], entry[4])
        print('patched %s (%d -> %d bytes)' % (name.decode(), len(original), len(data)))


# Reads code.pbin, changes it and writes the new one.
def main():
    parser = argparse.ArgumentParser(description='The Play menu for a game without Valve\'s servers.')
    parser.add_argument('pbin', help='path to csgo/panorama/code.pbin')
    parser.add_argument('--out', help='write the patched archive here instead of in place')
    args = parser.parse_args()

    blob = open(args.pbin, 'rb').read()
    if blob[:4] != b'PAN\x02':
        raise SystemExit('%s is not a code.pbin' % args.pbin)
    entries, comment = read_entries(blob[ENVELOPE_HEAD:-1])
    patch_entries(entries)
    out_blob = blob[:ENVELOPE_HEAD] + write_zip(entries, comment) + blob[-1:]
    if args.out:
        open(args.out, 'wb').write(out_blob)
        print('wrote %s (%d bytes)' % (args.out, len(out_blob)))
        return 0
    if out_blob == blob:
        print('code.pbin already has this patch')
        return 0
    game = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(args.pbin))))
    stamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    keep = os.path.join(game, '.dev', 'backups')
    backup = os.path.join(keep, 'code.pbin') if os.path.isdir(keep) else args.pbin
    backup += '.bak_pre_play_' + stamp
    open(backup, 'wb').write(blob)
    open(args.pbin, 'wb').write(out_blob)
    print('patched %s in place; original kept as %s' % (args.pbin, backup))
    return 0


if __name__ == '__main__':
    sys.exit(main())
