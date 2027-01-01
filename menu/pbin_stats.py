#!/usr/bin/env python3
"""
Patches csgo/panorama/code.pbin so the game's stats screen is CS:GO
Project Stats instead of the CS:GO 360 Stats subscription.

    python3 pbin_stats.py <path/to/code.pbin> [--out <file>]

WHAT CHANGES FOR THE PLAYER
  - The screen and its introduction are titled CS:GO PROJECT STATS.
  - Nothing mentions a subscription or a price any more.
  - The introduction's green button says START instead of Subscribe. Pressing
    it opens the stats screen, and from then on the stats button in the menu
    opens the screen directly.
  - On the stats screen itself the Subscribe and Manage Subscription buttons
    and the "Subscription Inactive" line are gone.

HOW IT WORKS. The original menu only opens the stats screen for an account
with a subscription object from the GC; everyone else gets the introduction
(the "upsell" popup) whose button opened Steam's subscription page. Here:

  mainmenu.js           _CanOpenStatsPanel no longer looks for a subscription.
                        It opens the screen once ui_show_subscription_alert is
                        1, and shows the introduction until then. That cvar is
                        the game's own "has seen the stats screen" setting and
                        is kept between sessions; the menu used to set it on
                        the first click, now START sets it.
  popup_subscription_upsell.xml / .js
                        the new words, no price line, and START, which sets
                        the cvar and opens the stats screen.
  mainmenu_playerstats.xml
                        the title, and the mode list: All 5v5, Competitive,
                        League and Wingman instead of Valve's modes.
  stats/playerstats.js  hides the subscription buttons and status line.
  hud/hudwinpanel.js and hudwinpanel_roundimpactscore.css
                        the round end win chance graph stays up through the
                        next round's freeze time and fades out over the last
                        3 seconds of it.
  mainmenu.xml, mainmenu_lastmatch.xml, hud/hudwinpanel.xml and the
  introduction          the 360 Stats logo becomes the CS:GO Project logo,
                        tools/stats_assets/cs_stats_logo.png, which is copied
                        to csgo/panorama/images/.

The words are written straight into the layout rather than the language
files, so csgo_english.txt and the others are not touched. They are in
English in every language for now.

Each file's original is kept INSIDE the archive under
panorama\\_cs_stats_orig\\, so running the tool again starts from the original
(a re-run on a patched file gives the same bytes). It touches nothing that
pbin_item_floats.py, pbin_watermark.py, pbin_killfeed.py or the launcher's
watermark step patch, so they can be run in any order.

WHERE THE NUMBERS COME FROM. The screen asks the GC for them (DeepStatsAPI,
the ClientDeepStats message). Since 4 Oct 2026 the GC answers with the host's
match analysis, which it gets through the launcher: see game_stats.h and
ClientGC::ClientDeepStats in gc_client.cpp. This tool only changes how the
screen looks and opens.
"""

import argparse
import datetime
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pbin_item_floats import ENVELOPE_HEAD, read_entries, write_zip  # noqa: E402

BACKUP_PREFIX = b'panorama\\_cs_stats_orig\\'
MARKER = 'CS:GO Project Stats'

# The CS:GO Project logo that replaces the CS:GO 360 Stats logo. It is a
# loose picture in the game folder, like the kill feed icon.
LOGO_NAME = 'cs_stats_logo.png'
LOGO_SOURCE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'stats_assets', LOGO_NAME)
OLD_LOGO = 'file://{images}/icons/ui/stats_logo.svg'
# It is a loose file in csgo/panorama/images, reached as {resources}/images.
# The game's console log showed (4 Oct 2026) that this build cannot read loose
# pictures under csgo/materials/panorama/images at all ("Error reading file"),
# nor pictures packed inside code.pbin, but it does read them from
# csgo/panorama/images, beside the menu videos and fonts.
NEW_LOGO = 'file://{resources}/images/' + LOGO_NAME
# The stats button at the side of the main menu. The launcher's watermark step
# rebuilds mainmenu.xml from the original it keeps in the archive, so this one
# line is swapped in every copy of mainmenu.xml instead of through PATCHES.
MENU_FILE = b'panorama\\layout\\mainmenu.xml'
MENU_OLD = '<Image textureheight="34" texturewidth="-1" src="%s" />' % OLD_LOGO
MENU_NEW = ('<Image style="width: 44px; height: 25px;" scaling="stretch-to-fit-preserve-aspect" src="%s" />'
            % NEW_LOGO)
# What earlier versions of this tool wrote there (in a folder the game does not read).
MENU_EARLIER = ('<Image textureheight="-1" texturewidth="40" '
                'src="file://{images}/icons/ui/cs_stats_logo.svg" />',
                '<Image style="width: 44px; height: 25px;" scaling="stretch-to-fit-preserve-aspect" '
                'src="file://{images}/icons/ui/cs_stats_logo.png" />',
                '<Image style="width: 44px; height: 25px;" scaling="stretch-to-fit-preserve-aspect" '
                'src="file://{images}/csgo_project/cs_stats_logo.png" />')
