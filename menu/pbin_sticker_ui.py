#!/usr/bin/env python3
"""
Patches csgo/panorama/code.pbin for ten-slot sticker crafts and the free
sticker placement editor (csgo_gc client_stickers.cpp):

    python3 pbin_sticker_ui.py <path/to/code.pbin> [--out <file>]

Without --out the file is patched in place and the original kept beside it
as code.pbin.bak_pre_sticker_ui_<stamp>. Safe to run again: the originals of
the files it touches are kept inside the archive (under _cs_stickers_orig)
and put back before patching afresh. Run it AFTER pbin_item_floats.py: that
tool restores its own copy of itemtile.js, which would drop this one's
change, so this tool goes last (and again after any re-run of that one).

THE ROLLING STICKER BAR (scripts/itemtile.js, styles/itemtile.css). An
item's tile shows its stickers in a row under the picture. Up to six fit;
with ten slots the rest fell off the tile. A row of seven or more now rolls
along the tile: slid to its far end and back, pausing at each end, by a
transition on the strip (smooth, no jump back to the start). Fewer than
seven stickers look as before.

THE FLOAT (styles/itemtile.css). The float pbin_item_floats.py writes on a
tile moves to the tile's top right corner, out of the sticker row's way.

THE SCRAPE SCREEN (popups/popup_capability_can_sticker.*). Scraping shows
every sticker on the item as a big picture to click; five filled the width
and the rest were off screen. Six or more now draw smaller so all ten fit
(and stay clickable, which a rolling row of buttons would not be).

THE PLACEMENT PANEL (popups/popup_capability_can_sticker.*). While a sticker
is being applied, a small panel in the bottom left of the apply view lists the editor's
controls (right-drag to move, W A S D, Q E, Z X, R, F for the grid,
Shift) and shows the placement as it is: the GC keeps the client cvar
cs_sticker_edit up to date ("state;slot;across;up;rotate;size;grid;max") and
the panel reads it ten times a second. The cvar is made here with setinfo,
so with a GC that does not know it the panel still shows the controls.

THE ENVELOPE. code.pbin is `PAN\\x02` + a 512-byte signature + a zip +
one trailer byte (as pbin_item_floats.py describes). Entries stored
uncompressed; the archive comment and entry order kept; CRCs written
correctly for every entry.
"""

import argparse
import datetime
import struct
import sys
import zlib

MARKER = b'cs_sticker_edit'
ENVELOPE_HEAD = 4 + 512  # 'PAN\x02' + RSA signature
CVAR = 'cs_sticker_edit'
BACKUP_PREFIX = b'panorama\\_cs_stickers_orig\\'


# ---------------------------------------------------------------------------
# zip in / out (stored entries only, CRCs recomputed)
# ---------------------------------------------------------------------------

def read_entries(zb):
    """Yields (name_bytes, data, dos_time, dos_date, external_attr) in central
    directory order. Sizes come from the local headers."""
    eocd = zb.rfind(b'PK\x05\x06')
    if eocd < 0:
        raise SystemExit('not a zip: no end-of-central-directory record')
    (_, _, _, _, count, _, cd_offset, comment_len) = struct.unpack('<IHHHHIIH', zb[eocd:eocd + 22])
    comment = zb[eocd + 22:eocd + 22 + comment_len]
    entries = []
    pos = cd_offset
    for _ in range(count):
        if zb[pos:pos + 4] != b'PK\x01\x02':
            raise SystemExit('central directory entry missing at %d' % pos)
        (_, _, _, flag, method, dos_time, dos_date, _, _, _, name_len, extra_len, comment_len2,
         _, _, external_attr, local_offset) = struct.unpack('<IHHHHHHIIIHHHHHII', zb[pos:pos + 46])
        name = zb[pos + 46:pos + 46 + name_len]
        pos += 46 + name_len + extra_len + comment_len2
        if method != 0:
            raise SystemExit('%s is compressed; this tool only handles stored entries' % name)
        (lsig, _, _, _, _, _, _, comp_size, _, lname_len, lextra_len) = struct.unpack(
            '<IHHHHHIIIHH', zb[local_offset:local_offset + 30])
        if lsig != 0x04034b50:
            raise SystemExit('local header missing for %s' % name)
        start = local_offset + 30 + lname_len + lextra_len
        entries.append((name, zb[start:start + comp_size], dos_time, dos_date, external_attr))
    return entries, comment


