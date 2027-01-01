#!/usr/bin/env python3
"""
Patches csgo/panorama/code.pbin so the game shows CS:GO Project ratings and
tiers instead of CS:GO skill groups, shows the XP rank on the player card, and
says Case Watch where the menus had Overwatch words in the layout itself.

    python3 pbin_ranks_xp.py <path/to/code.pbin> [--out <file>]

WHAT CHANGES FOR THE PLAYER
  - Every place that showed a skill group picture (Silver, Gold Nova, Global
    Elite and so on) now shows a small text badge with the tier and the
    rating, for example "B2 · 1640" or "Star · 3120". A player still in the
    10 placement matches shows "Placements" (with "3/10" where the game knows
    how many matches were played). CS:GO rank names and pictures are never
    shown.
  - Badge colours: Star gold, A tiers blue (#4e82ff), B green, C white, D grey,
    E dark grey. Dark see-through background, thin border, the game's own font.
  - Where it shows:
      scoreboard            next to each player's name (not in tournament
                            matches, not for spectators, as before)
      player card           Competitive and Wingman ratings (Danger Zone is
                            gone), with matches played in the tooltip. The
                            card's XP rank and bar are switched back on too
                            (Valve's legacy build had switched them off), so
                            the CS2 style levels 1 to 40 from the GC show.
      end of match          the old "skill group" screen shows the new tier
                            and rating, the change (for example "+23") and
                            what it was before, or how many placement
                            matches are left
      party list            each party member
      lobby tiles           friend lobbies and lobby adverts (the lobby's
                            average rating)
      Watch, live matches   the match's rating, if the GC sends one
  - In demos and Case Watch replays (GameStateAPI.IsDemoOrHltv) no
    rating is shown anywhere, so reviews stay anonymous.
  - The Case Watch result popup's "Postpone Judgement" button had its
    language token written without the # in front, so it was not looked up;
    it is fixed. All other Overwatch words in the menus come from the
    language files, which lang_case_watch.py changes.

WHERE THE NUMBERS COME FROM (the GC contract, see the GC side)
  - The player's own rank, friends' and party members' ranks (ClientGCRankUpdate,
    FriendsListAPI / PartyListAPI .GetFriendCompetitiveRank): rank_id is the
    rating itself, 0 while the player is in placements, -1 while loading.
    "wins" is the number of matches played in that mode.
  - In a match, GameStateAPI.GetPlayerCompetitiveRanking( xuid ) is the
    player's rating, 0 when unknown or in placements.
  - The end of match screen gets old_rank, new_rank and num_wins from the
    same rank update, so they are ratings and matches played too.
  - Lobby tiles read the lobby setting game/ark, which the game fills with
    the average rank times 10, so it is the average rating times 10.
  The tier is worked out from the rating in ONE place, the new shared script
  panorama/scripts/common/cs_rank.js (CSRank.Tier), exactly like
  cs::rank_tier_for_rating in the launcher: 3000 or more is Star, below that
  200 point bands from the top, A1 = 2800 to 2999 down to E3 = 0 to 199.

FILES IT CHANGES (all inside code.pbin)
  scripts/common/cs_rank.js            new shared script (tier, badge, text)
  layout/scoreboard.xml, scripts/scoreboard.js, styles/scoreboard.css
  layout/playercard.xml, scripts/playercard.js
  layout/endofmatch-skillgroup.xml, scripts/endofmatch-skillgroup.js
  layout/friendslist.xml, scripts/party.js
  layout/friendlobby.xml, scripts/friendlobby.js
  layout/friend_advertise_tile.xml, scripts/friend_advertise_tile.js
  scripts/watchtile.js plus the three layouts that load it
    (mainmenu_watch.xml, mainmenu_watch_tournament.xml,
    popups/popup_redeem_souvenir.xml) so they also load cs_rank.js
  scripts/endofmatch-podium.js         (an unused screen that had Gold Nova
                                        Master hard-coded; now shows none)
  layout/popups/popup_mainmenu_overwatch_verdict.xml   (the missing #)
  Every badge is styled from cs_rank.js itself, so no new style sheet is
  needed and the layouts only gain a script line and an empty Label.

HOW IT COMPOSES WITH THE OTHER TOOLS. Each file's original is kept INSIDE the
archive under panorama\\_cs_ranks_orig\\, so running the tool again starts from
the original (a re-run on a patched file gives the same bytes). None of the
files above are patched by pbin_stats.py, pbin_killfeed.py, pbin_watermark.py
(or the launcher's watermark step), pbin_sticker_ui.py or pbin_item_floats.py,
so the tools can be run in any order. The tool stops if one of those tools'
backup folders ever holds one of these files, so a clash cannot go unnoticed.

WHAT THE GAME ITSELF STILL DECIDES. client.dll fills the numbers. If it ever
caps a rank to the old 0 to 18 range before the scripts see it, the badge
shows the capped number; the scripts here never assume 1 to 18.
"""

import argparse
import datetime
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pbin_item_floats import ENVELOPE_HEAD, read_entries, write_zip  # noqa: E402

