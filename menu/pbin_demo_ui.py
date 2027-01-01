#!/usr/bin/env python3
"""
Patches csgo/panorama/code.pbin so watching a replay (demo) has a proper
control bar along the bottom of the screen, also in Case Watch
(Overwatch) case replays.

    python3 pbin_demo_ui.py <path/to/code.pbin> [--out <file>]

WHAT CHANGES FOR THE PLAYER
  - While a replay plays, a dark bar with rounded corners comes up along the
    bottom of the screen with:
      a big play / pause button,
      speed buttons 0.25x 0.5x 1x 2x 4x 8x, the one in use lit blue,
      -10s and +10s,
      PREV ROUND and NEXT ROUND,
      a timeline with the time so far and the length; click anywhere on it to
      jump there (hovering shows the time under the pointer), with a white
      mark at each round start, and (11 Dec 2026) icons for kills and deaths:
      a white skull above the line for a kill, a blue headshot icon for a
      headshot kill, a red skull below the line for a death. They are the
      kills and deaths of the Suspect in a Case Watch case, otherwise
      the player's own when they are in the recording, otherwise those of
      whoever made the recording. A small key next to the score says whose.
      the round number and the score (CT : T),
      STAY OPEN, which keeps the bar and the pointer up, and an X to shut it.
    PREV ROUND goes to the start of the round being watched (pressed again
    right away, the one before), NEXT ROUND to the start of the next one.
    A round skip while paused plays on from the round start.
  - The game keeps the mouse while a replay plays, so the bar comes up when
    the scoreboard key (TAB) is pressed. It takes the mouse so the pointer
    shows, stays up while the pointer is on it, and goes away 3 seconds after
    TAB is let go and the pointer is off it (unless STAY OPEN is on). When a
    replay starts it shows on its own for 8 seconds with "Press TAB for the
    replay controls".
  - Nothing on it is a player name, so it is the same in a Case Watch
    case, where the game hides the names.

WHAT THE GAME GIVES, AND SO HOW IT WORKS. Checked in client.dll and
engine.dll of this build on 1 Nov 2026:

  The panel  huddemoplayback.xml is the layout of the game's own HUD panel
             CSGOHudDemoPlayback (hud.xml). That panel, in client.dll:
               - writes the replay clock every frame into the dialog
                 variables demo-time and demo-time-max, as m:ss.mmm (from
                 the replay tick, total ticks and the tick length), but only
                 while it has the class demoplayback--active. Nothing in the
                 game ever turned that class on, which is why the old bar was
                 never seen. The new script turns it on while
                 GameStateAPI.IsDemoOrHltv() says a replay is playing, and
                 reads the clock from two hidden labels showing those values.
               - handles the event DemoPlaybackControl( 'Round', n ): it
                 looks up the replay's own list of round starts and runs
                 demo_gototick to the start of the round n rounds away. PREV
                 and NEXT ROUND use it, so they land exactly on round starts.
                 ( 'Play', x ) only runs demo_timescale x, so it is not used.
  Commands   engine.dll: demo_pause, demo_resume, demo_timescale <x> (0 to
             100) and demo_gototick, which takes a tick number, "N%" (a whole
             percent of the replay) or "Nmin" (whole minutes), then letters:
             R for relative and P to pause on arrival. (Its help text still
             says "[relative] [pause]" as 0 and 1; the code reads the
             letters.) The script runs them with GameInterfaceAPI.
             ConsoleCommand, as the menus already do for other commands.
  Timeline   One click area per whole percent (100 of them), because Panorama
             cannot tell where in a panel the pointer is. A click is
             demo_gototick N%, which needs no tick rate.
  10 seconds The tick rate does not reach Panorama (no convar, no API). It is
             measured once per replay the first time -10s or +10s is pressed:
             a paused jump to a known tick, then rate = ticks / clock there,
             rounded to the usual rates (64, 128 and so on), then the real
             jump. So that first press makes two quick jumps and shows
             "Reading the replay's tick rate...". If it cannot be measured
             (or the replay is under 30 seconds) the two buttons are greyed
             out for that replay; everything else still works.
  The mouse  UiToolkitAPI.AddDenyInputFlagsToGame( panel, name,
             'CaptureMouse' ), as the scoreboard's player card does, and it is
             always let go again when the bar hides, the replay ends, the
             pause menu opens or a map loads. The bar never takes the mouse
             outside a replay.
  Rounds     Round number from GameStateAPI.GetTimeDataJSO().rounds_played,
             score from GetScoreDataJSO(). The replay's list of rounds does
             not reach Panorama, so the timeline marks are the round starts
             seen while watching (from the round clock, or where the round
             count went up).

  Kills     (11 Dec 2026) The GC reads the recording being played itself
             (GC/demo_timeline.cpp, the file found among the game's open
             files) and puts every round start, kill and death into the
             cvars cs_tl_0 ... cs_tl_12, which this script makes with setinfo
             when it starts: cs_tl_0 is "<run>|<slots>|<whose>" (whose: s the
             Suspect, o the player, r the recording's maker, n nobody), the
             others a letter (R round, K kill, H headshot kill, D death) and
             four digits each, the place in ten-thousandths of the replay. So
             with a GC from 11 Dec 2026 on, every round has its mark from the
             start; with an older GC the bar works as before.

WHAT COULD NOT BE DONE
  - Keyboard shortcuts. Panorama only gets keys while one of its panels has
    the keyboard, and in a replay the game has it. Players can bind keys in
    the console to demo_togglepause, demo_timescale 4 and so on.
  - Dragging the timeline knob, and clicking finer than 1% of the replay.
  - Marks for rounds not reached yet (with a GC older than 11 Dec 2026).

FILES IN code.pbin
  panorama\\layout\\hud\\huddemoplayback.xml    replaced (the bar)
  panorama\\styles\\hud\\huddemoplayback.css    replaced (its look)
  panorama\\scripts\\hud\\huddemoplayback.js    new (everything it does)

The originals of the two replaced files are kept INSIDE the archive under
panorama\\_cs_demo_ui_orig\\, so running the tool again starts from them (a
re-run on a patched file gives the same bytes). The script is a new file and
is written again on every run. None of these files is touched by
pbin_item_floats.py, pbin_watermark.py, pbin_killfeed.py, pbin_stats.py,
pbin_sticker_ui.py or the launcher's watermark step, so they can be run in
any order. code.pbin then has to go out through the manifest as usual.
"""

import argparse
import datetime
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pbin_item_floats import ENVELOPE_HEAD, read_entries, write_zip  # noqa: E402

BACKUP_PREFIX = b'panorama\\_cs_demo_ui_orig\\'
MARKER = 'CS:GO Project replay controls'

LAYOUT = b'panorama\\layout\\hud\\huddemoplayback.xml'
STYLE = b'panorama\\styles\\hud\\huddemoplayback.css'
SCRIPT = b'panorama\\scripts\\hud\\huddemoplayback.js'


