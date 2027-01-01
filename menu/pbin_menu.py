#!/usr/bin/env python3
"""
CS:GO Project main menu changes (2 Nov 2026).

    python3 pbin_menu.py <path/to/code.pbin> [--out <file>]

WHAT CHANGES FOR THE PLAYER
  - The empty box at the bottom left of the main menu (where the CS:GO store
    used to show, blank for us) becomes a CS:GO Project card with three
    big buttons: Discord, Website and Help. Each opens the page in the
    player's own web browser. Under them a line tells players about the
    Looking to Play button.
  - Page titles (PLAY, INVENTORY, WATCH, SETTINGS) start to the right of
    the watermark instead of underneath it.
  - The News column moves down so the CS:GO PROJECT watermark in the top
    left no longer sits on top of the News heading. It only moves when the
    watermark is showing, and less when there is no name under it.
  - HUD colour 3 ("Dark blue") becomes CS:GO Project blue (#4e82ff, the
    launcher's blue) and is called "CS:GO Project Blue" in the settings.
  - New players (no config.cfg yet) start with better settings:
    csgo/cfg/config_default.cfg gets a short block at the end (CS:GO
    Project blue HUD, full network rate, no frame cap, no switching to a gun
    you pick up). Players who already have settings are not touched.

HOW
  Files inside code.pbin this tool changes, each kept first under
  panorama\\_cs_menu_orig\\ so running it again starts from the original:
    panorama\\layout\\mainmenu_store.xml          the store box, now our card
    panorama\\styles\\csgostyles.css               HUD colour 3
    panorama\\layout\\settings\\settings_game.xml   the colour's name
    panorama\\styles\\mainmenu.css                 page titles moved right
  and two new files: panorama\\scripts\\cs_menu.js, panorama\\styles\\cs_menu.css.
  Outside code.pbin it copies the three button pictures from tools\\menu_icons
  into csgo\\panorama\\images (cs_menu_discord.png, cs_menu_website.png,
  cs_menu_help.png).
  None of these files is changed by the launcher or any other tool, so the
  launcher rebuilding the menu at each game start leaves this alone.
"""

import argparse
import datetime
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pbin_item_floats import ENVELOPE_HEAD, read_entries, write_zip  # noqa: E402

BACKUP_PREFIX = b'panorama\\_cs_menu_orig\\'
OTHER_BACKUP_PREFIXES = [b'panorama\\_cs_stats_orig\\', b'panorama\\_cs_killfeed_orig\\',
                         b'panorama\\_cs_watermark_orig\\', b'panorama\\_cs_stickers_orig\\',
                         b'panorama\\_csgo_project_orig\\', b'panorama\\_cs_ranks_orig\\',
                         b'panorama\\_cs_demo_ui_orig\\']

DISCORD_URL = 'https://discord.gg/your-invite'
WEBSITE_URL = 'https://example.com'
HELP_URL = 'https://example.com/help.html'  # the page the launcher's Help button opens

CS_BLUE = '#4e82ff'

STORE_XML = """<root>
	<styles>
		<include src="file://{resources}/styles/csgostyles.css" />
		<include src="file://{resources}/styles/operation/operation_shared.css" />
		<include src="file://{resources}/styles/mainmenu_news.css" />
		<include src="file://{resources}/styles/mainmenu_store.css" />
		<include src="file://{resources}/styles/mainmenu_lastmatch.css" />
		<include src="file://{resources}/styles/cs_menu.css" />
	</styles>

	<scripts>
		<include src="file://{resources}/scripts/cs_menu.js" />
	</scripts>

	<Panel class="news-panel news-panel--store-container cs-menu MainMenuModeOnly">
		<Panel class="mainmenu__lastmatch_header" hittest="false">
			<Panel class="left-right-flow full-width vertical-center" hittest="false">
				<Image class="vertical-center" style="width: 30px; height: 17px;" scaling="stretch-to-fit-preserve-aspect" src="file://{resources}/images/cs_stats_logo.png" />
				<Label class="vertical-center mainmenu__lastmatch__text cs-menu__heading" text="CS:GO Project" />
				<Label class="vertical-center cs-menu__heading-right" text="Community" />
			</Panel>
		</Panel>
		<Panel class="cs-menu__tiles">
			<Button id="CsMenuDiscord" class="cs-menu__tile cs-menu__tile--first cs-menu__tile--main" onactivate="CsMenu.Open( 'discord' );">
				<Image class="cs-menu__icon" src="file://{resources}/images/cs_menu_discord.png" />
				<Label class="cs-menu__title" text="Discord" />
				<Label class="cs-menu__desc" text="News, teams and support" />
			</Button>
			<Button id="CsMenuWebsite" class="cs-menu__tile" onactivate="CsMenu.Open( 'website' );">
				<Image class="cs-menu__icon" src="file://{resources}/images/cs_menu_website.png" />
				<Label class="cs-menu__title" text="Website" />
				<Label class="cs-menu__desc" text="Stats and leaderboards" />
			</Button>
			<Button id="CsMenuHelp" class="cs-menu__tile" onactivate="CsMenu.Open( 'help' );">
				<Image class="cs-menu__icon" src="file://{resources}/images/cs_menu_help.png" />
				<Label class="cs-menu__title" text="Help" />
				<Label class="cs-menu__desc" text="Fixes for common problems" />
			</Button>
		</Panel>
		<Panel class="cs-menu__footer" hittest="false">
			<Image class="cs-menu__footer-icon" src="file://{images}/icons/ui/broadcast.svg" texturewidth="32" textureheight="32" />
			<Label class="cs-menu__footer-text" text="Want teammates? Press the antenna button on the left to show you're Looking to Play." />
		</Panel>
	</Panel>
</root>
"""

