#!/usr/bin/env python3
"""
Puts our own website news in the game's main menu News column (21 Nov 2026).

    python3 pbin_news.py <path/to/code.pbin> [--check]
    cs-game-tools.exe pbin_news "<path/to/code.pbin>"

    <path/to/code.pbin> is csgo/panorama/code.pbin in the game folder.
    --check     work everything out and print it, but write nothing

WHAT IT DOES

  The News column on the main menu used to show Valve's old CS:GO blog
  (BlogAPI.RequestRSSFeed in panorama\\scripts\\mainmenu_news.js). That
  script is replaced with one that reads our website's news instead:

      https://www.example.com/news.json

  The website builds that list straight from its News page (website
  server/lib/newsFeed.js), so every post put on the News page shows up in the
  game by itself, newest first: the picture, the month, the title and the
  first paragraph. Clicking a post opens it on the News page in the player's
  browser. The newest post is marked new until the player clicks it once.

  The list is fetched when the menu loads and again every 30 minutes. If the
  website cannot be reached, or this version of the game has no way to fetch
  a web page from a menu script ($.AsyncWebRequest), the column shows one
  "CS:GO Project news" card that opens the News page instead of Valve's
  blog. Valve's pop-up for a new blog post is not used any more.

  The original script is kept inside code.pbin under panorama\\_cs_news_orig\\
  and a second run starts from it, so running this again is safe.

NEW GAME FILE. code.pbin changes, so it goes out to players through the update
manifest like every other code.pbin change.
"""

import argparse
import datetime
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pbin_item_floats import ENVELOPE_HEAD, read_entries, write_zip  # noqa: E402

BACKUP_PREFIX = b'panorama\\_cs_news_orig\\'
TARGET = b'panorama\\scripts\\mainmenu_news.js'
STOCK_MARK = b'BlogAPI.RequestRSSFeed'
OUR_MARK = 'CS_NEWS_FEED_URL'

NEWS_JS = r"""'use strict';

// CS:GO Project (21 Nov 2026, menu/pbin_news.py): the News column shows
// our website's news (the News page at example.com) instead of
// Valve's old CS:GO blog. The website builds the list from its News page.

var NewsPanel = (function () {

	var CS_NEWS_FEED_URL = 'https://www.example.com/news.json';
	var CS_NEWS_PAGE = 'https://www.example.com/news.html';
	var REFRESH_SECONDS = 30 * 60;
	var GIVE_UP_SECONDS = 20;

	var _shownFeed = false;
	var _requestNumber = 0;
	var _refreshScheduled = false;

	function _Escape( text )
	{
		return String( text === undefined || text === null ? '' : text )
			.replace( /&/g, '&amp;' )
			.replace( /</g, '&lt;' )
			.replace( />/g, '&gt;' );
	}

	function _OpenLink( url )
	{
		if ( !url )
			return;
		if ( SteamOverlayAPI.OpenExternalBrowserURL )
			SteamOverlayAPI.OpenExternalBrowserURL( url );
		else
			SteamOverlayAPI.OpenURL( url );
	}

	function _Lister()
	{
		if ( $.GetContextPanel().BHasClass( 'news-panel--hide-news-panel' ) )
			return null;
		var elLister = $.GetContextPanel().FindChildInLayoutFile( 'NewsPanelLister' );
		return ( elLister === undefined || elLister === null ) ? null : elLister;
	}

	function _AddEntry( elLister, i, item, isNew )
	{
		var elEntry = $.CreatePanel( 'Panel', elLister, 'NewEntry' + i, {
			acceptsinput: true
		} );
		elEntry.BLoadLayoutSnippet( 'news-full-entry' );

		var elImage = elEntry.FindChildInLayoutFile( 'NewsHeaderImage' );
		if ( elImage )
			elImage.SetImage( item.image ? item.image : 'file://{images}/store/default-news.png' );

		var elEntryInfo = $.CreatePanel( 'Panel', elEntry, 'NewsInfo' + i );
		elEntryInfo.BLoadLayoutSnippet( 'news-info' );
		elEntryInfo.SetDialogVariable( 'news_item_date', _Escape( item.date ) );
		elEntryInfo.SetDialogVariable( 'news_item_title', _Escape( item.title ) );
		elEntryInfo.SetDialogVariable( 'news_item_body', _Escape( item.summary ) );

		var elBlur = elEntry.FindChildInLayoutFile( 'NewsEntryBlurTarget' );
		if ( elBlur )
			elBlur.AddBlurPanel( elEntryInfo );

		if ( isNew )
			elEntry.AddClass( 'new' );

		elEntry.SetPanelEvent( 'onactivate', function()
		{
			_OpenLink( item.link );
			if ( isNew )
			{
				GameInterfaceAPI.SetSettingString( 'ui_news_last_read_link', item.link );
				elEntry.RemoveClass( 'new' );
				isNew = false;
			}
		} );
	}

	function _ShowItems( items, markNew )
	{
		var elLister = _Lister();
		if ( !elLister )
			return;
		elLister.RemoveAndDeleteChildren();

		var lastRead = GameInterfaceAPI.GetSettingString( 'ui_news_last_read_link' );
		items.forEach( function( item, i )
		{
			_AddEntry( elLister, i, item, markNew && i === 0 && item.link !== lastRead );
		} );
	}

	// One card that opens the News page, for when the list cannot be fetched.
	function _ShowFallback()
	{
		if ( _shownFeed )
			return;
		_ShowItems( [ {
			title: 'CS:GO Project news',
			date: 'example.com',
			summary: 'Every update, month by month. Click to read the latest news on our website.',
			image: '',
			link: CS_NEWS_PAGE
		} ], false );
	}

	function _ReadItems( feed )
	{
		var items = [];
		if ( !feed || !feed.items || !feed.items.forEach )
			return items;
		feed.items.forEach( function( item )
		{
			if ( item && item.title && item.link && items.length < 10 )
				items.push( item );
		} );
		return items;
	}

	function _OnFeedText( text )
	{
		var feed = null;
		try
		{
			// Some versions of Panorama leave a 0 character on the end.
			feed = JSON.parse( String( text ).replace( /\u0000+$/, '' ) );
		}
		catch ( e )
		{
			feed = null;
		}
		var items = _ReadItems( feed );
		if ( items.length === 0 )
		{
			_ShowFallback();
			return;
		}
		_shownFeed = true;
		_ShowItems( items, true );
	}

	function _ScheduleRefresh()
	{
		if ( _refreshScheduled )
			return;
		_refreshScheduled = true;
		$.Schedule( REFRESH_SECONDS, function()
		{
			_refreshScheduled = false;
			_GetRssFeed();
		} );
	}

	var _GetRssFeed = function()
	{
		_ScheduleRefresh();

		if ( typeof $.AsyncWebRequest !== 'function' )
		{
			_ShowFallback();
			return;
		}

		var number = ++_requestNumber;
		var answered = false;

		$.Schedule( GIVE_UP_SECONDS, function()
		{
			if ( !answered && number === _requestNumber )
				_ShowFallback();
		} );

		try
		{
			$.AsyncWebRequest( CS_NEWS_FEED_URL, {
				type: 'GET',
				complete: function( response )
				{
					if ( answered )
						return;
					answered = true;
					var text = '';
					if ( typeof response === 'string' )
						text = response;
					else if ( response && response.responseText )
						text = response.responseText;
					if ( text )
						_OnFeedText( text );
					else
						_ShowFallback();
				}
			} );
		}
		catch ( e )
		{
			answered = true;
			_ShowFallback();
		}
	};

	// Valve's blog no longer feeds this column; kept so anything that still
	// sends the old event does nothing.
	var _OnRssFeedReceived = function( feed )
	{
	};

	return {
		GetRssFeed			: _GetRssFeed,
		OnRssFeedReceived	: _OnRssFeedReceived,
	};
})();


( function()
{
	NewsPanel.GetRssFeed();
})();
"""