# ---------------------------------------------------------------------------
# The bar. huddemoplayback.xml keeps the game's CSGOHudDemoPlayback as its
# root (the game creates that panel and loads this file into it), so the
# clock and the round skip of the game's panel keep working.
# ---------------------------------------------------------------------------
NEW_LAYOUT = r'''<root>
	<styles>
		<include src="file://{resources}/styles/csgostyles.css" />
		<include src="file://{resources}/styles/hud/huddemoplayback.css" />
	</styles>
	<scripts>
		<include src="file://{resources}/scripts/hud/huddemoplayback.js" />
	</scripts>

	<CSGOHudDemoPlayback class="csdb" hittest="false">

		<Label id="CsdbReadNow" class="csdb-reader" hittest="false" text="{s:demo-time}" />
		<Label id="CsdbReadMax" class="csdb-reader" hittest="false" text="{s:demo-time-max}" />

		<Panel id="CsdbBar" class="csdb-bar">

			<Panel class="csdb-head" hittest="false">
				<Label id="CsdbRound" class="csdb-round" hittest="false" text="" />
				<Label id="CsdbScoreCT" class="csdb-score csdb-score--ct" hittest="false" text="" />
				<Label class="csdb-score csdb-score--sep" hittest="false" text=":" />
				<Label id="CsdbScoreT" class="csdb-score csdb-score--t" hittest="false" text="" />
				<Panel id="CsdbKey" class="csdb-key" hittest="false" hittestchildren="false">
					<Label id="CsdbKeyWho" class="csdb-key-who" text="" />
					<Image class="csdb-key-ico csdb-ico--kill" src="file://{images}/icons/ui/elimination.svg" texturewidth="24" textureheight="24" />
					<Label class="csdb-key-text" text="KILL" />
					<Image class="csdb-key-ico csdb-ico--hs" src="file://{images}/hud/deathnotice/icon_headshot.svg" texturewidth="24" textureheight="24" />
					<Label class="csdb-key-text" text="HEADSHOT" />
					<Image class="csdb-key-ico csdb-ico--death" src="file://{images}/icons/ui/elimination.svg" texturewidth="24" textureheight="24" />
					<Label class="csdb-key-text" text="DEATH" />
				</Panel>
				<Label id="CsdbHint" class="csdb-hint" hittest="false" text="" />
				<Button id="CsdbPin" class="csdb-btn csdb-btn--small csdb-pin">
					<Label hittest="false" text="STAY OPEN" />
				</Button>
				<Button id="CsdbClose" class="csdb-btn csdb-btn--small csdb-close">
					<Image hittest="false" src="file://{images}/icons/ui/cancel.svg" texturewidth="14" textureheight="14" />
				</Button>
			</Panel>

			<Panel class="csdb-timeline" hittest="false">
				<Label id="CsdbNow" class="csdb-time csdb-clock" hittest="false" text="" />
				<Label class="csdb-time csdb-raw" hittest="false" text="{s:demo-time}" />
				<Panel id="CsdbTrack" class="csdb-track" hittest="false">
					<Panel class="csdb-line" hittest="false" hittestchildren="false" />
					<Panel id="CsdbFill" class="csdb-fill" hittest="false" hittestchildren="false" />
					<Panel id="CsdbMarkers" class="csdb-markers" hittest="false" hittestchildren="false" />
					<Panel id="CsdbIcons" class="csdb-icons" hittest="false" hittestchildren="false" />
					<Panel id="CsdbKnob" class="csdb-knob" hittest="false" hittestchildren="false" />
					<Panel id="CsdbCells" class="csdb-cells" />
					<Panel id="CsdbTipBox" class="csdb-tipbox" hittest="false" hittestchildren="false">
						<Label id="CsdbTip" class="csdb-tip" text="" />
					</Panel>
				</Panel>
				<Label id="CsdbMax" class="csdb-time csdb-time--max csdb-clock" hittest="false" text="" />
				<Label class="csdb-time csdb-time--max csdb-raw" hittest="false" text="{s:demo-time-max}" />
			</Panel>

			<Panel class="csdb-controls" hittest="false">
				<Panel class="csdb-transport" hittest="false">
					<Button id="CsdbPrevRound" class="csdb-btn">
						<Label hittest="false" text="PREV ROUND" />
					</Button>
					<Button id="CsdbBack" class="csdb-btn csdb-btn--skip">
						<Label hittest="false" text="-10s" />
					</Button>
					<Button id="CsdbPlay" class="csdb-play">
						<Image class="csdb-icon-pause" hittest="false" src="file://{images}/icons/ui/pause.svg" texturewidth="22" textureheight="22" />
						<Image class="csdb-icon-play" hittest="false" src="file://{images}/icons/ui/play.svg" texturewidth="22" textureheight="22" />
					</Button>
					<Button id="CsdbFwd" class="csdb-btn csdb-btn--skip">
						<Label hittest="false" text="+10s" />
					</Button>
					<Button id="CsdbNextRound" class="csdb-btn">
						<Label hittest="false" text="NEXT ROUND" />
					</Button>
				</Panel>
				<Panel id="CsdbSpeeds" class="csdb-speeds" />
			</Panel>

		</Panel>
	</CSGOHudDemoPlayback>
</root>
'''

