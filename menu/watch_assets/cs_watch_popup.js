'use strict';
// CS:GO Project: the Case Watch pop-up at the top of the main menu
// (8 Dec 2026, menu/pbin_watch.py). Shown when the GC says a case is
// ready (cs_watch_in, see cs_watch_common.js). Open goes to the Watch tab's
// Case Watch panel; Later hides it until the next case. Hidden in the
// pause menu (MainMenuModeOnly) and while a recording plays.
var CsWatchPopup = ( function ()
{
	var _current = '';   // the ready case, or ''
	var _hidden = '';    // the case Open or Later was pressed for
	var _chimed = '';

	var _Tick = function ()
	{
		var popup = $( '#CsWatchPopup' );
		if ( popup && popup.IsValid() )
		{
			var c = CsWatchData.Case();
			var ready = !!( c && c.state === 'ready' && c.caseId !== '0' && c.file );
			var playing = false;
			try { playing = GameStateAPI.IsDemoOrHltv(); } catch ( e ) {}
			_current = ready ? c.caseId : '';
			var show = ready && !playing && _hidden !== c.caseId;
			if ( show )
			{
				var text = $( '#CsWatchPopupText' );
				if ( text )
					text.text = 'Case ' + c.caseId + ' is ready for you to review. Watch it from the Suspect\'s eyes and give your verdict.';
				if ( _chimed !== c.caseId )
				{
					_chimed = c.caseId;
					$.DispatchEvent( 'PlaySoundEffect', 'UIPanorama.inventory_new_item', 'MOUSE' );
				}
			}
			popup.SetHasClass( 'cs-watch-popup--hidden', !show );
		}
		$.Schedule( 2.0, _Tick );
	};

	var _Open = function ()
	{
		_hidden = _current;
		$( '#CsWatchPopup' ).AddClass( 'cs-watch-popup--hidden' );
		MainMenu.NavigateToTab( 'JsWatch', 'mainmenu_watch' );
		// The Watch panel listens for NavigateToTab (mainmenu_watch.js).
		$.Schedule( 0.3, function () { $.DispatchEvent( 'NavigateToTab', 'JsDownloaded' ); } );
	};

	var _Later = function ()
	{
		_hidden = _current;
		$( '#CsWatchPopup' ).AddClass( 'cs-watch-popup--hidden' );
	};

	$.Schedule( 3.0, _Tick );
	return { Open: _Open, Later: _Later };
} )();