def stamp():
    return datetime.datetime.now().strftime('%Y%m%d_%H%M%S')


# Puts our news in place of the game's news in code.pbin.
def patch_pbin(pbin, game, check):
    print(pbin)
    blob = open(pbin, 'rb').read()
    if blob[:4] != b'PAN\x02':
        raise SystemExit('%s does not start with PAN\\x02; not a code.pbin' % pbin)
    head = blob[:ENVELOPE_HEAD]
    trailer = blob[-1:]
    entries, comment = read_entries(blob[ENVELOPE_HEAD:-1])
    names = [e[0] for e in entries]
    for name in names:
        if name.endswith(b'\\' + TARGET) and not name.startswith(BACKUP_PREFIX):
            raise SystemExit('%s is also changed by another tool (%s); stopping'
                             % (TARGET.decode(), name.decode()))
    if TARGET not in names:
        raise SystemExit('%s is not in the archive' % TARGET.decode())
    index = names.index(TARGET)
    backup_name = BACKUP_PREFIX + TARGET
    if backup_name in names:
        original = entries[names.index(backup_name)][1]
    else:
        original = entries[index][1]
        if STOCK_MARK not in original:
            raise SystemExit('%s is not the game\'s own script and no original is kept; run this on '
                             'a code.pbin from a backup' % TARGET.decode())
        e = entries[index]
        entries.append((backup_name, original, e[2], e[3], e[4]))
    crlf = b'\r\n' in original
    new_js = NEWS_JS.replace('\n', '\r\n') if crlf else NEWS_JS
    e = entries[index]
    entries[index] = (e[0], new_js.encode('utf-8'), e[2], e[3], e[4])
    print('  %s: the News column now shows example.com news' % TARGET.decode())

    out = head + write_zip(entries, comment) + trailer
    if out == blob:
        print('  code.pbin already has this; nothing written')
        return
    if check:
        print('  would write code.pbin (--check)')
        return
    dev_backups = os.path.join(game, '.dev', 'backups')
    if os.path.isdir(dev_backups):
        backup = os.path.join(dev_backups, 'code.pbin.bak_pre_news_' + stamp())
    else:
        backup = pbin + '.bak_pre_news_' + stamp()
    open(backup, 'wb').write(blob)
    open(pbin, 'wb').write(out)
    print('  patched code.pbin in place; original kept as %s' % backup)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('pbin', help='path to csgo/panorama/code.pbin')
    parser.add_argument('--check', action='store_true', help='work everything out but write nothing')
    args = parser.parse_args()
    pbin = os.path.abspath(args.pbin)
    game = os.path.dirname(os.path.dirname(os.path.dirname(pbin)))
    patch_pbin(pbin, game, args.check)
    print('done')
    return 0


if __name__ == '__main__':
    sys.exit(main())