# Writes the zip part of code.pbin: every file stored as it is, not packed.
def write_zip(entries, comment):
    out = bytearray()
    central = bytearray()
    for name, data, dos_time, dos_date, external_attr in entries:
        crc = zlib.crc32(data) & 0xFFFFFFFF
        offset = len(out)
        out += struct.pack('<IHHHHHIIIHH', 0x04034b50, 10, 0, 0, dos_time, dos_date, crc,
                           len(data), len(data), len(name), 0)
        out += name
        out += data
        central += struct.pack('<IHHHHHHIIIHHHHHII', 0x02014b50, 20, 10, 0, 0, dos_time, dos_date,
                               crc, len(data), len(data), len(name), 0, 0, 0, 0, external_attr,
                               offset)
        central += name
    cd_offset = len(out)
    out += central
    out += struct.pack('<IHHHHIIH', 0x06054b50, 0, 0, len(entries), len(entries), len(central),
                       cd_offset, len(comment))
    out += comment
    return bytes(out)


# ---------------------------------------------------------------------------
# the patches
# ---------------------------------------------------------------------------

def replace_once(text, old, new, where):
    """Replaces the one place `old` occurs in `text`, matching with the
    trailing whitespace of every line ignored (the archive's scripts carry
    blanked-out comments as lines of spaces, and editors trim such lines)."""
    lines = text.split('\n')
    stripped = [line.rstrip() for line in lines]
    want = [line.rstrip() for line in old.split('\n')]
    if want and want[-1] == '':
        want = want[:-1]  # `old` ends with a newline: the last split piece is empty
    hits = [i for i in range(len(stripped) - len(want) + 1) if stripped[i:i + len(want)] == want]
    if len(hits) != 1:
        raise SystemExit('%s: expected exactly one match for %r (found %d)' % (where, old[:70], len(hits)))
    start = hits[0]
    replacement = new.split('\n')
    if replacement and replacement[-1] == '':
        replacement = replacement[:-1]
    lines[start:start + len(want)] = replacement
    return '\n'.join(lines)


# --- the rolling sticker bar on the tile --------------------------------------

TILE_SETSTICKERS_OLD = '''	var _SetStickers = function( id )
	{
		var listStickers = ItemInfo.GetitemStickerList( id );
		var elParent = $.GetContextPanel().FindChildInLayoutFile( 'StickersOnWeapon' );
		elParent.RemoveAndDeleteChildren();

		if ( listStickers.length > 0 )
		{
			listStickers.forEach( function( entry )
			{

				$.CreatePanel( 'Image', elParent, 'ItemImage' + entry.image, {
					src: 'file://{images_econ}' + entry.image + '.png',
					scaling: 'stretch-to-fit-preserve-aspect',
					class: 'item-tile__stickers__image'
				} );
			} );
		}
	};
'''