CS_MENU_CSS = """/* CS:GO Project: the main menu card (Discord, Website, Help) and the
   colours that go with it. Made by menu/pbin_menu.py; do not edit inside
   code.pbin, edit the tool and run it again. The blue is the launcher's. */

.cs-menu
{
	flow-children: down;
}

.cs-menu__heading
{
	margin-left: 10px;
	width: fill-parent-flow( 1.0 );
}

.cs-menu__heading-right
{
	font-family: Stratum2, 'Arial Unicode MS';
	font-size: 14px;
	color: #ffffff88;
	margin-right: 16px;
	text-align: right;
}

.cs-menu__tiles
{
	flow-children: right;
	width: 100%;
	height: fill-parent-flow( 1.0 );
	padding: 12px 16px 4px 16px;
}

.cs-menu__tile
{
	width: fill-parent-flow( 1.0 );
	height: 100%;
	margin-left: 12px;
	flow-children: down;
	padding: 14px 14px 10px 14px;
	background-color: #ffffff0d;
	border: 1px solid #ffffff1f;
	border-radius: 3px;
	transition-property: background-color, border;
	transition-duration: 0.15s;
	transition-timing-function: ease-in-out;
}

.cs-menu__tile--first
{
	margin-left: 0px;
}

.cs-menu__tile--main
{
	background-color: #4e82ff24;
	border: 1px solid #4e82ff77;
}

.cs-menu__tile:hover
{
	background-color: #4e82ff40;
	border: 1px solid #4e82ffdd;
}

.cs-menu__icon
{
	width: 32px;
	height: 32px;
	wash-color: #4e82ff;
}

.cs-menu__tile:hover .cs-menu__icon
{
	wash-color: #ffffff;
}

.cs-menu__title
{
	margin-top: 10px;
	font-family: CSText, Stratum2;
	font-weight: normal;
	font-size: 22px;
	color: #f2f5f9;
}

.cs-menu__desc
{
	margin-top: 2px;
	width: 100%;
	font-family: Stratum2, 'Arial Unicode MS';
	font-size: 16px;
	color: #dce3ef;
	text-overflow: shrink;
}

.cs-menu__footer
{
	flow-children: right;
	width: 100%;
	height: 34px;
	padding: 0px 16px;
}

.cs-menu__footer-icon
{
	width: 16px;
	height: 16px;
	margin-right: 8px;
	vertical-align: center;
	wash-color: #4e82ff;
}

.cs-menu__footer-text
{
	vertical-align: center;
	font-family: Stratum2, 'Arial Unicode MS';
	font-size: 14px;
	color: #c9d3e6;
}
"""

