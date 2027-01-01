'use strict';
// CS:GO Project: the Watch tab's Case Watch and Your Matches panels
// (8 Dec 2026, menu/pbin_watch.py). Loaded by mainmenu_watch.xml after
// mainmenu_watch.js, which calls CsWatch.Init, CsWatch.ShowCase and
// CsWatch.ShowRecordings.
//
// CASE WATCH. The case comes from the GC through cs_watch_in. Review
// plays the anonymous recording the launcher downloaded (csgo\cs_watch) with
// the view locked on the Suspect (spec_lock_to_accountid 100: the Suspect is
// account 100 in every anonymous recording) and voice on. The GC keeps the
// lock on for as long as the recording plays. The verdict goes back through
// cs_watch_out, and the launcher deletes the recording once it is sent.
//
// YOUR MATCHES. The recordings the game saved on this PC (csgo\cs_recordings),
// from the launcher through the GC (cs_rec_0 ...). Watch asks the launcher to
// play one, which makes it safe to play first, like the Demos page.
var CsWatch = ( function ()
{
	var _built = false;
	var _caseSeen = '';
	var _noteSeen = '';
	var _recSeen = '';
	var _answers = { aim: false, wall: false, other: false, grief: false };
	var _verdictOpen = false;
	var _ticking = false;

	var QUESTIONS = [
		{ key: 'aim', title: 'Aim help', text: 'Aimbot, triggerbot or anything that aims or shoots for them.' },
		{ key: 'wall', title: 'Wall help', text: 'Seeing or hearing enemies through walls in a way a player could not.' },
		{ key: 'other', title: 'Other help', text: 'Speed changes, bunny hop scripts, no recoil or any other cheat.' },
		{ key: 'grief', title: 'Griefing', text: 'Team killing, blocking, throwing the match on purpose or abuse.' }
	];

	var _Root = function () { return $.GetContextPanel().Data().elMainMenuRoot || $.GetContextPanel(); };

	var _Reviewed = function ( caseId )
	{
		var data = _Root().Data();
		return !!( data.csWatchReviewed && data.csWatchReviewed === caseId );
	};

	// Every panel made here with an id, by id. Looked up here rather than with
	// $( '#id' ), which only finds panels written in the layout file.
	var _ui = {};
	var _U = function ( id ) { var el = _ui[ id ]; return el && el.IsValid() ? el : null; };

	var _Make = function ( type, parent, id, classes )
	{
		var el = $.CreatePanel( type, parent, id || '' );
		( classes || '' ).split( ' ' ).forEach( function ( c ) { if ( c ) el.AddClass( c ); } );
		if ( id )
			_ui[ id ] = el;
		return el;
	};

	var _Text = function ( parent, classes, text, id )
	{
		var el = _Make( 'Label', parent, id, classes );
		el.text = text;
		return el;
	};

	var _Button = function ( parent, id, classes, text, onPress )
	{
		var el = _Make( 'Button', parent, id, 'cs-watch-btn ' + ( classes || '' ) );
		_Text( el, 'cs-watch-btn__text', text );
		el.SetPanelEvent( 'onactivate', function ()
		{
			$.DispatchEvent( 'PlaySoundEffect', 'UIPanorama.generic_button_press', 'MOUSE' );
			onPress();
		} );
		return el;
	};

	var _Brand = function ( parent, subtitle )
	{
		var head = _Make( 'Panel', parent, '', 'cs-watch-head' );
		var brand = _Make( 'Panel', head, '', 'cs-watch-brand' );
		_Text( brand, 'cs-watch-brand__word', 'CS:GO' );
		_Text( brand, 'cs-watch-brand__word cs-watch-brand__word--blue', 'WATCH' );
		_Text( head, 'cs-watch-head__sub', subtitle );
		return head;
	};

	// ---- building the two panels ------------------------------------------

	var _BuildCase = function ()
	{
		var tab = $( '#JsDownloaded' );
		if ( !tab )
			return;
		tab.RemoveAndDeleteChildren();
		tab.AddClass( 'cs-watch' );
		var page = _Make( 'Panel', tab, 'CsWatchPage', 'cs-watch-page' );
		_Brand( page, 'Review reported matches and help keep CS:GO Project fair.' );

		var columns = _Make( 'Panel', page, '', 'cs-watch-columns' );
		var card = _Make( 'Panel', columns, 'CsWatchCard', 'cs-watch-card' );
		_Text( card, 'cs-watch-card__label', 'YOUR CASE', 'CsWatchCaseLabel' );
		_Text( card, 'cs-watch-card__title', 'Looking for a case...', 'CsWatchCaseTitle' );
		_Text( card, 'cs-watch-card__body', '', 'CsWatchCaseBody' );
		var bar = _Make( 'Panel', card, 'CsWatchBar', 'cs-watch-bar hidden' );
		_Make( 'Panel', bar, 'CsWatchBarFill', 'cs-watch-bar__fill' );
		var buttons = _Make( 'Panel', card, 'CsWatchButtons', 'cs-watch-card__buttons' );
		_Button( buttons, 'CsWatchReview', 'cs-watch-btn--main', 'REVIEW THE CASE', _Review );
		_Button( buttons, 'CsWatchVerdictOpen', '', 'GIVE A VERDICT', _OpenVerdict );
		_Button( buttons, 'CsWatchSkip', 'cs-watch-btn--quiet', 'SKIP THIS CASE', _Skip );
		_Text( card, 'cs-watch-card__hint', '', 'CsWatchHint' );

		var verdict = _Make( 'Panel', card, 'CsWatchVerdict', 'cs-watch-verdict hidden' );
		_Text( verdict, 'cs-watch-verdict__title', 'What did the Suspect do? Tick only what you are sure of.' );
		QUESTIONS.forEach( function ( q )
		{
			var row = _Make( 'Button', verdict, 'CsWatchQ_' + q.key, 'cs-watch-q' );
			var box = _Make( 'Panel', row, '', 'cs-watch-q__box' );
			_Text( box, 'cs-watch-q__tick', '' );
			var words = _Make( 'Panel', row, '', 'cs-watch-q__words' );
			_Text( words, 'cs-watch-q__title', q.title );
			_Text( words, 'cs-watch-q__text', q.text );
			row.SetPanelEvent( 'onactivate', function ()
			{
				_answers[ q.key ] = !_answers[ q.key ];
				row.SetHasClass( 'cs-watch-q--on', _answers[ q.key ] );
				$.DispatchEvent( 'PlaySoundEffect', 'UIPanorama.generic_button_press', 'MOUSE' );
				_UpdateVerdictButton();
			} );
		} );
		var verdictButtons = _Make( 'Panel', verdict, '', 'cs-watch-card__buttons' );
		_Button( verdictButtons, 'CsWatchSend', 'cs-watch-btn--main', 'SEND VERDICT: NOTHING WRONG', _SendVerdict );
		_Button( verdictButtons, 'CsWatchVerdictBack', 'cs-watch-btn--quiet', 'BACK', function () { _ShowVerdict( false ); } );

		var side = _Make( 'Panel', columns, '', 'cs-watch-side' );
		_Text( side, 'cs-watch-side__title', 'HOW IT WORKS' );
		[
			'Cases are matches other players reported. Each one is checked by several players before anything happens.',
			'Everyone in the recording is anonymous: no names, no pictures, no profiles. The player you are checking is called the Suspect.',
			'You watch from the Suspect\'s eyes only and cannot switch to anyone else.',
			'Voice and text chat are on, so you can hear the callouts that may explain what looks like a wall hack.',
			'Watch as much as you need, then give your verdict here. Once it is sent the recording is deleted from your PC.',
			'If you are not sure, tick nothing or skip the case. Only tick what you saw clearly.'
		].forEach( function ( line ) { _Text( side, 'cs-watch-side__line', line ); } );
	};

	var _BuildRecordings = function ()
	{
		var tab = $( '#JsYourMatches' );
		if ( !tab )
			return;
		tab.RemoveAndDeleteChildren();
		tab.AddClass( 'cs-watch' );
		var page = _Make( 'Panel', tab, 'CsRecPage', 'cs-watch-page' );
		// Just the replays of the player's own matches: no Case Watch
		// branding here, it is a plain list like Valve's.
		var head = _Make( 'Panel', page, '', 'cs-watch-head' );
		_Text( head, 'cs-rec-head__title', 'YOUR MATCHES' );
		_Text( head, 'cs-watch-head__sub', 'Replays of your matches saved on this PC.' );
		var tools = _Make( 'Panel', head, '', 'cs-watch-head__tools' );
		_Button( tools, 'CsRecRefresh', 'cs-watch-btn--quiet', 'REFRESH', _AskRecordings );
		_Text( page, 'cs-watch-note hidden', '', 'CsRecNote' );
		_Text( page, 'cs-watch-empty hidden', 'No replays found. The game saves one of every match you play while '
			+ '"Save a recording of every match" is on in the launcher\'s Settings. The launcher has to be open for '
			+ 'this list to fill in.', 'CsRecEmpty' );
		_Make( 'Panel', page, 'CsRecList', 'cs-rec-list' );
	};

	// ---- the case ---------------------------------------------------------

	var _ShowVerdict = function ( open )
	{
		_verdictOpen = open;
		var verdict = _U( 'CsWatchVerdict' );
		var buttons = _U( 'CsWatchButtons' );
		if ( verdict ) verdict.SetHasClass( 'hidden', !open );
		if ( buttons ) buttons.SetHasClass( 'hidden', open );
		if ( open )
			_UpdateVerdictButton();
	};

	var _UpdateVerdictButton = function ()
	{
		var send = _U( 'CsWatchSend' );
		if ( !send )
			return;
		var picked = QUESTIONS.filter( function ( q ) { return _answers[ q.key ]; } ).map( function ( q ) { return q.title.toUpperCase(); } );
		var label = send.GetChild( 0 );
		if ( label )
			label.text = picked.length ? 'SEND VERDICT: ' + picked.join( ', ' ) : 'SEND VERDICT: NOTHING WRONG';
	};

	var _UpdateCase = function ( force )
	{
		var c = CsWatchData.Case();
		var key = c ? c.count : 'none';
		if ( !force && key === _caseSeen )
			return;
		_caseSeen = key;
		var title = _U( 'CsWatchCaseTitle' );
		if ( !title )
			return;
		var body = _U( 'CsWatchCaseBody' );
		var hint = _U( 'CsWatchHint' );
		var bar = _U( 'CsWatchBar' );
		var fill = _U( 'CsWatchBarFill' );
		var card = _U( 'CsWatchCard' );
		var state = c ? c.state : 'none';
		var ready = state === 'ready' && c.caseId !== '0' && c.file;
		_U( 'CsWatchReview' ).SetHasClass( 'hidden', !ready );
		_U( 'CsWatchVerdictOpen' ).SetHasClass( 'hidden', !ready );
		_U( 'CsWatchSkip' ).SetHasClass( 'hidden', !ready );
		bar.SetHasClass( 'hidden', !( state === 'downloading' || state === 'preparing' ) );
		card.SetHasClass( 'cs-watch-card--ready', !!ready );
		hint.text = '';
		if ( !ready && _verdictOpen )
			_ShowVerdict( false );

		if ( ready )
		{
			_U( 'CsWatchCaseLabel' ).text = 'CASE ' + c.caseId;
			title.text = 'A case is ready for you';
			body.text = 'Watch the match from the Suspect\'s eyes, then give your verdict. Everyone in it is anonymous.';
			var reviewed = _Reviewed( c.caseId );
			_U( 'CsWatchVerdictOpen' ).enabled = reviewed;
			hint.text = reviewed ? 'Press Escape during the recording to come back here.'
				: 'Review the case first. Giving a verdict unlocks once you have started watching.';
			return;
		}
		_U( 'CsWatchCaseLabel' ).text = 'YOUR CASE';
		if ( state === 'preparing' )
		{
			title.text = 'Getting your case ready';
			body.text = 'The game servers are making an anonymous copy of the match. This can take a minute or two.';
			fill.style.width = '15%';
		}
		else if ( state === 'downloading' )
		{
			title.text = 'Downloading your case';
			body.text = 'The anonymous recording is on its way to your PC. ' + c.percent + '% done.';
			fill.style.width = Math.max( 3, Math.min( 100, c.percent ) ) + '%';
		}
		else if ( state === 'error' )
		{
			title.text = 'The case could not be got';
			body.text = ( c.message ? c.message + '. ' : '' ) + 'Another try is made in a few minutes.';
		}
		else if ( state === 'sent' )
		{
			title.text = 'Thank you';
			body.text = c.message || 'Your verdict was sent.';
		}
		else
		{
			title.text = 'No case right now';
			body.text = 'A new case is looked for every couple of minutes while the game is open. '
				+ 'You get a pop-up on the main menu when one is ready.';
		}
	};

	var _Review = function ()
	{
		var c = CsWatchData.Case();
		if ( !c || c.state !== 'ready' || !c.file || !/^[A-Za-z0-9_\/]+$/.test( c.file ) )
			return;
		_Root().Data().csWatchReviewed = c.caseId;
		CsWatchData.Send( 'r' + c.caseId );
		GameInterfaceAPI.ConsoleCommand( 'spec_lock_to_accountid 100; voice_enable 1; playdemo ' + c.file );
		_KeepInEye( c.caseId, 0, false );
		_UpdateCase( true );
	};

	// Puts the view in the Suspect's eyes once the recording has loaded, and
	// back again if anything (a key, the console) changes it. The GC keeps the
	// target locked on the Suspect the whole time.
	var _KeepInEye = function ( caseId, seconds, started )
	{
		var c = CsWatchData.Case();
		if ( !c || c.caseId !== caseId || c.state !== 'ready' || seconds > 4 * 60 * 60 )
			return;
		var playing = false;
		try { playing = GameStateAPI.IsDemoOrHltv(); } catch ( e ) { playing = seconds > 5; }
		if ( playing )
			GameInterfaceAPI.ConsoleCommand( 'spec_mode 4' );
		else if ( started || seconds > 60 )
			return; // the recording has stopped, or never started
		$.Schedule( 1.0, function () { _KeepInEye( caseId, seconds + 1, started || playing ); } );
	};

	var _OpenVerdict = function ()
	{
		var c = CsWatchData.Case();
		if ( !c || c.state !== 'ready' || !_Reviewed( c.caseId ) )
			return;
		_answers = { aim: false, wall: false, other: false, grief: false };
		QUESTIONS.forEach( function ( q ) { var row = $( '#CsWatchQ_' + q.key ); if ( row ) row.RemoveClass( 'cs-watch-q--on' ); } );
		_ShowVerdict( true );
	};

	var _StopRecording = function ()
	{
		var playing = false;
		try { playing = GameStateAPI.IsDemoOrHltv(); } catch ( e ) {}
		if ( playing )
			GameInterfaceAPI.ConsoleCommand( 'disconnect' );
	};

	var _SendVerdict = function ()
	{
		var c = CsWatchData.Case();
		if ( !c || c.state !== 'ready' )
			return;
		var picked = QUESTIONS.filter( function ( q ) { return _answers[ q.key ]; } ).map( function ( q ) { return q.title; } );
		var message = 'Case ' + c.caseId + ': ' + ( picked.length ? 'the Suspect is guilty of ' + picked.join( ', ' ).toLowerCase() + '.'
			: 'the Suspect did nothing wrong.' ) + '\n\nA verdict cannot be changed once it is sent, and the recording is deleted from your PC.';
		UiToolkitAPI.ShowGenericPopupOkCancel( 'Send this verdict?', message, '', function ()
		{
			var answer = 'v' + c.caseId + ':' + ( _answers.aim ? 1 : 0 ) + ( _answers.wall ? 1 : 0 ) + ( _answers.other ? 1 : 0 ) + ( _answers.grief ? 1 : 0 );
			_StopRecording();
			// A moment for the recording to close, so the launcher can delete it.
			$.Schedule( 1.0, function () { CsWatchData.Send( answer ); } );
			_ShowVerdict( false );
			_U( 'CsWatchCaseTitle' ).text = 'Sending your verdict...';
		}, function () {} );
	};

	var _Skip = function ()
	{
		var c = CsWatchData.Case();
		if ( !c || c.state !== 'ready' )
			return;
		UiToolkitAPI.ShowGenericPopupOkCancel( 'Skip this case?', 'It goes back to be checked by someone else, and a new case is looked for.', '', function ()
		{
			_StopRecording();
			$.Schedule( 1.0, function () { CsWatchData.Send( 's' + c.caseId ); } );
		}, function () {} );
	};

	// ---- your matches -----------------------------------------------------

	var _AskRecordings = function ()
	{
		CsWatchData.Send( 'l' );
	};

	var _Size = function ( bytes )
	{
		return bytes >= 1073741824 ? ( bytes / 1073741824 ).toFixed( 1 ) + ' GB' : Math.max( 1, Math.round( bytes / 1048576 ) ) + ' MB';
	};

	var _When = function ( unix )
	{
		if ( !unix )
			return '';
		var d = new Date( unix * 1000 );
		var months = [ 'Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec' ];
		var two = function ( n ) { return ( n < 10 ? '0' : '' ) + n; };
		return d.getDate() + ' ' + months[ d.getMonth() ] + ' ' + d.getFullYear() + ', ' + two( d.getHours() ) + ':' + two( d.getMinutes() );
	};

	var _Length = function ( seconds )
	{
		var m = Math.floor( seconds / 60 );
		return m >= 60 ? Math.floor( m / 60 ) + 'h ' + ( m % 60 ) + 'm' : m + ' min';
	};

	var _UpdateRecordings = function ( force )
	{
		var list = CsWatchData.Recordings();
		var key = list.map( function ( r ) { return r.file + r.flags + r.seconds; } ).join( ',' );
		if ( !force && key === _recSeen )
			return;
		_recSeen = key;
		var parent = _U( 'CsRecList' );
		if ( !parent )
			return;
		parent.RemoveAndDeleteChildren();
		_U( 'CsRecEmpty' ).SetHasClass( 'hidden', list.length > 0 );
		list.forEach( function ( r, i )
		{
			var row = _Make( 'Panel', parent, 'CsRec' + i, 'cs-rec' );
			var icon = _Make( 'Image', row, '', 'cs-rec__map' );
			icon.SetImage( 'file://{images}/map_icons/map_icon_' + r.map + '.svg' );
			var words = _Make( 'Panel', row, '', 'cs-rec__words' );
			_Text( words, 'cs-rec__title', CsWatchData.MapTitle( r.map ) );
			var bits = [ _When( r.playedAt ) ];
			if ( r.seconds > 0 ) bits.push( _Length( r.seconds ) );
			bits.push( _Size( r.bytes ) );
			if ( r.flags.indexOf( 'g' ) >= 0 ) bits.push( 'server recording' );
			_Text( words, 'cs-rec__info', bits.join( '  ·  ' ) );
			if ( r.flags.indexOf( 'w' ) >= 0 )
			{
				_Text( row, 'cs-rec__live', 'BEING RECORDED' );
				return;
			}
			_Button( row, '', 'cs-watch-btn--main cs-rec__watch', 'WATCH', function ()
			{
				CsWatchData.Send( 'p' + CsWatchData.ToHex( r.file ) );
				_ShowNote( 'Getting the recording ready...' );
			} );
		} );
	};

	var _ShowNote = function ( text )
	{
		var note = _U( 'CsRecNote' );
		if ( !note )
			return;
		note.text = text;
		note.SetHasClass( 'hidden', !text );
	};

	var _UpdateNote = function ()
	{
		var note = CsWatchData.Note();
		if ( !note || note.count === _noteSeen )
			return;
		_noteSeen = note.count;
		_ShowNote( note.text );
	};

	// ---- running ----------------------------------------------------------

	var _Tick = function ()
	{
		_UpdateCase( false );
		_UpdateNote();
		_UpdateRecordings( false );
		$.Schedule( 1.0, _Tick );
	};

	var _Init = function ()
	{
		if ( _built )
			return;
		_built = true;
		_BuildCase();
		_BuildRecordings();
		_UpdateCase( true );
		_UpdateRecordings( true );
		_AskRecordings();
		var note = CsWatchData.Note();
		_noteSeen = note ? note.count : '-'; // an old message is not shown again
		if ( !_ticking )
		{
			_ticking = true;
			$.Schedule( 1.0, _Tick );
		}
	};

	var _ShowCase = function ()
	{
		_Init();
		_UpdateCase( true );
	};

	var _ShowRecordings = function ()
	{
		_Init();
		_AskRecordings();
		_UpdateRecordings( true );
	};

	return { Init: _Init, ShowCase: _ShowCase, ShowRecordings: _ShowRecordings };
} )();
