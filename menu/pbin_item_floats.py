#!/usr/bin/env python3
"""
Patches csgo/panorama/code.pbin so the in-game inventory can write each
skin's float on its tile (and in the item tooltip), gated on a client cvar
the launcher sets at start-up.

    python3 pbin_item_floats.py <path/to/code.pbin> [--out <file>]

Without --out the file is patched in place and the original kept as
code.pbin.bak_pre_item_floats_<stamp>, in the game's .dev\\backups folder when
it has one (so it is never published), otherwise beside code.pbin. Running
it again on an already patched file starts again from the originals kept
inside the archive; when that gives the same file, nothing is written.

THE SWITCH. Panorama scripts can read any client cvar through
GameInterfaceAPI.GetSettingString, and `setinfo` creates a cvar that does not
exist -- the same device the refund strip uses for `cs_refund`. The launcher
passes `+setinfo cs_tilefloat 1` (or 0) on the game's command line from its
"Show floats on items" setting (kTileFloatCvar in game_launch.cpp), and the
tile script polls that cvar every time a tile is (re)drawn. So the pbin is
patched ONCE and the option lives in the launcher; nothing here needs to
change when a player flips it.

THE FLOAT. Read with InventoryAPI.GetItemAttributeValue( id, 'set item
texture wear' ) -- the attribute a paint's wear is stored under. Only asked
for items InventoryAPI.GetWear reports a wear bucket for (i.e. painted
skins), and anything that does not parse as a positive number draws nothing,
so a stock item, a case or a sticker never shows a stray "0.000000".

THE SORT. The inventory's sort dropdown gains a "Float" entry
(mainmenu_inventory.js). The native lister has no such sort and virtualises
its tiles, so the entry hides it and draws its own grid of item tiles
(styled inline; mainmenu_inventory.css) from the same ids, lowest float first, unpainted
items last. With `setinfo cs_tilefloat 2`, console lines tagged [tilefloat]
report what it did.

THE REFUND BADGE. The buy menu's refund strip (this client's own addition,
buymenu.js) gains a CS2-style twin: a "REFUND $x" button under the price on
the wheel wedge of each refundable purchase, matched by loadout position.

THE GROUND LIST. Beside the wheel, a CS2-style list of the weapons you and
your teammates dropped in spawn this buy period, read from the `cs_ground`
cvar the GC's ground pickup (refund.cpp) keeps set on each player. Clicking
one sends `buy pickup <entity>`; the GC checks it all again and hands it
over. The panel shares the refund badges' click layer.

THE ENVELOPE. code.pbin is `PAN\\x02` + a 512-byte signature + a zip +
one trailer byte. The signature is left as it was: a patched archive cannot
match it anyway, and this client already runs a patched one under -insecure.
Entries are stored uncompressed, as in the original; the archive comment
(Valve's XZP1 marker) and entry order are preserved; CRCs are written
correctly for every entry, including ones an earlier in-place edit left
stale.
"""

import argparse
import datetime
import os
import struct
import sys
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pbin_buymenu_base

MARKER = b'cs_tilefloat'
ENVELOPE_HEAD = 4 + 512  # 'PAN\x02' + RSA signature
CVAR = 'cs_tilefloat'

# The unpatched originals of every file this tool touches are kept INSIDE the
# archive under this prefix, so a later run can restore them and patch afresh
# (the engine loads files by path and never asks for these). The very first
# release of this tool did not keep them; unpatch_v1 below reverses that one.
BACKUP_PREFIX = b'panorama\\_csgo_project_orig\\'


# ---------------------------------------------------------------------------
# zip in / out (stored entries only, CRCs recomputed)
# ---------------------------------------------------------------------------

def read_entries(zb):
    """Yields (name_bytes, data, dos_time, dos_date, external_attr) in central
    directory order. Reads sizes from the local headers, not the CRCs, because
    an earlier edit of this archive left some CRCs wrong."""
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
    if text.count(old) != 1:
        raise SystemExit('%s: expected exactly one match for %r' % (where, old[:60]))
    return text.replace(old, new)


TILE_HELPER = r'''
	// --- CS:GO Project: the float on the tile ---------------------------
	// Gated on the cs_tilefloat cvar the launcher sets at start-up (its
	// "Show floats on items" setting). The cvar does not exist in a stock
	// client, so reading it may throw; that is "off".
	var _FloatsEnabled = function()
	{
		try
		{
			var setting = GameInterfaceAPI.GetSettingString( 'cs_tilefloat' );
			return setting === '1' || setting === '2';
		}
		catch ( e )
		{
			return false;
		}
	};

	// What GetItemAttributeValue answers for the paint wear, as a float.
	//
	// Attributes are stored as 32-bit words and the API hands the word back
	// as a number: for 'campaign id' that IS the value (the scripts parseInt
	// it), but for a float attribute it is the float's bit pattern -- a
	// wear of 0.0232 arrives as 1019088735. Anything above 1 is therefore
	// reinterpreted as float32 bits. A value already in (0, 1] is taken as a
	// float straight off, in case the API is smarter than that.
	var _FloatFromAttribute = function( raw )
	{
		var value = Number( raw );
		if ( !isFinite( value ) )
			return null;
		if ( value > 1 )
		{
			var words = new Uint32Array( 1 );
			words[ 0 ] = value >>> 0;
			value = new Float32Array( words.buffer )[ 0 ];
		}
		if ( !( value > 0 && value <= 1 ) )
			return null;
		return value;
	};

	var _saidOnce = false;

	// The paint's wear, or null for anything that is not a painted skin.
	// With cs_tilefloat set to 2 every read is logged to the console, and
	// the first painted skin is logged once regardless, so a blank tile can
	// be diagnosed from the console instead of guessed at.
	var _ReadFloat = function( id )
	{
		try
		{
			if ( InventoryAPI.IsFauxItemID( id ) )
				return null;
			var wear = InventoryAPI.GetWear( id );
			var raw = InventoryAPI.GetItemAttributeValue( id, 'set item texture wear' );
			var value = ( wear === undefined || wear === null || wear < 0 ) ? null : _FloatFromAttribute( raw );
			var verbose = false;
			try { verbose = GameInterfaceAPI.GetSettingString( 'cs_tilefloat' ) === '2'; } catch ( e2 ) {}
			// 7 Oct 2026: this used to also print for "the first painted skin, once",
			// but every tile runs its own copy of this script, so "once" was once
			// PER TILE: a [tilefloat] line for every skin in the inventory, in
			// every player's console. Now only with cs_tilefloat set to 2.
			if ( verbose )
			{
				_saidOnce = true;
				$.Msg( '[tilefloat] id=' + id + ' wear=' + wear + ' raw=' + raw + ' (' + ( typeof raw ) + ') -> ' + value + '\n' );
			}
			return value;
		}
		catch ( e )
		{
			if ( !_saidOnce )
			{
				_saidOnce = true;
				$.Msg( '[tilefloat] read failed for ' + id + ': ' + e + '\n' );
			}
			return null;
		}
	};

	var _SetFloat = function( id )
	{
		var elFloat = $.GetContextPanel().FindChildInLayoutFile( 'JsFloat' );
		if ( !elFloat )
			return;
		var value = _FloatsEnabled() ? _ReadFloat( id ) : null;
		if ( value === null )
		{
			elFloat.text = '';
			elFloat.AddClass( 'hidden' );
			return;
		}
		elFloat.text = value.toFixed( 6 );
		elFloat.RemoveClass( 'hidden' );
	};
'''

TOOLTIP_HELPER = r'''
// --- CS:GO Project: the float in the tooltip ------------------------------
// Same gate and same read as the tile (scripts/itemtile.js); see there.
function csTileFloat( id )
{
	try
	{
		var setting = GameInterfaceAPI.GetSettingString( 'cs_tilefloat' );
		if ( setting !== '1' && setting !== '2' )
			return null;
		if ( InventoryAPI.IsFauxItemID( id ) )
			return null;
		var wear = InventoryAPI.GetWear( id );
		if ( wear === undefined || wear === null || wear < 0 )
			return null;
		// The word the API hands back is the float's bit pattern for a float
		// attribute -- see _FloatFromAttribute in scripts/itemtile.js.
		var value = Number( InventoryAPI.GetItemAttributeValue( id, 'set item texture wear' ) );
		if ( !isFinite( value ) )
			return null;
		if ( value > 1 )
		{
			var words = new Uint32Array( 1 );
			words[ 0 ] = value >>> 0;
			value = new Float32Array( words.buffer )[ 0 ];
		}
		if ( !( value > 0 && value <= 1 ) )
			return null;
		return value;
	}
	catch ( e )
	{
		return null;
	}
}

'''

TILE_CSS = r'''

/* CS:GO Project: the float, bottom-right of the artwork. Drawn only when
   the launcher's "Show floats on items" is on (see scripts/itemtile.js). */
.item-tile__float
{
	horizontal-align: right;
	vertical-align: top;
	position: 0px 96px 0px;
	margin-right: 8px;
	padding: 1px 5px;
	font-size: 12px;
	font-family: stratum2Font;
	font-weight: bold;
	letter-spacing: 0.5px;
	color: #f0f0f0;
	background-color: rgba( 0, 0, 0, 0.55 );
	border-radius: 3px;
	text-shadow: 1px 1px 2px #000000;
	z-index: 2;
}

.item-tile--large .item-tile__float
{
	font-size: 15px;
	position: 0px 168px 0px;
}

.item-tile__float.hidden
{
	visibility: collapse;
}
'''


# Adds the float number to an item tile.
def patch_tile_js(js):
    js = replace_once(js,
                      '\t\t_SetRecentLabel( id );\n',
                      '\t\t_SetRecentLabel( id );\n\t\t_SetFloat( id );\n',
                      'itemtile.js')
    # What the click handler sees on a grid tile, once per session, so a menu
    # with no actions can be traced to its id or to the capability state.
    js = replace_once(js,
                      "\tvar _OnActivate = function()\n"
                      "\t{\n"
                      "\t\tvar id = $.GetContextPanel().GetAttributeString( 'itemid', '0' );\n",
                      "\tvar _csSaidActivate = false;\n"
                      "\tvar _OnActivate = function()\n"
                      "\t{\n"
                      "\t\tvar id = $.GetContextPanel().GetAttributeString( 'itemid', '0' );\n"
                      "\t\t// 7 Oct 2026: only with cs_tilefloat set to 2 (csTileVerbose, below)\n"
                      "\t\tif ( !_csSaidActivate && csTileVerbose() && $.GetContextPanel().GetAttributeString( 'cs_selfinit', '' ) === '1' )\n"
                      "\t\t{\n"
                      "\t\t\t_csSaidActivate = true;\n"
                      "\t\t\ttry\n"
                      "\t\t\t{\n"
                      "\t\t\t\t$.Msg( '[tilefloat] activate id=' + id + ' panel=' + $.GetContextPanel().id + ' cap=' + ( _GetPopUpCapability() ? 'popup' : 'none' ) +\n"
                      "\t\t\t\t\t' deletable=' + InventoryAPI.IsDeletable( id ) + ' marketable=' + InventoryAPI.IsPotentiallyMarketable( id ) + ' name=' + InventoryAPI.GetItemName( id ) + '\\n' );\n"
                      "\t\t\t}\n"
                      "\t\t\tcatch ( e )\n"
                      "\t\t\t{\n"
                      "\t\t\t\t$.Msg( '[tilefloat] activate probe failed: ' + e + '\\n' );\n"
                      "\t\t\t}\n"
                      "\t\t}\n",
                      'itemtile.js')
    # A tile the Float grid created (mainmenu_inventory.js) is not told to draw
    # by the native lister, so it draws itself on the next frame.
    js = replace_once(js,
                      "\t$.RegisterEventHandler( 'UpdateItemTile', $.GetContextPanel(), ItemTile.OnTileUpdated );\n",
                      "\t$.RegisterEventHandler( 'UpdateItemTile', $.GetContextPanel(), ItemTile.OnTileUpdated );\n"
                      "} )();\n"
                      "\n"
                      "// CS:GO Project: a 64-bit item id as hex, from its decimal string.\n"
                      "// Done by hand because this script engine has no BigInt and a double\n"
                      "// loses the low bits of an item id.\n"
                      "function csDecimalToHex( decimal )\n"
                      "{\n"
                      "\tvar digits = [];\n"
                      "\tfor ( var i = 0; i < decimal.length; i++ )\n"
                      "\t\tdigits.push( decimal.charCodeAt( i ) - 48 );\n"
                      "\tvar hex = '';\n"
                      "\twhile ( digits.length > 0 )\n"
                      "\t{\n"
                      "\t\tvar carry = 0;\n"
                      "\t\tvar next = [];\n"
                      "\t\tfor ( var d = 0; d < digits.length; d++ )\n"
                      "\t\t{\n"
                      "\t\t\tvar value = carry * 10 + digits[ d ];\n"
                      "\t\t\tvar q = Math.floor( value / 16 );\n"
                      "\t\t\tcarry = value % 16;\n"
                      "\t\t\tif ( next.length > 0 || q > 0 )\n"
                      "\t\t\t\tnext.push( q );\n"
                      "\t\t}\n"
                      "\t\thex = '0123456789abcdef'.charAt( carry ) + hex;\n"
                      "\t\tdigits = next;\n"
                      "\t}\n"
                      "\twhile ( hex.length < 16 )\n"
                      "\t\thex = '0' + hex;\n"
                      "\treturn hex;\n"
                      "}\n"
                      "\n"
                      "// CS:GO Project (7 Oct 2026): the [tilefloat] lines that only say what\n"
                      "// happened are printed only with `setinfo cs_tilefloat 2`. They used to\n"
                      "// go to every player's console.\n"
                      "function csTileVerbose()\n"
                      "{\n"
                      "\ttry\n"
                      "\t{\n"
                      "\t\treturn GameInterfaceAPI.GetSettingString( 'cs_tilefloat' ) === '2';\n"
                      "\t}\n"
                      "\tcatch ( e )\n"
                      "\t{\n"
                      "\t\treturn false;\n"
                      "\t}\n"
                      "}\n"
                      "\n"
                      "function csStripZeros( hex )\n"
                      "{\n"
                      "\tvar stripped = hex.replace( /^0+/, '' );\n"
                      "\treturn stripped === '' ? '0' : stripped;\n"
                      "}\n"
                      "\n"
                      "( function()\n"
                      "{\n"
                      "\t// CS:GO Project: a tile the Float grid made draws itself -- a\n"
                      "\t// frame or two in, once it has been laid out, and its image is asked\n"
                      "\t// for a second time later still, for the few (gloves) whose image did\n"
                      "\t// not arrive when asked for from a tile that had no size yet.\n"
                      "\tif ( $.GetContextPanel().GetAttributeString( 'cs_selfinit', '' ) === '1' )\n"
                      "\t{\n"
                      "\t\t$.Schedule( 0.03, ItemTile.OnTileUpdated );\n"
                      "\t\t$.Schedule( 0.6, function()\n"
                      "\t\t{\n"
                      "\t\t\tvar elPanel = $.GetContextPanel();\n"
                      "\t\t\tif ( !elPanel || !elPanel.IsValid() )\n"
                      "\t\t\t\treturn;\n"
                      "\t\t\tvar elImage = elPanel.FindChildInLayoutFile( 'ItemImage' );\n"
                      "\t\t\tvar id = elPanel.GetAttributeString( 'itemid', '0' );\n"
                      "\t\t\tif ( !elImage || id === '0' )\n"
                      "\t\t\t\treturn;\n"
                      "\t\t\ttry\n"
                      "\t\t\t{\n"
                      "\t\t\t\t// Gloves have no image file: the game renders them from the\n"
                      "\t\t\t\t// model and keeps the result in resource/flash/econ/weapons/cached\n"
                      "\t\t\t\t// as 13-<item id high 32 bits>-<low 32 bits>.iic, which an image\n"
                      "\t\t\t\t// panel on a tile outside the native list never finds by id. So\n"
                      "\t\t\t\t// it is given the cached file itself. Present once the native\n"
                      "\t\t\t\t// list has drawn the item at least once.\n"
                      "\t\t\t\tif ( ItemInfo.GetSlotSubPosition( id ) === 'clothing_hands' )\n"
                      "\t\t\t\t{\n"
                      "\t\t\t\t\tvar hex = csDecimalToHex( id );\n"
                      "\t\t\t\t\tvar name = '13-' + csStripZeros( hex.slice( 0, -8 ) ) + '-' + csStripZeros( hex.slice( -8 ) ) + '.iic';\n"
                      "\t\t\t\t\tif ( csTileVerbose() )\n"
                      "\t\t\t\t\t\t$.Msg( '[tilefloat] gloves ' + InventoryAPI.GetItemName( id ) + ' -> cached ' + name + '\\n' );\n"
                      "\t\t\t\t\telImage.SetImage( 'file://{images_econ}econ/weapons/cached/' + name );\n"
                      "\t\t\t\t\treturn;\n"
                      "\t\t\t\t}\n"
                      "\t\t\t}\n"
                      "\t\t\tcatch ( e )\n"
                      "\t\t\t{\n"
                      "\t\t\t\t$.Msg( '[tilefloat] image probe failed: ' + e + '\\n' );\n"
                      "\t\t\t}\n"
                      "\t\t\telImage.itemid = '0';\n"
                      "\t\t\telImage.itemid = id;\n"
                      "\t\t} );\n"
                      "\t}\n",
                      'itemtile.js')
    js = replace_once(js,
                      '\tvar _SetRecentLabel = function( id )\n',
                      TILE_HELPER + '\n\tvar _SetRecentLabel = function( id )\n',
                      'itemtile.js')
    return js