TILE_SETSTICKERS_NEW = '''	// --- CS:GO Project: the rolling sticker bar (cs_sticker_edit) ---------
	// Ten sticker slots. A row of stickers wider than the tile rolls along
	// it: slid to its far end and back, pausing at each end, by a transition
	// on the strip (itemtile.css), each leg started by a schedule when the
	// last is done. A row that fits stays as it was.
	var CS_STICKERS_ROLL_FROM = 7;
	var CS_STICKERS_LEG_SECONDS = 3.0;   // one way (itemtile.css, transition-duration)
	var CS_STICKERS_PAUSE_SECONDS = 1.2; // at each end

	var _RollStickers = function( elParent, elStrip, back, tries )
	{
		if ( !elParent || !elParent.IsValid() || !elStrip || !elStrip.IsValid() )
			return;
		var scale = elStrip.actualuiscale_x;
		var over = scale > 0 ? ( elStrip.actuallayoutwidth - elParent.actuallayoutwidth ) / scale : 0;
		if ( !( over > 1 ) )
		{
			// not laid out yet (the first look), or it fits after all
			if ( tries < 5 )
				$.Schedule( 0.5, function() { _RollStickers( elParent, elStrip, false, tries + 1 ); } );
			return;
		}
		elStrip.style.transform = back ? 'translateX( 0px )' : 'translateX( -' + over.toFixed( 1 ) + 'px )';
		$.Schedule( CS_STICKERS_LEG_SECONDS + CS_STICKERS_PAUSE_SECONDS, function() { _RollStickers( elParent, elStrip, !back, 0 ); } );
	};

	var _SetStickers = function( id )
	{
		var listStickers = ItemInfo.GetitemStickerList( id );
		var elParent = $.GetContextPanel().FindChildInLayoutFile( 'StickersOnWeapon' );
		elParent.RemoveAndDeleteChildren();

		var roll = listStickers.length >= CS_STICKERS_ROLL_FROM;
		elParent.SetHasClass( 'item-tile__stickers--roll', roll );

		if ( listStickers.length > 0 )
		{
			var elStrip = $.CreatePanel( 'Panel', elParent, 'StickersStrip', { class: 'item-tile__stickers__strip' } );
			listStickers.forEach( function( entry, i )
			{
				$.CreatePanel( 'Image', elStrip, 'ItemSticker' + i, {
					src: 'file://{images_econ}' + entry.image + '.png',
					scaling: 'stretch-to-fit-preserve-aspect',
					class: 'item-tile__stickers__image'
				} );
			} );
			if ( roll )
			{
				elStrip.AddClass( 'item-tile__stickers__strip--roll' );
				$.Schedule( 0.5, function() { _RollStickers( elParent, elStrip, false, 0 ); } );
			}
		}
	};
'''


def patch_tile_js(js):
    return replace_once(js, TILE_SETSTICKERS_OLD, TILE_SETSTICKERS_NEW, 'itemtile.js')


TILE_CSS_ADD = '''

/* --- CS:GO Project: the rolling sticker bar (cs_sticker_edit) ------------
   A row of seven or more stickers rolls along the tile (scripts/itemtile.js):
   the strip is slid to its far end and back by this transition, a schedule
   starting each leg, with a pause at each end. */
.item-tile__stickers--roll
{
	width: 160px;
	overflow: clip clip;
}

.item-tile__stickers__strip
{
	flow-children: right;
	height: 24px;
	width: fit-children;
}

.item-tile__stickers__strip--roll
{
	transform: translateX( 0px );

	transition-property: transform;
	transition-duration: 3.0s;
	transition-timing-function: ease-in-out;
}

/* --- CS:GO Project: the float (pbin_item_floats.py) at the top right of the
   tile, out of the sticker row's way (19 Oct 2026) */
.item-tile__float
{
	position: 0px 4px 0px;
}

.item-tile--large .item-tile__float
{
	position: 0px 6px 0px;
}
'''


def patch_tile_css(css):
    return css.rstrip('\n') + TILE_CSS_ADD


# --- the scrape screen and the placement panel --------------------------------

POPUP_JS_SCRAPE_OLD = '''		if ( m_isRemoveStickers )
		{
			var slotCount = InventoryAPI.GetItemStickerSlotCount( itemId );

			for ( var i = 0; i < slotCount; i++ )
			{
				var imagePath = InventoryAPI.GetItemStickerImageBySlot( itemId, i );
				if ( imagePath )
				{
					if ( !m_SlotSelectedForScratch )
						m_SlotSelectedForScratch = i;

					var elSticker = $.CreatePanel( 'Button', elStickersToRemove, imagePath );
'''