TITLE = 'CS:GO PROJECT STATS'


def once(text, old, new, where):
    if text.count(old) != 1:
        raise SystemExit('%s: expected exactly one of:\n%s\n(found %d)' % (where, old, text.count(old)))
    return text.replace(old, new)


def patch_mainmenu_js(js):
    old = """	var _CanOpenStatsPanel = function()
	{
		if( GameInterfaceAPI.GetSettingString( 'ui_show_subscription_alert' ) !== '1' )
		{
			GameInterfaceAPI.SetSettingString( 'ui_show_subscription_alert', '1' );
		}

		_UpdateSubscriptionAlert();
		
		var rtRecurringSubscriptionNextBillingCycle = InventoryAPI.GetCacheTypeElementFieldByIndex( 'RecurringSubscription', 0, 'time_next_cycle' );
		if( !rtRecurringSubscriptionNextBillingCycle )
		{
			$.DispatchEvent( 'OpenSubscriptionUpsell' );

			var rtTimeInitiated = InventoryAPI.GetCacheTypeElementFieldByIndex( 'RecurringSubscription', 0, 'time_initiated' );
			if ( rtTimeInitiated )
				return true;
			else
				return false;
		}
		
		return true;
	}
"""
    new = """	var _CanOpenStatsPanel = function()
	{
		// CS:GO Project Stats: there is no subscription. The introduction
		// is shown until the player presses START on it, which sets
		// ui_show_subscription_alert to 1 (popup_subscription_upsell.js);
		// after that the stats screen opens directly.
		_UpdateSubscriptionAlert();

		if ( GameInterfaceAPI.GetSettingString( 'ui_show_subscription_alert' ) === '1' )
		{
			return true;
		}

		$.DispatchEvent( 'OpenSubscriptionUpsell' );
		return false;
	}
"""
    return once(js, old, new, 'mainmenu.js')


def patch_lastmatch_xml(xml):
    return once(xml, '<Image class="vertical-center" src="%s" texturewidth="20" textureheight="-1" />' % OLD_LOGO,
                '<Image class="vertical-center" style="width: 30px; height: 17px;" '
                'scaling="stretch-to-fit-preserve-aspect" src="%s" />' % NEW_LOGO,
                'mainmenu_lastmatch.xml')


def patch_winpanel_xml(xml):
    # The logo at the top of the round end win chance graph.
    return once(xml, '<Image class="ris__top__logo" src="%s" texturewidth="32" textureheight="32"/>' % OLD_LOGO,
                '<Image class="ris__top__logo" style="width: 36px; height: 20px;" '
                'scaling="stretch-to-fit-preserve-aspect" src="%s"/>' % NEW_LOGO, 'hudwinpanel.xml')


# Takes the price line out of the stats page.
def patch_upsell_xml(xml):
    xml = once(xml, '<Image src="%s" texturewidth="96" textureheight="-1" class="sub-upsell-top__logo"/>' % OLD_LOGO,
               '<Image src="%s" class="sub-upsell-top__logo" scaling="stretch-to-fit-preserve-aspect" '
               'style="width: 120px; height: 68px; padding: 0px; margin: 32px 0px 16px 0px;"/>' % NEW_LOGO,
               'popup_subscription_upsell.xml')
    xml = once(xml, '<Label class="sub-upsell-top__title" text="#SFUI_MainMenu_Stats" />',
               '<Label class="sub-upsell-top__title" text="%s" />' % TITLE, 'popup_subscription_upsell.xml')
    xml = once(xml, '<Label class="sub-upsell-top__desc" text="#popup_subscription_desc" />',
               '<Label class="sub-upsell-top__desc" text="Dive deeper into your Competitive and Wingman matches." />',
               'popup_subscription_upsell.xml')
    # The price line goes, with its line break.
    xml = once(xml, '\t\t\t\t<Label class="sub-upsell-top__price" text="#playerstats_subscription_buy_button" />\n',
               '', 'popup_subscription_upsell.xml')
    xml = once(xml, 'text="#popup_subscription_stats_hub" />',
               'text="CS:GO Project Stats Hub" />', 'popup_subscription_upsell.xml')
    xml = once(xml, 'text="#popup_subscription_stats_hub_desc" />',
               'text="Explore all your Competitive and Wingman match stats in one place. '
               'Chart your progress over a single match or your career." />', 'popup_subscription_upsell.xml')
    xml = once(xml, '<TextButton class="PopupButton Positive" text="#playerstats_link_get" onactivate="OnOKPressed()" />',
               '<TextButton class="PopupButton Positive" text="START" onactivate="OnOKPressed()" />',
               'popup_subscription_upsell.xml')
    return xml