def patch_tile_xml(xml):
    old = '<Label class="item-tile__recent hidden" id="JsRecent" text="#inv_session_prop_recent"/>'
    new = old + '\n\t\t<Label class="item-tile__float hidden" id="JsFloat" text=""/>'
    return replace_once(xml, old, new, 'itemtile.xml')


def patch_tile_css(css):
    return css.rstrip('\r\n') + TILE_CSS.replace('\n', '\r\n' if '\r\n' in css else '\n')


def patch_tooltip_js(js):
    js = replace_once(js,
                      "\t    ctx.SetDialogVariable('grade', $.Localize('#SFUI_InvTooltip_Wear_Amount_' + numWear));\n",
                      "\t    var strGrade = $.Localize('#SFUI_InvTooltip_Wear_Amount_' + numWear);\n"
                      "\t    var numFloat = csTileFloat( id );\n"
                      "\t    if ( numFloat !== null )\n"
                      "\t        strGrade += '  \\u00b7  ' + numFloat.toFixed( 10 ).replace( /0+$/, '' ).replace( /\\.$/, '.0' );\n"
                      "\t    ctx.SetDialogVariable('grade', strGrade);\n",
                      'tooltip_inventory_item.js')
    return TOOLTIP_HELPER + js


FLOATSORT_MODULE = r"""'use strict';

// --- CS:GO Project: sort by float -----------------------------------------
// Shared by the inventory (mainmenu_inventory.js) and the trade-up screen
// (crafting.js). The sort methods a dropdown offers come from client.dll, and
// so does the lister that draws them (InventoryItemList): it virtualises,
// keeping only the visible tiles as panels, so no script can reorder it. So
// "Float" is drawn here instead: the native list is still asked to filter
// (its count is the reference), the same set of item ids is read back through
// InventoryAPI, sorted by each paint's wear, and laid out in a grid of
// ordinary item tiles right where the native list was. Any other sort puts
// the native list back. With `setinfo cs_tilefloat 2` what it does is logged
// under [tilefloat].
var CsFloatSort = ( function()
{
	var SORT_ID = 'cs_sort_float';
	var LIST_SUFFIX = '-CsFloatList';
	var MAX_TILES = 600;
	var BATCH = 36;

	// 7 Oct 2026: the two lines that say what the sort did are printed only
	// with `setinfo cs_tilefloat 2`. They used to go to every player's console.
	var _Verbose = function()
	{
		try
		{
			return GameInterfaceAPI.GetSettingString( 'cs_tilefloat' ) === '2';
		}
		catch ( e )
		{
			return false;
		}
	};

	var _FloatOf = function( id )
	{
		try
		{
			if ( InventoryAPI.IsFauxItemID( id ) )
				return null;
			var wear = InventoryAPI.GetWear( id );
			if ( wear === undefined || wear === null || wear < 0 )
				return null;
			var value = Number( InventoryAPI.GetItemAttributeValue( id, 'set item texture wear' ) );
			if ( !isFinite( value ) )
				return null;
			if ( value > 1 )
			{
				var words = new Uint32Array( 1 );
				words[ 0 ] = value >>> 0;
				value = new Float32Array( words.buffer )[ 0 ];
			}
			return ( value > 0 && value <= 1 ) ? value : null;
		}
		catch ( e )
		{
			return null;
		}
	};

	// The item ids the native list is showing. The filter API takes filter
	// text (and, it seems, a capability) rather than a category, so the
	// combinations that could describe this list are tried and the one whose
	// count matches the native list wins; the counts are logged so a wrong
	// pick is visible in the console.
	var _IdsForList = function( elLister, category, subCategory, capability )
	{
		var wanted = elLister.count;
		var texts = [];
		if ( subCategory && subCategory !== 'any' )
			texts.push( subCategory );
		if ( category && category !== 'any' )
		{
			texts.push( category );
			if ( subCategory && subCategory !== 'any' )
				texts.push( category + ',' + subCategory );
		}
		texts.push( '' );
		var caps = capability ? [ capability, '' ] : [ '' ];

		var candidates = [];
		for ( var c = 0; c < caps.length; c++ )
			for ( var t = 0; t < texts.length; t++ )
				candidates.push( { text: texts[ t ], cap: caps[ c ] } );
		if ( capability )
			candidates.push( { text: capability, cap: '' } );

		var chosen = null;
		var chosenCount = -1;
		var report = [];
		for ( var i = 0; i < candidates.length; i++ )
		{
			var count = -1;
			try
			{
				InventoryAPI.SetInventorySortAndFilters( 'inv_sort_age', false, candidates[ i ].text, candidates[ i ].cap, '' );
				count = InventoryAPI.GetInventoryCount();
			}
			catch ( e )
			{
				count = -1;
			}
			report.push( "'" + candidates[ i ].text + "'/'" + candidates[ i ].cap + "'=" + count );
			if ( count === wanted )
			{
				chosen = candidates[ i ];
				chosenCount = count;
				break;
			}
			if ( count > 0 && ( chosen === null || Math.abs( count - wanted ) < Math.abs( chosenCount - wanted ) ) )
			{
				chosen = candidates[ i ];
				chosenCount = count;
			}
		}
		if ( _Verbose() )
		$.Msg( '[tilefloat] filter for ' + category + '/' + subCategory + '/' + capability + ' (native ' + wanted + '): ' + report.join( ' ' ) +
			' -> ' + ( chosen === null ? 'none' : "'" + chosen.text + "'/'" + chosen.cap + "'" ) + '\n' );
		if ( chosen === null )
			return [];

		InventoryAPI.SetInventorySortAndFilters( 'inv_sort_age', false, chosen.text, chosen.cap, '' );
		var ids = [];
		var total = InventoryAPI.GetInventoryCount();
		for ( var k = 0; k < total; k++ )
		{
			var id = InventoryAPI.GetInventoryItemIDByIndex( k );
			if ( id === undefined || id === null || id === '' || id === '0' )
				continue;
			ids.push( String( id ) );
		}
		return ids;
	};

	var _ListFor = function( elLister, bCreate, options )
	{
		var elParent = elLister.GetParent();
		var name = elLister.id + LIST_SUFFIX;
		var el = elParent.FindChild( name );
		if ( !el && bCreate )
		{
			// A plain Panel. It was briefly a real InventoryItemList in the hope
			// its image panels would find gloves that way (they did not; the
			// tile fetches those from the render cache instead), and a real
			// list places its children itself, which scattered the tiles.
			el = $.CreatePanel( 'Panel', elParent, name, { class: 'cs-float-list' } );
			elParent.MoveChildAfter( el, elLister );
			// The native list's box, set here rather than trusted to a
			// stylesheet: inventory_item_list.css is included by the lister's
			// OWN layout and so scopes to it, never to a sibling panel.
			el.style.width = '100%';
			el.style.height = '100%';
			el.style.flowChildren = 'right-wrap';
			el.style.overflow = 'squish scroll';
			el.style.horizontalAlign = 'center';
			el.style.padding = ( options && options.padding ) ? options.padding : '32px 94px';
		}
		return el;
	};

	// Tiles are made a few dozen per frame: 300 layouts and 300 image loads
	// in one frame is a visible hitch and a flood of async events. A
	// generation counter PER LIST lets a rebuild of that list cancel the rest
	// of its previous build. Per list, because the inventory and the trade-up
	// screen share this module and their lists rebuild independently: one
	// counter for both had the trade-up list's build cancelling the
	// inventory's, which came back from Trade Up as a blank page.
	var _generations = {};
	var _NextGeneration = function( elLister )
	{
		var key = elLister.id;
		_generations[ key ] = ( _generations[ key ] || 0 ) + 1;
		return _generations[ key ];
	};
	var _CurrentGeneration = function( elLister )
	{
		return _generations[ elLister.id ] || 0;
	};

	var _MakeTile = function( el, id, category, contextMenuFilter )
	{
		try
		{
			var elTile = $.CreatePanel( 'Panel', el, 'csfloat-' + id );
			elTile.SetAttributeString( 'itemid', id );
			elTile.SetAttributeString( 'loadimage', '1' );
			elTile.SetAttributeString( 'filter_category', category );
			// What the native lister stamps on its tiles: the inventory's is
			// empty, the trade-up's is 'tradeup_items'. It decides which
			// actions the item's menu offers. An ABSENT attribute came back
			// as the string "null", which matched no action at all.
			elTile.SetAttributeString( 'context_menu_filter', contextMenuFilter || '' );
			// The tile draws itself: its script sees this and runs
			// OnTileUpdated on its next frame (itemtile.js).
			elTile.SetAttributeString( 'cs_selfinit', '1' );
			// The layout root's class does not land on the panel that loads
			// it; without it the tile has no size or padding of its own. Given
			// BEFORE the load, with the native lister's tile size, so the tile
			// has its box by the time its image is asked for -- an ItemImage
			// picks the image it fetches from the size it has, and a glove's
			// image was missing on a tile that was still 0x0.
			elTile.AddClass( 'item-tile' );
			elTile.style.width = '192px';
			elTile.style.height = '218px';
			elTile.BLoadLayout( 'file://{resources}/layout/itemtile.xml', false, false );
		}
		catch ( e )
		{
			$.Msg( '[tilefloat] tile ' + id + ' failed: ' + e + '\n' );
		}
	};

	var _MakeTiles = function( elLister, el, rows, from, category, contextMenuFilter, generation )
	{
		if ( !elLister.IsValid() || generation !== _CurrentGeneration( elLister ) || !el.IsValid() )
			return;
		var to = Math.min( rows.length, from + BATCH );
		for ( var k = from; k < to; k++ )
			_MakeTile( el, rows[ k ].id, category, contextMenuFilter );
		if ( to < rows.length )
			$.Schedule( 0.0, function() { _MakeTiles( elLister, el, rows, to, category, contextMenuFilter, generation ); } );
	};

	// options: { padding: '32px 94px', contextMenuFilter: '' }
	//
	// Coalesced: the game asks for the list several times in a row while the
	// inventory loads and whenever it changes, and each ask used to tear the
	// grid down and start again. The last ask within a short window wins.
	var _pending = {};
	var _Show = function( elLister, category, subCategory, capability, options )
	{
		var key = elLister.id;
		var generation = _NextGeneration( elLister );
		_pending[ key ] = { lister: elLister, category: category, subCategory: subCategory, capability: capability, options: options };
		$.Schedule( 0.05, function()
		{
			var ask = _pending[ key ];
			if ( !ask || !elLister.IsValid() || generation !== _CurrentGeneration( elLister ) )
				return;
			_pending[ key ] = null;
			_Build( ask.lister, ask.category, ask.subCategory, ask.capability, ask.options, generation );
		} );
	};

	var _Build = function( elLister, category, subCategory, capability, options, generation )
	{
		var el = _ListFor( elLister, true, options );
		el.RemoveAndDeleteChildren();

		var ids = _IdsForList( elLister, category, subCategory, capability );
		// The id read moved the API's own filter; put the native list's back,
		// since that is the state every other item query runs against.
		$.DispatchEvent( 'SetInventoryFilter', elLister, category, subCategory, 'any', 'inv_sort_age', capability || '', '' );

		var rows = [];
		for ( var i = 0; i < ids.length; i++ )
			rows.push( { id: ids[ i ], index: i, value: _FloatOf( ids[ i ] ) } );
		rows.sort( function( a, b )
		{
			if ( a.value === null && b.value === null ) return a.index - b.index;
			if ( a.value === null ) return 1;
			if ( b.value === null ) return -1;
			return a.value - b.value || a.index - b.index;
		} );

		var shown = Math.min( rows.length, MAX_TILES );
		_MakeTiles( elLister, el, rows.slice( 0, shown ), 0, category, options ? options.contextMenuFilter : '', generation );

		elLister.visible = false;
		el.visible = true;
		var painted = 0;
		for ( var r = 0; r < rows.length; r++ )
			if ( rows[ r ].value !== null ) painted++;
		if ( _Verbose() )
		$.Msg( '[tilefloat] float list: ' + shown + ' of ' + rows.length + ' tile(s) drawn, ' + painted + ' painted, lowest ' +
			( painted > 0 ? rows[ 0 ].value.toFixed( 6 ) : '-' ) + '\n' );
	};

	var _Hide = function( elLister )
	{
		_NextGeneration( elLister );
		_pending[ elLister.id ] = null;
		var el = _ListFor( elLister, false );
		if ( el )
		{
			el.visible = false;
			el.RemoveAndDeleteChildren();
		}
		elLister.visible = true;
	};

	// Adds the "Float" entry to a sort dropdown built from the native list.
	var _AddOption = function( elDropdown, elEntryParent )
	{
		var elEntry = $.CreatePanel( 'Label', elEntryParent, SORT_ID, { class: 'DropDownMenu' } );
		elEntry.text = 'Float';
		elDropdown.AddOption( elEntry );
	};

	return {
		SORT_ID: SORT_ID,
		Show: _Show,
		Hide: _Hide,
		AddOption: _AddOption
	};
} )();
"""