BACKUP_PREFIX = b'panorama\\_cs_ranks_orig\\'
MARKER = 'CS:GO Project rating'
OTHER_BACKUP_PREFIXES = [b'panorama\\_cs_stats_orig\\', b'panorama\\_cs_killfeed_orig\\',
                         b'panorama\\_cs_watermark_orig\\', b'panorama\\_cs_stickers_orig\\',
                         b'panorama\\_csgo_project_orig\\']
SHARED_SCRIPT = b'panorama\\scripts\\common\\cs_rank.js'
INCLUDE = '<include src="file://{resources}/scripts/common/cs_rank.js" />'


# ---------------------------------------------------------------------------
# The shared script. Every badge in the game is made here.
# ---------------------------------------------------------------------------
CS_RANK_JS = r"""'use strict';

// CS:GO Project rating and tier badges. Added by menu/pbin_ranks_xp.py;
// do not edit inside code.pbin, edit the tool and run it again.
//
// CS:GO Project does not use CS:GO skill groups. Where the game expected a
// skill group number the GC sends the player's rating (an Elo style number,
// normally 0 to about 3500):
//   FriendsListAPI / PartyListAPI .GetFriendCompetitiveRank   the rating, 0 in
//       placements (the first 10 matches), -1 while it is loading; the "wins"
//       next to it are the matches played in that mode
//   GameStateAPI.GetPlayerCompetitiveRanking( xuid )   the rating in a match,
//       0 when unknown or in placements
// The tier comes from the rating exactly like cs::rank_tier_for_rating in the
// launcher. Nothing is shown in demos, so Case Watch stays anonymous.

var CSRank = ( function()
{
	var PLACEMENT_MATCHES = 10;
	var TIERS = [ 'A1', 'A2', 'A3', 'B1', 'B2', 'B3', 'C1', 'C2', 'C3', 'D1', 'D2', 'D3', 'E1', 'E2', 'E3' ];
	var DOT = ' \u00B7 ';

	// [ text colour, border colour ] for each tier letter.
	var COLOURS = {
		Star: [ '#f2c94c', '#f2c94caa' ],
		A: [ '#4e82ff', '#4e82ffaa' ],
		B: [ '#4fce7a', '#4fce7a99' ],
		C: [ '#f2f5f9', '#f2f5f977' ],
		D: [ '#a3aab4', '#a3aab477' ],
		E: [ '#7d838c', '#7d838c77' ],
		None: [ '#c5cedc', '#c5cedc55' ]
	};
	var SIZES = { small: 13, medium: 16, large: 30 };

	// The rating as a whole number; anything that is not a rating is 0.
	function _Rating( value )
	{
		var n = parseInt( value, 10 );
		return ( isNaN( n ) || n < 0 ) ? 0 : n;
	}

	// Same as cs::rank_tier_for_rating in the launcher:
	// band = min( 14, ( 2999 - min( max( rating, 0 ), 2999 ) ) / 200 ).
	function _Tier( rating )
	{
		var r = _Rating( rating );
		if ( r >= 3000 )
			return 'Star';
		var band = Math.min( 14, Math.floor( ( 2999 - Math.min( r, 2999 ) ) / 200 ) );
		return TIERS[ band ];
	}

	function _Group( n )
	{
		return String( _Rating( n ) ).replace( /\B(?=(\d{3})+(?!\d))/g, ',' );
	}

	// "B2 \u00B7 1640", "Star \u00B7 3120", "Placements" or "Placements 3/10".
	// opts.wins: matches played (adds 3/10 in placements); opts.grouped: 1,640;
	// opts.short: just "3/10" (or "New") in placements, for tight spaces where
	// a label next to the badge already says placements.
	function _Text( rating, opts )
	{
		opts = opts || {};
		var r = _Rating( rating );
		if ( r < 1 )
		{
			var wins = parseInt( opts.wins, 10 );
			var known = !isNaN( wins ) && wins >= 0 && wins < PLACEMENT_MATCHES;
			if ( opts.short )
				return known ? wins + '/' + PLACEMENT_MATCHES : 'New';
			if ( known )
				return 'Placements ' + wins + '/' + PLACEMENT_MATCHES;
			return 'Placements';
		}
		return _Tier( r ) + DOT + ( opts.grouped ? _Group( r ) : String( r ) );
	}

	// "+23", "-12" or "+0".
	function _Change( oldRating, newRating )
	{
		var d = _Rating( newRating ) - _Rating( oldRating );
		return ( d < 0 ? '-' : '+' ) + _Group( Math.abs( d ) );
	}

	// True in demos and replays (Case Watch cases): show no ratings.
	function _IsDemo()
	{
		try
		{
			return !!GameStateAPI.IsDemoOrHltv();
		}
		catch ( e ) {}
		return false;
	}

	function _Colours( rating )
	{
		var r = _Rating( rating );
		if ( r < 1 )
			return COLOURS.None;
		var tier = _Tier( r );
		return ( tier === 'Star' ) ? COLOURS.Star : COLOURS[ tier.charAt( 0 ) ];
	}

	// Turns a Label into a badge. opts.size: 'small' (default), 'medium' or
	// 'large'; opts.width: a fixed width in pixels (text centred);
	// opts.wins and opts.grouped as for the text.
	function _ApplyBadge( el, rating, opts )
	{
		if ( !el || !el.IsValid() )
			return false;
		opts = opts || {};
		var size = SIZES[ opts.size ] || SIZES.small;
		var c = _Colours( rating );

		el.text = _Text( rating, opts );
		el.style.color = c[ 0 ];
		el.style.backgroundColor = '#0b0e13cc';
		el.style.border = ( size >= 24 ? 2 : 1 ) + 'px solid ' + c[ 1 ];
		el.style.borderRadius = Math.round( size / 4 ) + 'px';
		el.style.padding = Math.round( size / 8 ) + 'px ' + Math.round( size / 2.5 ) + 'px';
		el.style.fontSize = size + 'px';
		el.style.fontWeight = 'bold';
		if ( opts.width )
		{
			el.style.width = opts.width + 'px';
			el.style.textAlign = 'center';
		}
		el.SetHasClass( 'cs-rank-badge', true );
		return true;
	}

	// A short tooltip, for example for the player card.
	function _Describe( rating, wins, modeName )
	{
		var r = _Rating( rating );
		var played = parseInt( wins, 10 );
		var mode = modeName ? modeName + ' ' : '';
		if ( r < 1 )
		{
			var left = isNaN( played ) ? PLACEMENT_MATCHES : Math.max( 0, PLACEMENT_MATCHES - played );
			return 'Play ' + PLACEMENT_MATCHES + ' ' + mode + 'placement matches to get your rating.' +
				( isNaN( played ) ? '' : '<br><br>Matches left: ' + left );
		}
		return 'CS:GO Project ' + mode + 'rating: ' + _Group( r ) + '<br>Tier: ' + _Tier( r ) +
			( isNaN( played ) ? '' : '<br><br>Matches played: ' + played );
	}

	return {
		PLACEMENT_MATCHES: PLACEMENT_MATCHES,
		Rating: _Rating,
		Tier: _Tier,
		Text: _Text,
		Change: _Change,
		IsDemo: _IsDemo,
		ApplyBadge: _ApplyBadge,
		Describe: _Describe
	};
} )();
"""