def patch_upsell_js(js):
    old = """function OnOKPressed()
{
    MyPersonaAPI.ActionManageRecurringSubscription();
    $.DispatchEvent( 'UIPopupButtonClicked', '' );

    SendCallback();
}
"""
    new = """function OnOKPressed()
{
    // CS:GO Project Stats: START. Remember that the introduction was
    // seen (mainmenu.js opens the stats screen directly from now on), close
    // it and open the stats screen.
    GameInterfaceAPI.SetSettingString( 'ui_show_subscription_alert', '1' );
    $.DispatchEvent( 'UIPopupButtonClicked', '' );

    SendCallback();
    $.DispatchEvent( 'OpenStatsMenu' );
}
"""
    return once(js, old, new, 'popup_subscription_upsell.js')


def patch_playerstats_xml(xml):
    # The after-match coach strip (2 Nov 2026), above the top row.
    xml = once(xml, '<include src="file://{resources}/scripts/stats/playerstats.js" />',
               '<include src="file://{resources}/scripts/stats/playerstats.js" />\n\t\t' + COACH_INCLUDE,
               'mainmenu_playerstats.xml coach script')
    xml = once(xml, '\t\t\t\t\t<Panel class="playerstats__row--top left-right-flow rotatein" introorder="1">',
               COACH_STRIP + '\t\t\t\t\t<Panel class="playerstats__row--top left-right-flow rotatein" introorder="1">',
               'mainmenu_playerstats.xml coach strip')
    # The title. The CS:GO Project watermark already sits in the top left
    # corner of the menu, exactly where this screen put its own logo and
    # title, and the two were drawn on top of each other. So the old logo
    # goes, and the title is just STATS, moved to the right of the watermark:
    # together they read CS:GO PROJECT STATS.
    xml = once(xml, '<Image src="file://{images}/icons/ui/stats_logo.svg" texturewidth="72" textureheight="-1" '
                    'class="content-navbar__logo"/>', '', 'mainmenu_playerstats.xml logo')
    xml = once(xml, '<Label id="" class="content-navbar__title" text="#SFUI_MainMenu_Stats"/>',
               '<Label id="" class="content-navbar__title" style="margin-left: 330px; color: #f2f5f9; font-family: CSText, Stratum2; font-weight: normal; font-size: 26px; letter-spacing: 0px; text-shadow-fast: 1px 1px #000000aa;" text="STATS"/>',
               'mainmenu_playerstats.xml')
    # The mode list. The original offered Valve's modes (Premier, Active Duty,
    # Reserves). Ours are Competitive, League and Wingman. The
    # "value" of each entry is a filter client.dll applies to every match's
    # mm_game_mode, which the host sets (game_mode_number in the launcher's
    # match_analysis.cpp): 8 competitive, 8 + 256 League, 10 Wingman.
    #   240    every five against five match
    #   96     five against five without the 256 mark: Competitive
    #   16     five against five with the 256 mark: League
    #   12288  every Wingman match
    # The ids mode_id_11 and mode_id_16 are kept: playerstats.js picks them
    # by name when it opens on the mode of the last match played.
    start = xml.index('<Label text="#playerstats_mode_comp_all"')
    end_marker = 'id="mode_id_18" value="8192"'
    end = xml.index('/>', xml.index(end_marker)) + 2
    if xml.count(end_marker) != 1:
        raise SystemExit('mainmenu_playerstats.xml: the mode list is not as expected')
    row = ('<Label text="%s" group="playerstats-mode" id="%s" value="%s" '
           'class="DropDownChild playerstats_mode_label_primary" />')
    rows = [
        row % ('All 5v5', 'mode_id_11', '240'),
        row % ('Competitive', 'mode_id_12', '96'),
        row % ('League', 'mode_id_13', '16'),
        '<Label text="" group="playerstats-mode" disabled="true" '
        'class="DropDownChild playerstats_mode_label_primary_section" />',
        row % ('Wingman', 'mode_id_16', '12288'),
    ]
    return xml[:start] + '\n\t\t\t\t\t\t'.join(rows) + xml[end:]


# ---------------------------------------------------------------------------
# The look of the stats screen: CS:GO Project's colours instead of the
# old grey and green. Only colours, corners and borders are changed; nothing
# is moved or resized and the font stays the game's own, so the layout
# cannot break.
#
# The launcher's colours: page #0b0e13, panels #11161e and #141a23, lines
# #1c232d, blue #4e82ff (lighter #8fb0ff, border #2f4c8c), text #f2f5f9 and
# #a3aebf.
#
# What this cannot reach: the shapes the game draws itself (the filled area
# of the body picture and of the two web graphs) take their colour from the
# style sheets where they can, and stay as they are where they cannot.
# ---------------------------------------------------------------------------
STATS_COLOURS = [
    # greens -> the launcher blue
    ('#60ec77', '#4e82ff'), ('#60ec7e', '#4e82ff'), ('#0b50177a', '#18243c99'), ('#042c0bb9', '#18243ccc'),
    ('#99ff99', '#8fb0ff'), ('#25D96DFF', '#4e82ffff'), ('#25D96D90', '#4e82ff90'),
    ('#00AA0A60', '#4e82ff60'), ('#00AA0A30', '#4e82ff30'), ('#00ff00AA', '#6394ffee'),
    ('#00ff0066', '#4e82ff88'), ('#bbffbb99', '#a9c2ffbb'), ('#bbffbb55', '#a9c2ff66'),
    ('#50855050', '#2f4c8c66'), ('#669CED', '#4e82ff'), ('#344d7333', '#18243c88'),
    # greys -> the launcher's dark blues
    ('#2d2d2dAA', '#141a23dd'), ('#3f3f3f3f', '#1c232d99'), ('#c4c4c4ff', '#a3aebfff'),
]