POPUP_JS_SCRAPE_NEW = '''		if ( m_isRemoveStickers )
		{
			var slotCount = InventoryAPI.GetItemStickerSlotCount( itemId );

			// CS:GO Project: ten slots. Five big pictures filled the width;
			// six or more draw smaller (popup_capability_can_sticker.css) so
			// every sticker is on screen to click.
			var stickersOn = 0;
			for ( var n = 0; n < slotCount; n++ )
			{
				if ( InventoryAPI.GetItemStickerImageBySlot( itemId, n ) )
					stickersOn++;
			}
			elStickersToRemove.SetHasClass( 'popup-cansticker-many', stickersOn >= 6 );
			elStickersToRemove.SetHasClass( 'popup-cansticker-crowd', stickersOn >= 9 );

			for ( var i = 0; i < slotCount; i++ )
			{
				var imagePath = InventoryAPI.GetItemStickerImageBySlot( itemId, i );
				if ( imagePath )
				{
					if ( !m_SlotSelectedForScratch )
						m_SlotSelectedForScratch = i;

					var elSticker = $.CreatePanel( 'Button', elStickersToRemove, imagePath + '_' + i );
'''

POPUP_JS_INIT_OLD = '''		_StickerBtnActions( toolId, itemId );

		$.DispatchEvent( 'CapabilityPopupIsOpen', true );
	};
'''

POPUP_JS_INIT_NEW = '''		_StickerBtnActions( toolId, itemId );
		_CsPlaceHudInit();

		$.DispatchEvent( 'CapabilityPopupIsOpen', true );
	};

	// --- CS:GO Project: the placement panel (cs_sticker_edit) -------------
	// While a sticker is being applied, the panel at the left lists the
	// editor's controls (csgo_gc client_stickers.cpp) and shows the placement
	// as it is. The GC keeps the client cvar cs_sticker_edit up to date:
	//   "state;slot;across;up;rotate;size;grid;max"
	//   state 0 nothing being placed, 1 on the slot's own spot, 2 moved
	// The cvar is made here with setinfo, so a GC that does not know it
	// leaves the panel showing the controls alone. Read ten times a second
	// while the view is open.
	var m_csHudHandle = null;
	var m_csHudLast = null;

	var _CsPlaceHudInit = function()
	{
		var elHud = m_cP.FindChildInLayoutFile( 'CsPlaceHud' );
		if ( !elHud )
			return;
		if ( m_isRemoveStickers || !m_isSticker )
		{
			elHud.AddClass( 'hidden' );
			return;
		}
		try
		{
			GameInterfaceAPI.ConsoleCommand( 'setinfo cs_sticker_edit 0' );
		}
		catch ( e )
		{
		}
		m_csHudLast = null;
		elHud.RemoveClass( 'hidden' );
		_CsPlaceHudPoll();
	};

	var _CsPlaceHudSet = function( id, text )
	{
		var el = m_cP.FindChildInLayoutFile( id );
		if ( el )
			el.text = text;
	};

	var _CsPlaceHudPoll = function()
	{
		m_csHudHandle = null;
		if ( !m_cP || !m_cP.IsValid() )
			return;
		var elHud = m_cP.FindChildInLayoutFile( 'CsPlaceHud' );
		if ( !elHud || !elHud.IsValid() )
			return;

		var text = '';
		try
		{
			text = GameInterfaceAPI.GetSettingString( 'cs_sticker_edit' );
		}
		catch ( e )
		{
			text = '';
		}
		if ( text !== m_csHudLast )
		{
			m_csHudLast = text;
			var f = ( text || '' ).split( ';' );
			var state = parseInt( f[ 0 ] );
			var placing = ( state === 1 || state === 2 ) && f.length >= 7;
			elHud.SetHasClass( 'cs-place-hud--placing', placing );
			elHud.SetHasClass( 'cs-place-hud--moved', state === 2 );
			elHud.SetHasClass( 'cs-place-hud--grid', placing && f[ 6 ] === '1' );
			if ( placing )
			{
				_CsPlaceHudSet( 'CsPlaceSlot', 'Slot ' + f[ 1 ] + ( state === 1 ? '  ·  on its own spot' : '' ) );
				_CsPlaceHudSet( 'CsPlaceAcross', f[ 2 ] );
				_CsPlaceHudSet( 'CsPlaceUp', f[ 3 ] );
				_CsPlaceHudSet( 'CsPlaceRotate', f[ 4 ] + '°' );
				_CsPlaceHudSet( 'CsPlaceSize', f[ 5 ] );
				_CsPlaceHudSet( 'CsPlaceGrid', f[ 6 ] === '1' ? 'grid on' : 'grid off' );
				_CsPlaceHudSet( 'CsPlaceNote', state === 2 ? 'Apply to stick it there' : 'Move it, or apply it as it is' );
			}
			else
			{
				_CsPlaceHudSet( 'CsPlaceSlot', '' );
				_CsPlaceHudSet( 'CsPlaceAcross', '–' );
				_CsPlaceHudSet( 'CsPlaceUp', '–' );
				_CsPlaceHudSet( 'CsPlaceRotate', '–' );
				_CsPlaceHudSet( 'CsPlaceSize', '–' );
				_CsPlaceHudSet( 'CsPlaceGrid', 'grid on / off' );
				_CsPlaceHudSet( 'CsPlaceNote', 'Pick the slot, then move the sticker' );
			}
		}
		m_csHudHandle = $.Schedule( 0.1, _CsPlaceHudPoll );
	};

	var _CsPlaceHudStop = function()
	{
		if ( m_csHudHandle !== null )
		{
			$.CancelScheduled( m_csHudHandle );
			m_csHudHandle = null;
		}
	};
'''