FLOATSORT_PATH = b'panorama\\scripts\\common\\cs_floatsort.js'
FLOATSORT_INCLUDE = '\t\t<include src="file://{resources}/scripts/common/cs_floatsort.js" />\n'

# Entries this tool ADDS (rather than patches). Dropped again when the
# originals are restored, so a re-run never leaves two copies.
ADDED = [FLOATSORT_PATH]


LIST_CSS = r"""

/* CS:GO Project: the grid the "Float" sort draws in place of the native
   InventoryItemList (see CsFloatSort.Show in scripts/common/cs_floatsort.js).
   The box itself is set inline by the script; this only mirrors it for the
   aspect ratios the native list adjusts its padding for. */
.AspectRatio16x10 .cs-float-list
{
	padding: 32px 50px;
}

.AspectRatio4x3 .cs-float-list
{
	padding: 32px 24px;
}
"""


def patch_list_css(css):
    return css.rstrip('\r\n') + LIST_CSS


def patch_inventory_xml(xml):
    return replace_once(xml,
                        '\t\t<include src="file://{resources}/scripts/mainmenu_inventory.js" />\n',
                        FLOATSORT_INCLUDE + '\t\t<include src="file://{resources}/scripts/mainmenu_inventory.js" />\n',
                        'mainmenu_inventory.xml')


def patch_crafting_xml(xml):
    return replace_once(xml,
                        '\t\t<include src="file://{resources}/scripts/crafting.js" />\n',
                        FLOATSORT_INCLUDE + '\t\t<include src="file://{resources}/scripts/crafting.js" />\n',
                        'crafting.xml')


# Adds the float sort to the inventory.
def patch_inventory_js(js):
    js = replace_once(js,
                      "\t\t\t\tnewEntry.text = $.Localize('#'+sort);\n"
                      "\t\t\t\telDropdown.AddOption(newEntry);\n"
                      "\t\t\t}\n",
                      "\t\t\t\tnewEntry.text = $.Localize('#'+sort);\n"
                      "\t\t\t\telDropdown.AddOption(newEntry);\n"
                      "\t\t\t}\n"
                      "\n"
                      "\t\t\t// CS:GO Project: the one sort the native side does not have.\n"
                      "\t\t\tCsFloatSort.AddOption( elDropdown, elDropdownParent );\n",
                      'mainmenu_inventory.js')
    js = replace_once(js,
                      "\t\t$.DispatchEvent('SetInventoryFilter',\n"
                      "\t\t\telListerToUpdate,\n"
                      "\t\t\tcategory,\n"
                      "\t\t\tsubCategory,\n"
                      "\t\t\t'any',\n"
                      "\t\t\tsortString,\n"
                      "\t\t\tcapabilityFilter,\n"
                      "\t\t\t''               \n"
                      "\t\t);\n"
                      "\n"
                      "\t\t_ShowHideNoItemsMessage( elListerToUpdate, capabilityFilter );\n",
                      "\t\t// CS:GO Project: 'Float' is not a sort the native lister knows.\n"
                      "\t\t// The native list is filled (newest first) for its count and its\n"
                      "\t\t// empty-list message, then hidden behind a grid CsFloatSort sorts\n"
                      "\t\t// itself. Any other sort puts it back.\n"
                      "\t\tvar bFloatSort = ( sortString === CsFloatSort.SORT_ID );\n"
                      "\t\t$.DispatchEvent('SetInventoryFilter',\n"
                      "\t\t\telListerToUpdate,\n"
                      "\t\t\tcategory,\n"
                      "\t\t\tsubCategory,\n"
                      "\t\t\t'any',\n"
                      "\t\t\tbFloatSort ? 'inv_sort_age' : sortString,\n"
                      "\t\t\tcapabilityFilter,\n"
                      "\t\t\t''               \n"
                      "\t\t);\n"
                      "\n"
                      "\t\t_ShowHideNoItemsMessage( elListerToUpdate, capabilityFilter );\n"
                      "\t\tif ( bFloatSort )\n"
                      "\t\t\tCsFloatSort.Show( elListerToUpdate, category, subCategory, capabilityFilter, { padding: '32px 94px', contextMenuFilter: '' } );\n"
                      "\t\telse\n"
                      "\t\t\tCsFloatSort.Hide( elListerToUpdate );\n",
                      'mainmenu_inventory.js')
    return js


# Adds the float sort to the trade-up page.
def patch_crafting_js(js):
    js = replace_once(js,
                      "\t\t\tnewEntry.text = $.Localize( '#' + sort );\n"
                      "\t\t\telDropdown.AddOption( newEntry );\n"
                      "\t\t}\n",
                      "\t\t\tnewEntry.text = $.Localize( '#' + sort );\n"
                      "\t\t\telDropdown.AddOption( newEntry );\n"
                      "\t\t}\n"
                      "\n"
                      "\t\t// CS:GO Project: the one sort the native side does not have.\n"
                      "\t\tCsFloatSort.AddOption( elDropdown, elDropdown );\n",
                      'crafting.js')
    js = replace_once(js,
                      "        $.DispatchEvent( 'SetInventoryFilter',\n"
                      "            $( '#Crafting-Items' ),\n"
                      "            'inv_group_equipment',\n"
                      "            'any',\n"
                      "            'any',\n"
                      "            sortType,\n"
                      "            'recipe',                                 \n"
                      "            ''               \n"
                      "        );\n"
                      "    }\n",
                      "        // CS:GO Project: 'Float' is drawn by CsFloatSort over the native\n"
                      "        // list (see mainmenu_inventory.js for the same arrangement).\n"
                      "        var bFloatSort = ( sortType === CsFloatSort.SORT_ID );\n"
                      "        $.DispatchEvent( 'SetInventoryFilter',\n"
                      "            $( '#Crafting-Items' ),\n"
                      "            'inv_group_equipment',\n"
                      "            'any',\n"
                      "            'any',\n"
                      "            bFloatSort ? 'inv_sort_age' : sortType,\n"
                      "            'recipe',                                 \n"
                      "            ''               \n"
                      "        );\n"
                      "        if ( bFloatSort )\n"
                      "            CsFloatSort.Show( $( '#Crafting-Items' ), 'inv_group_equipment', 'any', 'recipe', { padding: '32px 94px', contextMenuFilter: 'tradeup_items' } );\n"
                      "        else\n"
                      "            CsFloatSort.Hide( $( '#Crafting-Items' ) );\n"
                      "    }\n",
                      'crafting.js')
    return js