def _find_all(text, old):
    """Where `old` occurs in `text`, as (start, end) pairs. Spaces and tabs at
    the end of a line are not compared: Valve's files keep them where comments
    were stripped, and editors drop them from the copies written here."""
    import re
    lines = old.split('\n')
    pattern = '[ \t]*\n'.join(re.escape(line.rstrip(' \t')) for line in lines)
    return [(m.start(), m.end()) for m in re.finditer(pattern, text)]


def once(text, old, new, where):
    found = _find_all(text, old)
    if len(found) != 1:
        raise SystemExit('%s: expected exactly one of:\n%s\n(found %d)' % (where, old, len(found)))
    a, b = found[0]
    return text[:a] + new + text[b:]


def replace_block(text, start, end, new, where):
    """Replaces from `start` (which must occur once) up to and including the
    first `end` after it."""
    found = _find_all(text, start)
    if len(found) != 1:
        raise SystemExit('%s: expected exactly one of:\n%s\n(found %d)' % (where, start, len(found)))
    a = found[0][0]
    after = [f for f in _find_all(text, end) if f[0] >= found[0][1]]
    if not after:
        raise SystemExit('%s: the end of the block was not found:\n%s' % (where, end))
    return text[:a] + new + text[after[0][1]:]


def add_include(xml, after, where):
    """Puts the cs_rank.js include on its own line after the line `after`."""
    line_start = xml.index(after) if xml.count(after) == 1 else None
    if line_start is None:
        raise SystemExit('%s: expected exactly one of:\n%s' % (where, after))
    indent = xml[xml.rfind('\n', 0, line_start) + 1:line_start]
    return xml.replace(after, after + '\n' + indent + INCLUDE, 1)


def insert_after_element(xml, anchor, new_line, count, where):
    """Puts `new_line` on its own line after the element that contains
    `anchor` (up to its "/>"), indented like that element. `anchor` must occur
    exactly `count` times. Trailing spaces in Valve's files do not matter."""
    if xml.count(anchor) != count:
        raise SystemExit('%s: expected %d of %s (found %d)' % (where, count, anchor, xml.count(anchor)))
    pos = 0
    for _ in range(count):
        a = xml.index(anchor, pos)
        line_start = xml.rfind('\n', 0, a) + 1
        indent = xml[line_start:len(xml[line_start:]) - len(xml[line_start:].lstrip('\t')) + line_start]
        close = xml.index('/>', a)
        eol = xml.index('\n', close)
        insert = '\n' + indent + new_line
        xml = xml[:eol] + insert + xml[eol:]
        pos = eol + len(insert)
    return xml


# --- scoreboard --------------------------------------------------------------