STATS_RULES = [
    ('@define backgroundGradient: gradient( linear, 75% 100%, 0% 0%, from( #14202b ), to( #1e2d3d ) );',
     '@define backgroundGradient: gradient( linear, 75% 100%, 0% 0%, from( #0b0e13 ), to( #141a23 ) );'),
    ('@define baseText: #ccccccff;', '@define baseText: #c5cedcff;'),
    ('@define panel-border: 1px solid rgba(255, 255, 255, 0.1);', '@define panel-border: 1px solid #2f4c8c55;'),
    ('@define record-value-color: gold;', '@define record-value-color: #f2f5f9;'),
    ('@define dark-panel-bg: rgba(20, 20, 20, 0.5);', '@define dark-panel-bg: rgba(11, 14, 19, 0.8);'),
    ('@define radiobutton-hover: rgba(50,50,50,0.8);', '@define radiobutton-hover: rgba(31, 39, 51, 0.92);'),
    ('@define radiobutton-selected: rgba(100,100,100,0.8);', '@define radiobutton-selected: rgba(47, 76, 140, 0.9);'),
    # The label font is NOT changed. The launcher's font was tried (4 Oct
    # 2026) and it is wider and taller than the game's: headings ran into the
    # lines under them and the weapon table was cut off. Every box on this
    # screen is sized for the game's own font, so that stays.
]


def patch_stats_css(css):
    import re
    for old, new in STATS_COLOURS:
        css = re.sub(re.escape(old) + r'(?![0-9a-fA-F])', new, css, flags=re.IGNORECASE)
    for old, new in STATS_RULES:
        css = css.replace(old, new)
    # The panels: the launcher's dark blue with a thin line round them and
    # rounder corners, instead of a see-through black.
    css = re.sub(r'(\.playerstats-std-bg\s*\{\s*)background-color:\s*rgba\(\s*0,0,0,0\.2\);\s*border-radius:\s*10px;',
                 r'\1background-color: rgba( 17, 22, 30, 0.84);\n\tborder: 1px solid #1c232d;\n\tborder-radius: 14px;',
                 css)
    # A marker at the end, so a second run can tell this file has been done.
    return css + '\n/* %s look */\n' % MARKER


def patch_playerstats_js(js):
    old = """	function _UpdateSubscriptionStatus()
	{
"""
    new = """	function _UpdateSubscriptionStatus()
	{
		// CS:GO Project Stats: there is no subscription, so the status
		// line and both subscription buttons stay hidden.
		{
			var csPanels = [ 'id-subscription-status-desc', 'id-get-subscription', 'id-manage-subscription' ];
			for ( var csIndex = 0; csIndex < csPanels.length; csIndex++ )
			{
				var csPanel = $.GetContextPanel().FindChildInLayoutFile( csPanels[ csIndex ] );
				if ( csPanel )
					csPanel.visible = false;
			}
			return;
		}

"""
    return once(js, old, new, 'stats/playerstats.js')