BUYMENU_JS = r"""
var BuyMenuRefundBadges = ( function() {

    // --- CS:GO Project: refund on the wedge ---------------------------------
    // Puts the refund offer where CS2 puts it: on the buy wheel wedge of the
    // item itself, as a "REFUND $x" button under its price. The wheel is
    // native -- it rebuilds its wedges whenever a category opens, decides the
    // wedge under the mouse itself, and a button dropped INSIDE a wedge never
    // gets the click (that was the first attempt). So the badges live in
    // their own layer laid over the wheel: a full-screen panel that lets
    // input through everywhere except the badges themselves. Each tick of the
    // poll that reads cs_refund, every badge is moved to sit under the
    // textbox of its wedge, from the wedge's on-screen position. Clicking a
    // badge sends `buy refund <slot>`; the rest of the wedge -- with Ctrl
    // held, buying for a teammate -- is the native wedge's, untouched.
    //
    // A wedge is matched to a refundable purchase by its loadout position:
    // the wheel buys with `buy unused <loadout_pos>` and the server records
    // that number as the purchase's slot, so it is the same number on both
    // sides.

    var LAYER_ID = 'RefundBadgeLayer';
    var BADGE_WIDTH = 110;     // matches .refund-badge in buymenu.css
    var BADGE_GAP = 3;         // px under the price

    var m_offers = {};         // slot -> { name, price }, from cs_refund
    var m_badges = {};         // slot -> badge panel in the layer
    // 7 Oct 2026: starts as true, so the [refund] layer/wedge debug lines below
    // are no longer printed. They went to every player's console each time the
    // buy menu loaded (seven lines, usually "Infinity" and "-1" because the
    // menu was not open yet). Set it to false again to get them back.
    var m_saidProbe = true;

    var _Parse = function( raw )
    {
        var offers = {};
        if ( !raw )
            return offers;
        raw.split( ',' ).forEach( function( entry ) {
            var parts = entry.split( ':' );
            if ( parts.length < 3 )
                return;
            offers[ parts[ 0 ] ] = { name: parts[ 1 ], price: parts[ 2 ] };
        } );
        return offers;
    };

    var _SlotOf = function( elWedge )
    {
        var el = elWedge;
        for ( var depth = 0; el && depth < 4; depth++ )
        {
            var pos = el.GetAttributeString( 'loadout_pos', '' );
            if ( pos !== '' )
                return pos;
            el = el.GetParent();
        }
        return '';
    };

    var _IsShown = function( el )
    {
        for ( var depth = 0; el && depth < 12; depth++ )
        {
            if ( el.visible === false || el.BHasClass( 'Hidden' ) )
                return false;
            el = el.GetParent();
        }
        return true;
    };

    // 7 Oct 2026 (speed): the layer is remembered. It used to be searched for
    // through the whole buy menu several times on every poll.
    var m_elLayer = null;
    var _Layer = function()
    {
        if ( m_elLayer && m_elLayer.IsValid() )
            return m_elLayer;
        var cp = $.GetContextPanel();
        var elLayer = cp.FindChildTraverse( LAYER_ID );
        if ( elLayer && elLayer.IsValid() )
        {
            m_elLayer = elLayer;
            return elLayer;
        }

        // The strip's parent is the full-screen panel (flow-children: none),
        // so a 100% layer at position 0 covers exactly the buy menu.
        var elStrip = cp.FindChildTraverse( 'RefundStrip' );
        var elParent = elStrip ? elStrip.GetParent() : null;
        if ( !elParent )
            return null;
        if ( elStrip )
            elStrip.visible = false;

        elLayer = $.CreatePanel( 'Panel', elParent, LAYER_ID, { class: 'refund-badge-layer' } );
        elLayer.hittest = false;
        elLayer.hittestchildren = true;
        m_elLayer = elLayer;
        return elLayer;
    };

    // 7 Oct 2026 (speed): a panel's place is only written when it has changed.
    // The badges, the dropped weapons list and the grid were all given the
    // same place again ten times a second. Kept by panel id; forgotten when a
    // panel is made again or moved to another parent, and all of them when
    // the buy menu is opened, so the first poll of an open menu always writes.
    var m_positions = {};
    var _SetPos = function( el, value )
    {
        var key = el.id;
        if ( m_positions[ key ] === value )
            return;
        m_positions[ key ] = value;
        el.style.position = value;
    };
    var _ForgetPos = function( id )
    {
        delete m_positions[ id ];
    };

    // 7 Oct 2026 (speed): is the buy menu on screen? The poll used to do all
    // of its work ten times a second for the whole match, open or not. Now,
    // while the game has the menu hidden, the work is done only on every
    // tenth poll (once a second), which keeps everything nearly up to date
    // for the moment it opens, and is the safety net should this build not
    // report "hidden" the way it is read here. Open, nothing has changed.
    var m_idlePolls = 0;
    var m_wasShowing = false;
    var _Showing = function()
    {
        var hidden = false;
        try
        {
            hidden = ( $.GetContextPanel().visible === false );
        }
        catch ( e ) {}
        if ( !hidden )
        {
            if ( !m_wasShowing )
                m_positions = {};
            m_wasShowing = true;
            m_idlePolls = 0;
            return true;
        }
        m_wasShowing = false;
        m_idlePolls++;
        if ( m_idlePolls >= 10 )
        {
            m_idlePolls = 0;
            return true;
        }
        return false;
    };

    // A small box centred under the wedge's price.
    var _Place = function( elBadge, elWedge, elBox, elLayer )
    {
        var sx = elLayer.actualuiscale_x || 1;
        var sy = elLayer.actualuiscale_y || sx;
        var elPrice = elWedge.FindChildTraverse( 'ItemPrice' ) || elBox;
        var price = elPrice.GetPositionWithinWindow();
        var origin = elLayer.GetPositionWithinWindow();
        var w = elPrice.actuallayoutwidth / sx;
        var h = elPrice.actuallayoutheight / sy;
        var x = ( price.x - origin.x ) / sx + ( w - BADGE_WIDTH ) / 2;
        var y = ( price.y - origin.y ) / sy + h + BADGE_GAP;
        _SetPos( elBadge, Math.round( x ) + 'px ' + Math.round( y ) + 'px 0px' );
    };

    var _MakeBadge = function( elLayer, slot, text )
    {
        _ForgetPos( 'RefundBadge_' + slot );
        var elBadge = $.CreatePanel( 'Button', elLayer, 'RefundBadge_' + slot, { class: 'refund-badge' } );
        elBadge.hittest = true;
        var elLabel = $.CreatePanel( 'Label', elBadge, 'RefundBadgeText', { class: 'refund-badge__text' } );
        elLabel.text = text;
        elBadge.SetPanelEvent( 'onactivate', function() {
            $.DispatchEvent( 'PlaySoundEffect', 'buymenu_select', 'MOUSE' );
            GameInterfaceAPI.ConsoleCommand( 'buy refund ' + slot );
        } );
        return elBadge;
    };

    var _Probe = function( wedges, elLayer )
    {
        if ( m_saidProbe || wedges.length === 0 )
            return;
        m_saidProbe = true;
        var origin = elLayer.GetPositionWithinWindow();
        $.Msg( '[refund] layer at ' + origin.x + ',' + origin.y + ' scale ' + elLayer.actualuiscale_x + '\n' );
        for ( var i = 0; i < Math.min( wedges.length, 6 ); i++ )
        {
            var el = wedges[ i ];
            var elName = el.FindChildTraverse( 'ItemName' );
            var elBox = elName ? elName.GetParent() : null;
            var pos = elBox ? elBox.GetPositionWithinWindow() : { x: -1, y: -1 };
            $.Msg( '[refund] wedge ' + i + ' slot=' + _SlotOf( el ) + ' name=' + ( elName ? elName.text : '?' ) +
                ' box=' + pos.x + ',' + pos.y + ( elBox ? ' ' + elBox.actuallayoutwidth + 'x' + elBox.actuallayoutheight : '' ) + '\n' );
        }
    };

    var _Decorate = function()
    {
        var elLayer = _Layer();
        if ( !elLayer )
            return;

        var elContainer = $.GetContextPanel().FindChildTraverse( 'BuyWheelContainer' );
        var wedges = elContainer ? elContainer.FindChildrenWithClassTraverse( 'buywheel-button' ) : [];
        _Probe( wedges, elLayer );

        var wanted = {};
        for ( var i = 0; i < wedges.length; i++ )
        {
            var elWedge = wedges[ i ];
            var elName = elWedge.FindChildTraverse( 'ItemName' );
            var elBox = elName ? elName.GetParent() : null;   // the textbox the price sits in
            if ( !elBox )
                continue;   // a category wedge
            var slot = _SlotOf( elWedge );
            var offer = slot !== '' ? m_offers[ slot ] : undefined;
            var refundable = !!offer && _IsShown( elWedge );
            elWedge.SetHasClass( 'buywheel-button--refundable', refundable );
            if ( !refundable )
                continue;

            var text = 'REFUND $' + offer.price;
            var elBadge = m_badges[ slot ];
            if ( elBadge && !elBadge.IsValid() )
                elBadge = undefined;
            if ( !elBadge )
            {
                elBadge = _MakeBadge( elLayer, slot, text );
                m_badges[ slot ] = elBadge;
            }
            else
            {
                var elText = elBadge.FindChild( 'RefundBadgeText' );
                if ( elText && elText.text !== text )
                    elText.text = text;
            }
            _Place( elBadge, elWedge, elBox, elLayer );
            wanted[ slot ] = true;
        }

        for ( var key in m_badges )
        {
            if ( wanted[ key ] )
                continue;
            var elOld = m_badges[ key ];
            if ( elOld && elOld.IsValid() )
                elOld.DeleteAsync( 0.0 );
            delete m_badges[ key ];
        }
    };

    var _Update = function( raw )
    {
        m_offers = _Parse( raw );
    };

    return { Update: _Update, Decorate: _Decorate, Layer: _Layer, Showing: _Showing, SetPos: _SetPos, ForgetPos: _ForgetPos };
} )();
"""

BUYMENU_GROUND_JS = r"""
var BuyMenuGround = ( function() {

    // --- CS:GO Project: weapons on the ground -------------------------------
    // CS2's list of what you and your teammates dropped in spawn, to the right
    // of the wheel. The server side (the GC's "ground pickup" in refund.cpp)
    // sends it as the cs_ground cvar, nearest first, one entry per weapon:
    // "entity:shortname:itemdef:mine:dropper". Clicking a row sends
    // `buy pickup <entity>`; the server checks everything again (buy zone, buy
    // time, your team, still on the floor) before it hands anything over, so
    // this list is only ever a menu, never the rule.
    //
    // The panel lives in the refund badges' layer, so it takes clicks the
    // same way the badges do and leaves the wheel's own input alone. It is
    // moved beside the wheel on every poll, because the wheel's size and
    // place depend on the screen.

    var PANEL_ID = 'GroundPanel';
    var GAP = 28;              // px between the wheel and the list
    var TOP = 40;              // px down from the top of the wheel
    var ROWS_PER_COLUMN = 6;

    var m_last = null;
    var m_count = 0;

    // Which weapon slot an item goes in, so a swap can bring the gun it
    // replaces into the player's hands first: the server cannot switch
    // weapons, only the player's own input can, and it can only drop the
    // gun that is in their hands.
    var PISTOLS = [ 'deagle', 'elite', 'fiveseven', 'glock', 'tec9', 'hkp2000', 'p250', 'usp_silencer', 'cz75a', 'revolver' ];
    var OTHERS = [ 'flashbang', 'hegrenade', 'smokegrenade', 'molotov', 'decoy', 'incgrenade', 'tagrenade', 'taser' ];
    var _SlotCommand = function( name )
    {
        if ( PISTOLS.indexOf( name ) >= 0 )
            return 'slot2';
        if ( OTHERS.indexOf( name ) >= 0 )
            return '';
        return 'slot1';
    };

    var _Parse = function( raw )
    {
        var list = [];
        if ( !raw )
            return list;
        raw.split( ',' ).forEach( function( entry ) {
            var parts = entry.split( ':' );
            if ( parts.length < 5 || !/^[0-9]+$/.test( parts[ 0 ] ) || !/^[a-z0-9_]+$/.test( parts[ 1 ] ) )
                return;
            var count = parts.length > 5 ? parseInt( parts[ 5 ], 10 ) : 1;
            list.push( { ent: parts[ 0 ], name: parts[ 1 ], def: parseInt( parts[ 2 ], 10 ),
                         mine: parts[ 3 ] === '1', dropper: parseInt( parts[ 4 ], 10 ),
                         count: count > 1 ? count : 1 } );
        } );
        return list;
    };

    // "AK-47" from the item definition, as the rest of the game names it
    var _ItemName = function( entry )
    {
        try
        {
            var id = InventoryAPI.GetFauxItemIDFromDefAndPaintIndex( entry.def, 0 );
            var name = InventoryAPI.GetItemName( id );
            if ( name )
                return name;
        }
        catch ( e ) {}
        return entry.name.toUpperCase();
    };

    var _WhoDropped = function( entry )
    {
        if ( entry.mine )
            return 'Yours';
        // several of the same weapon from different players share one row
        if ( !entry.dropper )
            return 'Team';
        try
        {
            var xuid = GameStateAPI.GetPlayerXuidStringFromEntIndex( entry.dropper );
            if ( xuid && xuid !== '0' )
            {
                var name = GameStateAPI.GetPlayerName( xuid );
                if ( name )
                    return name;
            }
        }
        catch ( e ) {}
        return 'Teammate';
    };

    var _Panel = function()
    {
        var elLayer = BuyMenuRefundBadges.Layer();
        if ( !elLayer )
            return null;

        // FindChildTraverse: the grid moves the list into its own area
        var elPanel = elLayer.FindChildTraverse( PANEL_ID );
        if ( elPanel && elPanel.IsValid() )
            return elPanel;

        BuyMenuRefundBadges.ForgetPos( PANEL_ID );
        elPanel = $.CreatePanel( 'Panel', elLayer, PANEL_ID, { class: 'ground-panel' } );
        elPanel.hittest = false;
        elPanel.hittestchildren = true;
        var elTitle = $.CreatePanel( 'Label', elPanel, 'GroundTitle', { class: 'ground-panel__title' } );
        elTitle.text = 'DROPPED IN SPAWN';
        var elHint = $.CreatePanel( 'Label', elPanel, 'GroundHint', { class: 'ground-panel__hint' } );
        elHint.text = 'Click one to pick it up';
        $.CreatePanel( 'Panel', elPanel, 'GroundList', { class: 'ground-panel__list' } );
        elPanel.visible = false;
        return elPanel;
    };

    var _MakeRow = function( elList, entry )
    {
        var elRow = $.CreatePanel( 'Button', elList, 'GroundRow_' + entry.ent, { class: 'ground-row' } );
        elRow.hittest = true;

        // the wheel's own icons keep their shape; so do these
        var elIcon = $.CreatePanel( 'Image', elRow, '', { class: 'ground-row__icon', scaling: 'stretch-to-fit-preserve-aspect' } );
        elIcon.SetImage( 'file://{images}/icons/equipment/' + entry.name + '.svg' );

        var elText = $.CreatePanel( 'Panel', elRow, '', { class: 'ground-row__text' } );
        var elName = $.CreatePanel( 'Label', elText, '', { class: 'ground-row__name' } );
        elName.text = _ItemName( entry );
        var elWho = $.CreatePanel( 'Label', elText, '', { class: 'ground-row__who' } );
        elWho.text = _WhoDropped( entry );
        elRow.SetHasClass( 'ground-row--mine', entry.mine );

        // "x3" when the row stands for several of the same weapon
        if ( entry.count > 1 )
        {
            var elCount = $.CreatePanel( 'Label', elRow, '', { class: 'ground-row__count' } );
            elCount.text = 'x' + entry.count;
        }

        var ent = entry.ent;
        var slot = _SlotCommand( entry.name );
        elRow.SetPanelEvent( 'onactivate', function() {
            $.DispatchEvent( 'PlaySoundEffect', 'buymenu_select', 'MOUSE' );
            if ( slot === '' )
            {
                GameInterfaceAPI.ConsoleCommand( 'buy pickup ' + ent );
                return;
            }
            // switch to the slot first, then ask; the switch travels with the
            // next movement packet, which always reaches the server before a
            // command sent after it
            GameInterfaceAPI.ConsoleCommand( slot );
            $.Schedule( 0.15, function() { GameInterfaceAPI.ConsoleCommand( 'buy pickup ' + ent ); } );
        } );
    };

    var _Update = function( raw )
    {
        if ( raw === m_last )
            return;
        m_last = raw;

        var elPanel = _Panel();
        if ( !elPanel )
        {
            m_last = null;   // no layer yet: build it on the next poll
            return;
        }

        var elList = elPanel.FindChild( 'GroundList' );
        elList.RemoveAndDeleteChildren();

        // Six rows to a column; a seventh starts a second column beside the
        // first, so a long list widens the panel instead of running off it.
        var list = _Parse( raw );
        var elColumn = null;
        list.forEach( function( entry, i ) {
            if ( i % ROWS_PER_COLUMN === 0 )
                elColumn = $.CreatePanel( 'Panel', elList, 'GroundColumn' + ( i / ROWS_PER_COLUMN ), { class: 'ground-panel__column' } );
            _MakeRow( elColumn, entry );
        } );
        m_count = list.length;
        elPanel.visible = m_count > 0;
    };

    // Beside the wheel's right edge, level with its top, so it grows
    // downwards as weapons are added instead of jumping about. The team's
    // equipment list sits under the wheel on the other side, so a full 5v5
    // list never runs into it.
    var _Place = function()
    {
        if ( m_count === 0 )
            return;

        var elLayer = BuyMenuRefundBadges.Layer();
        var elPanel = elLayer ? elLayer.FindChildTraverse( PANEL_ID ) : null;
        var elWheel = $.GetContextPanel().FindChildTraverse( 'BuyWheelContainer' );
        if ( !elPanel || !elWheel )
            return;

        // while the grid is showing it places the list itself (BuyMenuGrid)
        var elParent = elPanel.GetParent();
        if ( elParent && elParent.id === 'BuyGridArea' )
            return;

        var sx = elLayer.actualuiscale_x || 1;
        var sy = elLayer.actualuiscale_y || sx;
        var wheel = elWheel.GetPositionWithinWindow();
        var origin = elLayer.GetPositionWithinWindow();
        var wheelW = elWheel.actuallayoutwidth / sx;

        var x = ( wheel.x - origin.x ) / sx + wheelW + GAP;
        var y = ( wheel.y - origin.y ) / sy + TOP;

        // never off the right edge on a narrow screen
        var layerW = elLayer.actuallayoutwidth / sx;
        var panelW = elPanel.actuallayoutwidth / sx;
        if ( layerW > 0 && panelW > 0 )
            x = Math.max( 0, Math.min( x, layerW - panelW - 8 ) );

        BuyMenuRefundBadges.SetPos( elPanel, Math.round( x ) + 'px ' + Math.round( y ) + 'px 0px' );
    };

    return { Update: _Update, Place: _Place };
} )();
"""