def patch_scoreboard_js(js):
    js = once(js, """					var newStatValue = MockAdapter.GetPlayerCompetitiveRanking( oPlayer.m_xuid );
""", """					var newStatValue = MockAdapter.GetPlayerCompetitiveRanking( oPlayer.m_xuid );
					// CS:GO Project rating: nothing in demos and replays, so
					// Case Watch cases stay anonymous.
					if ( MockAdapter.IsDemoOrHltv() )
						newStatValue = 0;
""", 'scoreboard.js')
    return replace_block(js, '\t\t\t\t\t\t\tvar elSkillGroupImage = elPlayer.FindChildTraverse( "id-sb-skillgroup-image" );\n',
                         '\t\t\t\t\t\t\t\telSkillGroupImage.SetImage( imagepath );\n\t\t\t\t\t\t\t}\n', """\
							// CS:GO Project rating: the tier and rating as a small
							// badge instead of the skill group picture (cs_rank.js).
							var elSkillGroupImage = elPlayer.FindChildTraverse( "id-sb-skillgroup-image" );
							if ( elSkillGroupImage && elSkillGroupImage.IsValid() )
							{
								elSkillGroupImage.AddClass( "hidden" );
							}

							var elCsRankBadge = elPlayer.FindChildTraverse( "id-sb-skillgroup-badge" );
							if ( elCsRankBadge && elCsRankBadge.IsValid() )
							{
								var bCsShowRank = ( newStatValue > 0 );
								if ( bCsShowRank )
									CSRank.ApplyBadge( elCsRankBadge, newStatValue, { size: 'small' } );
								elCsRankBadge.SetHasClass( "hidden", !bCsShowRank );
							}
""", 'scoreboard.js skill group')


def patch_scoreboard_xml(xml):
    xml = add_include(xml, '<include src="file://{resources}/scripts/scoreboard.js" />', 'scoreboard.xml')
    return insert_after_element(xml, '<Image id="id-sb-skillgroup-image"',
                                '<Label id="id-sb-skillgroup-badge" class="hidden" text="" />', 2, 'scoreboard.xml')


def patch_scoreboard_css(css):
    return css.rstrip('\n') + """


/* %s: the rating badge next to the name (scoreboard.js and
   common/cs_rank.js draw it). It is hidden in tournament matches like the
   skill group picture was. */
#id-sb-name__nameicons #id-sb-skillgroup-badge
{
	vertical-align: center;
	margin-left: 3px;
	margin-right: 3px;
	margin-top: 0px;
	/* 4 Nov 2026: the scoreboard gives every Label in the name cell
	   width: fill-parent-flow( 1.0 ), so the badge took the whole cell and
	   the player's name was squeezed to nothing. The badge is only as wide
	   as its text, so the name shows first and the badge after it. */
	width: fit-children;
	text-align: center;
	text-overflow: clip;
}

.sb-tournament-match #id-sb-skillgroup-badge
{
	visibility: collapse;
}
""" % MARKER


# --- player card ---------------------------------------------------------------

def patch_playercard_xml(xml):
    xml = add_include(xml, '<include src="file://{resources}/scripts/common/sessionutil.js" />', 'playercard.xml')
    old_start = '\t\t\t\t<Panel class="player-card-skillgroup__icon-container">\n\t\t\t\t\t<Image id="JsPlayerSkillIcon"'
    old_end = '<Image class="player-card-nonprime__lock" textureheight=\'12\' texturewidth=\'-1\' src="file://{images}/icons/ui/locked.svg"/>\n\t\t\t\t</Panel>\n'
    return replace_block(xml, old_start, old_end, """\
				<Panel class="player-card-skillgroup__icon-container" style="height: 100%;">
					<Label id="JsPlayerSkillBadge" class="hidden" style="vertical-align: center; height: 28px; text-overflow: shrink; margin: 0px 8px 0px 8px;" text="" />
				</Panel>
""", 'playercard.xml skill group snippet')


PLAYERCARD_UPDATE = """	var _UpdateSkillGroup = function( elSkillGroup, skillGroup, wins, type )
	{
		// CS:GO Project rating: a tier and rating badge for Competitive and
		// Wingman instead of the skill group picture and name. skillGroup is
		// the rating (0 in placements, -1 while loading) and wins is the
		// number of matches played in that mode.
		var elBadge = elSkillGroup.FindChildInLayoutFile( 'JsPlayerSkillBadge' );
		var elLabel = elSkillGroup.FindChildInLayoutFile( 'JsPlayerSkillLabel' );
		var modeName = ( type === 'wingman' ) ? 'Wingman' : 'Competitive';
		var isloading = ( skillGroup === -1 ) ? true : false;
		var rating = isloading ? 0 : CSRank.Rating( skillGroup );
		var tooltipText = '';

		// Other players' cards only show a rating they have, and nothing in
		// demos and replays (Case Watch stays anonymous).
		if ( !_m_isSelf && ( isloading || rating < 1 || CSRank.IsDemo() ) )
		{
			elSkillGroup.AddClass( 'hidden' );
			return;
		}

		if ( isloading )
		{
			elBadge.AddClass( 'hidden' );
			elLabel.text = $.Localize( '#SFUI_LOADING' );
		}
		else
		{
			// One line only: a fixed size badge ("B2 \u00B7 1640" or "3/10")
			// so the Competitive and Wingman rows never run into each other.
			CSRank.ApplyBadge( elBadge, rating, { wins: wins, size: 'medium', width: 112, short: true } );
			elBadge.RemoveClass( 'hidden' );
			elLabel.text = ( rating > 0 ) ? modeName + ' rating' : modeName + ' placements';
			tooltipText = CSRank.Describe( rating, wins, modeName );
		}

		elSkillGroup.RemoveClass( 'hidden' );
		if ( !isloading )
		{
			elSkillGroup.SetPanelEvent( 'onmouseover', _ShowSkillGroupTooltip.bind( undefined, elSkillGroup.id, tooltipText ) );
			elSkillGroup.SetPanelEvent( 'onmouseout', _HideSkillGroupTooltip );
		}

		elSkillGroup.SetHasClass( 'player-card-nonprime-locked-xp-row', false );
	};

"""


