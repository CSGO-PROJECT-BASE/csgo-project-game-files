#!/usr/bin/env python3
"""
Case Watch in the game's Watch tab, and its pop-up on the main menu
(8 Dec 2026).

    python3 pbin_watch.py <path/to/code.pbin> [--out <file>]
    python3 pbin_watch.py <path/to/code.pbin> --remove

WHY
  The game's own Overwatch panel never shows in this game: client.dll only
  hands a case to the menus for a "trusted" client, and the game is started
  with -insecure. So the case is shown by our own panel instead, fed by the
  GC through cvars (GC/client_progress.h has the list).

WHAT CHANGES FOR THE PLAYER
  Main menu: a Case Watch pop-up at the top when a case is ready, with
  Open Case Watch and Later. Not in the pause menu, not during a
  recording.
  Watch tab: the tabs are now Case Watch, Your Matches and Tournaments.
  Live and Events are gone, and Downloaded became Case Watch:
   - Case Watch: the case (getting ready, downloading, ready), Review
     the case (plays the anonymous recording locked on the Suspect's view,
     voice and text chat on), Give a verdict (after watching), Skip.
   - Your Matches: the recordings the game saved on this PC
     (csgo\\cs_recordings), each with Watch. The launcher plays it with the
     same safety steps as its Demos page.

HOW
  New files inside code.pbin (from menu/watch_assets):
    panorama\\scripts\\cs_watch_common.js   reads the GC's cvars
    panorama\\scripts\\cs_watch_popup.js    the pop-up
    panorama\\scripts\\cs_watch_panel.js    the two Watch tab panels
    panorama\\styles\\cs_watch_popup.css, panorama\\styles\\cs_watch_panel.css
  Changed:
    panorama\\layout\\mainmenu.xml          the pop-up and its includes
    panorama\\layout\\mainmenu_watch.xml    the tabs and the includes
    panorama\\scripts\\mainmenu_watch.js    the tabs use the new panels
  Two of those have kept originals written by other tools, and they are
  changed too so the change survives those tools and the launcher:
    panorama\\_cs_watermark_orig\\...\\mainmenu.xml  (the launcher rebuilds the
                                                live mainmenu.xml from it
                                                at every game start)
    panorama\\_cs_ranks_orig\\...\\mainmenu_watch.xml (pbin_ranks_xp.py)
  Every file is kept as it was before this tool under panorama\\_cs_watch_orig\\,
  so running this again starts from those, and --remove puts them back.
"""

import argparse
import datetime
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from pbin_item_floats import ENVELOPE_HEAD, read_entries, write_zip  # noqa: E402

BACKUP_PREFIX = b'panorama\\_cs_watch_orig\\'
MENU = b'panorama\\layout\\mainmenu.xml'
WATCH_XML = b'panorama\\layout\\mainmenu_watch.xml'
WATCH_JS = b'panorama\\scripts\\mainmenu_watch.js'
MENU_COPIES = [MENU, b'panorama\\_cs_watermark_orig\\' + MENU]
WATCH_XML_COPIES = [WATCH_XML, b'panorama\\_cs_ranks_orig\\' + WATCH_XML]
ASSETS = {
    b'panorama\\scripts\\cs_watch_common.js': 'cs_watch_common.js',
    b'panorama\\scripts\\cs_watch_popup.js': 'cs_watch_popup.js',
    b'panorama\\scripts\\cs_watch_panel.js': 'cs_watch_panel.js',
    b'panorama\\styles\\cs_watch_popup.css': 'cs_watch_popup.css',
    b'panorama\\styles\\cs_watch_panel.css': 'cs_watch_panel.css',
}
MARKER = 'pbin_watch.py'  # written into every changed file

POPUP = '''		<!-- CS:GO Project: Case Watch pop-up (menu/pbin_watch.py) -->
		<Panel id="CsWatchPopup" class="cs-watch-popup cs-watch-popup--hidden MainMenuModeOnly" hittest="false">
			<Panel class="cs-watch-popup__card" hittest="true">
				<Panel class="cs-watch-popup__stripe" />
				<Panel class="cs-watch-popup__words">
					<Panel class="cs-watch-popup__brand">
						<Label class="cs-watch-popup__word" text="CS:GO" />
						<Label class="cs-watch-popup__word cs-watch-popup__word--watch" text="WATCH" />
					</Panel>
					<Label id="CsWatchPopupText" class="cs-watch-popup__text" text="A case is ready for you to review." />
				</Panel>
				<Panel class="cs-watch-popup__buttons">
					<Button class="cs-watch-popup__btn cs-watch-popup__btn--main" onactivate="CsWatchPopup.Open();">
						<Label text="OPEN CASE WATCH" />
					</Button>
					<Button class="cs-watch-popup__btn" onactivate="CsWatchPopup.Later();">
						<Label text="LATER" />
					</Button>
				</Panel>
			</Panel>
		</Panel>
'''