BUYMENU_GROUND_POLL = r"""        // CS:GO Project: the ground list (BuyMenuGround), in its own try so a
        // client that has not been sent cs_ground yet still gets its refunds
        try
        {
            var ground = GameInterfaceAPI.GetSettingString( 'cs_ground' );
            BuyMenuGround.Update( typeof ground === 'string' ? ground : '' );
            BuyMenuGround.Place();
        }
        catch ( e ) {}

"""

BUYMENU_GROUND_CSS = r"""

/* CS:GO Project: the weapons you and your teammates dropped in spawn,
   beside the wheel (BuyMenuGround in buymenu.js). It sits over the
   character model, so it is solid rather than see-through, with bright
   text, and lights up in the CS:GO Project blue on hover. */
.ground-panel
{
	width: fit-children;
	height: fit-children;
	flow-children: down;
	position: 0px 0px 0px;
	padding: 12px;
	border-radius: 4px;
	background-color: #0d1117f5;
	border: 1px solid #4e82ff59;
	box-shadow: #000000cc 0px 4px 16px 0px;
}

.ground-panel__title
{
	font-family: Stratum2, 'Arial Unicode MS';
	font-size: 16px;
	font-weight: bold;
	letter-spacing: 1px;
	color: #ffffff;
}

.ground-panel__hint
{
	font-family: Stratum2, 'Arial Unicode MS';
	font-size: 13px;
	color: #9aa4b2;
	margin-bottom: 10px;
}

.ground-panel__list
{
	width: fit-children;
	height: fit-children;
	flow-children: right;
}

/* six rows each; a second one appears beside the first for a long list */
.ground-panel__column
{
	width: 276px;
	height: fit-children;
	flow-children: down;
	margin-right: 8px;
}

.ground-row
{
	width: 100%;
	height: 54px;
	flow-children: right;
	margin-bottom: 6px;
	padding: 6px 10px;
	border-radius: 3px;
	background-color: #1c222c;
	border: 1px solid #ffffff24;
	transition-property: background-color, border;
	transition-duration: 0.1s;
}

.ground-row:hover
{
	background-color: #24406f;
	border: 1px solid #4e82ff;
}

.ground-row:active
{
	background-color: #2f5596;
}

.ground-row__icon
{
	width: 84px;
	height: 30px;
	vertical-align: center;
	margin-right: 12px;
}

.ground-row__text
{
	width: fill-parent-flow( 1 );
	height: fit-children;
	flow-children: down;
	vertical-align: center;
}

.ground-row__name
{
	font-family: Stratum2, 'Arial Unicode MS';
	font-size: 19px;
	font-weight: bold;
	color: #ffffff;
	text-overflow: shrink;
}

.ground-row__who
{
	font-family: Stratum2, 'Arial Unicode MS';
	font-size: 14px;
	color: #b8c2d0;
	text-overflow: ellipsis;
}

.ground-row__count
{
	font-family: Stratum2, 'Arial Unicode MS';
	font-size: 20px;
	font-weight: bold;
	color: #7fa6ff;
	vertical-align: center;
	margin-left: 8px;
}

.ground-row--mine .ground-row__who
{
	color: #7fa6ff;
	font-weight: bold;
}
"""

BUYMENU_CSS = r"""

/* CS:GO Project: the refund button on a purchased item's wedge. Badges
   live in their own layer over the wheel (see BuyMenuRefundBadges in
   buymenu.js) and are placed under the price of their wedge every tick, so
   they land where the eye already is when reading the wedge. The layer lets
   input through everywhere but the badges. */
.refund-badge-layer
{
	width: 100%;
	height: 100%;
	flow-children: none;
	position: 0px 0px 0px;
	z-index: 60;
}

.refund-badge
{
	width: 110px;
	height: 20px;
	flow-children: none;
	border-radius: 2px;
	background-color: #0b0d10b0;
	border: 1px solid #ffffff1a;
	transition-property: background-color, border;
	transition-duration: 0.1s;
}

.refund-badge:hover
{
	background-color: #1a1e24e0;
	border: 1px solid #ffffff40;
}

.refund-badge:active
{
	background-color: #2a2f38f0;
}

/* Set like the wedge's own labels: the price's face, one step smaller, in
   the muted grey the wedge uses for the item name, lighting up on hover. */
.refund-badge__text
{
	font-family: Stratum2, 'Arial Unicode MS';
	font-size: 13px;
	font-weight: bold;
	letter-spacing: 1px;
	color: #c9c7c7;
	text-overflow: noclip;
	horizontal-align: center;
	vertical-align: center;
	transition-property: color;
	transition-duration: 0.1s;
}

.refund-badge:hover .refund-badge__text
{
	color: #ffffff;
}

/* The old top-left refund list: replaced by the badges. */
.refund-strip
{
	visibility: collapse;
}
"""


def patch_buymenu_js(js):
    # A code.pbin straight from the game has no refund script yet.
    js = pbin_buymenu_base.add_refund_base(js)
    # 7 Oct 2026: the refund script already in the archive prints "[refund] js"
    # and "[refund] ui ..." (or "[refund] no cvar") to every player's console
    # each time the buy menu loads. They were debug lines; take them out. Each
    # is removed only if it is there exactly once, so an archive without them
    # still patches.
    for debug_line, replacement in (
            ("    $.Msg('[refund] js\\n');\n", ""),
            ("            if ( !m_said ) { m_said = true; $.Msg('[refund] ui '+raw+'\\n'); }\n", ""),
            ("            if ( !m_said ) { m_said = true; $.Msg('[refund] no cvar\\n'); }\n",
             "            // the cvar does not exist until the server sends it\n")):
        if js.count(debug_line) == 1:
            js = js.replace(debug_line, replacement)
    # The refund poll feeds the badges instead of the strip, and re-places
    # them every tick because the native wheel rebuilds and moves its wedges.
    js = replace_once(js,
                      "            if ( raw !== m_last ) { m_last = raw; _Rebuild( raw ); }\n",
                      "            if ( raw !== m_last ) { m_last = raw; BuyMenuRefundBadges.Update( raw ); }\n"
                      "            // 7 Oct 2026 (speed): the wheel's badges are hidden while the grid\n"
                      "            // is showing (its tiles carry their own), so they are left alone then\n"
                      "            if ( !BuyMenuGrid.IsOn() )\n"
                      "                BuyMenuRefundBadges.Decorate();\n",
                      'buymenu.js')
    # 7 Oct 2026 (speed): nothing is done while the buy menu is closed, apart
    # from every tenth poll (see BuyMenuRefundBadges.Showing).
    js = replace_once(js,
                      "    var _Poll = function()\n"
                      "    {\n",
                      "    var _Poll = function()\n"
                      "    {\n"
                      "        var showing = true;\n"
                      "        try { showing = BuyMenuRefundBadges.Showing(); } catch ( e ) {}\n"
                      "        if ( !showing )\n"
                      "        {\n"
                      "            $.Schedule( 0.1, _Poll );\n"
                      "            return;\n"
                      "        }\n"
                      "\n",
                      'buymenu.js')
    js = replace_once(js,
                      "        $.Schedule( 0.25, _Poll );\n",
                      BUYMENU_GROUND_POLL + BUYMENU_GRID_POLL + "        $.Schedule( 0.1, _Poll );\n",
                      'buymenu.js')
    js = replace_once(js,
                      "( function ()\n{\n    $.RegisterForUnhandledEvent( \"BuyMenu_UpdateCharacter\", BuyMenu.UpdateCharacter );\n",
                      BUYMENU_JS + BUYMENU_GROUND_JS + BUYMENU_GRID_JS + "\n( function ()\n{\n    $.RegisterForUnhandledEvent( \"BuyMenu_UpdateCharacter\", BuyMenu.UpdateCharacter );\n",
                      'buymenu.js')
    return js


# 7 Oct 2026: the three "transition-property: background-color, border;" lines
# in the style sheets above (.refund-badge, .ground-row, .buy-grid__tile) used
# to say "background-color, border-color". The game does not know border-color
# there and threw the whole line away, with a "Parsing error on buymenu.css"
# line in every player's console. Its own style sheets name it "border".
def patch_buymenu_css(css):
    # 7 Oct 2026: the same mistake is once in the style sheet already in the
    # archive (.refund-strip__item, the old refund list). Put right only if
    # it is there exactly once, so an archive without it still patches.
    base_line = '\ttransition-property: background-color, border-color;\n'
    if css.count(base_line) == 1:
        css = css.replace(base_line, '\ttransition-property: background-color, border;\n')
    return css.rstrip('\r\n') + BUYMENU_CSS + BUYMENU_GROUND_CSS + BUYMENU_GRID_CSS


# Adds the float to an item's right click menu.
def patch_context_menu_js(js):
    return replace_once(js,
                        "\t\tvar validEntries = ItemContextEntires.FilterEntries( populateFilterText );\n",
                        "\t\tvar validEntries = ItemContextEntires.FilterEntries( populateFilterText );\n"
                        "\t\t// CS:GO Project: what this menu was asked about, for the console.\n"
                        "\t\t// 7 Oct 2026: only with `setinfo cs_tilefloat 2`; it used to print on\n"
                        "\t\t// every right click of an item, in every player's console.\n"
                        "\t\tvar csMenuVerbose = false;\n"
                        "\t\ttry { csMenuVerbose = GameInterfaceAPI.GetSettingString( 'cs_tilefloat' ) === '2'; } catch ( e ) {}\n"
                        "\t\ttry\n"
                        "\t\t{\n"
                        "\t\t\tif ( csMenuVerbose )\n"
                        "\t\t\t$.Msg( '[tilefloat] menu id=' + id + ' filter=' + populateFilterText + ' entries=' + validEntries.length +\n"
                        "\t\t\t\t' deletable=' + InventoryAPI.IsDeletable( id ) + ' marketable=' + InventoryAPI.IsPotentiallyMarketable( id ) + ' name=' + InventoryAPI.GetItemName( id ) + '\\n' );\n"
                        "\t\t}\n"
                        "\t\tcatch ( e )\n"
                        "\t\t{\n"
                        "\t\t\t$.Msg( '[tilefloat] menu probe failed: ' + e + '\\n' );\n"
                        "\t\t}\n",
                        'context_menu_inventory_item.js')