# --- the round end graph stays into the next round, then fades out ------------
# The win chance graph comes up at the end of a round. The game takes it off
# the screen the moment the next round begins. Here it stays up through the
# next round's freeze time and fades away over the last FADE_SECONDS of it, so
# it is gone just as the players can move.
#
# How: the game shows and hides the graph only by putting classes on the win
# panel (ShowRoundEndReport, WinPanelRoot--ForceHide and so on). The script
# puts its own class, cs-ris-hold, on the win panel just before the next round
# begins; the style sheet keeps the graph drawn while that class is there, and
# the script takes it off again when the fade has finished.
#
# The times come from the server's own settings: mp_round_restart_delay (the
# wait between rounds) and mp_freezetime. The GC shows the graph 0.3 seconds
# after the round ends (see client_winchance.cpp), which is GRAPH_SHOWN_AFTER.
# At half time and at the end of the match the waits are different, so there
# the graph is left to the game as before.
# --- the after-match coach strip (2 Nov 2026) -----------------------------------
# A strip at the top of the stats screen: the newest map's coach (what went
# well, what to work on and how), in the launcher's language. The words come
# from the GC, which puts them in the cvars cs_coach_0 to cs_coach_12 ("x" and
# the hex of the UTF-8 text); the launcher makes those cvars empty at every start. The strip stays
# hidden while cs_coach_0 is empty. See ClientProgress::SetCoach in the GC and
# coach_game_lines in the launcher's web_view_host.cpp for what each slot holds.
# The strip shows the top two of each (the launcher's Coach tab shows all
# three), so the graphs below keep their room.
COACH_JS_NAME = b'panorama\\scripts\\stats\\cs_coach.js'
COACH_INCLUDE = '<include src="file://{resources}/scripts/stats/cs_coach.js" />'
COACH_TEXT = 'font-size: 14px; color: #dce3ef; width: 100%; margin-bottom: 2px;'
COACH_TIP = 'font-size: 13px; color: #9aa6b8; width: 100%; margin-bottom: 6px;'
COACH_STRIP = """					<Panel id="CsCoach" class="full-width left-right-flow playerstats-std-bg" style="margin: 10px 0px 6px 0px; padding: 12px 16px; height: fit-children; visibility: collapse;">
						<Panel class="top-bottom-flow" style="width: 22%; margin-right: 2%;">
							<Label id="CsCoachTitle" style="font-size: 13px; color: #8fb0ff; text-transform: uppercase; letter-spacing: 1px; width: 100%;" text="" />
							<Label id="CsCoachHead" style="font-size: 17px; color: #f2f5f9; font-weight: bold; width: 100%; margin-top: 4px;" text="" />
						</Panel>
						<Panel class="top-bottom-flow" style="width: 28%; margin-right: 2%;">
							<Label id="CsCoachGoodTitle" style="font-size: 13px; color: #45c98a; text-transform: uppercase; letter-spacing: 1px; margin-bottom: 4px;" text="" />
							<Label id="CsCoach2" style="@TEXT@" text="" />
							<Label id="CsCoach3" style="@TEXT@" text="" />
						</Panel>
						<Panel class="top-bottom-flow" style="width: 46%;">
							<Label id="CsCoachWorkTitle" style="font-size: 13px; color: #f06a6a; text-transform: uppercase; letter-spacing: 1px; margin-bottom: 4px;" text="" />
							<Label id="CsCoach5" style="@TEXT@" text="" />
							<Label id="CsCoach8" style="@TIP@" text="" />
							<Label id="CsCoach6" style="@TEXT@" text="" />
							<Label id="CsCoach9" style="@TIP@" text="" />
						</Panel>
					</Panel>
""".replace('@TEXT@', COACH_TEXT).replace('@TIP@', COACH_TIP)

COACH_JS = r"""'use strict';

// CS:GO Project: the after-match coach strip at the top of the stats
// screen (2 Nov 2026). Made by menu/pbin_stats.py; do not edit inside
// code.pbin, edit the tool and run it again.
//
// The GC puts the newest map's coach, in the launcher's language, in the
// cvars cs_coach_0 to cs_coach_12 as hex (UTF-8 bytes). Read every two
// seconds; the strip shows once cs_coach_0 has something in it.
//   0 verdict and rating   1 heading with the map   2-4 went well
//   5-7 work on            8-10 how to improve       11, 12 the two headings

var CsCoach = ( function()
{
	var SLOTS = 13;

	// "x" then the hex of the UTF-8 bytes (the x stops the engine reading the
	// value as a number and spoiling it).
	function _Decode( value )
	{
		if ( !value || value.charAt( 0 ) !== 'x' )
			return '';
		var hex = value.substr( 1 );
		if ( hex.length % 2 !== 0 || !/^[0-9a-f]*$/i.test( hex ) )
			return '';
		var escaped = '';
		for ( var i = 0; i < hex.length; i += 2 )
			escaped += '%' + hex.substr( i, 2 );
		try
		{
			return decodeURIComponent( escaped );
		}
		catch ( e )
		{
			return '';
		}
	}

	function _Read( slot )
	{
		var value = '';
		try
		{
			value = GameInterfaceAPI.GetSettingString( 'cs_coach_' + slot );
		}
		catch ( e ) {}
		return _Decode( value );
	}

	function _Set( root, id, text )
	{
		var label = root.FindChildTraverse( id );
		if ( !label )
			return;
		label.text = text;
		label.visible = text !== '';
	}

	function _Fill()
	{
		var root = $.GetContextPanel().FindChildTraverse( 'CsCoach' );
		if ( !root || !root.IsValid() )
			return;
		var lines = [];
		for ( var slot = 0; slot < SLOTS; slot++ )
			lines.push( _Read( slot ) );
		if ( lines[ 0 ] === '' )
		{
			root.style.visibility = 'collapse';
		}
		else
		{
			_Set( root, 'CsCoachHead', lines[ 0 ] );
			_Set( root, 'CsCoachTitle', lines[ 1 ] );
			_Set( root, 'CsCoachGoodTitle', lines[ 11 ] );
			_Set( root, 'CsCoachWorkTitle', lines[ 12 ] );
			for ( var n = 2; n <= 10; n++ )
				_Set( root, 'CsCoach' + n, lines[ n ] );
			root.style.visibility = 'visible';
		}
		$.Schedule( 2.0, _Fill );
	}

	return {
		Start: function()
		{
			$.Schedule( 0.5, _Fill );
		}
	};
} )();

( function()
{
	CsCoach.Start();
} )();
"""