TABS = '''<Panel class="content-navbar__tabs">
						<!-- CS:GO Project (menu/pbin_watch.py): Case Watch replaces
						     Downloaded; Live and Events are gone. -->
						<RadioButton id="WatchNavBarButtonCaseWatch" group="WatchNavBar" onactivate="mainmenu_watch.NavigateToTab('JsDownloaded', 'case watch menu button');">
							<Label class="" text="CASE WATCH"/>
						</RadioButton>
						<RadioButton id="WatchNavBarButtonYourMatches" group="WatchNavBar" onactivate="mainmenu_watch.NavigateToTab('JsYourMatches', 'yourmatches menu button');">
							<Label class="" text="#CSGO_Watch_Cat_YourMatches"/>
						</RadioButton>
						<RadioButton id="WatchNavBarButtonTournaments" group="WatchNavBar" onactivate="mainmenu_watch.NavigateToTab('JsTournaments', 'tournament menu button');">
							<Label class="" text="#CSGO_Watch_Cat_Tournament_0"/>
						</RadioButton>
					</Panel>
					'''


def once(text, old, new, where):
    if text.count(old) != 1:
        raise SystemExit('could not find %r in %s (found %d)' % (old[:70], where, text.count(old)))
    return text.replace(old, new)


def patch_menu(t, where):
    t = re.sub(r'(\n[ \t]*)</styles>',
               r'\n\t\t<include src="file://{resources}/styles/cs_watch_popup.css" />\1</styles>', t, count=1)
    t = re.sub(r'(\n[ \t]*)</scripts>',
               r'\n\t\t<include src="file://{resources}/scripts/cs_watch_common.js" />'
               r'\n\t\t<include src="file://{resources}/scripts/cs_watch_popup.js" />\1</scripts>', t, count=1)
    anchor = '\t\t<CSGOPopupManager id="PopupManager"'
    t = once(t, anchor, POPUP + anchor, where)
    if t.count('cs_watch_popup') < 2:
        raise SystemExit('the includes did not go into %s' % where)
    return t


def patch_watch_xml(t, where):
    old = '<include src="file://{resources}/styles/mainmenu_watch.css" />'
    t = once(t, old, old + '\n\t\t<include src="file://{resources}/styles/cs_watch_panel.css" />', where)
    old = '<include src="file://{resources}/scripts/mainmenu_watch.js" />'
    t = once(t, old, old + '\n\t\t<include src="file://{resources}/scripts/cs_watch_common.js" />'
                           '\n\t\t<include src="file://{resources}/scripts/cs_watch_panel.js" />', where)
    start = t.find('<Panel class="content-navbar__tabs">')
    end = t.find('<Panel class="horizontal-align-right vertical-center left-right-padding">')
    if start < 0 or end < start or t.count('<Panel class="content-navbar__tabs">') != 1:
        raise SystemExit('could not find the Watch tabs in %s' % where)
    t = t[:start] + TABS + t[end:]
    t = re.sub(r'\n[ \t]*<Panel id="JsLive" class="WatchMenu WatchMenu--Hide"/>', '', t, count=1)
    t = re.sub(r'\n[ \t]*<Frame id="JsEvents"[^\n]*/>', '', t, count=1)
    if 'JsLive' in t or 'JsEvents' in t:
        raise SystemExit('Live or Events is still in %s' % where)
    return t


# Adds the Case Watch tab to the Watch page.
def patch_watch_js(t, where):
    t = once(t, "\t\t_InitTab( 'JsYourMatches' );\n\t\t_InitTab( 'JsDownloaded' )\n\t\t_InitTab( 'JsLive' );",
             "\t\t// CS:GO Project (menu/pbin_watch.py): our own panels, no Live.\n"
             "\t\t_InitResourceManagement( $( '#JsYourMatches' ) );\n"
             "\t\t_InitResourceManagement( $( '#JsDownloaded' ) );\n"
             "\t\tCsWatch.Init();", where)
    t = once(t, "\t\t\t_InitResourceManagement( $( '#JsEvents' ) );",
             "\t\t\t// Events is gone (menu/pbin_watch.py).", where)
    t = once(t, '\t\t\tcase "JsYourMatches":\n\t\t\tcase "JsDownloaded":\n\t\t\tcase "JsLive":\n'
                '\t\t\t\tmatchList.UpdateMatchList( elTab, MATCHLISTDESCRIPTOR[ elTab.id ], optbFromMatchListChangeEvent );\n'
                '\t\t\t\tbreak;',
             '\t\t\t// CS:GO Project (menu/pbin_watch.py)\n'
             '\t\t\tcase "JsYourMatches":\n\t\t\t\tCsWatch.ShowRecordings();\n\t\t\t\tbreak;\n'
             '\t\t\tcase "JsDownloaded":\n\t\t\t\tCsWatch.ShowCase();\n\t\t\t\tbreak;', where)
    t = once(t, '\t\tvar tabbyid = MATCHLISTTABBYNAME[ listId ];\n\t\tif ( tabbyid )',
             '\t\tvar tabbyid = MATCHLISTTABBYNAME[ listId ];\n'
             '\t\tif ( tabbyid && $( "#" + tabbyid ) && listId !== "downloaded" && tabbyid !== "JsYourMatches" )', where)
    t = once(t, "\t\t_NavigateToTab( 'JsYourMatches' );\n\t\t$( '#WatchNavBarButtonYourMatches' ).checked = true;",
             "\t\t_NavigateToTab( 'JsDownloaded' );\n\t\t$( '#WatchNavBarButtonCaseWatch' ).checked = true;", where)
    t = once(t, '\t\tStoreAPI.RecordUIEvent( "WatchMenuTab_" + tab );',
             '\t\tStoreAPI.RecordUIEvent( "WatchMenuTab_" + tab );\n'
             '\t\t// The tab button follows, also when the main menu pop-up opens the tab.\n'
             '\t\tif ( tab === "JsDownloaded" && $( "#WatchNavBarButtonCaseWatch" ) )\n'
             '\t\t\t$( "#WatchNavBarButtonCaseWatch" ).checked = true;\n'
             '\t\telse if ( tab === "JsYourMatches" && $( "#WatchNavBarButtonYourMatches" ) )\n'
             '\t\t\t$( "#WatchNavBarButtonYourMatches" ).checked = true;', where)
    return t