BUYMENU_GRID_JS = r"""
var BuyMenuGrid = ( function() {

    // --- CS:GO Project: the CS2 style grid ----------------------------------
    // Every item on one screen, in columns, bought with one click, in place of
    // the wheel's two clicks. The wheel is native and cannot be rearranged, so
    // it is left exactly as it is and made invisible; the grid is this
    // script's own panel, laid over it in the refund badges' layer.
    //
    // WHAT IT SHOWS. For each buy slot the game has (pistols secondary0-5,
    // SMGs smg0-5, rifles rifle0-5, heavy heavy0-5, grenades grenade0-5,
    // equipment0-5) it asks the loadout which item this player has there for
    // their team, so an M4A1-S or a CZ75 shows where the player equipped it,
    // exactly as on the wheel. The price is the game's own for that slot.
    //
    // HOW IT BUYS. `buy unused <loadout position>`, the same command the
    // wheel sends, so the server, the refund and the ground list all see a
    // grid purchase as an ordinary one. A refundable purchase shows its
    // REFUND button on its own tile.
    //
    // THE SWITCH. On unless the cs_buygrid cvar says 0 (`setinfo cs_buygrid
    // 0` in the console brings the wheel back at once). The number keys still
    // drive the wheel underneath, so b-4-2 buys what it always bought.
    //
    // BUYING FOR A TEAMMATE. Holding the donate key (Ctrl unless the player
    // changed cl_buywheel_donate_key) and clicking a tile sends `buy unused
    // <position> unused2`, the very command the wheel sends with the key
    // held, so the game drops the weapon in front of the buyer as it always
    // did. The script cannot read the keyboard; it reads the game's own
    // "buying for a teammate" hint label, which the game un-hides for exactly
    // as long as the key is down.
    //
    // WHO ALREADY HAS IT. The server's GC sends `setinfo cs_team` listing what
    // each living teammate carries ("player:item.item;player:..."; see
    // refund.cpp, "Team items for the buy menu"). Each tile shows one dot per
    // teammate carrying that item, top right, in that teammate's colour.
    //
    // WHAT YOU ALREADY HAVE. The GC also sends `setinfo cs_own` with the
    // player's own items in the same tokens ("item.item.k"). Those tiles are
    // greyed out and say OWNED where the price was. The GC leaves out what is
    // still worth buying (a first flashbang, worn armour). When the player
    // carries as many grenades as the server allows (four), the GC adds the
    // token "g": every grenade tile is then greyed, and the ones the player
    // does not already own say FULL, because no grenade can be bought. A
    // greyed tile can
    // still be clicked, and nothing is greyed while the donate key is held,
    // because buying a second one for a teammate is a real purchase.
    //
    // Not here yet: the weapon stats panel on the right follows the wheel's
    // hover, so it does not change as the mouse moves over the grid.

    var PANEL_ID = 'BuyGrid';
    var AREA_ID = 'BuyGridArea';
    var GRID_WIDTH = 846;      // matches .buy-grid in buymenu.css
    var GROUND_GAP = 16;

    var COLUMNS = [
        { title: 'EQUIPMENT', prefix: 'equipment', base: 32 },
        { title: 'PISTOLS',   prefix: 'secondary', base: 2 },
        { title: 'SMGS',      prefix: 'smg',       base: 8 },
        { title: 'HEAVY',     prefix: 'heavy',     base: 20 },
        { title: 'RIFLES',    prefix: 'rifle',     base: 14 },
        { title: 'GRENADES',  prefix: 'grenade',   base: 26 }
    ];
    var SKIP = [ 'heavyassaultsuit', 'cutters', 'shield' ];

    var m_signature = null;
    var m_tiles = [];          // { pos, price, el, elRefundText }
    var m_offers = {};
    var m_refundClickAt = 0;
    var m_said = false;
    var m_saidError = false;
    var m_nextCollect = 0;
    var m_elHint = null;
    // 7 Oct 2026 (speed): see _Refresh, _Tick and _Off
    var m_on = false;          // the grid is showing in place of the wheel
    var m_offersRaw = null;    // the cs_refund text m_offers was read from
    var m_teamRaw = null;      // the cs_team text m_holders was read from
    var m_teamAt = 0;          // when m_holders is read again regardless
    var m_holders = {};
    var m_holdersVersion = 0;
    var m_ownRaw = null;       // the cs_own text m_own was read from
    var m_own = {};
    var m_refreshKey = null;   // what the tiles were last drawn from
    var m_elGround = null;     // the dropped weapons list's panel
    var MATE_DEFAULT_COLOUR = '#c9c7c7';   // game modes with no teammate colours

    // True while the donate key is held: the game shows its hint label then.
    var _Donating = function()
    {
        try
        {
            if ( !m_elHint || !m_elHint.IsValid() )
                m_elHint = $.GetContextPanel().FindChildTraverse( 'BuyForTeammateHintLabel' );
            return !!m_elHint && m_elHint.IsValid() && !m_elHint.BHasClass( 'Hidden' );
        }
        catch ( e )
        {
            return false;
        }
    };

    // What the server says the teammates carry: token -> list of colours, one
    // per teammate. A token is an item definition number, or k / h / d for
    // kevlar, kevlar and helmet, defuse kit.
    var _TeamHolders = function()
    {
        var holders = {};
        var raw = '';
        try
        {
            raw = GameInterfaceAPI.GetSettingString( 'cs_team' );
        }
        catch ( e )
        {
            return holders;   // the cvar does not exist until the server sends it
        }
        if ( typeof raw !== 'string' || !raw )
            return holders;

        raw.split( ';' ).forEach( function( entry ) {
            var colon = entry.indexOf( ':' );
            if ( colon <= 0 )
                return;
            var ent = parseInt( entry.substring( 0, colon ), 10 );
            if ( !( ent > 0 ) )
                return;
            var colour = '';
            try
            {
                var xuid = GameStateAPI.GetPlayerXuidStringFromEntIndex( ent );
                if ( xuid )
                    colour = GameStateAPI.GetPlayerColor( xuid ) || '';
            }
            catch ( e ) {}
            if ( typeof colour !== 'string' || !colour )
                colour = MATE_DEFAULT_COLOUR;
            entry.substring( colon + 1 ).split( '.' ).forEach( function( token ) {
                if ( !token )
                    return;
                if ( !holders[ token ] )
                    holders[ token ] = [];
                if ( holders[ token ].length < 4 )
                    holders[ token ].push( colour );
            } );
        } );
        return holders;
    };

    // What the server says this player carries: token -> true.
    var _OwnItems = function()
    {
        var own = {};
        var raw = '';
        try
        {
            raw = GameInterfaceAPI.GetSettingString( 'cs_own' );
        }
        catch ( e )
        {
            return own;   // the cvar does not exist until the server sends it
        }
        if ( typeof raw !== 'string' || !raw )
            return own;
        raw.split( '.' ).forEach( function( token ) {
            if ( token )
                own[ token ] = true;
        } );
        // 15 Nov 2026: full kevlar but no helmet. The game then sells kevlar
        // and helmet as the helmet alone (its price less the kevlar's, $350),
        // so that tile shows the lower price.
        own[ 'helmetOnly' ] = !!own[ 'k' ] && !own[ 'h' ];
        // kevlar and helmet covers the plain kevlar tile as well
        if ( own[ 'h' ] )
            own[ 'k' ] = true;
        return own;
    };

    // 7 Oct 2026 (speed): the two lists above were read and split up again
    // ten times a second. Now only when the text the server sent has changed.
    // The teammates' list is also read again every two seconds, because the
    // colours in it come from the game, not from the text.
    var _RawSetting = function( name )
    {
        try
        {
            var raw = GameInterfaceAPI.GetSettingString( name );
            return typeof raw === 'string' ? raw : '';
        }
        catch ( e )
        {
            return '';
        }
    };

    var _TeamHoldersCached = function()
    {
        var raw = _RawSetting( 'cs_team' );
        var now = Date.now();
        if ( raw !== m_teamRaw || now >= m_teamAt )
        {
            m_teamRaw = raw;
            m_teamAt = now + 2000;
            m_holders = _TeamHolders();
            m_holdersVersion++;
        }
        return m_holders;
    };

    var _OwnItemsCached = function()
    {
        var raw = _RawSetting( 'cs_own' );
        if ( raw !== m_ownRaw )
        {
            m_ownRaw = raw;
            m_own = _OwnItems();
        }
        return m_own;
    };

    var _Token = function( id, shortName )
    {
        if ( shortName === 'kevlar' )
            return 'k';
        if ( shortName === 'assaultsuit' )
            return 'h';
        if ( shortName === 'defuser' )
            return 'd';
        try
        {
            var def = InventoryAPI.GetItemDefinitionIndex( id );
            if ( def > 0 )
                return String( def );
        }
        catch ( e ) {}
        return '';
    };

    var _Enabled = function()
    {
        try
        {
            var raw = GameInterfaceAPI.GetSettingString( 'cs_buygrid' );
            return !( typeof raw === 'string' && raw.charAt( 0 ) === '0' );
        }
        catch ( e )
        {
            return true;   // the cvar does not exist until someone sets it
        }
    };

    // 7 Oct 2026: the [buygrid] console lines are only printed with
    // `setinfo cs_buygrid 2` (the grid on, and saying what it does). They
    // used to go to every player's console.
    var _Verbose = function()
    {
        try
        {
            return GameInterfaceAPI.GetSettingString( 'cs_buygrid' ) === '2';
        }
        catch ( e )
        {
            return false;
        }
    };

    var _Team = function()
    {
        try
        {
            var team = MockAdapter.GetPlayerTeamName( MockAdapter.GetLocalPlayerXuid() );
            team = CharacterAnims.NormalizeTeamName( team, true );
            return ( team === 'ct' || team === 't' ) ? team : '';
        }
        catch ( e )
        {
            return '';
        }
    };

    // 2 Nov 2026: on the deathmatch server guns are free (the server's plugin
    // hands them out and saves them for every spawn). The game may price them
    // at 0 there, so they are shown as FREE instead of being left out, never
    // greyed out for money, and the grenades column is left out because
    // deathmatch has no grenades.
    var _FreeGuns = function()
    {
        try
        {
            return GameStateAPI.GetGameModeInternalName( false ) === 'deathmatch';
        }
        catch ( e )
        {
            return false;
        }
    };

    var _Money = function()
    {
        try
        {
            var money = GameStateAPI.GetPlayerMoney( MockAdapter.GetLocalPlayerXuid() );
            return typeof money === 'number' ? money : -1;
        }
        catch ( e )
        {
            return -1;
        }
    };

    // "AK-47" from "StatTrak(tm) AK-47 | Redline"
    var _BaseName = function( name )
    {
        if ( !name )
            return '';
        var bar = name.indexOf( ' | ' );
        if ( bar >= 0 )
            name = name.substring( 0, bar );
        var space = name.indexOf( ' ' );
        if ( space > 0 && /^(StatTrak|Souvenir)/.test( name ) )
            name = name.substring( space + 1 );
        return name;
    };

    var _Collect = function( team )
    {
        var columns = [];
        var free = _FreeGuns();
        COLUMNS.forEach( function( column ) {
            if ( free && column.prefix === 'grenade' )
                return;
            var items = [];
            for ( var i = 0; i < 6; i++ )
            {
                var slot = column.prefix + i;
                try
                {
                    var id = LoadoutAPI.GetItemID( team, slot );
                    if ( !id || id === '0' )
                        continue;
                    var def = InventoryAPI.GetItemDefinitionName( id );
                    if ( !def )
                        continue;
                    var shortName = def.replace( /^weapon_/, '' ).replace( /^item_/, '' );
                    if ( SKIP.indexOf( shortName ) >= 0 )
                        continue;
                    if ( shortName === 'defuser' && team !== 'ct' )
                        continue;
                    var price = LoadoutAPI.GetItemGamePrice( team, slot );
                    price = typeof price === 'number' ? price : parseInt( price, 10 );
                    if ( !( price > 0 ) && !free )
                        continue;
                    items.push( { pos: column.base + i, id: id, shortName: shortName,
                                  token: _Token( id, shortName ),
                                  name: _BaseName( InventoryAPI.GetItemName( id ) ) || shortName.toUpperCase(),
                                  price: price > 0 ? price : 0, free: free } );
                }
                catch ( e ) {}
            }
            // The M4A4 and the M4A1-S are both sold (loadout slots rifle5 and
            // rifle1), so the game lists them four tiles apart. Show them
            // together: M4A4 first, the M4A1-S straight under it.
            var m4a4 = -1;
            var m4a1s = -1;
            items.forEach( function( item, index ) {
                if ( item.shortName === 'm4a1' )
                    m4a4 = index;
                else if ( item.shortName === 'm4a1_silencer' )
                    m4a1s = index;
            } );
            if ( m4a4 >= 0 && m4a1s >= 0 && m4a4 !== m4a1s - 1 )
            {
                var moved = items.splice( m4a4, 1 )[ 0 ];
                if ( m4a4 < m4a1s )
                    m4a1s--;
                items.splice( m4a1s, 0, moved );
            }
            columns.push( { title: column.title, items: items } );
        } );
        return columns;
    };

    var _Signature = function( team, columns )
    {
        var parts = [ team, _FreeGuns() ? 'free' : 'paid' ];
        columns.forEach( function( column ) {
            column.items.forEach( function( item ) { parts.push( item.pos + '=' + item.shortName + '$' + item.price ); } );
        } );
        return parts.join( ',' );
    };

    var _Panel = function()
    {
        var elLayer = BuyMenuRefundBadges.Layer();
        if ( !elLayer )
            return null;
        // The area covers the whole screen and holds both the grid and the
        // dropped weapons list. It is the one panel that is shrunk when the
        // screen is too narrow for them (see _Layout), so everything inside
        // it is placed in the same full-size numbers at every resolution.
        var elArea = elLayer.FindChild( AREA_ID );
        if ( !elArea || !elArea.IsValid() )
        {
            elArea = $.CreatePanel( 'Panel', elLayer, AREA_ID, { class: 'buy-grid-area' } );
            m_fitClass = '';
            elArea.hittest = false;
            elArea.hittestchildren = true;
        }
        var elPanel = elArea.FindChild( PANEL_ID );
        if ( elPanel && elPanel.IsValid() )
            return elPanel;
        elPanel = $.CreatePanel( 'Panel', elArea, PANEL_ID, { class: 'buy-grid' } );
        // 7 Oct 2026: a newly made panel is empty and has no place yet, so the
        // tiles are built again and its place written again.
        BuyMenuRefundBadges.ForgetPos( PANEL_ID );
        m_signature = null;
        m_refreshKey = null;
        // takes the mouse everywhere inside it, so the invisible wheel
        // underneath never gets a click through a gap between tiles
        elPanel.hittest = true;
        elPanel.hittestchildren = true;
        elPanel.visible = false;
        return elPanel;
    };

    var _MakeTile = function( elColumn, item )
    {
        var elTile = $.CreatePanel( 'Button', elColumn, 'BuyGridTile_' + item.pos, { class: 'buy-grid__tile' } );
        elTile.hittest = true;

        var elName = $.CreatePanel( 'Label', elTile, '', { class: 'buy-grid__name' } );
        elName.text = item.name;

        var elIcon = $.CreatePanel( 'Image', elTile, '', { class: 'buy-grid__icon', scaling: 'stretch-to-fit-preserve-aspect' } );
        elIcon.SetImage( 'file://{images}/icons/equipment/' + item.shortName + '.svg' );

        var elPrice = $.CreatePanel( 'Label', elTile, '', { class: 'buy-grid__price' } );
        elPrice.text = item.free ? 'FREE' : '$' + item.price;

        // shown in place of the price on an item the player already has
        var elOwned = $.CreatePanel( 'Label', elTile, '', { class: 'buy-grid__owned' } );
        elOwned.text = 'OWNED';
        elOwned.hittest = false;

        // one dot per teammate who already carries this item
        var elMates = $.CreatePanel( 'Panel', elTile, '', { class: 'buy-grid__mates' } );
        elMates.hittest = false;

        var elRefund = $.CreatePanel( 'Button', elTile, '', { class: 'buy-grid__refund' } );
        elRefund.hittest = true;
        var elRefundText = $.CreatePanel( 'Label', elRefund, '', { class: 'buy-grid__refund-text' } );
        elRefundText.text = 'REFUND';

        var pos = item.pos;
        elRefund.SetPanelEvent( 'onactivate', function() {
            m_refundClickAt = Date.now();
            $.DispatchEvent( 'PlaySoundEffect', 'buymenu_select', 'MOUSE' );
            GameInterfaceAPI.ConsoleCommand( 'buy refund ' + pos );
        } );
        elTile.SetPanelEvent( 'onactivate', function() {
            // a click on the refund button must not also buy the item again
            if ( Date.now() - m_refundClickAt < 150 )
                return;
            $.DispatchEvent( 'PlaySoundEffect', 'buymenu_purchase', 'MOUSE' );
            // with the donate key held this is the wheel's buy-for-a-teammate
            GameInterfaceAPI.ConsoleCommand( 'buy unused ' + pos + ( _Donating() ? ' unused2' : '' ) );
        } );

        m_tiles.push( { pos: pos, price: item.price, free: !!item.free, el: elTile, elRefundText: elRefundText,
                        elPrice: elPrice, shortName: item.shortName,
                        token: item.token, elMates: elMates, matesShown: '', elOwned: elOwned,
                        grenade: pos >= 26 && pos < 32 } );
    };

    var _Build = function( elPanel, columns )
    {
        elPanel.RemoveAndDeleteChildren();
        m_tiles = [];
        m_refreshKey = null;
        columns.forEach( function( column, index ) {
            var elColumn = $.CreatePanel( 'Panel', elPanel, 'BuyGridColumn' + index, { class: 'buy-grid__column' } );
            var elTitle = $.CreatePanel( 'Label', elColumn, '', { class: 'buy-grid__title' } );
            elTitle.text = column.title;
            column.items.forEach( function( item ) { _MakeTile( elColumn, item ); } );
        } );
    };

    var _Refresh = function( elPanel )
    {
        var money = _Money();
        var holders = _TeamHoldersCached();
        var donating = _Donating();
        var own = donating ? {} : _OwnItemsCached();
        if ( elPanel && elPanel.IsValid() )
            elPanel.SetHasClass( 'buy-grid--donate', donating );

        // 7 Oct 2026 (speed): everything a tile shows comes from the values
        // in this key. While none of them has changed the tiles are already
        // right, so the pass over all of them is skipped.
        var key = money + '|' + ( donating ? 1 : 0 ) + '|' + m_holdersVersion + '|' + m_ownRaw + '|' + m_offersRaw + '|' + m_tiles.length;
        if ( key === m_refreshKey )
            return;
        m_refreshKey = key;
        // kevlar's own price, for the helmet-only price of kevlar and helmet
        var kevlarPrice = 650;
        m_tiles.forEach( function( tile ) {
            if ( tile.shortName === 'kevlar' && tile.price > 0 )
                kevlarPrice = tile.price;
        } );
        m_tiles.forEach( function( tile ) {
            if ( !tile.el || !tile.el.IsValid() )
                return;

            // what this tile costs THIS player now (only kevlar and helmet
            // changes: $350 over full kevlar, as the game charges)
            var price = tile.price;
            if ( tile.shortName === 'assaultsuit' && own[ 'helmetOnly' ] && tile.price > kevlarPrice )
                price = tile.price - kevlarPrice;
            if ( !tile.free && tile.elPrice && tile.elPrice.IsValid() )
            {
                var priceText = '$' + price;
                if ( tile.elPrice.text !== priceText )
                    tile.elPrice.text = priceText;
            }

            var colours = ( tile.token && holders[ tile.token ] ) || [];
            var shown = colours.join( '|' );
            if ( shown !== tile.matesShown && tile.elMates && tile.elMates.IsValid() )
            {
                tile.matesShown = shown;
                tile.elMates.RemoveAndDeleteChildren();
                colours.forEach( function( colour ) {
                    var elDot = $.CreatePanel( 'Panel', tile.elMates, '', { class: 'buy-grid__mate' } );
                    elDot.style.backgroundColor = colour;
                } );
                tile.el.SetHasClass( 'buy-grid__tile--mates', colours.length > 0 );
            }
            var offer = m_offers[ String( tile.pos ) ];
            tile.el.SetHasClass( 'buy-grid__tile--refundable', !!offer );
            if ( offer )
            {
                var text = 'REFUND $' + offer.price;
                if ( tile.elRefundText.text !== text )
                    tile.elRefundText.text = text;
            }
            var owned = !!( tile.token && own[ tile.token ] );
            // all four grenade slots taken: no grenade can be bought
            var full = !owned && tile.grenade && !!own[ 'g' ];
            if ( tile.elOwned && tile.elOwned.IsValid() )
            {
                var ownedText = full ? 'FULL' : 'OWNED';
                if ( tile.elOwned.text !== ownedText )
                    tile.elOwned.text = ownedText;
            }
            owned = owned || full;
            tile.el.SetHasClass( 'buy-grid__tile--owned', owned );
            tile.el.SetHasClass( 'buy-grid__tile--poor', !tile.free && money >= 0 && money < price && !offer && !owned );
        } );
    };

    // FITTING THE SCREEN. The game scales its UI by the screen's height
    // only, so every screen is 1080 units tall and as wide as its shape
    // makes it: 1920 on 16:9, 1440 on 4:3, 1350 on 5:4, less in a narrow
    // window. The grid and the dropped weapons list beside it need 1188 of
    // those units. When the screen has fewer, the whole area is shrunk
    // (ui-scale, through the buy-fit-NN classes in buymenu.css) until both
    // fit, so the grenades column and the list are never cut off.
    //
    // Room for one column of the list is always kept, even with nothing
    // dropped, so the grid does not change size under the mouse the moment
    // somebody drops a gun. Only a list long enough for a second column
    // (seven or more different weapons) can shrink it further.
    //
    // The grid stays where it always was on a wide screen: centred in the
    // left 60%, 78 down. It slides left only as far as it must.
    var AREA_SHARE = 0.6;
    var GRID_TOP = 78;
    var EDGE = 8;              // kept clear at both sides of the screen
    var GROUND_ONE_COLUMN = 310;   // .ground-panel with one .ground-panel__column
    var FIT_MIN = 50;          // smallest buy-fit-NN class in buymenu.css
    var m_fitClass = '';

    // layerW: the screen's width in UI units. groundW: the list's width now,
    // 0 when it is not showing. Returns the scale in percent (100 = full
    // size, otherwise an even number) and where the two panels go, in the
    // area's own units.
    var _Fit = function( layerW, groundW )
    {
        var need = GRID_WIDTH + GROUND_GAP + Math.max( GROUND_ONE_COLUMN, groundW ) + EDGE * 2;
        var percent = 100;
        if ( layerW < need )
            percent = Math.max( FIT_MIN, Math.floor( layerW / need * 50 ) * 2 );
        var w = layerW * 100 / percent;
        var gridX = Math.max( EDGE, ( w * AREA_SHARE - GRID_WIDTH ) / 2 );
        var furthest = w - need + EDGE;   // any further right and the list leaves the screen
        if ( gridX > furthest )
            gridX = Math.max( EDGE, furthest );
        gridX = Math.round( gridX );
        return { percent: percent, gridX: gridX, groundX: gridX + GRID_WIDTH + GROUND_GAP };
    };

    var _Layout = function( elPanel )
    {
        var elLayer = BuyMenuRefundBadges.Layer();
        var elArea = elPanel ? elPanel.GetParent() : null;
        if ( !elLayer || !elArea || !elArea.IsValid() )
            return;

        var sx = elLayer.actualuiscale_x || 1;
        var layerW = elLayer.actuallayoutwidth / sx;
        if ( !( layerW > 400 ) )
            layerW = 1920;

        // the list lives in the area while the grid shows, so it shrinks
        // with the grid and is placed in the same units
        // 7 Oct 2026 (speed): the list's panel is remembered; it used to be
        // searched for through every tile of the grid on every poll
        if ( !m_elGround || !m_elGround.IsValid() )
            m_elGround = elLayer.FindChildTraverse( 'GroundPanel' );
        var elGround = m_elGround;
        if ( elGround && !elGround.IsValid() )
            elGround = null;
        var groundW = 0;
        if ( elGround )
        {
            var elParent = elGround.GetParent();
            if ( !elParent || elParent.id !== AREA_ID )
            {
                elGround.SetParent( elArea );
                BuyMenuRefundBadges.ForgetPos( 'GroundPanel' );
            }
            if ( elGround.visible )
                groundW = elGround.actuallayoutwidth / ( elGround.actualuiscale_x || sx );
            if ( !( groundW > 0 ) )
                groundW = 0;
        }

        var fit = _Fit( layerW, groundW );
        var fitClass = fit.percent < 100 ? 'buy-fit-' + fit.percent : '';
        if ( fitClass !== m_fitClass )
        {
            if ( m_fitClass )
                elArea.RemoveClass( m_fitClass );
            if ( fitClass )
                elArea.AddClass( fitClass );
            m_fitClass = fitClass;
            if ( _Verbose() )
                $.Msg( '[buygrid] screen ' + Math.round( layerW ) + ' wide, list ' + Math.round( groundW ) + ', shown at ' + fit.percent + '%\n' );
        }

        BuyMenuRefundBadges.SetPos( elPanel, fit.gridX + 'px ' + GRID_TOP + 'px 0px' );
        if ( elGround )
            BuyMenuRefundBadges.SetPos( elGround, fit.groundX + 'px ' + GRID_TOP + 'px 0px' );
    };

    var _Off = function()
    {
        // 7 Oct 2026 (speed): already off, nothing to put back. This ran in
        // full on every poll for a player with the grid turned off.
        if ( !m_on )
            return;
        m_on = false;
        $.GetContextPanel().SetHasClass( 'buymenu--grid', false );
        var elLayer = BuyMenuRefundBadges.Layer();
        var elArea = elLayer ? elLayer.FindChild( AREA_ID ) : null;
        var elPanel = elArea ? elArea.FindChild( PANEL_ID ) : null;
        if ( elPanel && elPanel.IsValid() )
            elPanel.visible = false;

        // back to the wheel: hand the dropped weapons list back to the layer,
        // where BuyMenuGround places it beside the wheel at full size
        var elGround = elArea ? elArea.FindChild( 'GroundPanel' ) : null;
        if ( elGround && elGround.IsValid() )
        {
            elGround.SetParent( elLayer );
            BuyMenuRefundBadges.ForgetPos( 'GroundPanel' );
        }
    };

    // Called from the buy menu's poll, ten times a second.
    var _Tick = function( rawRefund )
    {
        var team = _Enabled() ? _Team() : '';
        if ( !team )
        {
            _Off();
            return;
        }

        var elPanel = _Panel();
        if ( !elPanel )
            return;

        // the loadout only changes between lives; look once a second
        var now = Date.now();
        if ( m_signature === null || now >= m_nextCollect )
        {
            m_nextCollect = now + 1000;
            var columns = _Collect( team );
            var signature = _Signature( team, columns );
            if ( signature !== m_signature )
            {
                m_signature = signature;
                _Build( elPanel, columns );
                if ( !m_said && _Verbose() )
                {
                    m_said = true;
                    $.Msg( '[buygrid] ' + signature + '\n' );
                }
            }
        }

        // nothing found (an API this build does not have): keep the wheel
        if ( m_tiles.length === 0 )
        {
            _Off();
            return;
        }

        // 7 Oct 2026 (speed): read again only when the text has changed
        if ( rawRefund !== m_offersRaw )
        {
            m_offersRaw = rawRefund;
            m_offers = {};
            if ( rawRefund )
            {
                rawRefund.split( ',' ).forEach( function( entry ) {
                    var parts = entry.split( ':' );
                    if ( parts.length >= 3 )
                        m_offers[ parts[ 0 ] ] = { name: parts[ 1 ], price: parts[ 2 ] };
                } );
            }
        }

        m_on = true;
        $.GetContextPanel().SetHasClass( 'buymenu--grid', true );
        elPanel.visible = true;
        try { _Refresh( elPanel ); } catch ( e ) { if ( !m_saidError ) { m_saidError = true; $.Msg( '[buygrid] refresh: ' + e + '\n' ); } }
        try { _Layout( elPanel ); } catch ( e ) { if ( !m_saidError ) { m_saidError = true; $.Msg( '[buygrid] layout: ' + e + '\n' ); } }
    };

    return { Tick: _Tick, Fit: _Fit, IsOn: function() { return m_on; } };
} )();
"""