POPUP_JS_CLOSE_OLD = '''	var _ClosePopUp = function()
	{
		_CancelHandleForTimeout();

'''

POPUP_JS_CLOSE_NEW = '''	var _ClosePopUp = function()
	{
		_CancelHandleForTimeout();
		_CsPlaceHudStop();

'''


def patch_popup_js(js):
    js = replace_once(js, POPUP_JS_SCRAPE_OLD, POPUP_JS_SCRAPE_NEW, 'popup_capability_can_sticker.js (scrape)')
    js = replace_once(js, POPUP_JS_INIT_OLD, POPUP_JS_INIT_NEW, 'popup_capability_can_sticker.js (init)')
    js = replace_once(js, POPUP_JS_CLOSE_OLD, POPUP_JS_CLOSE_NEW, 'popup_capability_can_sticker.js (close)')
    return js


POPUP_XML_OLD = '''					<Frame id="PopUpInspectAsyncBar" class="hidden" src="file://{resources}/layout/popups/popup_inspect_async-bar.xml" />

				</Panel>
'''

POPUP_XML_NEW = '''					<Frame id="PopUpInspectAsyncBar" class="hidden" src="file://{resources}/layout/popups/popup_inspect_async-bar.xml" />

					<!-- CS:GO Project: the placement panel (cs_sticker_edit): the editor's controls and the placement as it is -->
					<Panel id="CsPlaceHud" class="cs-place-hud hidden" hittest="false" hittestchildren="false">
						<Label class="cs-place-hud__title" text="PLACING THE STICKER" />
						<Label id="CsPlaceSlot" class="cs-place-hud__slot" text="" />
						<Panel class="cs-place-hud__values">
							<Panel class="cs-place-hud__value">
								<Label class="cs-place-hud__key" text="ACROSS" />
								<Label id="CsPlaceAcross" class="cs-place-hud__num" text="–" />
							</Panel>
							<Panel class="cs-place-hud__value">
								<Label class="cs-place-hud__key" text="UP" />
								<Label id="CsPlaceUp" class="cs-place-hud__num" text="–" />
							</Panel>
							<Panel class="cs-place-hud__value">
								<Label class="cs-place-hud__key" text="ROTATE" />
								<Label id="CsPlaceRotate" class="cs-place-hud__num" text="–" />
							</Panel>
							<Panel class="cs-place-hud__value">
								<Label class="cs-place-hud__key" text="SIZE" />
								<Label id="CsPlaceSize" class="cs-place-hud__num" text="–" />
							</Panel>
						</Panel>
						<Panel class="cs-place-hud__keys">
							<Panel class="cs-place-hud__row">
								<Label class="cs-place-hud__k" text="Right drag" />
								<Label class="cs-place-hud__what" text="move the sticker" />
							</Panel>
							<Panel class="cs-place-hud__row">
								<Label class="cs-place-hud__k" text="W A S D" />
								<Label class="cs-place-hud__what" text="nudge" />
							</Panel>
							<Panel class="cs-place-hud__row">
								<Label class="cs-place-hud__k" text="Q  E" />
								<Label class="cs-place-hud__what" text="turn" />
							</Panel>
							<Panel class="cs-place-hud__row">
								<Label class="cs-place-hud__k" text="Z  X" />
								<Label class="cs-place-hud__what" text="smaller / bigger" />
							</Panel>
							<Panel class="cs-place-hud__row">
								<Label class="cs-place-hud__k" text="R" />
								<Label class="cs-place-hud__what" text="back to the slot's spot" />
							</Panel>
							<Panel class="cs-place-hud__row">
								<Label class="cs-place-hud__k" text="F" />
								<Label id="CsPlaceGrid" class="cs-place-hud__what cs-place-hud__grid" text="grid on / off" />
							</Panel>
							<Panel class="cs-place-hud__row">
								<Label class="cs-place-hud__k" text="Shift · Ctrl" />
								<Label class="cs-place-hud__what" text="big steps · tiny steps" />
							</Panel>
							<Panel class="cs-place-hud__row">
								<Label class="cs-place-hud__k" text="Left drag · wheel" />
								<Label class="cs-place-hud__what" text="turn and zoom the gun" />
							</Panel>
						</Panel>
						<Label id="CsPlaceNote" class="cs-place-hud__note" text="Pick the slot, then move the sticker" />
					</Panel>

				</Panel>
'''