FADE_SECONDS = 3.0
GRAPH_SHOWN_AFTER = 0.3


def patch_winpanel_js(js):
    js = once(js, """	var _m_delay = 0;""",
              """	var _m_csFadeMsg = null;                // CS:GO Project: the graph being shown,
	var _m_csFadeShownAt = 0;               // and when it first came up
	var _m_delay = 0;""", 'hud/hudwinpanel.js')

    js = once(js, """		var shutdownDelay = roundRestartDelay + freezetime - 1;
""", """		var shutdownDelay = roundRestartDelay + freezetime - 1;

		// CS:GO Project: keep the graph up through the next round's freeze
		// time and fade it out over the last %(fade)s seconds of that freeze
		// time. (This function can run again for the same graph while it waits
		// for its drawing area, so the clock starts the first time only.)
		if ( _m_csFadeMsg !== msg )
		{
			_m_csFadeMsg = msg;
			_m_csFadeShownAt = Date.now();
		}
		Scheduler.Cancel( 'cs-hold' );

		var elCsRoot = $.GetContextPanel();
		var csHudRoot = null;           // the panel the game marks while the graph is up
		var csFreeze = ( freezetime > 0 ) ? freezetime : 0;
		var csToRound = roundRestartDelay - %(after)s - ( Date.now() - _m_csFadeShownAt ) / 1000;
		var csToGo = csToRound + csFreeze;      // seconds until the freeze time ends
		var csFade = Math.min( %(fade)s, Math.max( 0.2, csToGo - 0.1 ) );

		// Half time and the end of the match have their own, longer waits.
		function csLongBreak ()
		{
			try
			{
				var csTime = GameStateAPI.GetTimeDataJSO();
				return !!( csTime && ( csTime[ 'gamephase' ] === 4 || csTime[ 'gamephase' ] === 5 ) );
			}
			catch ( e ) {}
			return false;
		}

		// While the graph is held, the rest of the HUD keeps making room for
		// it, the same as at the end of the round.
		function csKeep ()
		{
			try
			{
				if ( !csHudRoot )
				{
					for ( var p = elCsRoot.GetParent(); p; p = p.GetParent() )
					{
						if ( p.BHasClass( 'round-end-report-visible' ) )
						{
							csHudRoot = p;
							break;
						}
					}
				}
				if ( csHudRoot && !csHudRoot.BHasClass( 'round-end-report-visible' ) )
					csHudRoot.AddClass( 'round-end-report-visible' );
			}
			catch ( e ) {}

			Scheduler.Schedule( 0.1, csKeep, 'cs-hold' );
		}

		function csRelease ()
		{
			Scheduler.Cancel( 'cs-hold' );
			elCsRoot.RemoveClass( 'cs-ris-hold' );
			try
			{
				if ( csHudRoot && !elCsRoot.BHasClass( 'ShowRoundEndReport' ) )
					csHudRoot.RemoveClass( 'round-end-report-visible' );
			}
			catch ( e ) {}
		}

		// Just before the next round begins: take over keeping the graph up.
		Scheduler.Schedule( Math.max( 0, csToRound - 0.8 ), function()
		{
			if ( csLongBreak() )
				return;

			elCsRoot.AddClass( 'cs-ris-hold' );
			csKeep();
		}, 'cs-hold' );

		// %(fade)s seconds before the freeze time ends: fade out, then let go.
		Scheduler.Schedule( Math.max( 0, csToGo - 0.1 - csFade ), function()
		{
			if ( csLongBreak() )
			{
				// 7 Oct 2026: half time or the end of the match began while the
				// graph was being held. Let go of it here; it used to stay held
				// (and the HUD kept making room for it) until the next graph.
				if ( _m_csFadeMsg === msg )
					csRelease();
				return;
			}

			var elReport = elCsRoot.FindChildTraverse( 'RoundImpactScoreReport' );
			if ( elReport )
			{
				elReport.style.transitionDuration = csFade + 's';
				elReport.AddClass( 'cs-ris-fadeout' );
			}
			$.Schedule( csFade + 0.1, function()
			{
				// A newer graph may have come up since; then this one is
				// already let go and the new one must be left alone.
				if ( _m_csFadeMsg === msg )
					csRelease();
			} );
		}, 'cs-hold' );
""" % {'fade': FADE_SECONDS, 'after': GRAPH_SHOWN_AFTER}, 'hud/hudwinpanel.js')

    js = once(js, """		Scheduler.Cancel();
""", """		Scheduler.Cancel();

		// CS:GO Project: let go of the last graph and bring this one up at
		// full strength.
		Scheduler.Cancel( 'cs-hold' );
		$.GetContextPanel().RemoveClass( 'cs-ris-hold' );
		var elCsReport = $.GetContextPanel().FindChildTraverse( 'RoundImpactScoreReport' );
		if ( elCsReport )
		{
			elCsReport.style.transitionDuration = '0s';
			elCsReport.RemoveClass( 'cs-ris-fadeout' );
		}
""", 'hud/hudwinpanel.js')

    # 6 Dec 2026: the damage list under the graph.
    #
    # 1. It showed the player you were watching, not you. _Reset worked out
    #    "my team" from whoever the last graph was for (nobody, on the first
    #    graph of a map), so it often fell back on the player in view. Now it
    #    always starts from your own Steam id, and only a spectator or a demo
    #    uses the player in view.
    js = once(js, """var bUseInEye = GameStateAPI.IsDemoOrHltv() || ( localTeamNumber != 2 && localTeamNumber != 3 );""",
              """var csMyXuid = GameStateAPI.GetLocalPlayerXuid();    // CS:GO Project: always start from you
		localTeamNumber = GameStateAPI.GetAssociatedTeamNumber( csMyXuid );
		var bUseInEye = GameStateAPI.IsDemoOrHltv() || ( localTeamNumber != 2 && localTeamNumber != 3 );""",
              'hud/hudwinpanel.js')
    js = once(js, """_m_localXuid = bUseInEye ? GameStateAPI.GetHudPlayerXuid() : GameStateAPI.GetLocalPlayerXuid();""",
              """_m_localXuid = bUseInEye ? GameStateAPI.GetHudPlayerXuid() : csMyXuid;
		localTeamNumber = GameStateAPI.GetAssociatedTeamNumber( _m_localXuid );""",
              'hud/hudwinpanel.js')

    # 2. Hurting several bots showed one line. Bots have no Steam id, so every
    #    bot in the message had the same one and their rows (made per Steam id)
    #    landed on top of each other. Every player in the message is now named
    #    the way the scoreboard names them, from their entity number, which is
    #    different for every bot (and also avoids long Steam ids losing their
    #    last digits as JavaScript numbers).
    js = once(js, """var arrEvents = Object.values( _m_RisData[ 'all_ris_event_data' ] );""",
              """var arrEvents = Object.values( _m_RisData[ 'all_ris_event_data' ] );

		// CS:GO Project: one name per player, the scoreboard's.
		function csXuidOf ( entindex, xuid )
		{
			var csName = '';
			try
			{
				if ( entindex > 0 )
					csName = GameStateAPI.GetPlayerXuidStringFromEntIndex( entindex );
			}
			catch ( e ) {}
			if ( csName && csName !== '0' )
				return String( csName );
			if ( xuid && String( xuid ) !== '0' )
				return String( xuid );
			return 'csbot' + entindex;
		}
		arrEvents.forEach( function( oEvent )
		{
			var oVictim = oEvent[ 'victim_data' ];
			if ( oVictim )
				oVictim[ 'xuid' ] = csXuidOf( oVictim[ 'entindex' ], oVictim[ 'xuid' ] );
			if ( oEvent[ 'all_damage_data' ] )
			{
				Object.values( oEvent[ 'all_damage_data' ] ).forEach( function( oHit )
				{
					oHit[ 'target_xuid' ] = csXuidOf( oHit[ 'target_entindex' ], oHit[ 'target_xuid' ] );
				} );
			}
		} );
		_m_localXuid = String( _m_localXuid );""",
              'hud/hudwinpanel.js')
    return js