NEW_STYLE = r'''/* CS:GO Project replay controls (menu/pbin_demo_ui.py).
   CS:GO Project colours: dark panels, blue #4e82ff (#6394ff on hover),
   white text, rounded corners. The font stays the game's own Stratum2. */

.csdb
{
	width: 100%;
	height: 100%;
}

.csdb Label
{
	font-family: Stratum2, 'Arial Unicode MS';
	color: #f2f5f9;
	font-size: 15px;
}

/* The two clock labels the script reads. They stay in the layout so the
   game keeps their text up to date, but are never seen. */
.csdb-reader
{
	width: 1px;
	height: 1px;
	opacity: 0;
}

/* --- the bar ------------------------------------------------------------ */

.csdb-bar
{
	width: 940px;
	horizontal-align: center;
	vertical-align: bottom;
	margin-bottom: 36px;
	padding: 12px 18px 14px 18px;
	flow-children: down;
	background-color: #0b0e13eb;
	border: 1px solid #1c232d;
	border-radius: 12px;
	box-shadow: #000000a0 0px 8px 28px 0px;
	opacity: 0;
	transform: translateY( 30px );
	transition-property: opacity, transform;
	transition-duration: 0.18s;
	transition-timing-function: ease-out;
}

.csdb--shown .csdb-bar
{
	opacity: 1;
	transform: translateY( 0px );
}

/* --- top line: round, score, hint, stay open, close ---------------------- */

.csdb-head
{
	width: 100%;
	height: 28px;
	flow-children: right;
}

.csdb-round
{
	vertical-align: center;
	font-weight: bold;
	letter-spacing: 1px;
	margin-right: 14px;
}

.csdb-score
{
	vertical-align: center;
	font-family: Stratum2 Bold Monodigit, 'Arial Unicode MS';
	font-weight: bold;
}

.csdb-score--ct
{
	color: #8fb0ff;
}

.csdb-score--sep
{
	color: #a3aebf;
	margin: 0px 6px;
}

.csdb-score--t
{
	color: #e4b34f;
}

.csdb--noscore .csdb-score
{
	visibility: collapse;
}

.csdb-hint
{
	width: fill-parent-flow( 1.0 );
	vertical-align: center;
	text-align: center;
	color: #a3aebf;
	font-size: 14px;
	margin: 0px 12px;
}

/* --- the timeline ------------------------------------------------------- */

.csdb-timeline
{
	width: 100%;
	height: 42px;
	margin-top: 8px;
	flow-children: right;
}

.csdb-time
{
	width: 64px;
	vertical-align: center;
	font-family: Stratum2 Monodigit, 'Arial Unicode MS';
	color: #c5cedc;
}

.csdb-time--max
{
	text-align: right;
}

.csdb-raw
{
	visibility: collapse;
	font-size: 12px;
}

.csdb--noclock .csdb-raw
{
	visibility: visible;
}

.csdb--noclock .csdb-clock,
.csdb--noclock .csdb-fill,
.csdb--noclock .csdb-knob
{
	visibility: collapse;
}

.csdb-track
{
	width: fill-parent-flow( 1.0 );
	height: 42px;
	margin: 0px 12px;
	overflow: noclip;
}

.csdb-line
{
	width: 100%;
	height: 6px;
	vertical-align: center;
	background-color: #1c232d;
	border-radius: 3px;
}

.csdb-fill
{
	width: 0%;
	height: 6px;
	vertical-align: center;
	background-color: #4e82ff;
	border-radius: 3px;
}

.csdb-markers
{
	width: 100%;
	height: 100%;
}

/* Kills above the line, deaths below it (11 Dec 2026). The script places
   each one along the line; white skull a kill, blue a headshot, red skull a
   death. */
.csdb-icons
{
	width: 100%;
	height: 100%;
}

.csdb-ico
{
	width: 12px;
	height: 12px;
	transform: translateX( -6px );
}

.csdb-ico--kill
{
	wash-color: #f2f5f9;
}

.csdb-ico--hs
{
	wash-color: #6394ff;
}

.csdb-ico--death
{
	wash-color: #ff5f5f;
}

.csdb-key
{
	vertical-align: center;
	margin-left: 18px;
	flow-children: right;
	visibility: collapse;
}

.csdb--haskey .csdb-key
{
	visibility: visible;
}

.csdb-key Label
{
	vertical-align: center;
	font-size: 12px;
	color: #a3aebf;
}

.csdb-key-who
{
	margin-right: 8px;
	letter-spacing: 1px;
}

.csdb-key-ico
{
	width: 12px;
	height: 12px;
	vertical-align: center;
	margin-right: 4px;
}

.csdb-key-text
{
	margin-right: 10px;
}

.csdb-marker
{
	width: 2px;
	height: 12px;
	background-color: #f2f5f9aa;
	border-radius: 1px;
	transform: translateX( -1px );
}

.csdb-knob
{
	width: 14px;
	height: 14px;
	border-radius: 7px;
	background-color: #f2f5f9;
	box-shadow: #00000099 0px 1px 4px 0px;
	transform: translateX( -7px );
}

.csdb--tip .csdb-knob
{
	background-color: #6394ff;
}

.csdb-cells
{
	width: 100%;
	height: 100%;
	flow-children: right;
}

.csdb-cell
{
	width: fill-parent-flow( 1.0 );
	height: 100%;
}

.csdb-cell:hover
{
	background-color: #4e82ff33;
}

.csdb-tipbox
{
	width: 72px;
	height: 24px;
	background-color: #141a23;
	border: 1px solid #2f4c8c;
	border-radius: 6px;
	transform: translateX( -36px );
	visibility: collapse;
}

.csdb--tip .csdb-tipbox
{
	visibility: visible;
}

.csdb-tip
{
	horizontal-align: center;
	vertical-align: center;
	font-family: Stratum2 Monodigit, 'Arial Unicode MS';
	font-size: 14px;
}

/* --- buttons ------------------------------------------------------------ */

.csdb-controls
{
	width: 100%;
	height: 52px;
	margin-top: 8px;
}

.csdb-transport
{
	horizontal-align: left;
	vertical-align: center;
	flow-children: right;
}

.csdb-btn
{
	height: 36px;
	padding: 0px 14px;
	margin-right: 6px;
	vertical-align: center;
	background-color: #141a23;
	border: 1px solid #1c232d;
	border-radius: 8px;
	transition-property: background-color, border, opacity;
	transition-duration: 0.1s;
}

.csdb-btn:hover
{
	background-color: #1f2733;
	border: 1px solid #2f4c8c;
}

.csdb-btn:active
{
	background-color: #2f4c8c;
}

.csdb-btn Label
{
	vertical-align: center;
	horizontal-align: center;
	font-size: 14px;
	font-weight: bold;
	letter-spacing: 0.5px;
}

.csdb-btn--skip
{
	padding: 0px 12px;
}

.csdb-btn--off,
.csdb-btn--off:hover
{
	opacity: 0.35;
	background-color: #141a23;
	border: 1px solid #1c232d;
}

.csdb-btn--small
{
	height: 26px;
	padding: 0px 10px;
	margin-right: 0px;
	margin-left: 6px;
	border-radius: 6px;
}

.csdb-btn--small Label
{
	font-size: 12px;
}

.csdb-close
{
	padding: 0px 7px;
}

.csdb-close Image
{
	width: 12px;
	height: 12px;
	vertical-align: center;
	horizontal-align: center;
}

.csdb--pinned .csdb-pin,
.csdb--pinned .csdb-pin:hover
{
	background-color: #4e82ff;
	border: 1px solid #4e82ff;
}

.csdb-play
{
	width: 52px;
	height: 52px;
	margin: 0px 12px 0px 6px;
	vertical-align: center;
	background-color: #4e82ff;
	border-radius: 26px;
	box-shadow: #4e82ff55 0px 0px 12px 0px;
	transition-property: background-color;
	transition-duration: 0.1s;
}

.csdb-play:hover
{
	background-color: #6394ff;
}

.csdb-play Image
{
	width: 22px;
	height: 22px;
	horizontal-align: center;
	vertical-align: center;
}

.csdb-icon-play
{
	visibility: collapse;
}

.csdb--paused .csdb-icon-play
{
	visibility: visible;
}

.csdb--paused .csdb-icon-pause
{
	visibility: collapse;
}

/* --- speeds --------------------------------------------------------------- */

.csdb-speeds
{
	horizontal-align: right;
	vertical-align: center;
	flow-children: right;
	padding: 3px;
	background-color: #11161e;
	border: 1px solid #1c232d;
	border-radius: 9px;
}

.csdb-speed
{
	height: 32px;
	padding: 0px 11px;
	margin: 0px 1px;
	border-radius: 6px;
	background-color: #00000000;
	transition-property: background-color;
	transition-duration: 0.1s;
}

.csdb-speed:hover
{
	background-color: #1f2733;
}

.csdb-speed Label
{
	vertical-align: center;
	horizontal-align: center;
	font-size: 14px;
	font-weight: bold;
	color: #c5cedc;
}

.csdb-speed.csdb-speed--on,
.csdb-speed.csdb-speed--on:hover
{
	background-color: #4e82ff;
}

.csdb-speed.csdb-speed--on Label
{
	color: #ffffff;
}
'''