def patch_playercard_js(js):
    js = once(js, "\tvar _m_arrAdditionalSkillGroups = [ 'wingman', 'dangerzone' ];\n",
              "\tvar _m_arrAdditionalSkillGroups = [ 'wingman' ];          // CS:GO Project rating: no Danger Zone\n",
              'playercard.js')
    # The XP rank and bar: Valve's legacy build hid them and returned at once.
    js = once(js, """		var elRank = $.GetContextPanel().FindChildInLayoutFile( 'JsPlayerXp' );
		elRank.AddClass( 'hidden' );
		return;
""", """		var elRank = $.GetContextPanel().FindChildInLayoutFile( 'JsPlayerXp' );
		// CS:GO Project rating and XP: the XP rank and bar are shown again
		// (levels 1 to 40 from the GC). The checks below still hide them when
		// there is no level yet.
""", 'playercard.js _SetRank')
    # The skill groups: the legacy build hid them too.
    js = once(js, """		var elSkillGroupContainer = $.GetContextPanel().FindChildInLayoutFile( 'JsPlayerCardSkillGroupContainer' );
		elSkillGroupContainer.AddClass( 'hidden' );
		return;


		if ( !_HasXpProgressToFreeze() && !_IsPlayerPrime() )
		{
			elSkillGroupContainer.AddClass( 'hidden' );
			return;
		}
""", """		var elSkillGroupContainer = $.GetContextPanel().FindChildInLayoutFile( 'JsPlayerCardSkillGroupContainer' );

		// CS:GO Project rating: the ratings are shown again (as badges, see
		// _UpdateSkillGroup). Other players' ratings never show in demos.
		if ( !_m_isSelf && CSRank.IsDemo() )
		{
			elSkillGroupContainer.AddClass( 'hidden' );
			return;
		}
""", 'playercard.js _SetAllSkillGroups')
    return replace_block(js, '\tvar _UpdateSkillGroup = function( elSkillGroup, skillGroup, wins, type )\n',
                         '\tvar GetMatchWinsText = function', PLAYERCARD_UPDATE + '\tvar GetMatchWinsText = function',
                         'playercard.js _UpdateSkillGroup')


# --- end of match ----------------------------------------------------------------

EOM_SNIPPET = """
		<snippet name="cs-eom-rating">
			<Panel class="full-width vertical-center">
				<Panel class="top-bottom-flow horizontal-center">
					<Panel id="id-eom-skillgroup__wins" class="left-right-flow horizontal-center bottom-margin" >
						<Image class="eom-skillgroup__trophy-icon right-margin vertical-center" textureheight="20" texturewidth="-1" src="file://{images}/icons/ui/trophy.svg" />
						<Label id="id-eom-skillgroup__wins-label" class="eom-skillgroup__info-label small right-margin" text=""/>
						<Label id="id-eom-skillgroup__wins-desc" class="eom-skillgroup__info-label eom-skillgroup__info-label-noglow small" text=""/>
					</Panel>
					<Panel class="left-right-flow horizontal-center">
						<Label id="cs-eom-rating-badge" class="vertical-center" text=""/>
						<Label id="cs-eom-rating-change" class="eom-skillgroup__info-label vertical-center hidden" style="margin-left: 20px;" text=""/>
					</Panel>
					<Label id="id-eom-skillgroup__rankname-label" class="eom-skillgroup__info-label horizontal-center" style="margin-top: 14px;" text=""/>
					<Label id="id-eom-skillgroup__rankname-desc" class="eom-skillgroup__info-label eom-skillgroup__info-label-noglow small horizontal-center hidden" text=""/>
				</Panel>
			</Panel>
		</snippet>
"""


def patch_eom_xml(xml):
    xml = add_include(xml, '<include src="file://{resources}/scripts/common/sessionutil.js" />',
                      'endofmatch-skillgroup.xml')
    return once(xml, '\t<snippets>\n', '\t<snippets>\n' + EOM_SNIPPET, 'endofmatch-skillgroup.xml')