def patch_popup_xml(xml):
    return replace_once(xml, POPUP_XML_OLD, POPUP_XML_NEW, 'popup_capability_can_sticker.xml')


POPUP_CSS_ADD = '''

/* --- CS:GO Project: ten slots on the scrape screen ------------------------
   Six or more stickers draw smaller so every one is on screen to click. */
.popup-cansticker-many .popup-cansticker-pickedslot
{
	max-width: 190px;
	max-height: 190px;
	padding-top: 8px;
	padding-bottom: 8px;
	margin-left: 6px;
	margin-right: 6px;
}

.popup-cansticker-crowd .popup-cansticker-pickedslot
{
	max-width: 150px;
	max-height: 150px;
}

/* --- CS:GO Project: the placement panel (cs_sticker_edit) ----------------
   The sticker editor's controls and the placement as it is, small, in the
   bottom left corner of the apply view (clear of the centred button row)
   (scripts/popups/popup_capability_can_sticker.js). */
.cs-place-hud
{
	flow-children: down;
	horizontal-align: left;
	vertical-align: bottom;
	margin-left: 24px;
	margin-bottom: 24px;
	width: 300px;
	padding: 12px 14px 10px 14px;
	background-color: rgba( 8, 10, 12, 0.72 );
	border: 1px solid rgba( 125, 225, 155, 0.3 );
	border-radius: 3px;
	opacity: 1;

	transition-property: opacity;
	transition-duration: .2s;
	transition-timing-function: ease-in-out;
}

.cs-place-hud.hidden
{
	opacity: 0;
	visibility: collapse;
}

.cs-place-hud__title
{
	font-family: stratum2Font;
	font-weight: bold;
	font-size: 14px;
	letter-spacing: 1.5px;
	color: #9be7b0;
}

.cs-place-hud__slot
{
	font-size: 12px;
	color: #d4d4d4;
	min-height: 15px;
	margin-bottom: 6px;
}

.cs-place-hud__values
{
	flow-children: right;
	margin-bottom: 8px;
}

.cs-place-hud__value
{
	flow-children: down;
	width: 68px;
}

.cs-place-hud__key
{
	font-size: 10px;
	letter-spacing: 1px;
	color: #8c9aa0;
}

.cs-place-hud__num
{
	font-family: stratum2Font;
	font-size: 17px;
	color: #ffffff;
}

.cs-place-hud__keys
{
	flow-children: down;
}

.cs-place-hud__row
{
	flow-children: right;
	margin-bottom: 1px;
}

.cs-place-hud__k
{
	width: 110px;
	font-size: 12px;
	font-weight: bold;
	color: #9be7b0;
}

.cs-place-hud__what
{
	font-size: 12px;
	color: #e8e8e8;
}

.cs-place-hud--grid .cs-place-hud__grid
{
	color: #9be7b0;
	font-weight: bold;
}

.cs-place-hud__note
{
	margin-top: 6px;
	font-size: 11px;
	color: #a8a8a8;
}

.cs-place-hud--moved .cs-place-hud__note
{
	color: #9be7b0;
}
'''