NEW_SCRIPT = r''''use strict';

// CS:GO Project replay controls: the bar along the bottom of the screen
// while a replay (demo) plays, also in Case Watch (Overwatch) cases.
//
// This file is written into code.pbin by menu/pbin_demo_ui.py. Change it
// there and run the tool again; the docstring at the top of the tool says
// what the game gives this script and why the bar works the way it does.
//
// In short:
//   - The game's own panel (CSGOHudDemoPlayback) writes the replay clock into
//     the dialog variables demo-time and demo-time-max ("m:ss.mmm") while it
//     has the class demoplayback--active. Two hidden labels show them and
//     this script reads the labels.
//   - The same panel handles DemoPlaybackControl( 'Round', n ), which jumps to
//     the start of a round using the replay's own list of round starts.
//   - Pause, play and speed are the console commands demo_pause, demo_resume
//     and demo_timescale. Jumps are demo_gototick: "N%" for the timeline,
//     a tick number for 10 seconds back and forward, and the letter P keeps
//     the replay paused when it gets there.
//   - Nothing gives Panorama the replay's tick rate, so it is measured once
//     per replay, the first time 10 seconds back or forward is pressed.
//   - The game has the mouse while a replay plays. The bar takes it (so the
//     pointer shows) only while the scoreboard key is held, for a few seconds
//     after, while the pointer is on the bar, or while STAY OPEN is on.
//   - The bar never shows a player name.

var CsDemoBar = ( function ()
{
	var SPEEDS = [ 0.25, 0.5, 1, 2, 4, 8 ];
	var CELLS = 100;                 // click areas on the timeline, one per whole percent
	var SKIP_SECONDS = 10;
	var HIDE_AFTER_MS = 3000;        // the bar stays this long after the scoreboard key is let go
	var INTRO_MS = 8000;             // and shows on its own this long when a replay starts
	var MIN_LENGTH_FOR_SKIP = 30;    // seconds; shorter replays only get the timeline
	// The tick rate test jumps to tick CHECK_TICKS_PER_SECOND x (target seconds),
	// at least CHECK_MIN_TICKS. 16 is below any real tick rate, so the test
	// jump always lands before the target and never runs off the end.
	var CHECK_TICKS_PER_SECOND = 16;
	var CHECK_MIN_TICKS = 320;
	var COMMON_RATES = [ 16, 20, 32, 100 / 3, 64, 200 / 3, 100, 102.4, 128 ];

	var _cp = $.GetContextPanel();
	var _el = {};
	var _speedButtons = [];
	var _texts = {};
	var _styles = {};

	var _hDeny = null;               // from UiToolkitAPI.AddDenyInputFlagsToGame while the bar has the mouse
	var _inDemo = false;
	var _clocksOk = false;           // the clock labels could be read
	var _now = 0;                    // seconds into the replay
	var _max = 0;                    // length of the replay in seconds
	var _demoKey = '';

	var _scoreboardOpen = false;
	var _closed = false;             // the X was pressed; stays shut until the scoreboard opens again
	var _pinned = false;
	var _hover = false;
	var _lastActive = 0;
	var _introUntil = 0;
	var _shown = false;
	var _control = false;

	var _speed = 1;
	var _speedSetAt = 0;
	var _speedVotes = 0;
	var _paused = false;
	var _pausedHoldUntil = 0;
	var _samples = [];

	var _rate = 0;                   // ticks per second, 0 until measured
	var _rateFailed = false;
	var _check = null;               // the tick rate test while it runs
	var _resumeAt = null;            // play again once a paused jump has landed
	var _seekAt = 0;

	var _markers = [];               // seconds where a round began
	var _markersDrawn = '';
	// From the GC (11 Dec 2026): every round start, kill and death of the replay.
	var TIMELINE_SLOTS = 13;         // cs_tl_0 ... cs_tl_12
	var _tl = { key: '', who: 'n', marks: [] };  // marks: { k: 'R' 'K' 'H' or 'D', p: 0 to 1 }
	var _iconsDrawn = '';
	var _lastRoundsPlayed = -1;
	var _lastRoundAt = -1;
	var _lastSlow = 0;

	// --- small helpers -----------------------------------------------------

	function _Ms () { return Date.now(); }

	function _Cmd ( command )
	{
		try { GameInterfaceAPI.ConsoleCommand( command ); } catch ( e ) {}
	}

	function _Clamp ( v, lo, hi ) { return v < lo ? lo : ( v > hi ? hi : v ); }

	// "12:34.567" (the game pads the minutes) -> seconds, or null.
	function _ParseClock ( text )
	{
		var m = /(\d+):(\d{1,2})\.(\d{1,3})/.exec( String( text || '' ) );
		if ( !m )
			return null;
		return Number( m[ 1 ] ) * 60 + Number( m[ 2 ] ) + Number( m[ 3 ] ) / 1000;
	}

	function _FormatClock ( seconds )
	{
		seconds = Math.max( 0, Math.floor( seconds ) );
		var h = Math.floor( seconds / 3600 );
		var m = Math.floor( ( seconds % 3600 ) / 60 );
		var s = seconds % 60;
		var ss = ( s < 10 ? '0' : '' ) + s;
		if ( h > 0 )
			return h + ':' + ( m < 10 ? '0' : '' ) + m + ':' + ss;
		return m + ':' + ss;
	}

	function _SetText ( key, text )
	{
		if ( _texts[ key ] !== text )
		{
			_texts[ key ] = text;
			_el[ key ].text = text;
		}
	}

	function _SetStyle ( key, prop, value )
	{
		var id = key + '.' + prop;
		if ( _styles[ id ] !== value )
		{
			_styles[ id ] = value;
			_el[ key ].style[ prop ] = value;
		}
	}

	function _GameSaysDemo ()
	{
		try { return !!GameStateAPI.IsDemoOrHltv(); } catch ( e ) { return false; }
	}

	function _InGameUi ()
	{
		try { return GameStateAPI.GetCSGOGameUIStateName() === 'CSGO_GAME_UI_STATE_INGAME'; } catch ( e ) { return true; }
	}

	function _MapName ()
	{
		try { return String( GameStateAPI.GetMapBSPName() || '' ); } catch ( e ) { return ''; }
	}

	function _Activity () { _lastActive = _Ms(); }

	// --- the mouse ---------------------------------------------------------

	function _Capture ()
	{
		if ( _hDeny )
			return;
		try { _hDeny = UiToolkitAPI.AddDenyInputFlagsToGame( _cp, 'CSReplayControls', 'CaptureMouse' ); }
		catch ( e ) { _hDeny = null; }
	}

	function _Release ()
	{
		if ( !_hDeny )
			return;
		try { UiToolkitAPI.ReleaseDenyInputFlagsToGame( _hDeny ); } catch ( e ) {}
		_hDeny = null;
	}

	// --- one replay --------------------------------------------------------

	// --- kills, deaths and rounds from the GC (11 Dec 2026) --------------------

	function _Setting ( name )
	{
		try { return String( GameInterfaceAPI.GetSettingString( name ) || '' ); } catch ( e ) { return ''; }
	}

	// The GC fills the cvars; they have to exist first. setinfo empties them,
	// and the GC puts the text back within a quarter of a second.
	function _MakeTimelineCvars ()
	{
		var command = '';
		for ( var i = 0; i < TIMELINE_SLOTS; i++ )
			command += 'setinfo cs_tl_' + i + ' ""; ';
		_Cmd( command );
	}

	function _ReadTimeline ()
	{
		var head = _Setting( 'cs_tl_0' );
		var m = /^(\d+)\|(\d+)\|([nsor])$/.exec( head );
		if ( !m )
		{
			if ( _tl.key !== '' )
				_tl = { key: '', who: 'n', marks: [] };
			return;
		}
		var text = '';
		var slots = Math.min( Number( m[ 2 ] ), TIMELINE_SLOTS - 1 );
		for ( var i = 1; i <= slots; i++ )
			text += _Setting( 'cs_tl_' + i );
		var key = head + '#' + text.length;
		if ( key === _tl.key )
			return;
		var marks = [];
		var re = /([RKHD])(\d{4})/g;
		var r;
		while ( ( r = re.exec( text ) ) !== null )
			marks.push( { k: r[ 1 ], p: Number( r[ 2 ] ) / 10000 } );
		_tl = { key: key, who: m[ 3 ], marks: marks };
	}

	function _TimelineRounds ()
	{
		var rounds = [];
		for ( var i = 0; i < _tl.marks.length; i++ )
		{
			if ( _tl.marks[ i ].k === 'R' )
				rounds.push( _tl.marks[ i ].p );
		}
		return rounds;
	}

	function _DrawIcons ()
	{
		var who = { s: 'THE SUSPECT', o: 'YOU', r: 'RECORDER' }[ _tl.who ] || '';
		var any = false;
		for ( var i = 0; i < _tl.marks.length && !any; i++ )
			any = _tl.marks[ i ].k !== 'R';
		_cp.SetHasClass( 'csdb--haskey', who !== '' && any );
		_SetText( 'keyWho', who );
		if ( _tl.key === _iconsDrawn )
			return;
		_iconsDrawn = _tl.key;
		_el.icons.RemoveAndDeleteChildren();
		var ICONS = {
			K: [ 'file://{images}/icons/ui/elimination.svg', 'csdb-ico--kill', '1px' ],
			H: [ 'file://{images}/hud/deathnotice/icon_headshot.svg', 'csdb-ico--hs', '1px' ],
			D: [ 'file://{images}/icons/ui/elimination.svg', 'csdb-ico--death', '29px' ]
		};
		for ( var j = 0; j < _tl.marks.length; j++ )
		{
			var mark = _tl.marks[ j ];
			var look = ICONS[ mark.k ];
			if ( !look )
				continue;
			var el = $.CreatePanel( 'Image', _el.icons, '', {
				src: look[ 0 ],
				texturewidth: '24',
				textureheight: '24',
				scaling: 'stretch-to-fit-preserve-aspect'
			} );
			el.AddClass( 'csdb-ico' );
			el.AddClass( look[ 1 ] );
			el.style.position = ( mark.p * 100 ).toFixed( 2 ) + '% ' + look[ 2 ] + ' 0px';
		}
	}

	function _ResetReplay ()
	{
		_rate = 0;
		_rateFailed = false;
		_check = null;
		_resumeAt = null;
		_markers = [];
		_speed = 1;
		_speedVotes = 0;
		_paused = false;
		_samples = [];
		_lastRoundsPlayed = -1;
		_lastRoundAt = -1;
	}

	function _OnReplayStart ()
	{
		_ResetReplay();
		_closed = false;
		_pinned = false;
		_hover = false;
		_lastActive = 0;
		_introUntil = _Ms() + INTRO_MS;
	}

	function _OnReplayEnd ()
	{
		_ResetReplay();
		_pinned = false;
		_hover = false;
		_scoreboardOpen = false;
		_introUntil = 0;
		_Release();
	}

	function _ReadClocks ()
	{
		var n = _ParseClock( _el.readNow.text );
		var m = _ParseClock( _el.readMax.text );
		_clocksOk = ( n !== null && m !== null );
		if ( _clocksOk )
		{
			_now = n;
			_max = m;
		}
	}

	// --- play, pause and speed ---------------------------------------------

	function _TrackPlayback ( now )
	{
		_samples.push( { r: now, t: _now } );
		while ( _samples.length > 2 && now - _samples[ 0 ].r > 700 )
			_samples.shift();
		if ( now < _pausedHoldUntil || _check || _resumeAt )
			return;
		var first = _samples[ 0 ];
		if ( now - first.r < 450 )
			return;
		var lo = _now;
		var hi = _now;
		for ( var i = 0; i < _samples.length; i++ )
		{
			lo = Math.min( lo, _samples[ i ].t );
			hi = Math.max( hi, _samples[ i ].t );
		}
		_paused = ( hi - lo ) < 0.03;
		if ( _paused || now - _speedSetAt < 2000 )
		{
			_speedVotes = 0;
			return;
		}

		// Someone changed the speed outside the bar (console, or a speed left
		// over from the last replay): follow it. Only upwards above 1x, as a
		// slow PC can play 4x or 8x slower than asked.
		var seen = ( _now - first.t ) / ( ( now - first.r ) / 1000 );
		var match = 0;
		for ( var s = 0; s < SPEEDS.length; s++ )
		{
			if ( Math.abs( seen - SPEEDS[ s ] ) / SPEEDS[ s ] < 0.2 )
				match = SPEEDS[ s ];
		}
		var differs = match && match !== _speed && ( match > _speed || _speed <= 1 );
		_speedVotes = differs ? _speedVotes + 1 : 0;
		if ( _speedVotes >= 6 )
		{
			_speed = match;
			_speedVotes = 0;
		}
	}

	function _PlayPause ()
	{
		_Activity();
		if ( !_inDemo )
			return;
		_CancelPending();
		if ( _paused )
			_Cmd( 'demo_resume' );
		else
			_Cmd( 'demo_pause' );
		_paused = !_paused;
		_pausedHoldUntil = _Ms() + 1000;
		_samples = [];
	}

	function _SetSpeed ( speed )
	{
		_Activity();
		if ( !_inDemo )
			return;
		_Cmd( 'demo_timescale ' + speed );
		_speed = speed;
		_speedSetAt = _Ms();
		_speedVotes = 0;
	}

	// --- jumps -------------------------------------------------------------

	function _AfterJump ()
	{
		var now = _Ms();
		_seekAt = now;
		_pausedHoldUntil = now + 1500;
		_samples = [];
		_lastRoundAt = -1;
	}

	// A jump or round skip pressed while the tick rate test runs replaces it.
	function _CancelPending ()
	{
		if ( _check )
		{
			_paused = _check.wasPaused;
			_check = null;
		}
		if ( _resumeAt )
		{
			_paused = false;
			_resumeAt = null;
		}
	}

	// demo_gototick with "N%" or a tick number. demo_resume first, in case a
	// jump does not run while the replay is paused; P pauses it again on
	// arrival when it was paused.
	function _Go ( where )
	{
		_Cmd( 'demo_resume; demo_gototick ' + where + ( _paused ? ' P' : '' ) );
		_AfterJump();
	}

	function _OnCell ( index )
	{
		_Activity();
		if ( !_inDemo )
			return;
		_CancelPending();
		_Go( index + '%' );
	}

	function _Round ( n )
	{
		_Activity();
		if ( !_inDemo )
			return;
		_CancelPending();
		// The game's panel finds the round start and runs demo_gototick.
		_Cmd( 'demo_resume' );
		_paused = false;
		try { $.DispatchEvent( 'DemoPlaybackControl', _cp, 'Round', n ); } catch ( e ) {}
		_AfterJump();
	}

	function _CanSkip ()
	{
		return _inDemo && _clocksOk && !_rateFailed && _max >= MIN_LENGTH_FOR_SKIP;
	}

	function _Skip ( delta )
	{
		_Activity();
		if ( !_CanSkip() || _check )
			return;
		_CancelPending();
		var target = _Clamp( _now + delta, 0, Math.max( 0, _max - 1 ) );
		if ( target < 0.5 )
		{
			_Go( '0' );
			return;
		}
		if ( _rate > 0 )
		{
			_Go( String( Math.round( target * _rate ) ) );
			return;
		}
		_StartRateCheck( target );
	}

	// --- the tick rate -----------------------------------------------------
	// Jump paused to a known tick (CHECK_TICKS_PER_SECOND x target), read the
	// clock there: rate = ticks / seconds. Then jump to the real target and
	// play on if the replay was playing.

	function _SnapRate ( raw )
	{
		if ( !( raw > 4 && raw < 400 ) )
			return 0;
		// The test jump is at least CHECK_MIN_TICKS long, so the reading is
		// off by well under 1%: take the nearest usual rate within 1%.
		var best = 0;
		for ( var i = 0; i < COMMON_RATES.length; i++ )
		{
			var off = Math.abs( raw - COMMON_RATES[ i ] ) / COMMON_RATES[ i ];
			if ( off < 0.01 && ( !best || off < Math.abs( raw - best ) / best ) )
				best = COMMON_RATES[ i ];
		}
		return best || Math.round( raw * 10 ) / 10;
	}

	function _StartRateCheck ( target )
	{
		var ticks = Math.max( CHECK_MIN_TICKS, Math.round( target * CHECK_TICKS_PER_SECOND ) );
		_check = { target: target, wasPaused: _paused, ticks: ticks, from: _now, sentAt: _Ms(), seen: [] };
		_Cmd( 'demo_resume; demo_gototick ' + ticks + ' P' );
		_AfterJump();
	}

	function _RateCheckStep ( now )
	{
		var c = _check;
		c.seen.push( _now );
		if ( c.seen.length > 5 )
			c.seen.shift();
		var waited = now - c.sentAt;
		if ( waited > 10000 )
		{
			_RateCheckDone( 0 );
			return;
		}
		if ( waited < 400 || c.seen.length < 5 )
			return;
		var lo = Math.min.apply( null, c.seen );
		var hi = Math.max.apply( null, c.seen );
		if ( hi - lo > 0.03 )
			return;                                  // still jumping, or not paused
		if ( Math.abs( _now - c.from ) < 0.05 || _now < 0.05 )
			return;                                  // has not moved yet
		if ( _now >= _max - 1 )
		{
			_RateCheckDone( 0 );
			return;
		}
		_RateCheckDone( _SnapRate( c.ticks / _now ) );
	}

	function _RateCheckDone ( rate )
	{
		var c = _check;
		_check = null;
		if ( !rate )
		{
			// Could not measure it: no 10 second jumps in this replay. Go back
			// near where the player was.
			_rateFailed = true;
			_paused = c.wasPaused;
			_Go( Math.round( _Clamp( c.from / Math.max( _max, 1 ), 0, 0.99 ) * 100 ) + '%' );
			return;
		}
		_rate = rate;
		var tick = Math.round( c.target * rate );
		if ( Math.abs( tick - c.ticks ) > 1 )
			_Cmd( 'demo_resume; demo_gototick ' + tick + ' P' );
		_AfterJump();
		_paused = true;
		if ( !c.wasPaused )
			_resumeAt = { target: c.target, since: _Ms() };
	}

	function _ResumeStep ( now )
	{
		var waited = now - _resumeAt.since;
		var there = _clocksOk && Math.abs( _now - _resumeAt.target ) < 1.0;
		if ( ( there && waited > 300 ) || waited > 6000 )
		{
			_Cmd( 'demo_resume' );
			_resumeAt = null;
			_paused = false;
			_pausedHoldUntil = now + 1000;
			_samples = [];
		}
	}

	// --- round markers -----------------------------------------------------
	// The replay's list of rounds does not reach Panorama, so the markers are
	// the round starts seen so far: from the round clock when the game gives
	// it (start = now - seconds into the round), otherwise where the round
	// count went up while the replay played on.

	function _AddMarker ( t )
	{
		if ( !( t >= 0 && t <= _max ) )
			return;
		for ( var i = 0; i < _markers.length; i++ )
		{
			if ( Math.abs( _markers[ i ] - t ) < 3 )
				return;
		}
		_markers.push( t );
		_markers.sort( function ( a, b ) { return a - b; } );
	}

	function _LearnRounds ( now )
	{
		if ( now - _seekAt < 1500 || _check || _resumeAt )
			return;
		var td = null;
		try { td = GameStateAPI.GetTimeDataJSO(); } catch ( e ) {}
		if ( !td )
			return;
		var warmup = false;
		try { warmup = !!GameStateAPI.IsGameInWarmup(); } catch ( e ) {}
		var played = Number( td.rounds_played );
		var elapsed = Number( td.roundtime_elapsed );
		if ( !warmup && isFinite( elapsed ) && elapsed > 0.5 && elapsed < 900 )
			_AddMarker( _now - elapsed );
		else if ( !warmup && isFinite( played ) && played === _lastRoundsPlayed + 1 &&
			_lastRoundAt >= 0 && _now >= _lastRoundAt && _now - _lastRoundAt < 2.5 )
			_AddMarker( _now );
		if ( isFinite( played ) )
		{
			_lastRoundsPlayed = played;
			_lastRoundAt = _now;
		}
	}

	// --- drawing -----------------------------------------------------------

	function _ScoreboardKey ()
	{
		var key = '';
		try { key = $.Localize( '{v:csgo_bind:bind_showscores}', _cp ); } catch ( e ) {}
		if ( !key || key.indexOf( '{' ) >= 0 || key.indexOf( 'bind' ) >= 0 )
			key = 'TAB';
		return String( key ).toUpperCase();
	}

	// Every round from the GC when it has read the replay; otherwise the
	// rounds seen so far.
	function _DrawMarkers ()
	{
		var fromGc = _TimelineRounds();
		var places = [];
		if ( fromGc.length > 0 )
			places = fromGc;
		else if ( _clocksOk && _max > 0 )
		{
			for ( var i = 0; i < _markers.length; i++ )
				places.push( _markers[ i ] / _max );
		}
		var drawn = places.join( ',' );
		if ( drawn === _markersDrawn )
			return;
		_markersDrawn = drawn;
		_el.markers.RemoveAndDeleteChildren();
		for ( var j = 0; j < places.length; j++ )
		{
			var el = $.CreatePanel( 'Panel', _el.markers, '' );
			el.AddClass( 'csdb-marker' );
			el.style.position = ( places[ j ] * 100 ).toFixed( 2 ) + '% 15px 0px';
		}
	}

	function _DrawRoundAndScore ()
	{
		var td = null;
		var sd = null;
		var warmup = false;
		try { td = GameStateAPI.GetTimeDataJSO(); } catch ( e ) {}
		try { sd = GameStateAPI.GetScoreDataJSO(); } catch ( e ) {}
		try { warmup = !!GameStateAPI.IsGameInWarmup(); } catch ( e ) {}

		var round = '';
		if ( warmup )
			round = 'WARMUP';
		else if ( td && Number( td.gamephase ) === 5 )
			round = 'MATCH OVER';
		else if ( td && isFinite( Number( td.rounds_played ) ) )
			round = 'ROUND ' + ( Number( td.rounds_played ) + 1 );
		_SetText( 'round', round );

		var ct = '';
		var t = '';
		if ( sd && sd.teamdata && sd.teamdata.CT && sd.teamdata.TERRORIST )
		{
			ct = 'CT ' + Number( sd.teamdata.CT.score || 0 );
			t = Number( sd.teamdata.TERRORIST.score || 0 ) + ' T';
		}
		_SetText( 'scoreCT', ct );
		_SetText( 'scoreT', t );
		_cp.SetHasClass( 'csdb--noscore', ct === '' );
	}

	function _Draw ( now )
	{
		var frac = ( _clocksOk && _max > 0 ) ? _Clamp( _now / _max, 0, 1 ) : 0;
		var pct = ( frac * 100 ).toFixed( 2 ) + '%';
		_SetStyle( 'fill', 'width', pct );
		_SetStyle( 'knob', 'position', pct + ' 14px 0px' );
		_SetText( 'now', _clocksOk ? _FormatClock( _now ) : '' );
		_SetText( 'max', _clocksOk ? _FormatClock( _max ) : '' );

		_cp.SetHasClass( 'csdb--noclock', !_clocksOk );
		_cp.SetHasClass( 'csdb--paused', _paused );
		_cp.SetHasClass( 'csdb--pinned', _pinned );
		_el.back.SetHasClass( 'csdb-btn--off', !_CanSkip() );
		_el.fwd.SetHasClass( 'csdb-btn--off', !_CanSkip() );
		for ( var i = 0; i < _speedButtons.length; i++ )
			_speedButtons[ i ].SetHasClass( 'csdb-speed--on', SPEEDS[ i ] === _speed );

		var hint = '';
		if ( _check || _resumeAt )
			hint = 'Reading the replay\'s tick rate...';
		else if ( !_control )
			hint = 'Press ' + _ScoreboardKey() + ' for the replay controls';
		_SetText( 'hint', hint );

		if ( now - _lastSlow > 500 )
		{
			_lastSlow = now;
			_ReadTimeline();
			_DrawRoundAndScore();
			_DrawMarkers();
			_DrawIcons();
		}
	}

	function _Show ( shown, control )
	{
		if ( control )
			_Capture();
		else
		{
			_Release();
			_hover = false;
		}
		_control = control;
		_cp.SetHasClass( 'csdb--control', control );
		if ( shown !== _shown )
		{
			_shown = shown;
			if ( shown )
			{
				_el.bar.visible = true;
				$.Schedule( 0.0, function () { if ( _shown ) _cp.AddClass( 'csdb--shown' ); } );
			}
			else
			{
				_cp.RemoveClass( 'csdb--shown' );
				$.Schedule( 0.25, function () { if ( !_shown ) _el.bar.visible = false; } );
			}
		}
	}

	// --- the loop ----------------------------------------------------------

	function _Update ()
	{
		var gameDemo = _GameSaysDemo();
		// The game writes the clock only while this class is on.
		_cp.SetHasClass( 'demoplayback--active', gameDemo );
		if ( gameDemo )
			_ReadClocks();
		else
			_clocksOk = false;

		// Watching a live match on GOTV has no length: not a replay.
		var inDemo = gameDemo && ( !_clocksOk || _max > 0.5 );
		if ( inDemo )
		{
			var key = _MapName() + '|' + ( _clocksOk ? Math.round( _max / 2 ) : '' );
			if ( !_inDemo || key !== _demoKey )
				_OnReplayStart();
			_demoKey = key;
		}
		else if ( _inDemo )
			_OnReplayEnd();
		_inDemo = inDemo;

		if ( !inDemo )
		{
			_demoKey = '';
			_Show( false, false );
			return;
		}

		var now = _Ms();
		if ( _clocksOk )
		{
			_TrackPlayback( now );
			_LearnRounds( now );
			if ( _check )
				_RateCheckStep( now );
			else if ( _resumeAt )
				_ResumeStep( now );
		}

		var ingame = _InGameUi();
		var control = ingame && !_closed &&
			( _scoreboardOpen || _pinned || _hover || now - _lastActive < HIDE_AFTER_MS );
		var shown = ingame && !_closed && ( control || now < _introUntil );
		_Show( shown, control );
		if ( shown )
			_Draw( now );
	}

	function _Tick ()
	{
		$.Schedule( _inDemo ? 0.1 : 0.25, _Tick );
		try
		{
			_Update();
		}
		catch ( e )
		{
			_Release();
		}
	}

	// --- set up ------------------------------------------------------------

	function _OnOver () { _hover = true; _Activity(); }
	function _OnOut () { _hover = false; _Activity(); }

	function _Hoverable ( el )
	{
		el.SetPanelEvent( 'onmouseover', _OnOver );
		el.SetPanelEvent( 'onmouseout', _OnOut );
	}

	function _Button ( id, fn )
	{
		var el = _cp.FindChildInLayoutFile( id );
		el.SetPanelEvent( 'onactivate', fn );
		_Hoverable( el );
		return el;
	}

	function _CellOver ( index )
	{
		_OnOver();
		var text = ( _clocksOk && _max > 0 ) ? _FormatClock( ( index + 0.5 ) / CELLS * _max ) : index + '%';
		_el.tip.text = text;
		_el.tipBox.style.position = ( ( index + 0.5 ) / CELLS * 100 ).toFixed( 2 ) + '% -30px 0px';
		_cp.AddClass( 'csdb--tip' );
	}

	function _CellOut ()
	{
		_OnOut();
		_cp.RemoveClass( 'csdb--tip' );
	}

	function _Init ()
	{
		var find = function ( id ) { return _cp.FindChildInLayoutFile( id ); };
		_el.readNow = find( 'CsdbReadNow' );
		_el.readMax = find( 'CsdbReadMax' );
		_el.bar = find( 'CsdbBar' );
		_el.fill = find( 'CsdbFill' );
		_el.knob = find( 'CsdbKnob' );
		_el.markers = find( 'CsdbMarkers' );
		_el.icons = find( 'CsdbIcons' );
		_el.keyWho = find( 'CsdbKeyWho' );
		_el.cells = find( 'CsdbCells' );
		_el.tipBox = find( 'CsdbTipBox' );
		_el.tip = find( 'CsdbTip' );
		_el.now = find( 'CsdbNow' );
		_el.max = find( 'CsdbMax' );
		_el.round = find( 'CsdbRound' );
		_el.scoreCT = find( 'CsdbScoreCT' );
		_el.scoreT = find( 'CsdbScoreT' );
		_el.hint = find( 'CsdbHint' );
		_el.bar.visible = false;
		_Hoverable( _el.bar );

		_Button( 'CsdbPlay', _PlayPause );
		_Button( 'CsdbPrevRound', function () { _Round( -1 ); } );
		_Button( 'CsdbNextRound', function () { _Round( 1 ); } );
		_el.back = _Button( 'CsdbBack', function () { _Skip( -SKIP_SECONDS ); } );
		_el.fwd = _Button( 'CsdbFwd', function () { _Skip( SKIP_SECONDS ); } );
		_Button( 'CsdbPin', function () { _Activity(); _pinned = !_pinned; } );
		_Button( 'CsdbClose', function () { _pinned = false; _hover = false; _lastActive = 0; _introUntil = 0; _closed = true; } );

		var speeds = find( 'CsdbSpeeds' );
		SPEEDS.forEach( function ( speed )
		{
			var b = $.CreatePanel( 'Button', speeds, '' );
			b.AddClass( 'csdb-speed' );
			var label = $.CreatePanel( 'Label', b, '' );
			label.text = String( speed ) + 'x';
			b.SetPanelEvent( 'onactivate', function () { _SetSpeed( speed ); } );
			_Hoverable( b );
			_speedButtons.push( b );
		} );

		for ( var i = 0; i < CELLS; i++ )
		{
			( function ( index )
			{
				var cell = $.CreatePanel( 'Button', _el.cells, '' );
				cell.AddClass( 'csdb-cell' );
				cell.SetPanelEvent( 'onactivate', function () { _OnCell( index ); } );
				cell.SetPanelEvent( 'onmouseover', function () { _CellOver( index ); } );
				cell.SetPanelEvent( 'onmouseout', _CellOut );
			} )( i );
		}

		_MakeTimelineCvars();

		$.RegisterForUnhandledEvent( 'OnOpenScoreboard', function ()
		{
			_scoreboardOpen = true;
			_closed = false;
			_Activity();
		} );
		$.RegisterForUnhandledEvent( 'OnCloseScoreboard', function ()
		{
			_scoreboardOpen = false;
			_Activity();
		} );
		$.RegisterForUnhandledEvent( 'GameState_OnLevelLoad', function ()
		{
			_OnReplayEnd();
			_inDemo = false;
			_Show( false, false );
		} );
		// Case Watch: the case replay has ended and the verdict comes up.
		$.RegisterForUnhandledEvent( 'PanoramaComponent_Overwatch_DemoFileEndReached', function ()
		{
			_pinned = false;
			_closed = true;
			_Show( false, false );
		} );

		_Tick();
	}

	return {
		Init: _Init
	};
} )();

( function ()
{
	CsDemoBar.Init();
} )();
'''