EOM_DISPLAY = """	var _DisplayMe = function()
	{
		// CS:GO Project rating: old_rank and new_rank are the ratings
		// before and after the match (0 while in placements) and num_wins is
		// the number of matches played in this mode. Shows the new tier and
		// rating, the change and what it was before, or how many placement
		// matches are left. Never shows CS:GO skill groups.
		if ( !_m_cP.bSkillgroupDataReady && !MockAdapter.GetMockData() )
		{
			return false;
		}

		if( MyPersonaAPI.GetElevatedState() !== 'elevated' )
		{
			return false;
		}

		if ( CSRank.IsDemo() )
		{
			return false;
		}

		var oSkillgroupData = MockAdapter.SkillgroupDataJSO( _m_cP );
		if ( !oSkillgroupData )
		{
			return false;
		}

		var mode = MockAdapter.GetGameModeInternalName( true );
		if ( mode === 'survival' )
		{
			return false;
		}

		var matches = CSRank.Rating( oSkillgroupData[ "num_wins" ] );
		var oldRating = CSRank.Rating( oSkillgroupData[ "old_rank" ] );
		var newRating = CSRank.Rating( oSkillgroupData[ "new_rank" ] );
		var modeName = MockAdapter.GetGameModeName( true );

		_m_cP.SetDialogVariable( 'eom_mode', modeName );
		_m_cP.FindChildInLayoutFile( "id-eom-skillgroup" ).BLoadLayoutSnippet( "cs-eom-rating" );

		_m_cP.FindChildInLayoutFile( "id-eom-skillgroup__wins-label" ).text = matches;
		_m_cP.FindChildInLayoutFile( "id-eom-skillgroup__wins-desc" ).text =
			modeName + ( matches === 1 ? ' Match Played' : ' Matches Played' );

		var elBadge = _m_cP.FindChildInLayoutFile( "cs-eom-rating-badge" );
		var elChange = _m_cP.FindChildInLayoutFile( "cs-eom-rating-change" );
		var elTitle = _m_cP.FindChildInLayoutFile( "id-eom-skillgroup__rankname-label" );
		var elDesc = _m_cP.FindChildInLayoutFile( "id-eom-skillgroup__rankname-desc" );

		CSRank.ApplyBadge( elBadge, newRating, { wins: matches, grouped: true, size: 'large' } );

		if ( newRating < 1 )
		{
			// Still in placements.
			var left = Math.max( 0, CSRank.PLACEMENT_MATCHES - matches );
			elTitle.text = ( left === 1 ) ? 'Play 1 more match to get your rating' :
				'Play ' + left + ' more matches to get your rating';
		}
		else if ( oldRating < 1 )
		{
			// Placements just finished.
			elTitle.text = 'Placements done! This is your first ' + modeName + ' rating';
			_m_pauseBeforeEnd = 3.0;
			$.Schedule( 0.5, function() { $.DispatchEvent( 'PlaySoundEffect', 'UIPanorama.XP.NewSkillGroup', 'MOUSE' ); } );
		}
		else
		{
			var delta = newRating - oldRating;
			elChange.text = CSRank.Change( oldRating, newRating );
			elChange.style.color = ( delta > 0 ) ? '#4fce7a' : ( ( delta < 0 ) ? '#ff6b6b' : '#c5cedc' );
			elChange.RemoveClass( 'hidden' );

			var oldTier = CSRank.Tier( oldRating );
			var newTier = CSRank.Tier( newRating );
			elTitle.text = 'Your ' + modeName + ' Rating' + ( ( newTier !== oldTier ) ? ( ( delta > 0 ) ? ' - New tier!' : ' - Tier down' ) : '' );

			if ( delta !== 0 )
			{
				elDesc.text = 'Before this match: ' + CSRank.Text( oldRating, { grouped: true } );
				elDesc.RemoveClass( 'hidden' );
			}

			_m_pauseBeforeEnd = 3.0;
			if ( newTier !== oldTier && delta > 0 )
				$.Schedule( 0.5, function() { $.DispatchEvent( 'PlaySoundEffect', 'UIPanorama.XP.NewSkillGroup', 'MOUSE' ); } );
		}

		return true;
	};

"""


def patch_eom_js(js):
    return replace_block(js, '\tvar _DisplayMe = function()\n', '\tfunction _LoadAndShowRank ()\n',
                         EOM_DISPLAY + '\tfunction _LoadAndShowRank ()\n', 'endofmatch-skillgroup.js')


# --- party list and lobby tiles ----------------------------------------------------

def patch_friendslist_xml(xml):
    xml = add_include(xml, '<include src="file://{resources}/scripts/common/sessionutil.js" />', 'friendslist.xml')
    return once(xml, """							<Image id="PartyRank" class="right-padding" textureheight="24" texturewidth="-1" src="file://{images}/icons/skillgroups/skillgroup10.svg"/>
""", """							<Image id="PartyRank" class="right-padding hidden" textureheight="24" texturewidth="-1" src=""/>
							<Label id="PartyRankBadge" class="right-margin vertical-center hidden" text=""/>
""", 'friendslist.xml')


PARTY_RANK = """	var _SetPartyMemberRank = function( elPartyMember, xuid )
	{
		// CS:GO Project rating: a tier and rating badge instead of the skill
		// group picture. The rank is the rating (0 in placements, -1 while
		// loading) and the wins are the matches played in that mode.
		var skillgroupType = PartyListAPI.GetFriendCompetitiveRankType( xuid );
		var rating = PartyListAPI.GetFriendCompetitiveRank( xuid, skillgroupType );
		var matches = PartyListAPI.GetFriendCompetitiveWins( xuid, skillgroupType );
		var elRank = elPartyMember.FindChildInLayoutFile( 'PartyRank' );
		var elBadge = elPartyMember.FindChildInLayoutFile( 'PartyRankBadge' );

		if ( elRank )
			elRank.visible = false;
		if ( !elBadge )
			return;

		var type = String( skillgroupType ).toLowerCase();
		var bShow = ( type !== 'survival' && type !== 'dangerzone' ) &&
			( rating > 0 || ( rating === 0 && matches > 0 && matches < CSRank.PLACEMENT_MATCHES ) );
		if ( bShow )
			CSRank.ApplyBadge( elBadge, rating, { wins: matches, size: 'small' } );
		elBadge.SetHasClass( 'hidden', !bShow );
	};
"""