def patch_popup_css(css):
    return css.rstrip('\n') + POPUP_CSS_ADD


PATCHES = {
    b'panorama\\scripts\\itemtile.js': patch_tile_js,
    b'panorama\\styles\\itemtile.css': patch_tile_css,
    b'panorama\\scripts\\popups\\popup_capability_can_sticker.js': patch_popup_js,
    b'panorama\\layout\\popups\\popup_capability_can_sticker.xml': patch_popup_xml,
    b'panorama\\styles\\popups\\popup_capability_can_sticker.css': patch_popup_css,
}


def restore_originals(entries):
    """Puts back the originals kept under BACKUP_PREFIX and drops the backups.
    Returns how many were restored."""
    backups = {name[len(BACKUP_PREFIX):]: data for name, data, *_r in entries if name.startswith(BACKUP_PREFIX)}
    if not backups:
        return 0
    kept = []
    for entry in entries:
        name = entry[0]
        if name.startswith(BACKUP_PREFIX):
            continue
        if name in backups:
            entry = (name, backups[name], entry[2], entry[3], entry[4])
        kept.append(entry)
    entries[:] = kept
    return len(backups)


# Puts the sticker editor in the menu.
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
    zb = blob[ENVELOPE_HEAD:-1]

    entries, comment = read_entries(zb)
    by_name = {name: index for index, (name, *_rest) in enumerate(entries)}
    for name in PATCHES:
        if name not in by_name:
            raise SystemExit('%s is not in the archive' % name.decode())

    restored = restore_originals(entries)
    if restored:
        print('restored %d original file(s) kept by an earlier run' % restored)
        by_name = {name: index for index, (name, *_rest) in enumerate(entries)}
    elif MARKER in entries[by_name[b'panorama\\scripts\\popups\\popup_capability_can_sticker.js']][1]:
        raise SystemExit('this archive already carries the sticker UI patch but not the originals to put back; '
                         'run the tool on an unpatched code.pbin (or the .bak_pre_sticker_ui_* kept beside it)')

    for name in PATCHES:
        entry = entries[by_name[name]]
        entries.append((BACKUP_PREFIX + name, entry[1], entry[2], entry[3], entry[4]))

    patched = 0
    for name, patch in PATCHES.items():
        index = by_name[name]
        entry = entries[index]
        text = entry[1].decode('utf-8')
        crlf = '\r\n' in text
        work = text.replace('\r\n', '\n') if crlf else text
        work = patch(work)
        if crlf:
            work = work.replace('\n', '\r\n')
        entries[index] = (entry[0], work.encode('utf-8'), entry[2], entry[3], entry[4])
        patched += 1
        print('patched %s (%d -> %d bytes)' % (name.decode(), len(entry[1]), len(entries[index][1])))

    out_blob = head + write_zip(entries, comment) + trailer

    if args.out:
        open(args.out, 'wb').write(out_blob)
        print('wrote %s (%d bytes)' % (args.out, len(out_blob)))
    else:
        stamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
        backup = args.pbin + '.bak_pre_sticker_ui_' + stamp
        open(backup, 'wb').write(blob)
        open(args.pbin, 'wb').write(out_blob)
        print('patched %s in place; original kept as %s' % (args.pbin, backup))
    print('%d file(s) patched; the GC reports the placement through the %s cvar' % (patched, CVAR))
    return 0


if __name__ == '__main__':
    sys.exit(main())
