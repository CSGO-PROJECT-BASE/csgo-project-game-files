'use strict';
// CS:GO Project: helpers shared by the Case Watch panel and the main
// menu pop-up (8 Dec 2026, menu/pbin_watch.py). The GC puts its values
// into cvars as "x" + hex so the engine never reads them as numbers; see
// GC/client_progress.h for what each one holds.
var CsWatchData = ( function ()
{
	var _FromHex = function ( raw )
	{
		if ( !raw || raw.charAt( 0 ) !== 'x' || raw.length < 3 )
			return '';
		var hex = raw.substring( 1 );
		var escaped = '';
		for ( var i = 0; i + 1 < hex.length; i += 2 )
			escaped += '%' + hex.substr( i, 2 );
		try { return decodeURIComponent( escaped ); } catch ( e ) { return ''; }
	};

	var _ToHex = function ( text )
	{
		var utf8 = unescape( encodeURIComponent( text ) );
		var out = '';
		for ( var i = 0; i < utf8.length; i++ )
		{
			var code = utf8.charCodeAt( i );
			out += ( code < 16 ? '0' : '' ) + code.toString( 16 );
		}
		return out;
	};

	var _Get = function ( name )
	{
		try { return GameInterfaceAPI.GetSettingString( name ); } catch ( e ) { return ''; }
	};

	// The case: { count, caseId, state, percent, message, file } or null.
	var _Case = function ()
	{
		var parts = _FromHex( _Get( 'cs_watch_in' ) ).split( '|' );
		if ( parts.length < 6 )
			return null;
		return {
			count: parts[ 0 ],
			caseId: parts[ 1 ],
			state: parts[ 2 ],
			percent: parseInt( parts[ 3 ], 10 ) || 0,
			message: parts[ 4 ],
			file: parts[ 5 ]
		};
	};

	// The last message for the panel: { count, text } or null.
	var _Note = function ()
	{
		var text = _FromHex( _Get( 'cs_watch_note' ) );
		var bar = text.indexOf( '|' );
		if ( bar < 0 )
			return null;
		return { count: text.substring( 0, bar ), text: text.substring( bar + 1 ) };
	};

	// The player's recordings, newest first.
	var _Recordings = function ()
	{
		var list = [];
		for ( var slot = 0; slot < 30; slot++ )
		{
			var parts = _FromHex( _Get( 'cs_rec_' + slot ) ).split( '|' );
			if ( parts.length < 6 || !parts[ 0 ] )
				break;
			list.push( {
				file: parts[ 0 ],
				map: parts[ 1 ],
				playedAt: parseInt( parts[ 2 ], 10 ) || 0,
				seconds: parseInt( parts[ 3 ], 10 ) || 0,
				bytes: parseInt( parts[ 4 ], 10 ) || 0,
				flags: parts[ 5 ]
			} );
		}
		return list;
	};

	// Something the panel pressed, for the GC (read and emptied by it).
	var _Send = function ( text )
	{
		try { GameInterfaceAPI.SetSettingString( 'cs_watch_out', text ); } catch ( e ) {}
	};

	var _MapTitle = function ( map )
	{
		var name = ( map || '' ).replace( /^(de|cs|ar|dz|gd|aim|awp|workshop)_/i, '' ).replace( /_/g, ' ' );
		return name.replace( /\b[a-z]/g, function ( c ) { return c.toUpperCase(); } ) || 'Unknown map';
	};

	return { FromHex: _FromHex, ToHex: _ToHex, Case: _Case, Note: _Note, Recordings: _Recordings,
		Send: _Send, MapTitle: _MapTitle };
} )();