def patch_text(data, fn, where):
    text = data.decode('utf-8')
    crlf = '\r\n' in text
    work = text.replace('\r\n', '\n')
    work = fn(work, where)
    if crlf:
        work = work.replace('\n', '\r\n')
    return work.encode('utf-8')


# Puts the change in, or takes it out again.
def patch_entries(entries, remove=False):
    names = [e[0] for e in entries]

    def find(name):
        return names.index(name) if name in names else -1

    targets = [(n, patch_menu) for n in MENU_COPIES] + [(n, patch_watch_xml) for n in WATCH_XML_COPIES] + \
              [(WATCH_JS, patch_watch_js)]
    for name, fn in targets:
        index = find(name)
        backup = BACKUP_PREFIX + name
        bindex = find(backup)
        if index < 0:
            if name == targets[0][0] or name in (WATCH_XML, WATCH_JS):
                raise SystemExit('%s is not in the archive' % name.decode())
            continue  # another tool's kept original that is not there
        e = entries[index]
        if remove:
            if bindex >= 0:
                entries[index] = (e[0], entries[bindex][1], e[2], e[3], e[4])
                print('put back %s' % name.decode())
            continue
        current = e[1]
        if MARKER.encode() in current:
            if bindex < 0:
                raise SystemExit('%s already has Case Watch but its original is not kept; '
                                 'run this on a code.pbin from a backup' % name.decode())
            original = entries[bindex][1]
        else:
            original = current
            if bindex >= 0:
                b = entries[bindex]
                entries[bindex] = (b[0], original, b[2], b[3], b[4])
            else:
                entries.append((backup, original, e[2], e[3], e[4]))
                names.append(backup)
        entries[index] = (e[0], patch_text(original, fn, name.decode()), e[2], e[3], e[4])
        print('patched %s (%d -> %d bytes)' % (name.decode(), len(original), len(entries[index][1])))

    template = entries[find(WATCH_JS)]
    for name, file in ASSETS.items():
        index = find(name)
        if remove:
            if index >= 0:
                del entries[index]
                names.pop(index)
            continue
        data = open(os.path.join(HERE, 'watch_assets', file), 'rb').read()
        if index >= 0:
            e = entries[index]
            entries[index] = (e[0], data, e[2], e[3], e[4])
        else:
            entries.append((name, data, template[2], template[3], template[4]))
            names.append(name)
        print('added %s (%d bytes)' % (name.decode(), len(data)))
    if remove:
        keep = [e for e in entries if not e[0].startswith(BACKUP_PREFIX)]
        entries[:] = keep


# Reads code.pbin, changes it and writes the new one.
def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('pbin', help='path to csgo/panorama/code.pbin')
    parser.add_argument('--out', help='write the patched archive here instead of in place')
    parser.add_argument('--remove', action='store_true', help='put everything back as it was')
    args = parser.parse_args()

    blob = open(args.pbin, 'rb').read()
    if blob[:4] != b'PAN\x02':
        raise SystemExit('%s is not a code.pbin' % args.pbin)
    head = blob[:ENVELOPE_HEAD]
    trailer = blob[-1:]
    entries, comment = read_entries(blob[ENVELOPE_HEAD:-1])
    patch_entries(entries, remove=args.remove)
    out_blob = head + write_zip(entries, comment) + trailer
    if args.out:
        open(args.out, 'wb').write(out_blob)
        print('wrote %s (%d bytes)' % (args.out, len(out_blob)))
        return 0
    if out_blob != blob:
        game = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(args.pbin))))
        stamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
        dev_backups = os.path.join(game, '.dev', 'backups')
        backup = os.path.join(dev_backups, 'code.pbin.bak_pre_watch_' + stamp) if os.path.isdir(dev_backups) \
            else args.pbin + '.bak_pre_watch_' + stamp
        open(backup, 'wb').write(blob)
        open(args.pbin, 'wb').write(out_blob)
        print('patched %s in place; the one from before is kept as %s' % (args.pbin, backup))
    else:
        print('code.pbin already has this change')
    return 0


if __name__ == '__main__':
    sys.exit(main())