BUYMENU_GRID_POLL = r"""        // CS:GO Project: the CS2 style grid (BuyMenuGrid), in its own try so
        // a fault in it can never stop the refunds or the ground list
        try
        {
            BuyMenuGrid.Tick( typeof m_last === 'string' ? m_last : '' );
        }
        catch ( e ) {}

"""

BUYMENU_GRID_CSS = r"""

/* CS:GO Project: the CS2 style grid (BuyMenuGrid in buymenu.js). The wheel
   stays where it is, invisible, so the layout around it does not move and the
   number keys still work; the grid is laid over it. */
.buymenu--grid .buy-wheel,
.buymenu--grid .buy-wheel-background,
.buymenu--grid .team-logo
{
	opacity: 0;
}

/* the wedge badges belong to the wheel; the grid's tiles carry their own */
.buymenu--grid .refund-badge
{
	visibility: collapse;
}

/* the money sits half way down the left edge, which is under the grid on a
   4:3 screen; move it to the top left corner, above the grid */
.buymenu--grid .buymenu-money
{
	padding-top: 2px;
}

/* the whole screen; holds the grid and, while the grid shows, the dropped
   weapons list. The script places both (BuyMenuGrid._Layout). */
.buy-grid-area
{
	width: 100%;
	height: 100%;
	flow-children: none;
	position: 0px 0px 0px;
}

/* A screen too narrow for the grid and the list side by side: the script
   puts one of these on the area and everything in it is drawn that much
   smaller, so nothing is cut off. */
.buy-fit-50
{
	ui-scale: 50%;
}

.buy-fit-52
{
	ui-scale: 52%;
}

.buy-fit-54
{
	ui-scale: 54%;
}

.buy-fit-56
{
	ui-scale: 56%;
}

.buy-fit-58
{
	ui-scale: 58%;
}

.buy-fit-60
{
	ui-scale: 60%;
}

.buy-fit-62
{
	ui-scale: 62%;
}

.buy-fit-64
{
	ui-scale: 64%;
}

.buy-fit-66
{
	ui-scale: 66%;
}

.buy-fit-68
{
	ui-scale: 68%;
}

.buy-fit-70
{
	ui-scale: 70%;
}

.buy-fit-72
{
	ui-scale: 72%;
}

.buy-fit-74
{
	ui-scale: 74%;
}

.buy-fit-76
{
	ui-scale: 76%;
}

.buy-fit-78
{
	ui-scale: 78%;
}

.buy-fit-80
{
	ui-scale: 80%;
}

.buy-fit-82
{
	ui-scale: 82%;
}

.buy-fit-84
{
	ui-scale: 84%;
}

.buy-fit-86
{
	ui-scale: 86%;
}

.buy-fit-88
{
	ui-scale: 88%;
}

.buy-fit-90
{
	ui-scale: 90%;
}

.buy-fit-92
{
	ui-scale: 92%;
}

.buy-fit-94
{
	ui-scale: 94%;
}

.buy-fit-96
{
	ui-scale: 96%;
}

.buy-fit-98
{
	ui-scale: 98%;
}

.buy-grid
{
	width: 846px;
	height: 612px;
	flow-children: right;
	position: 0px 78px 0px;
}

.buy-grid__column
{
	width: 136px;
	height: 100%;
	flow-children: down;
	margin-right: 6px;
}

.buy-grid__title
{
	font-family: Stratum2, 'Arial Unicode MS';
	font-size: 15px;
	font-weight: bold;
	letter-spacing: 1px;
	color: #9aa4b2;
	height: 22px;
	margin-bottom: 4px;
	margin-left: 2px;
}

.buy-grid__tile
{
	width: 100%;
	height: 90px;
	margin-bottom: 6px;
	flow-children: none;
	border-radius: 3px;
	background-color: #1c222ce6;
	border: 1px solid #ffffff24;
	transition-property: background-color, border;
	transition-duration: 0.1s;
}

.buy-grid__tile:hover
{
	background-color: #24406f;
	border: 1px solid #4e82ff;
}

.buy-grid__tile:active
{
	background-color: #2f5596;
}

.buy-grid__name
{
	font-family: Stratum2, 'Arial Unicode MS';
	font-size: 13px;
	font-weight: bold;
	color: #c9c7c7;
	horizontal-align: left;
	vertical-align: top;
	margin: 4px 0px 0px 8px;
	max-width: 122px;
	text-overflow: ellipsis;
	white-space: nowrap;
}

.buy-grid__tile:hover .buy-grid__name
{
	color: #ffffff;
}

.buy-grid__icon
{
	width: 100px;
	height: 36px;
	horizontal-align: center;
	vertical-align: top;
	margin-top: 26px;
}

.buy-grid__price
{
	font-family: Stratum2 Bold Monodigit, 'Arial Unicode MS';
	font-size: 15px;
	color: #ffffff;
	horizontal-align: right;
	vertical-align: bottom;
	margin: 0px 8px 4px 0px;
}

/* cannot afford it: still clickable (the game says why it refused) */
.buy-grid__tile--poor .buy-grid__icon
{
	opacity: 0.35;
}

.buy-grid__tile--poor .buy-grid__price
{
	color: #d25a5a;
}

.buy-grid__refund
{
	visibility: collapse;
	height: 20px;
	horizontal-align: left;
	vertical-align: bottom;
	margin: 0px 0px 4px 6px;
	padding: 0px 6px;
	border-radius: 2px;
	background-color: #24406f;
	border: 1px solid #4e82ff;
}

.buy-grid__tile--refundable .buy-grid__refund
{
	visibility: visible;
}

.buy-grid__refund:hover
{
	background-color: #2f5596;
}

.buy-grid__refund-text
{
	font-family: Stratum2, 'Arial Unicode MS';
	font-size: 12px;
	font-weight: bold;
	letter-spacing: 1px;
	color: #ffffff;
	vertical-align: center;
}

/* a refundable tile shows the refund in place of the price */
.buy-grid__tile--refundable .buy-grid__price
{
	visibility: collapse;
}

/* who on the team already carries this item: one dot each, top right, in
   that teammate's colour */
.buy-grid__mates
{
	flow-children: right;
	horizontal-align: right;
	vertical-align: top;
	margin: 6px 6px 0px 0px;
}

.buy-grid__mate
{
	width: 10px;
	height: 10px;
	margin-left: 3px;
	border-radius: 50%;
	border: 1px solid #000000a0;
	background-color: #c9c7c7;
}

/* keep a long name clear of the dots */
.buy-grid__tile--mates .buy-grid__name
{
	max-width: 76px;
}

/* the player already has this item: the whole tile is greyed out and says
   OWNED where the price was. Still clickable (the game says why it refused). */
.buy-grid__owned
{
	visibility: collapse;
	font-family: Stratum2, 'Arial Unicode MS';
	font-size: 12px;
	font-weight: bold;
	letter-spacing: 1px;
	color: #8a929e;
	horizontal-align: right;
	vertical-align: bottom;
	margin: 0px 8px 5px 0px;
}

.buy-grid__tile--owned
{
	background-color: #12151bcc;
	border: 1px solid #ffffff10;
}

.buy-grid__tile--owned:hover
{
	background-color: #1a1f28;
	border: 1px solid #ffffff30;
}

.buy-grid__tile--owned .buy-grid__name,
.buy-grid__tile--owned:hover .buy-grid__name
{
	color: #5d6570;
}

.buy-grid__tile--owned .buy-grid__icon
{
	opacity: 0.22;
}

.buy-grid__tile--owned .buy-grid__price
{
	visibility: collapse;
}

.buy-grid__tile--owned .buy-grid__owned
{
	visibility: visible;
}

/* bought this round: the refund button takes the bottom row, at full strength */
.buy-grid__tile--refundable .buy-grid__owned
{
	visibility: collapse;
}

/* the donate key is held: the next click buys for a teammate */
.buy-grid--donate .buy-grid__tile
{
	border: 1px solid #e0a83a;
}

.buy-grid--donate .buy-grid__tile:hover
{
	background-color: #5a4416;
	border: 1px solid #ffc857;
}
"""


