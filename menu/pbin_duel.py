#!/usr/bin/env python3
"""
Honour duel buttons in the game's player menu (2 Nov 2026).

    python3 pbin_duel.py <path/to/code.pbin> [--out <file>]

WHAT CHANGES FOR THE PLAYER
  Clicking a player on the scoreboard (or in the friends list) opens the
  game's player menu. It gets two CS:GO Project buttons:
  - "Challenge to an honour duel": challenges that player to a one against
    one on an aim map, with the AK-47 and a random duel map. The launcher
    sends it to the host (the same as the Challenge button on a profile).
  - "Accept the honour duel": only on the player who has challenged you.
  The game says in chat when a challenge comes in, when it was sent, and when
  the duel server is ready. The duel is joined from the launcher.

HOW
  One file inside code.pbin changes, kept first under
  panorama\\_cs_duel_orig\\ so running this again starts from the original:
    panorama\\scripts\\context_menus\\context_menu_playercard.js
  A button writes into the cs_duel_out cvar ("c" + Steam id, or "a" + duel
  id); the GC reads it and passes it to the launcher (GC/gc_duel.cpp). The
  GC puts the challenge waiting for this player into cs_duel_in ("x" + hex of
  "steam id|duel id|name"), which is how the menu knows to offer Accept.
  The launcher makes both cvars at every game start.
"""

import argparse
import datetime
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pbin_item_floats import ENVELOPE_HEAD, read_entries, write_zip  # noqa: E402

BACKUP_PREFIX = b'panorama\\_cs_duel_orig\\'
TARGET = b'panorama\\scripts\\context_menus\\context_menu_playercard.js'
OTHER_BACKUP_PREFIXES = [b'panorama\\_cs_stats_orig\\', b'panorama\\_cs_killfeed_orig\\',
                         b'panorama\\_cs_watermark_orig\\', b'panorama\\_cs_stickers_orig\\',
                         b'panorama\\_csgo_project_orig\\', b'panorama\\_cs_ranks_orig\\',
                         b'panorama\\_cs_demo_ui_orig\\', b'panorama\\_cs_menu_orig\\']

HELPER = """// CS:GO Project honour duels (menu/pbin_duel.py): the challenge
// waiting for this player, from the cs_duel_in cvar the GC fills.
var CsDuel = ( function () {
	var _Waiting = function () {
		var raw = GameInterfaceAPI.GetSettingString( 'cs_duel_in' );
		if ( !raw || raw.charAt( 0 ) !== 'x' || raw.length < 3 )
			return null;
		var hex = raw.substring( 1 );
		var escaped = '';
		for ( var i = 0; i + 1 < hex.length; i += 2 )
			escaped += '%' + hex.substr( i, 2 );
		var text = '';
		try { text = decodeURIComponent( escaped ); } catch ( e ) { return null; }
		var parts = text.split( '|' );
		if ( parts.length < 2 )
			return null;
		return { from: parts[ 0 ], duelId: parts[ 1 ], name: parts.length > 2 ? parts[ 2 ] : '' };
	};
	var _IsPlayer = function ( id ) {
		return /^7656119[0-9]{10}$/.test( '' + id );
	};
	return { Waiting: _Waiting, IsPlayer: _IsPlayer };
} )();

"""

ENTRIES = """
		// CS:GO Project honour duels (menu/pbin_duel.py).
		{
			name: 'cs_duel_accept',
			icon: 'check',
			tooltip: 'Accept the honour duel',
			AvailableForItem: function ( id ) {
				var waiting = CsDuel.Waiting();
				return waiting !== null && waiting.from === id;
			},
			OnSelected: function ( id ) {
				var waiting = CsDuel.Waiting();
				if ( waiting !== null && waiting.from === id )
					GameInterfaceAPI.SetSettingString( 'cs_duel_out', 'a' + waiting.duelId );
				$.DispatchEvent( 'ContextMenuEvent', '' );
			}
		},
		{
			name: 'cs_duel',
			icon: 'elimination',
			tooltip: 'Challenge to an honour duel (one against one, for honour only)',
			AvailableForItem: function ( id ) {
				var waiting = CsDuel.Waiting();
				return !_IsSelf( id ) && CsDuel.IsPlayer( id ) && !( waiting !== null && waiting.from === id );
			},
			OnSelected: function ( id ) {
				GameInterfaceAPI.SetSettingString( 'cs_duel_out', 'c' + id );
				$.DispatchEvent( 'ContextMenuEvent', '' );
			}
		},"""


