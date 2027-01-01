"use strict";

// CS:GO Project (13 Dec 2026, more sounds 17 Dec 2026): the CS2 noise
// ring on the radar.
//
// Each time your own character makes a noise enemies can hear, a thin ring
// flashes round you on the radar, as big as the distance that noise carries,
// then fades. Running steps, jumps, landings, gunshots, knife swings and
// reloads each have their own ring, so two at once both show. Walking with
// shift or crouching makes no step sound, so it draws nothing, the same as
// CS2. A gunshot heard all over the map draws its ring at the edge of the
// radar.
//
// The GC (silent_reload.cpp, "the noise ring on the radar") counts the noises
// and puts "2 <count> <radius> ..." in the cvar cs_radar_noise, one count and
// radius (game units, -1 = all over the map) for each of the six kinds. This
// script, included by hud/hudradar.xml (menu/pbin_radar_noise.py), turns
// that into rings inside the round radar.
//
// How big: the radar shows the map's 1024 pixel overview picture inside a
// 250 pixel circle, enlarged by the scale the game puts on
// Radar__Round--InnerTransform (scale3d(1.68) at cl_radar_scale 0.7, which
// is 2.4 times the zoom). One game unit is 250 * scale / (1024 * the map's
// overview scale) radar pixels. The overview scales are below, read from
// resource/overviews/<map>.txt. With cl_radar_always_centered 0 the player is
// not in the middle of the radar, so the ring is not drawn then.
(function ()
{
	var _ctx = $.GetContextPanel();
	var _gen = '' + Date.now() + '_' + Math.floor( Math.random() * 1000000000 );
	try { _ctx.SetAttributeString( 'cs_noise_gen', _gen ); } catch ( e ) {}
	var _Current = function ()
	{
		try { return _ctx.GetAttributeString( 'cs_noise_gen', _gen ) === _gen; } catch ( e ) { return true; }
	};

	var OVERVIEW_SCALE = {"ar_baggage":4.0,"ar_dizzy":3.0,"ar_lunacy":3.0,"ar_monastery":3.0,"ar_shoots":4.0,"coop_autumn":12.0,"coop_cementplant":12.0,"coop_fall":12.0,"coop_kasbah":12.0,"cs_agency":5.0,"cs_apollo":5.03,"cs_assault":4.6,"cs_backalley":3.5,"cs_climb":4.29,"cs_cruise":5.0,"cs_insertion":10.0,"cs_insertion2":9.0,"cs_italy":4.6,"cs_militia":4.5,"cs_office":4.1,"cs_rush":5.2,"cs_siege":6.5,"cs_workout":6.06,"de_abbey":6.5,"de_ali":5.0,"de_ancient":5.0,"de_anubis":5.22,"de_austria":5.8,"de_aztec":6.0,"de_bank":4.0,"de_basalt":4.37,"de_bazaar":5.0,"de_biome":5.0,"de_blackgold":5.3,"de_blagai":3.15,"de_boyard":2.98,"de_breach":5.5,"de_cache":5.5,"de_calavera":2.82,"de_canals":4.0,"de_castle":5.5,"de_cbble":6.0,"de_chalice":3.0,"de_chinatown":4.0,"de_chlorine":5.25,"de_coast":5.5,"de_crete":3.31,"de_dust":6.0,"de_dust2":4.4,"de_elysion":2.59,"de_empire":4.5,"de_engage":5.77,"de_extraction":3.56,"de_facade":6.0,"de_grind":5.0,"de_guard":4.02,"de_gwalior":5.0,"de_hive":4.01,"de_inferno":4.9,"de_iris":4.5,"de_lake":5.2,"de_lite":5.0,"de_log":6.5,"de_marquis":5.0,"de_mikla":4.1,"de_mirage":5.0,"de_mist":4.8,"de_mocha":4.93,"de_mutiny":4.93,"de_nuke":7.0,"de_overgrown":7.0,"de_overpass":5.2,"de_pitstop":3.88,"de_prime":4.0,"de_rails":4.5,"de_ravine":2.95,"de_resort":5.5,"de_royal":4.0,"de_ruby":4.5,"de_ruins":6.25,"de_safehouse":4.52,"de_santorini":4.0,"de_seaside":7.0,"de_season":5.0,"de_shipped":5.8,"de_shortdust":3.6,"de_shortnuke":7.0,"de_shorttrain":4.7,"de_stmarc":4.0,"de_studio":6.17,"de_subzero":5.0,"de_sugarcane":4.25,"de_swamp":6.0,"de_thrill":5.5,"de_train":4.7,"de_tulip":5.5,"de_tuscan":4.85,"de_vertigo":4.0,"de_zoo":7.0,"dz_blacksite":17.0,"dz_county":20.0,"dz_frostbite":17.0,"dz_junglety":17.0,"dz_sirocco":17.0,"dz_vineyard":16.0,"gd_bank":4.0,"gd_cbble":6.0,"gd_crashsite":3.5,"gd_lake":5.2,"gd_lunacy":3.0,"gd_rialto":3.0,"training1":5.0};
	var RING_ALPHA = 0.55;
	var RING_FADE = 0.75;   // seconds to fade out after a noise
	var KINDS = 6;          // running step, jump, landing, gunshot, knife, reload
	var _last = null;
	var _counts = null;
	var _rings = {};
	var _fadeTokens = {};

	var _Setting = function ( name )
	{
		try { var v = GameInterfaceAPI.GetSettingString( name ); return v ? String( v ) : ''; }
		catch ( e ) { return ''; }
	};

	var _MapScale = function ()
	{
		var map = '';
		try { map = GameStateAPI.GetMapBSPName(); } catch ( e ) {}
		if ( !map ) return 0;
		map = String( map ).toLowerCase();
		var slash = map.lastIndexOf( '/' );
		if ( slash >= 0 ) map = map.substr( slash + 1 );
		return OVERVIEW_SCALE[ map ] || 0;
	};

	// The zoom the game puts on the radar picture: scale3d( 1.680, ... ).
	var _RadarZoom = function ( transform )
	{
		var t = '';
		try { t = transform.style.transform || ''; } catch ( e ) {}
		var m = /scale3d\(\s*([0-9.]+)/.exec( String( t ) );
		if ( m ) return parseFloat( m[ 1 ] );
		var z = parseFloat( _Setting( 'cl_radar_scale' ) );
		return ( z > 0 ? z : 0.7 ) * 2.4;
	};

	var _Ring = function ( inner, kind )
	{
		var id = 'CsNoiseRing' + kind;
		var ring = _rings[ kind ];
		if ( ring && ring.IsValid() && ring.GetParent() === inner ) return ring;
		var old = inner.FindChildTraverse( id );
		if ( old && old.IsValid() ) { _rings[ kind ] = old; return old; }
		ring = $.CreatePanel( 'Panel', inner, id );
		ring.hittest = false;
		ring.style.horizontalAlign = 'center';
		ring.style.verticalAlign = 'center';
		ring.style.borderRadius = '50% / 50%';
		ring.style.borderWidth = '2px';
		ring.style.borderStyle = 'solid';
		ring.style.borderColor = '#ffffffe6';
		ring.style.backgroundColor = '#ffffff10';
		ring.style.opacity = '0';
		ring.style.transitionProperty = 'opacity';
		ring.style.transitionTimingFunction = 'ease-out';
		ring.style.transitionDuration = '0s';
		_rings[ kind ] = ring;
		return ring;
	};

	// A noise heard all over the map: a ring just inside the radar's own
	// 250 pixel circle. It goes in Radar__Round after the game's overlay,
	// which darkens the radar towards its edge, so it is not hidden under it
	// (Radar__Round--Inner is under that overlay).
	var EDGE_SIZE = 246;

	var _Pulse = function ( kind, radiusUnits )
	{
		if ( _Setting( 'cl_radar_always_centered' ) === '0' ) return;
		var inner = _ctx.FindChildTraverse( 'Radar__Round--Inner' );
		var transform = _ctx.FindChildTraverse( 'Radar__Round--InnerTransform' );
		if ( !inner || !transform ) return;
		var size;
		var parent = inner;
		if ( radiusUnits < 0 )
		{
			size = EDGE_SIZE;
			parent = _ctx.FindChildTraverse( 'Radar__Round' ) || inner;
		}
		else
		{
			var ov = _MapScale();
			if ( !( ov > 0 ) ) return;
			var px = radiusUnits * 250 * _RadarZoom( transform ) / ( 1024 * ov );
			if ( !( px > 2 ) ) return;
			size = Math.round( px * 2 );
		}
		var ring = _Ring( parent, kind );
		ring.style.width = size + 'px';
		ring.style.height = size + 'px';
		ring.style.transitionDuration = '0s';
		ring.style.opacity = '' + RING_ALPHA;
		var token = ( _fadeTokens[ kind ] || 0 ) + 1;
		_fadeTokens[ kind ] = token;
		$.Schedule( 0.06, function ()
		{
			if ( token !== _fadeTokens[ kind ] || !ring.IsValid() ) return;
			ring.style.transitionDuration = RING_FADE + 's';
			ring.style.opacity = '0';
		} );
	};

	var _Tick = function ()
	{
		if ( !_Current() ) return;
		var value = _Setting( 'cs_radar_noise' );
		if ( value !== _last )
		{
			_last = value;
			var parts = value.split( ' ' );
			var counts = [];
			var radii = [];
			if ( parts[ 0 ] === '2' && parts.length >= 1 + KINDS * 2 )
			{
				for ( var k = 0; k < KINDS; k++ )
				{
					counts.push( parts[ 1 + k * 2 ] );
					radii.push( parseFloat( parts[ 2 + k * 2 ] ) );
				}
			}
			else
			{
				// the 13 Dec layout, "<count> <radius>": footsteps only
				counts.push( parts[ 0 ] );
				radii.push( parseFloat( parts[ 1 ] ) );
			}
			if ( _counts !== null )
			{
				for ( var j = 0; j < counts.length; j++ )
				{
					var r = radii[ j ];
					if ( counts[ j ] !== _counts[ j ] && ( r > 0 || r === -1 ) ) _Pulse( j, r );
				}
			}
			_counts = counts;
		}
		$.Schedule( 0.03, _Tick );
	};
	_Tick();
})();