def check_layout(xml):
    # The game's original: CSGOHudDemoPlayback with the round buttons. If it
    # is something else, someone has changed it and this tool must not guess.
    for needed in ('<CSGOHudDemoPlayback', "DemoPlaybackControl('Round', 1)", '{s:demo-time}'):
        if needed not in xml:
            raise SystemExit('huddemoplayback.xml is not the game\'s original (no %s)' % needed)
    return NEW_LAYOUT


def check_style(css):
    if '.demoplayback-control-row' not in css:
        raise SystemExit('huddemoplayback.css is not the game\'s original')
    return NEW_STYLE


PATCHES = [
    (LAYOUT, check_layout),
    (STYLE, check_style),
]


def with_line_ends(text, crlf):
    text = text.replace('\r\n', '\n')
    return text.replace('\n', '\r\n') if crlf else text


# Puts the replay bar into code.pbin.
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

    names = [e[0] for e in entries]
    patched_before = any((BACKUP_PREFIX + target) in names for target, _ in PATCHES)
    if SCRIPT in names and not patched_before:
        raise SystemExit('%s is already in the archive but this tool has not been run on it; '
                         'something else made that file, so it is left alone' % SCRIPT.decode())

    crlf = True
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
            if MARKER.encode() in original or b'csdb' in original:
                raise SystemExit('%s is already patched but its original is not in the archive; '
                                 'run this on a code.pbin from a backup' % target.decode())
            entry = entries[index]
            entries.append((backup_name, original, entry[2], entry[3], entry[4]))
        text = original.decode('utf-8')
        crlf = '\r\n' in text
        work = with_line_ends(patch(text.replace('\r\n', '\n')), crlf)
        entry = entries[index]
        entries[index] = (entry[0], work.encode('utf-8'), entry[2], entry[3], entry[4])
        print('patched %s (%d -> %d bytes)' % (target.decode(), len(original), len(entries[index][1])))

    # The script: a new file, with the layout's date and attributes.
    script = with_line_ends(NEW_SCRIPT, crlf).encode('utf-8')
    names = [e[0] for e in entries]
    layout_entry = entries[names.index(LAYOUT)]
    if SCRIPT in names:
        index = names.index(SCRIPT)
        entry = entries[index]
        entries[index] = (entry[0], script, entry[2], entry[3], entry[4])
    else:
        entries.append((SCRIPT, script, layout_entry[2], layout_entry[3], layout_entry[4]))
    print('wrote %s (%d bytes)' % (SCRIPT.decode(), len(script)))

    out_blob = head + write_zip(entries, comment) + trailer
    if args.out:
        open(args.out, 'wb').write(out_blob)
        print('wrote %s (%d bytes)' % (args.out, len(out_blob)))
        return 0
    if out_blob == blob:
        print('code.pbin already has this patch; nothing written')
        return 0
    stamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    # Backups go in the game's .dev\backups folder when it has one, so they
    # stay out of the list of files that ship to players.
    game = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(args.pbin))))
    dev_backups = os.path.join(game, '.dev', 'backups')
    if os.path.isdir(dev_backups):
        backup = os.path.join(dev_backups, 'code.pbin.bak_pre_demo_ui_' + stamp)
    else:
        backup = args.pbin + '.bak_pre_demo_ui_' + stamp
    open(backup, 'wb').write(blob)
    open(args.pbin, 'wb').write(out_blob)
    print('patched %s in place; original kept as %s' % (args.pbin, backup))
    return 0


if __name__ == '__main__':
    sys.exit(main())