def patch_party_js(js):
    return replace_block(js, '\tvar _SetPartyMemberRank = function( elPartyMember, xuid )\n', '\n\t};\n',
                         PARTY_RANK.rstrip('\n') + '\n', 'party.js')


def lobby_badge_fn(image_id, badge_id):
    return """	var _SetSkillGroup = function ( elTile, gameMode )
	{
		// CS:GO Project rating: game/ark is the lobby's average rank times
		// 10, and the rank is the rating, so this is the average rating. It is
		// shown as a tier and rating badge instead of a skill group picture.
		var rating = Math.floor( CSRank.Rating( PartyBrowserAPI.GetPartySessionSetting( _m_xuid, 'game/ark' ) ) / 10 );

		var elSkillGroupImg = elTile.FindChildTraverse( '%s' );
		var elBadge = elTile.FindChildTraverse( '%s' );
		if ( elSkillGroupImg )
			elSkillGroupImg.AddClass( 'hidden' );
		if ( !elBadge )
			return;

		var bShow = ( rating > 0 ) && ( gameMode !== 'survival' );
		if ( bShow )
			CSRank.ApplyBadge( elBadge, rating, { size: 'small' } );
		elBadge.SetHasClass( 'hidden', !bShow );
	};
""" % (image_id, badge_id)


def patch_friendlobby_js(js):
    return replace_block(js, '\tvar _SetSkillGroup = function ( elTile, gameMode )\n', '\n\t};\n',
                         lobby_badge_fn('JsFriendLobbySkillGroup', 'JsFriendLobbyRankBadge').rstrip('\n') + '\n',
                         'friendlobby.js')


def patch_friend_advertise_js(js):
    return replace_block(js, '\tvar _SetSkillGroup = function ( elTile, gameMode )\n', '\n\t};\n',
                         lobby_badge_fn('JsFriendAdvertiseSkillGroup', 'JsFriendAdvertiseRankBadge').rstrip('\n') + '\n',
                         'friend_advertise_tile.js')


def patch_friendlobby_xml(xml):
    return insert_after_element(xml, '<Image id="JsFriendLobbySkillGroup"',
                                '<Label id="JsFriendLobbyRankBadge" class="vertical-center right-margin hidden" text="" />',
                                1, 'friendlobby.xml')


def patch_friend_advertise_xml(xml):
    return insert_after_element(xml, '<Image id="JsFriendAdvertiseSkillGroup"',
                                '<Label id="JsFriendAdvertiseRankBadge" class="vertical-center right-margin hidden" text="" />',
                                1, 'friend_advertise_tile.xml')


# --- Watch tab ---------------------------------------------------------------------

def patch_watchtile_js(js):
    return once(js, """		if ( elSkillGroupImg )
		{
			var skillgroup = MatchInfoAPI.GetMatchSkillGroup( elTile.matchId );
			if ( skillgroup )
				elSkillGroupImg.SetImage( "file://{images}/icons/skillgroups/skillgroup"+skillgroup+".svg" );
		}
""", """		if ( elSkillGroupImg )
		{
			// CS:GO Project rating: the match's rating as a tier and rating
			// badge instead of a skill group picture, and nothing in demos.
			elSkillGroupImg.visible = false;
			var elCsParent = elSkillGroupImg.GetParent();
			var elCsBadge = elCsParent.FindChildTraverse( 'cs-skillgroup-badge' );
			if ( !elCsBadge )
			{
				elCsBadge = $.CreatePanel( 'Label', elCsParent, 'cs-skillgroup-badge' );
				elCsParent.MoveChildAfter( elCsBadge, elSkillGroupImg );
			}
			var skillgroup = MatchInfoAPI.GetMatchSkillGroup( elTile.matchId );
			var bCsShow = ( typeof CSRank !== 'undefined' ) && !CSRank.IsDemo() && CSRank.Rating( skillgroup ) > 0;
			if ( bCsShow )
			{
				CSRank.ApplyBadge( elCsBadge, skillgroup, { size: 'medium' } );
				elCsBadge.style.horizontalAlign = 'center';
				elCsBadge.style.marginBottom = '5px';
			}
			elCsBadge.SetHasClass( 'hidden', !bCsShow );
		}
""", 'watchtile.js')


def include_after_watchtile(xml, where):
    return add_include(xml, '<include src="file://{resources}/scripts/watchtile.js" />', where)


# --- the rest ------------------------------------------------------------------------

def patch_podium_js(js):
    # Not loaded by any screen in this build, but it had the Gold Nova Master
    # picture hard-coded for every player.
    return once(js, 'var skillGroup = 8;',
                'var skillGroup = 0; /* CS:GO Project rating: never a CS:GO skill group picture */',
                'endofmatch-podium.js')


def patch_verdict_xml(xml):
    return once(xml, 'text="SFUI_Overwatch_Res_Postpone_Label"',
                'text="#SFUI_Overwatch_Res_Postpone_Label"', 'popup_mainmenu_overwatch_verdict.xml')