def patch_winpanel_ris_css(css):
    return css + """
/* %s: the round end graph stays up through the next round's freeze time and
   fades out at the end of it (hudwinpanel.js adds these classes and sets how
   long the fade takes). */
#RoundImpactScoreReport
{
	opacity: 1.0;
	transition-property: opacity;
	transition-duration: 0s;
	transition-timing-function: linear;
}

#RoundImpactScoreReport.cs-ris-fadeout
{
	opacity: 0.0;
	transition-duration: %ss;
}

/* While the script holds the graph, it is drawn where the game draws it at
   the end of a round, whatever the game's own classes say. */
.WinPanelRoot.cs-ris-hold
{
	visibility: visible;
	y: 120px;
}

.WinPanelRoot.cs-ris-hold #RoundImpactScoreReport,
.WinPanelRoot.cs-ris-hold #RoundImpactScoreMain
{
	visibility: visible;
}

.WinPanelRoot.cs-ris-hold .WinPanelFadeParent
{
	visibility: collapse;
}

.WinPanelRoot.cs-ris-hold.ShowRoundEndReport .WinPanelFadeParent
{
	visibility: visible;
}
""" % (MARKER, FADE_SECONDS)


PATCHES = [
    (b'panorama\\scripts\\mainmenu.js', patch_mainmenu_js),
    (b'panorama\\layout\\popups\\popup_subscription_upsell.xml', patch_upsell_xml),
    (b'panorama\\scripts\\popups\\popup_subscription_upsell.js', patch_upsell_js),
    (b'panorama\\layout\\mainmenu_playerstats.xml', patch_playerstats_xml),
    (b'panorama\\layout\\mainmenu_lastmatch.xml', patch_lastmatch_xml),
    (b'panorama\\layout\\hud\\hudwinpanel.xml', patch_winpanel_xml),
    (b'panorama\\scripts\\hud\\hudwinpanel.js', patch_winpanel_js),
    (b'panorama\\styles\\hud\\hudwinpanel_roundimpactscore.css', patch_winpanel_ris_css),
    (b'panorama\\scripts\\stats\\playerstats.js', patch_playerstats_js),
    (b'panorama\\styles\\stats\\playerstats.css', patch_stats_css),
    (b'panorama\\styles\\stats\\playerstats_heatmap.css', patch_stats_css),
    (b'panorama\\styles\\stats\\playerstats_linegraph.css', patch_stats_css),
    (b'panorama\\styles\\stats\\playerstats_mapsgraph.css', patch_stats_css),
    (b'panorama\\styles\\stats\\playerstats_matchlister.css', patch_stats_css),
    (b'panorama\\styles\\stats\\playerstats_weaponsgraph.css', patch_stats_css),
]