CS_MENU_JS = """'use strict';

// CS:GO Project: the main menu card (Discord, Website, Help). Made by
// menu/pbin_menu.py; do not edit inside code.pbin, edit the tool and run
// it again.
//
// It also moves the News column down while the CS:GO PROJECT watermark
// (the launcher's, panel CsWatermarkMenu) shows in the top left, so the two
// are no longer drawn on top of each other.

var CsMenu = ( function()
{
	var URLS = {
		discord: '%DISCORD%',
		website: '%WEBSITE%',
		help: '%HELP%'
	};

	// Where the News column starts: the menu's own 24px, or below the
	// watermark (its name line is 16px tall).
	var TOP_PLAIN = 24;
	var TOP_WATERMARK = 88;
	var TOP_WATERMARK_NO_NAME = 64;

	var _news = null;
	var _watermark = null;
	var _top = -1;

	function _Open( which )
	{
		var url = URLS[ which ];
		if ( !url )
			return;
		$.DispatchEvent( 'PlaySoundEffect', 'UIPanorama.generic_button_press', 'MOUSE' );
		SteamOverlayAPI.OpenExternalBrowserURL( url );
	}

	function _Root()
	{
		var p = $.GetContextPanel();
		while ( p && p.GetParent() )
			p = p.GetParent();
		return p;
	}

	function _Watch()
	{
		if ( !_news || !_news.IsValid() )
		{
			var parent = $.GetContextPanel().GetParent();
			_news = ( parent && parent.id === 'JsNewsContainer' ) ? parent : null;
			if ( !_news )
			{
				var root = _Root();
				_news = root ? root.FindChildTraverse( 'JsNewsContainer' ) : null;
			}
		}
		if ( !_watermark || !_watermark.IsValid() )
		{
			var r = _Root();
			_watermark = r ? r.FindChildTraverse( 'CsWatermarkMenu' ) : null;
		}

		var top = TOP_PLAIN;
		if ( _watermark && _watermark.IsValid() && !_watermark.BHasClass( 'cs-watermark--off' ) )
			top = _watermark.BHasClass( 'cs-watermark--noname' ) ? TOP_WATERMARK_NO_NAME : TOP_WATERMARK;

		if ( top !== _top && _news && _news.IsValid() )
		{
			_news.style.marginTop = top + 'px';
			_top = top;
		}
		$.Schedule( 2.0, _Watch );
	}

	return {
		Open: _Open,
		Watch: _Watch
	};
} )();

( function()
{
	$.Schedule( 0.5, CsMenu.Watch );
} )();
"""

NEW_FILES = [
    (b'panorama\\scripts\\cs_menu.js', b'panorama\\scripts\\mainmenu_store.js'),
    (b'panorama\\styles\\cs_menu.css', b'panorama\\styles\\mainmenu_store.css'),
]

CONFIG_MARK = '// CS:GO Project: better first-time settings'
CONFIG_BLOCK = """
// CS:GO Project: better first-time settings for new players (2 Nov 2026,
// menu/pbin_menu.py). This file only runs for a player with no config.cfg
// yet, so nobody's own settings are changed.
cl_hud_color "3"          // CS:GO Project blue
rate "786432"             // the full network rate, so hits register smoothly
fps_max "0"               // no frame rate cap in matches
cl_autowepswitch "0"      // picking up a gun does not switch to it
"""


def once(text, old, new, where):
    if text.count(old) != 1:
        raise SystemExit('%s: expected one of %r (found %d)' % (where, old[:60], text.count(old)))
    return text.replace(old, new, 1)


def patch_store_xml(_xml):
    return STORE_XML


def patch_csgostyles(css):
    import re
    m = re.search(r'@define color-hud-3: #[0-9a-fA-F]{6};', css)
    if not m:
        raise SystemExit('csgostyles.css: color-hud-3 not found')
    return css[:m.start()] + '@define color-hud-3: %s;' % CS_BLUE + css[m.end():]


def patch_settings_game(xml):
    return once(xml, '<Label text="#SFUI_Settings_HUD_Color_3" value="3" id ="hudcolor3"/>',
                '<Label text="CS:GO Project Blue" value="3" id ="hudcolor3"/>', 'settings_game.xml')


def patch_mainmenu_css(css):
    # The title of each menu page (PLAY, INVENTORY, WATCH, SETTINGS...) sat in
    # the top left corner, exactly where the CS:GO PROJECT watermark is,
    # and the two were drawn on top of each other. The title now starts to the
    # right of the watermark. The stats page already does this itself.
    rule = '''
/* CS:GO Project (menu/pbin_menu.py): page titles start to the right
   of the CS:GO PROJECT watermark in the top left corner. */
.content-navbar__title
{
	margin-left: 300px;
}
'''
    return css.rstrip('\n') + '\n' + rule


PATCHES = [
    (b'panorama\\styles\\mainmenu.css', patch_mainmenu_css),
    (b'panorama\\layout\\mainmenu_store.xml', patch_store_xml),
    (b'panorama\\styles\\csgostyles.css', patch_csgostyles),
    (b'panorama\\layout\\settings\\settings_game.xml', patch_settings_game),
]