PATCHES = [
    (b'panorama\\layout\\scoreboard.xml', patch_scoreboard_xml),
    (b'panorama\\scripts\\scoreboard.js', patch_scoreboard_js),
    (b'panorama\\styles\\scoreboard.css', patch_scoreboard_css),
    (b'panorama\\layout\\playercard.xml', patch_playercard_xml),
    (b'panorama\\scripts\\playercard.js', patch_playercard_js),
    (b'panorama\\layout\\endofmatch-skillgroup.xml', patch_eom_xml),
    (b'panorama\\scripts\\endofmatch-skillgroup.js', patch_eom_js),
    (b'panorama\\layout\\friendslist.xml', patch_friendslist_xml),
    (b'panorama\\scripts\\party.js', patch_party_js),
    (b'panorama\\layout\\friendlobby.xml', patch_friendlobby_xml),
    (b'panorama\\scripts\\friendlobby.js', patch_friendlobby_js),
    (b'panorama\\layout\\friend_advertise_tile.xml', patch_friend_advertise_xml),
    (b'panorama\\scripts\\friend_advertise_tile.js', patch_friend_advertise_js),
    (b'panorama\\scripts\\watchtile.js', patch_watchtile_js),
    (b'panorama\\layout\\mainmenu_watch.xml', lambda x: include_after_watchtile(x, 'mainmenu_watch.xml')),
    (b'panorama\\layout\\mainmenu_watch_tournament.xml',
     lambda x: include_after_watchtile(x, 'mainmenu_watch_tournament.xml')),
    (b'panorama\\layout\\popups\\popup_redeem_souvenir.xml',
     lambda x: include_after_watchtile(x, 'popup_redeem_souvenir.xml')),
    (b'panorama\\scripts\\endofmatch-podium.js', patch_podium_js),
    (b'panorama\\layout\\popups\\popup_mainmenu_overwatch_verdict.xml', patch_verdict_xml),
]


def is_ours(target, data):
    """True when a file already carries this tool's change."""
    if target.endswith(b'popup_mainmenu_overwatch_verdict.xml'):
        return b'text="#SFUI_Overwatch_Res_Postpone_Label"' in data
    return MARKER.encode() in data or b'CSRank' in data


def patch_entries(entries):
    """Patches the archive's entries in place. Returns the number patched."""
    names = [e[0] for e in entries]
    targets = [t for t, _ in PATCHES]

    # Never touch a file another tool patches.
    for name in names:
        for prefix in OTHER_BACKUP_PREFIXES:
            if name.startswith(prefix) and name[len(prefix):] in targets:
                raise SystemExit('%s is also patched by another tool (it keeps a backup under %s); '
                                 'this tool would undo that. Stopping.' % (name[len(prefix):].decode(),
                                                                         prefix.decode()))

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
            if is_ours(target, original):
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

    # The shared script: added the first time, replaced after that. It is
    # ASCII only (the dot is written as \\u00B7) and CRLF like its neighbours.
    data = CS_RANK_JS.replace('\n', '\r\n').encode('ascii')
    names = [e[0] for e in entries]
    template = entries[names.index(b'panorama\\scripts\\common\\sessionutil.js')]
    if SHARED_SCRIPT in names:
        index = names.index(SHARED_SCRIPT)
        entries[index] = (SHARED_SCRIPT, data, entries[index][2], entries[index][3], entries[index][4])
        print('replaced %s (%d bytes)' % (SHARED_SCRIPT.decode(), len(data)))
    else:
        entries.append((SHARED_SCRIPT, data, template[2], template[3], template[4]))
        print('added %s (%d bytes)' % (SHARED_SCRIPT.decode(), len(data)))
    return len(PATCHES)


# Puts our ranks, levels and prestige in the menu.
def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('pbin', help='path to csgo/panorama/code.pbin')
    parser.add_argument('--out', help='write the patched archive here instead of in place')
    args = parser.parse_args()

    blob = open(args.pbin, 'rb').read()
    if blob[:4] != b'PAN\x02':
        raise SystemExit('%s does not start with PAN\\x02; not a code.pbin' % args.pbin)
    head = blob[:ENVELOPE_HEAD]
    trailer = blob[-1:]
    entries, comment = read_entries(blob[ENVELOPE_HEAD:-1])

    patch_entries(entries)

    out_blob = head + write_zip(entries, comment) + trailer
    if args.out:
        open(args.out, 'wb').write(out_blob)
        print('wrote %s (%d bytes)' % (args.out, len(out_blob)))
        return 0
    if out_blob == blob:
        print('code.pbin already has this patch; nothing written')
        return 0
    stamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    game = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(args.pbin))))
    dev_backups = os.path.join(game, '.dev', 'backups')
    if os.path.isdir(dev_backups):
        backup = os.path.join(dev_backups, 'code.pbin.bak_pre_ranks_xp_' + stamp)
    else:
        backup = args.pbin + '.bak_pre_ranks_xp_' + stamp
    open(backup, 'wb').write(blob)
    open(args.pbin, 'wb').write(out_blob)
    print('patched %s in place; original kept as %s' % (args.pbin, backup))
    return 0


if __name__ == '__main__':
    sys.exit(main())