def once(text, old, new, what):
    if text.count(old) != 1:
        raise SystemExit('could not find %s in context_menu_playercard.js (found %d)' % (what, text.count(old)))
    return text.replace(old, new)


def patch(js):
    js = once(js, "var contextmenuPlayerCard = ( function (){",
              HELPER + "var contextmenuPlayerCard = ( function (){", 'the start of the menu script')
    js = once(js, "var _ContextMenus = [", "var _ContextMenus = [" + ENTRIES, 'the list of buttons')
    js = once(js, "UiToolkitAPI.ShowTextTooltip( elEntryBtn.id, '#tooltip_' + entry.name );",
              "UiToolkitAPI.ShowTextTooltip( elEntryBtn.id, entry.tooltip ? entry.tooltip : '#tooltip_' + entry.name );",
              'the tooltip line')
    return js


# Changes the scoreboard menu so a player can be challenged to a duel.
def patch_entries(entries):
    names = [e[0] for e in entries]
    for prefix in OTHER_BACKUP_PREFIXES:
        if prefix + TARGET in names:
            raise SystemExit('%s is also patched by another tool (backup under %s). Stopping.'
                             % (TARGET.decode(), prefix.decode()))
    if TARGET not in names:
        raise SystemExit('%s is not in the archive' % TARGET.decode())
    index = names.index(TARGET)
    backup_name = BACKUP_PREFIX + TARGET
    if backup_name in names:
        original = entries[names.index(backup_name)][1]
    else:
        original = entries[index][1]
        if b'CsDuel' in original:
            raise SystemExit('the player menu already has the duel buttons but its original is not kept; '
                             'run this on a code.pbin from a backup')
        e = entries[index]
        entries.append((backup_name, original, e[2], e[3], e[4]))
    text = original.decode('utf-8')
    crlf = '\r\n' in text
    work = text.replace('\r\n', '\n') if crlf else text
    work = patch(work)
    if crlf:
        work = work.replace('\n', '\r\n')
    e = entries[index]
    entries[index] = (e[0], work.encode('utf-8'), e[2], e[3], e[4])
    print('patched %s (%d -> %d bytes)' % (TARGET.decode(), len(original), len(entries[index][1])))


# Reads code.pbin, changes it and writes the new one.
def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('pbin', help='path to csgo/panorama/code.pbin')
    parser.add_argument('--out', help='write the patched archive here instead of in place')
    args = parser.parse_args()

    blob = open(args.pbin, 'rb').read()
    if blob[:4] != b'PAN\x02':
        raise SystemExit('%s is not a code.pbin' % args.pbin)
    head = blob[:ENVELOPE_HEAD]
    trailer = blob[-1:]
    entries, comment = read_entries(blob[ENVELOPE_HEAD:-1])
    patch_entries(entries)
    out_blob = head + write_zip(entries, comment) + trailer
    if args.out:
        open(args.out, 'wb').write(out_blob)
        print('wrote %s (%d bytes)' % (args.out, len(out_blob)))
        return 0
    if out_blob != blob:
        game = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(args.pbin))))
        stamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
        dev_backups = os.path.join(game, '.dev', 'backups')
        backup = os.path.join(dev_backups, 'code.pbin.bak_pre_duel_' + stamp) if os.path.isdir(dev_backups) \
            else args.pbin + '.bak_pre_duel_' + stamp
        open(backup, 'wb').write(blob)
        open(args.pbin, 'wb').write(out_blob)
        print('patched %s in place; original kept as %s' % (args.pbin, backup))
    else:
        print('code.pbin already has this patch')
    return 0


if __name__ == '__main__':
    sys.exit(main())