PATCHES = {
    b'panorama\\scripts\\buymenu.js': patch_buymenu_js,
    b'panorama\\styles\\buymenu.css': patch_buymenu_css,
    b'panorama\\scripts\\context_menus\\context_menu_inventory_item.js': patch_context_menu_js,
    b'panorama\\layout\\mainmenu_inventory.xml': patch_inventory_xml,
    b'panorama\\layout\\crafting.xml': patch_crafting_xml,
    b'panorama\\scripts\\crafting.js': patch_crafting_js,
    b'panorama\\scripts\\mainmenu_inventory.js': patch_inventory_js,
    b'panorama\\styles\\mainmenu_inventory.css': patch_list_css,
    b'panorama\\scripts\\itemtile.js': patch_tile_js,
    b'panorama\\layout\\itemtile.xml': patch_tile_xml,
    b'panorama\\styles\\itemtile.css': patch_tile_css,
    b'panorama\\scripts\\tooltips\\tooltip_inventory_item.js': patch_tooltip_js,
}


def unpatch_v1(entries, by_name):
    """Reverses the first release's edits exactly (they were textual and
    deterministic), so an archive patched before backups were kept can be
    re-patched. Returns False when the text is not what v1 wrote."""
    import re
    ok = True

    def strip(name, fn):
        nonlocal ok
        index = by_name[name]
        entry = entries[index]
        text = entry[1].decode('utf-8')
        crlf = '\r\n' in text
        work = text.replace('\r\n', '\n') if crlf else text
        result = fn(work)
        if result is None:
            ok = False
            return
        if crlf:
            result = result.replace('\n', '\r\n')
        entries[index] = (entry[0], result.encode('utf-8'), entry[2], entry[3], entry[4])

    def tile_js(t):
        a = t.find('\n\t// --- CS:GO Project: the float on the tile')
        b = t.find('\tvar _SetRecentLabel = function( id )\n')
        if a < 0 or b < 0 or b < a or t.count('\t\t_SetFloat( id );\n') != 1:
            return None
        t = t[:a] + t[b:]
        return t.replace('\t\t_SetFloat( id );\n', '')

    def tile_xml(t):
        line = '\n\t\t<Label class="item-tile__float hidden" id="JsFloat" text=""/>'
        return t.replace(line, '') if t.count(line) == 1 else None

    def tile_css(t):
        a = t.find('\n\n/* CS:GO Project: the float, bottom-right of the artwork.')
        return t[:a] + '\n' if a >= 0 else None

    def tooltip_js(t):
        a = t.find('// --- CS:GO Project: the float in the tooltip')
        b = t.find('function setupTooltip()')
        if a < 0 or b < 0 or b < a:
            return None
        t = t[b:]
        block = re.compile(r"\t    var strGrade = \$\.Localize\('#SFUI_InvTooltip_Wear_Amount_' \+ numWear\);\n"
                           r"(?:\t    .*\n){3}"
                           r"\t    ctx\.SetDialogVariable\('grade', strGrade\);\n")
        if len(block.findall(t)) != 1:
            return None
        return block.sub("\t    ctx.SetDialogVariable('grade', $.Localize('#SFUI_InvTooltip_Wear_Amount_' + numWear));\n", t)

    strip(b'panorama\\scripts\\itemtile.js', tile_js)
    strip(b'panorama\\layout\\itemtile.xml', tile_xml)
    strip(b'panorama\\styles\\itemtile.css', tile_css)
    strip(b'panorama\\scripts\\tooltips\\tooltip_inventory_item.js', tooltip_js)
    return ok


def restore_originals(entries):
    """Puts back the originals kept under BACKUP_PREFIX and drops the backups.
    Returns the number restored."""
    backups = {name[len(BACKUP_PREFIX):]: data for name, data, *_r in entries if name.startswith(BACKUP_PREFIX)}
    if not backups:
        return 0
    kept = []
    for entry in entries:
        name = entry[0]
        if name.startswith(BACKUP_PREFIX) or name in ADDED:
            continue
        if name in backups:
            entry = (name, backups[name], entry[2], entry[3], entry[4])
        kept.append(entry)
    entries[:] = kept
    return len(backups)


def _same_files(blob_a, blob_b):
    """True when two code.pbin files hold the same files with the same
    contents. The order is not compared: each run of this tool moves the
    originals it keeps to the end of the archive, so two runs that change
    nothing still differ in order. (7 Oct 2026)"""
    if blob_a == blob_b:
        return True
    try:
        a, comment_a = read_entries(blob_a[ENVELOPE_HEAD:-1])
        b, comment_b = read_entries(blob_b[ENVELOPE_HEAD:-1])
    except SystemExit:
        return False
    if blob_a[:ENVELOPE_HEAD] != blob_b[:ENVELOPE_HEAD] or blob_a[-1:] != blob_b[-1:] or comment_a != comment_b:
        return False
    if len(a) != len(b):
        return False
    return {e[0]: e[1] for e in a} == {e[0]: e[1] for e in b} and len({e[0] for e in a}) == len(a)


# Reads code.pbin, changes it and writes the new one.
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

    # Already patched: put the originals back first, then patch again with
    # whatever this version of the tool does. Preferably from the backups a
    # previous run kept in the archive; failing that, by reversing the first
    # release's edits.
    restored = restore_originals(entries)
    if restored:
        print('restored %d original file(s) kept by an earlier run' % restored)
        by_name = {name: index for index, (name, *_rest) in enumerate(entries)}
    elif MARKER in entries[by_name[b'panorama\\scripts\\itemtile.js']][1]:
        if not unpatch_v1(entries, by_name):
            raise SystemExit('this archive was patched by something this tool cannot reverse; '
                             'run it on an unpatched code.pbin')
        print('reversed the first-release patch')

    # Keep the originals of what is about to change, for the next run.
    for name in PATCHES:
        entry = entries[by_name[name]]
        entries.append((BACKUP_PREFIX + name, entry[1], entry[2], entry[3], entry[4]))

    patched = 0
    for name, patch in PATCHES.items():
        index = by_name[name]
        entry = entries[index]
        text = entry[1].decode('utf-8')
        # Keep the file's own line endings: the scripts in this archive are
        # CRLF and a mixed file is a diff nobody wants to read later.
        crlf = '\r\n' in text
        work = text.replace('\r\n', '\n') if crlf else text
        work = patch(work)
        if crlf:
            work = work.replace('\n', '\r\n')
        entries[index] = (entry[0], work.encode('utf-8'), entry[2], entry[3], entry[4])
        patched += 1
        print('patched %s (%d -> %d bytes)' % (name.decode(), len(entry[1]), len(entries[index][1])))

    # The shared module, as a new entry (stamped like its neighbours).
    template = entries[by_name[b'panorama\\scripts\\itemtile.js']]
    entries.append((FLOATSORT_PATH, FLOATSORT_MODULE.replace('\n', '\r\n').encode('utf-8'),
                    template[2], template[3], template[4]))
    print('added %s (%d bytes)' % (FLOATSORT_PATH.decode(), len(FLOATSORT_MODULE)))

    out_blob = head + write_zip(entries, comment) + trailer

    if args.out:
        open(args.out, 'wb').write(out_blob)
        print('wrote %s (%d bytes)' % (args.out, len(out_blob)))
    elif _same_files(blob, out_blob):
        # 7 Oct 2026: like the other pbin tools, a run that changes nothing
        # writes nothing (it used to write a new 5 MB backup every time).
        print('code.pbin already has this patch; nothing written')
    else:
        stamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
        # 7 Oct 2026: the backup used to be written beside code.pbin, inside the
        # game folder that is published to players (5 MB each run). Like the
        # other pbin tools, it now goes in the game's .dev\\backups folder when
        # there is one, which never ships.
        import os
        game = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(args.pbin))))
        dev_backups = os.path.join(game, '.dev', 'backups')
        if os.path.isdir(dev_backups):
            backup = os.path.join(dev_backups, 'code.pbin.bak_pre_item_floats_' + stamp)
        else:
            backup = args.pbin + '.bak_pre_item_floats_' + stamp
        open(backup, 'wb').write(blob)
        open(args.pbin, 'wb').write(out_blob)
        print('patched %s in place; original kept as %s' % (args.pbin, backup))
    print('%d file(s) patched; the launcher toggles the float with +setinfo %s 1|0' % (patched, CVAR))
    return 0


if __name__ == '__main__':
    sys.exit(main())