# Opens the stats page for everyone.
def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('pbin', help='path to csgo/panorama/code.pbin')
    parser.add_argument('--out', help='write the patched archive here instead of in place')
    parser.add_argument('--no-logo', action='store_true', help='do not copy the logo into the game folder')
    args = parser.parse_args()

    blob = open(args.pbin, 'rb').read()
    if blob[:4] != b'PAN\x02':
        raise SystemExit('%s does not start with PAN\\x02; not a code.pbin' % args.pbin)
    head = blob[:ENVELOPE_HEAD]
    trailer = blob[-1:]
    entries, comment = read_entries(blob[ENVELOPE_HEAD:-1])

    for target, patch in PATCHES:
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
            if MARKER.encode() in original or TITLE.encode() in original:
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

    # The coach strip's script: added the first time, replaced after that.
    coach_data = COACH_JS.replace('\n', '\r\n').encode('ascii')
    names = [e[0] for e in entries]
    template = entries[names.index(b'panorama\\scripts\\stats\\playerstats.js')]
    if COACH_JS_NAME in names:
        index = names.index(COACH_JS_NAME)
        entries[index] = (COACH_JS_NAME, coach_data, entries[index][2], entries[index][3], entries[index][4])
        print('replaced %s (%d bytes)' % (COACH_JS_NAME.decode(), len(coach_data)))
    else:
        entries.append((COACH_JS_NAME, coach_data, template[2], template[3], template[4]))
        print('added %s (%d bytes)' % (COACH_JS_NAME.decode(), len(coach_data)))

    # The menu button's logo, in the menu layout and in any kept original of it.
    swapped = 0
    for index, entry in enumerate(entries):
        if entry[0] == MENU_FILE or entry[0].endswith(b'\\' + MENU_FILE):
            if any(old.encode() in entry[1] for old in (MENU_OLD,) + MENU_EARLIER):
                changed = entry[1]
                for old in (MENU_OLD,) + MENU_EARLIER:
                    changed = changed.replace(old.encode(), MENU_NEW.encode())
                entries[index] = (entry[0], changed, entry[2], entry[3], entry[4])
                swapped += 1
            elif MENU_NEW.encode() not in entry[1]:
                raise SystemExit('the stats button was not found in %s' % entry[0].decode())
    print('menu button logo: changed in %d file(s)' % swapped)

    out_blob = head + write_zip(entries, comment) + trailer
    if args.out:
        open(args.out, 'wb').write(out_blob)
        print('wrote %s (%d bytes)' % (args.out, len(out_blob)))
        return 0
    if not args.no_logo:
        csgo = os.path.dirname(os.path.dirname(os.path.abspath(args.pbin)))
        folder = os.path.join(csgo, 'panorama', 'images')
        os.makedirs(folder, exist_ok=True)
        shutil.copyfile(LOGO_SOURCE, os.path.join(folder, LOGO_NAME))
        print('copied the logo to %s' % os.path.join(folder, LOGO_NAME))
    if out_blob == blob:
        print('code.pbin already has this patch; nothing written')
        return 0
    stamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    game = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(args.pbin))))
    dev_backups = os.path.join(game, '.dev', 'backups')
    if os.path.isdir(dev_backups):
        backup = os.path.join(dev_backups, 'code.pbin.bak_pre_stats_' + stamp)
    else:
        backup = args.pbin + '.bak_pre_stats_' + stamp
    open(backup, 'wb').write(blob)
    open(args.pbin, 'wb').write(out_blob)
    print('patched %s in place; original kept as %s' % (args.pbin, backup))
    return 0


if __name__ == '__main__':
    sys.exit(main())