# Changes the main menu's own files.
def patch_entries(entries):
    names = [e[0] for e in entries]
    targets = [t for t, _ in PATCHES]
    for name in names:
        for prefix in OTHER_BACKUP_PREFIXES:
            if name.startswith(prefix) and name[len(prefix):] in targets:
                raise SystemExit('%s is also patched by another tool (backup under %s). Stopping.'
                                 % (name[len(prefix):].decode(), prefix.decode()))

    for target, patch in PATCHES:
        names = [e[0] for e in entries]
        if target not in names:
            raise SystemExit('%s is not in the archive' % target.decode())
        index = names.index(target)
        backup_name = BACKUP_PREFIX + target
        if backup_name in names:
            original = entries[names.index(backup_name)][1]
        else:
            original = entries[index][1]
            if b'CS:GO Project' in original and target.endswith(b'.xml'):
                raise SystemExit('%s already looks patched but its original is not kept; '
                                 'run this on a code.pbin from a backup' % target.decode())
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
        print('patched %s (%d -> %d bytes)' % (target.decode(), len(original), len(entries[index][1])))

    js = CS_MENU_JS.replace('%DISCORD%', DISCORD_URL).replace('%WEBSITE%', WEBSITE_URL).replace('%HELP%', HELP_URL)
    contents = {NEW_FILES[0][0]: js, NEW_FILES[1][0]: CS_MENU_CSS}
    for name, template_name in NEW_FILES:
        data = contents[name].replace('\n', '\r\n').encode('ascii')
        names = [e[0] for e in entries]
        template = entries[names.index(template_name)]
        if name in names:
            i = names.index(name)
            entries[i] = (name, data, entries[i][2], entries[i][3], entries[i][4])
            print('replaced %s (%d bytes)' % (name.decode(), len(data)))
        else:
            entries.append((name, data, template[2], template[3], template[4]))
            print('added %s (%d bytes)' % (name.decode(), len(data)))


# The three button pictures, white on clear, 128 by 128: the Discord logo, a
# usual web globe, and the launcher's own Help question mark
# (launcher/assets/icon_nav_help.png). They live in tools/menu_icons and are
# copied into csgo/panorama/images, the only folder the game reads loose
# pictures from. The buttons colour them blue, and white under the mouse.
ICON_NAMES = ['cs_menu_discord.png', 'cs_menu_website.png', 'cs_menu_help.png']


def write_icons(game):
    source = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'menu_icons')
    folder = os.path.join(game, 'csgo', 'panorama', 'images')
    os.makedirs(folder, exist_ok=True)
    for name in ICON_NAMES:
        src = os.path.join(source, name)
        if not os.path.isfile(src):
            raise SystemExit('%s is missing (it should be in menu/menu_icons)' % src)
        raw = open(src, 'rb').read()
        path = os.path.join(folder, name)
        if not os.path.isfile(path) or open(path, 'rb').read() != raw:
            open(path, 'wb').write(raw)
            print('wrote %s' % path)


def patch_config_default(game):
    path = os.path.join(game, 'csgo', 'cfg', 'config_default.cfg')
    if not os.path.isfile(path):
        print('config_default.cfg not found; first-time settings not added')
        return
    raw = open(path, 'rb').read()
    text = raw.decode('utf-8', 'replace')
    if CONFIG_MARK in text:
        print('config_default.cfg already has the first-time settings')
        return
    nl = '\r\n' if '\r\n' in text else '\n'
    block = CONFIG_BLOCK.replace('\n', nl)
    if not text.endswith(nl):
        block = nl + block
    open(path, 'wb').write(raw + block.encode('ascii'))
    print('added the first-time settings to %s' % path)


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

    game = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(args.pbin))))
    if args.out:
        open(args.out, 'wb').write(out_blob)
        print('wrote %s (%d bytes)' % (args.out, len(out_blob)))
        return 0
    if out_blob != blob:
        stamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
        dev_backups = os.path.join(game, '.dev', 'backups')
        backup = os.path.join(dev_backups, 'code.pbin.bak_pre_menu_' + stamp) if os.path.isdir(dev_backups) \
            else args.pbin + '.bak_pre_menu_' + stamp
        open(backup, 'wb').write(blob)
        open(args.pbin, 'wb').write(out_blob)
        print('patched %s in place; original kept as %s' % (args.pbin, backup))
    else:
        print('code.pbin already has this patch')
    write_icons(game)
    patch_config_default(game)
    return 0


if __name__ == '__main__':
    sys.exit(main())
