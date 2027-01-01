"""The Armory's inspect and buy popup (operation_store_inspect), and the glove pictures it shows.

Part of pbin_operation.py, which is the tool to run. Split out on 19 Dec 2026.
"""
from pbin_operation_edit import sub, tabs


# ---------------------------------------------------------------------------
# scripts/operation/operation_store_inspect.js and its stylesheet
# ---------------------------------------------------------------------------

def patch_inspect_js(js):
    js = sub(js, '''    var _m_recievedRewardId = '';
''', '''    var _m_recievedRewardId = '';

    // --- CS:GO Project: the CS2 Ports operation (cs_operation, pbin_operation.py) ---
    // A CS2 Ports reward holds up to 29 skins; one of more than 16 draws on
    // smaller tiles (operation_store_inspect.css) so every one fits. Each skin
    // keeps its own rarity colour, which a collection needs (mixed rarities).
    var CS_OP_TRAY_SMALL_FROM = 17;

    // Gloves (4 Nov 2026): the client's loot-list gloves carry no finish, so
    // ItemImage drew the bare hands model. Each glove gets its own light icon
    // instead, by its place in the loot list (pbin_operation.py writes the
    // list from items_game_cs2.txt). An icon the item itself names wins.
    var CS_OP_GLOVE_ICONS = %%GLOVE_ICONS%%;

    // An opened knife stack (up to 12 finishes): as many tiles per row as fit
    // the popup with a margin, rows evened out, a small gap between tiles.
    var _CsLayoutExpanded = function( elGroup, elParent )
    {
        var tiles = elGroup.Children();
        if ( !tiles.length )
            return;
        var sx = elGroup.actualuiscale_x || 1;
        var sy = elGroup.actualuiscale_y || 1;
        var gap = 12;
        var tileW = tiles[ 0 ].actuallayoutwidth / sx + gap;
        var tileH = tiles[ 0 ].actuallayoutheight / sy + gap;
        var avail = ( elParent ? elParent.actuallayoutwidth / sx : 1600 ) - 200;
        var perRow = Math.max( 1, Math.min( tiles.length, Math.floor( avail / tileW ) ) );
        var rows = Math.ceil( tiles.length / perRow );
        perRow = Math.ceil( tiles.length / rows );
        elGroup.style.width = ( tileW * perRow ) + 'px;';
        elGroup.style.height = ( tileH * rows ) + 'px;';
        tiles.forEach( function( tile, index )
        {
            tile.style.x = ( tileW * ( index % perRow ) ) + 'px;';
            tile.style.y = ( tileH * Math.floor( index / perRow ) ) + 'px;';
        } );
    };

    // Buy 1 / 5 / 10 on a collection (4 Nov 2026) and a pin capsule (round
    // 30). The stock button is Buy 1; two more beside it send 5 or 10 redeems
    // (one each, a quarter second apart: csgo_gc answers every one), and the
    // reveal shows the rarest.
    var _CsBuyCount = 1;
    var _CsReceived = [];

    // Round 32: while a purchase is in flight the Armory marks the top panel (cs_armory_busy = when, in ms), and the
    // inventory tab then holds back its "new items" screen (mainmenu_inventory.js; the owner: "sometimes buying from the
    // armoury instantly shows the new item screen with the item while the animation plays below" -- it came up
    // whenever the Inventory was the tab under the Armory, as csgo_gc's item lands the moment it is bought). The
    // reveal shows what was bought and acknowledges it, so the screen never comes for it afterwards either. The
    // mark lapses after 40 s by itself (a popup closed mid-roll).
    var _CsTopPanel = function()
    {
        var p = $.GetContextPanel();
        while ( p.GetParent() )
            p = p.GetParent();
        return p;
    };
    var _CsSetArmoryBusy = function( bBusy )
    {
        try
        {
            _CsTopPanel().SetAttributeString( 'cs_armory_busy', bBusy ? String( Date.now() ) : '' );
        }
        catch ( e ) {}
    };
    var _CsAcknowledgeBought = function()
    {
        var ids = _CsReceived.length ? _CsReceived.slice() : ( _m_recievedRewardId ? [ _m_recievedRewardId ] : [] );
        ids.forEach( function( id )
        {
            try
            {
                if ( !InventoryAPI.IsValidItemID( id ) )
                    return;
                InventoryAPI.SetItemSessionPropertyValue( id, 'item_pickup_method', ItemInfo.GetItemPickUpMethod( id ) );
                InventoryAPI.SetItemSessionPropertyValue( id, 'recent', '1' );
                InventoryAPI.AcknowledgeNewItembyItemID( id );
            }
            catch ( e ) {}
        } );
    };

    // Round 35 (10 Nov 2026: "some items are showing an item not retrievable error then giving the item anyways
    // but with a slight delay"). The reveal used to give up after a fixed 4 s (5 s for a music kit, 6 s in the roll)
    // and then showed the game's "We are unable to retrieve your item" whenever csgo_gc's answer came later than
    // that -- and the item turned up a moment after. csgo_gc itself waits up to mint_timeout_ms (20 s) for the
    // launcher, so the page now waits for the items themselves: up to CS_WAIT_LIMIT s after the click, and after
    // each item that came (a Buy 5 / 10 is answered one redeem after another). A quick answer looks exactly as
    // before. Past CS_WAIT_SHOW s with something still to come the page says it is still getting the item. Only
    // when nothing came in the whole time does the page close, with a plain message that says what csgo_gc tells
    // the player in the chat (a refusal says why there, a slow launcher that the item follows).
    var CS_WAIT_LIMIT = 25;
    var CS_WAIT_SHOW = 6;
    var _CsClickAt = 0;         // when the purchase was confirmed, in s
    var _CsLastInAt = 0;        // when the last item came, in s (0: none yet)

    var _CsNow = function()
    {
        return Date.now() / 1000;
    };

    // when the page stops waiting for the items still to come
    var _CsGiveUpAt = function()
    {
        var nAsked = Math.max( 1, _CsBuyCount );
        // round 36: every buy answered and at least one of them refused -- nothing left to wait for
        var oNo = _CsRefused();
        if ( oNo.n > 0 && _CsReceived.length + oNo.n >= nAsked )
            return 0;
        return Math.max( _CsClickAt + CS_WAIT_LIMIT + 0.25 * ( nAsked - 1 ), _CsLastInAt ? _CsLastInAt + CS_WAIT_LIMIT : 0 );
    };

    var _CsAllIn = function()
    {
        return _CsReceived.length >= Math.max( 1, _CsBuyCount );
    };

    // a new word, or its English while csgo_english.txt does not have it yet
    var _CsText = function( strToken, strEnglish )
    {
        var s = $.Localize( strToken );
        // the game hands back the token without its '#' when csgo_english.txt lacks it (2 Dec 2026: players saw
        // the raw op_cs2ports_item_not_here), so that counts as missing too
        return ( !s || s === strToken || s === strToken.replace( /^#/, '' ) || s.charAt( 0 ) === '#' ) ? strEnglish : s;
    };

    // Round 36 (3 Dec 2026): a refused buy stops the wait at once. csgo_gc puts every refusal into the
    // cs_armory_answer cvar ("x" + hex of "count|kind|reason", the count going up by one each time;
    // ClientProgress::SetOperationRefused). The page notes the count at the click, and once every buy has been
    // answered (an item or a refusal) with at least one refusal, it stops and shows the host's reason. Before
    // this a player was refused in 42 ms (the host had an older items_game.txt) and the reel rolled on for the
    // full 25 s. The page makes the cvar itself (setinfo) the first time; an older csgo_gc just never answers.
    var _CsAnswer = function()
    {
        var raw = '';
        try { raw = String( GameInterfaceAPI.GetSettingString( 'cs_armory_answer' ) || '' ); } catch ( e ) {}
        var none = { n: 0, kind: '', why: '', raw: raw };
        if ( raw.charAt( 0 ) !== 'x' || raw.length < 3 )
            return none;
        var hex = raw.substring( 1 );
        var esc = '';
        for ( var i = 0; i + 1 < hex.length; i += 2 )
            esc += '%' + hex.substr( i, 2 );
        var text = '';
        try { text = decodeURIComponent( esc ); } catch ( e ) { return none; }
        var parts = text.split( '|' );
        return { n: Number( parts[ 0 ] ) || 0, kind: parts[ 1 ] || '', why: parts.slice( 2 ).join( '|' ), raw: raw };
    };

    // the count at the click; makes the cvar when it is not there yet
    var _CsAnswerStart = function()
    {
        var o = _CsAnswer();
        if ( !o.raw )
        {
            try { GameInterfaceAPI.ConsoleCommand( 'setinfo cs_armory_answer ""' ); } catch ( e ) {}
        }
        return o.n;
    };

    var _CsAnswerAtClick = 0;
    var _CsRefusedSeen = { n: 0, why: '' };
    var _CsRefusedReadAt = 0;

    // the buys refused since the click (and the last reason), read again at most five times a second
    var _CsRefused = function()
    {
        var t = _CsNow();
        if ( t - _CsRefusedReadAt >= 0.2 )
        {
            _CsRefusedReadAt = t;
            var o = _CsAnswer();
            if ( o.n > _CsAnswerAtClick )
                _CsRefusedSeen = { n: o.n - _CsAnswerAtClick, why: o.why };
        }
        return _CsRefusedSeen;
    };

    var _CsWaitWords = function()
    {
        return Math.max( 1, _CsBuyCount ) > 1
            ? _CsText( '#op_cs2ports_getting_items', 'Getting your items\\u2026 the server is busy, this can take a few more seconds.' )
            : _CsText( '#op_cs2ports_getting_item', 'Getting your item\\u2026 the server is busy, this can take a few more seconds.' );
    };

    // nothing came in the whole wait: said plainly, as csgo_gc says it in the chat (never "unable to retrieve")
    var _CsShowNotHere = function()
    {
        // round 36: the host said no -- its reason, straight away
        _CsRefusedReadAt = 0;
        var oNo = _CsRefused();
        if ( oNo.n > 0 )
        {
            UiToolkitAPI.ShowGenericPopupOk(
                _CsText( '#op_cs2ports_nav', 'Armory' ),
                _CsText( '#op_cs2ports_refused', 'Nothing was bought and no Stars were spent.' ) +
                    ( oNo.why ? ' ' + oNo.why : '' ),
                '',
                function() {},
                function() {}
            );
            return;
        }
        UiToolkitAPI.ShowGenericPopupOk(
            _CsText( '#op_cs2ports_nav', 'Armory' ),
            _CsText( '#op_cs2ports_item_not_here', 'Your item has not arrived yet. If your Stars were spent, it is on its way ' +
                'and will show in your inventory shortly. If they were not spent, nothing was bought: the message from ' +
                'CS:GO Project in the chat says why.' ),
            '',
            function() {},
            function() {}
        );
    };

    // the stock spinner (its "Getting your reward..." under it); bSlow: our words instead, the wait is a long one
    var _CsSpinner = function( bSlow )
    {
        try
        {
            _m_cp.FindChildInLayoutFile( 'id-store-inspect-container' ).AddClass( 'hide' );
            _m_cp.FindChildInLayoutFile( 'id-store-inspect-movie' ).AddClass( 'unblur' );
            var elLoading = _m_cp.FindChildInLayoutFile( 'id-store-inspect-loading' );
            elLoading.RemoveClass( 'hide' );
            if ( bSlow )
            {
                elLoading.Children().forEach( function( el )
                {
                    if ( el.paneltype === 'Label' )
                        el.text = _CsWaitWords();
                } );
            }
        }
        catch ( e ) {}
    };

    // the stock spinner's reveal: never before the stock time (nMin s after the click), then as soon as every item
    // asked for is in, or when the wait is over
    var _CsRevealWhenAll = function( fnReveal, nMin )
    {
        var bSlow = false;
        var fnPoll = function()
        {
            if ( !_m_cp.IsValid() )
                return;
            var t = _CsNow();
            if ( ( t >= _CsClickAt + nMin && _CsAllIn() ) || t >= _CsGiveUpAt() )
            {
                fnReveal();
                return;
            }
            if ( !bSlow && t >= _CsClickAt + Math.max( nMin, CS_WAIT_SHOW ) )
            {
                bSlow = true;
                _CsSpinner( true );
            }
            $.Schedule( 0.1, fnPoll );
        };
        fnPoll();
    };

    // Round 32: a music kit needs no roll (the owner: "Music kits in armory don't need animation when bought"): the
    // reveal comes as soon as csgo_gc's answer is in. Round 35: it waits as long as the roll does (it gave up
    // after 5 s); past 1.5 s the stock spinner shows, past CS_WAIT_SHOW s with our words under it
    var _CsRevealWhenIn = function( fnReveal )
    {
        var elConfirm = _m_cp.FindChildInLayoutFile( 'id-op-inspect-shop-get-confirm' );
        if ( elConfirm )
            elConfirm.AddClass( 'hide' );
        var nSpin = 0;
        var fnPoll = function()
        {
            if ( !_m_cp.IsValid() )
                return;
            if ( _CsReceived.length > 0 )
            {
                $.Schedule( 0.15, function() { if ( _m_cp.IsValid() ) fnReveal(); } );
                return;
            }
            var t = _CsNow();
            if ( t >= _CsGiveUpAt() )
            {
                fnReveal();
                return;
            }
            if ( nSpin < 1 && t >= _CsClickAt + 1.5 )
            {
                nSpin = 1;
                _CsSpinner( false );
            }
            if ( nSpin < 2 && t >= _CsClickAt + CS_WAIT_SHOW )
            {
                nSpin = 2;
                _CsSpinner( true );
            }
            $.Schedule( 0.1, fnPoll );
        };
        fnPoll();
    };

    // Round 30: a music kit's page also sells its StatTrak version (the owner: "Yes,
    // StatTrak versions too"), a reward of its own in the season
    // (selfopeningitem_cs2ports_mkst_<kit>) with no tile in the shop. The
    // StatTrak button picks it; the confirm row and the redeem then go by it.
    var _CsBuyStat = false;
    var _CsStatReward = null;   // { idx, cost } of the kit's StatTrak reward

    // a purchase button beside the stock one, made the way the stock one is
    var _CsMakeBuyButton = function( elRow, id, strClass )
    {
        var elBtn = elRow.FindChildInLayoutFile( id );
        if ( elBtn )
            return elBtn;
        elBtn = $.CreatePanel( 'Button', elRow, id );
        elBtn.AddClass( 'op-store-inspect-purchase-container' );
        elBtn.AddClass( 'cs-op-buy-many' );
        if ( strClass )
            elBtn.AddClass( strClass );
        elBtn.hittestchildren = false;
        var elInner = $.CreatePanel( 'Panel', elBtn, '' );
        elInner.AddClass( 'op-store-inspect-purchase__text-icon' );
        var elText = $.CreatePanel( 'Label', elInner, id + '_label' );
        elText.html = true;
        elText.AddClass( 'op-store-progress__pass-upsell__text-btn' );
        elText.AddClass( 'op-store-progress__pass-upsell__text-btn--fit-children' );
        var elStar = $.CreatePanel( 'Image', elInner, '' );
        elStar.AddClass( 'op-store-shop-balance__icon-inspect' );
        elStar.SetImage( 'file://{images}/icons/ui/icon_star_multi.svg' );
        return elBtn;
    };

    // the kit's StatTrak reward in this season, or null
    var _CsFindStatReward = function()
    {
        var strName = InventoryAPI.GetItemDefinitionName( _m_rewardId ) || '';
        var strStat = strName.replace( 'selfopeningitem_cs2ports_mk_', 'selfopeningitem_cs2ports_mkst_' );
        if ( strStat === strName )
            return null;
        var oFound = null;
        ( OperationUtil.GetRewardsData() || [] ).forEach( function( oReward )
        {
            if ( !oFound && InventoryAPI.GetItemDefinitionName( oReward.itempremium.ids[ 0 ] ) === strStat )
                oFound = { idx: Number( oReward.idx ), cost: Number( oReward.points ) };
        } );
        return oFound;
    };

    // a music kit: "Get the <kit>" / "Spend N to get the <kit>", StatTrak when that is the one being bought
    var _CsKitWords = function()
    {
        var strKit = ( _m_aLootist && _m_aLootist.length ) ? InventoryAPI.GetItemName( _m_aLootist[ 0 ] ) : '';
        if ( !strKit )
            strKit = ItemInfo.GetName( _m_rewardId );
        _m_cp.SetDialogVariable( 'item_name', ( _CsBuyStat ? $.Localize( '#strange' ) + ' ' : '' ) + strKit );
        var elGet = _m_cp.FindChildInLayoutFile( 'id-op-store-inspect-get-reward-text' );
        if ( elGet )
            elGet.text = $.Localize( '#op_coin_get_reward_case', _m_cp );
        var elDesc = _m_cp.FindChildInLayoutFile( 'id-op-inspect-shop-get-confirm-desc-label' );
        if ( elDesc )
            elDesc.text = $.Localize( 'op_stars_use_confirm_case', _m_cp );
    };

    var _CsSetUpBuyMany = function()
    {
        var elRow = _m_cp.FindChildInLayoutFile( 'id-op-inspect-shop-get-reward' );
        if ( !elRow )
            return;
        var strKind = OperationUtil.GetCs2PortsKind( { itempremium: { ids: [ _m_rewardId ] } } );
        var isMany = strKind === 'col' || strKind === 'pin';
        var oInfo = OperationUtil.GetOperationInfo();
        [ 5, 10 ].forEach( function( n )
        {
            var id = 'id-cs-op-buy-' + n;
            var elBtn = elRow.FindChildInLayoutFile( id );
            if ( !isMany )
            {
                if ( elBtn )
                    elBtn.visible = false;
                return;
            }
            elBtn = _CsMakeBuyButton( elRow, id, '' );
            elBtn.visible = true;
            var elLabel = elBtn.FindChildInLayoutFile( id + '_label' );
            elLabel.SetDialogVariableInt( 'buy_count', n );
            elLabel.SetDialogVariableInt( 'buy_cost', n * _m_rewardCost );
            elLabel.text = $.Localize( '#op_cs2ports_buy_many', elLabel );
            elBtn.enabled = oInfo.bPremiumUser && n * _m_rewardCost <= oInfo.nRedeemableBalance;
            elBtn.SetPanelEvent( 'onactivate', function() { _CsBuyCount = n; _CsBuyStat = false; OnActivateShowHideConfirm( true ); } );
        } );

        // a music kit: its StatTrak version beside it
        _CsStatReward = strKind === 'mk' ? _CsFindStatReward() : null;
        var elStat = elRow.FindChildInLayoutFile( 'id-cs-op-buy-st' );
        if ( _CsStatReward )
        {
            elStat = _CsMakeBuyButton( elRow, 'id-cs-op-buy-st', 'cs-op-buy-stattrak' );
            elStat.visible = true;
            var elStatLabel = elStat.FindChildInLayoutFile( 'id-cs-op-buy-st_label' );
            elStatLabel.SetDialogVariableInt( 'buy_cost', _CsStatReward.cost );
            elStatLabel.text = $.Localize( '#op_cs2ports_buy_stattrak', elStatLabel );
            elStat.enabled = oInfo.bPremiumUser && _CsStatReward.cost <= oInfo.nRedeemableBalance;
            elStat.SetPanelEvent( 'onactivate', function() { _CsBuyCount = 1; _CsBuyStat = true; OnActivateShowHideConfirm( true ); } );
        }
        else if ( elStat )
        {
            elStat.visible = false;
        }
        if ( strKind === 'mk' )
            _CsKitWords();

        var elOne = _m_cp.FindChildInLayoutFile( 'id-op-store-inspect-get-reward-btn' );
        if ( elOne && strKind )
            elOne.SetPanelEvent( 'onactivate', function() { _CsBuyCount = 1; _CsBuyStat = false; OnActivateShowHideConfirm( true ); } );
    };

    var _CsGloveIcon = function( rewardId )
    {
        if ( InventoryAPI.GetSlot( rewardId ) !== 'clothing' || InventoryAPI.GetSlotSubPosition( rewardId ) !== 'clothing_hands' )
            return '';
        var img = InventoryAPI.GetItemInventoryImage( rewardId );
        if ( img && img.indexOf( 'default_generated/' ) >= 0 )
            return img;
        var list = CS_OP_GLOVE_ICONS[ InventoryAPI.GetItemDefinitionName( _m_rewardId ) ];
        var idx = _m_aLootist ? _m_aLootist.indexOf( rewardId ) : -1;
        return ( list && idx >= 0 && idx < list.length ) ? list[ idx ] : '';
    };

    var _CsFitTray = function( oReward )
    {
        var elTray = _m_cp.FindChildInLayoutFile( 'id-op-inspect-rewards-tray-container' );
        if ( elTray )
            elTray.SetHasClass( 'cs-op-tray-many', OperationUtil.IsCs2PortsReward( oReward ) && oReward.lootlist.length >= CS_OP_TRAY_SMALL_FROM );
        // round 30: a reward of one item (a music kit) draws it large
        if ( elTray )
            elTray.SetHasClass( 'cs-op-tray-one', OperationUtil.IsCs2PortsReward( oReward ) && oReward.lootlist.length === 1 );
        // Valve's single-line layout (8 skins or fewer) stretches each card to
        // the tray's height with the skin small in the middle: CS2 Ports
        // rewards always wrap, on skin-sized cards, rows evened and centred
        if ( elTray && OperationUtil.IsCs2PortsReward( oReward ) )
        {
            _m_cp.SetHasClass( 'single-line', false );
            $.Schedule( 0.05, _CsCentreTray );
        }
    };

    // The cards' pitch is measured (first to second card), as many fit per row
    // as Valve's padding allows, the rows are evened out (10 skins: 5 + 5, not
    // 8 + 2; never more rows) and the padding set so the block is centred.
    var _CsCentreTray = function()
    {
        var elTray = _m_cp.FindChildInLayoutFile( 'id-op-inspect-rewards-tray-container' );
        if ( !elTray || !elTray.IsValid() )
            return;
        var kids = elTray.Children().filter( function( k ) { return k.visible; } );
        if ( kids.length === 0 )
            return;
        var sx = elTray.actualuiscale_x || 1;
        var trayW = elTray.actuallayoutwidth / sx;
        var pitch = kids.length > 1 && kids[ 1 ].actualyoffset === kids[ 0 ].actualyoffset
            ? ( kids[ 1 ].actualxoffset - kids[ 0 ].actualxoffset ) / sx
            : kids[ 0 ].actuallayoutwidth / sx + 16;
        if ( !( pitch > 0 ) || !( trayW > 0 ) )
            return;
        var perRow = Math.max( 1, Math.min( kids.length, Math.floor( ( trayW - 128 ) / pitch ) ) );
        var rows = Math.ceil( kids.length / perRow );
        perRow = Math.ceil( kids.length / rows );
        var pad = Math.max( 16, Math.floor( ( trayW - perRow * pitch - 2 ) / 2 ) );
        elTray.style.paddingLeft = pad + 'px;';
        elTray.style.paddingRight = pad + 'px;';
    };

    // The roll (rounds 15-24, 5 Nov 2026). the owner asked for it ("instead of a
    // spinner would it be possible to have a light roll across each option and
    // land on the one it picks, also for the 5 and 10 options it should do
    // this for all of them at once"), then: rarity-coloured glows, no long last
    // hop, landings one by one, the lights popping up at random instead of
    // scrolling, quicker and smoother flashes, and (round 24) "the glow looks
    // low quality and static ... more dynamci with its size and colour; the
    // half opacity looks bad ... the darkened area with the skins lighting up
    // as the scroll/random pop happens".
    //
    // How it looks. The page stays up. A dark veil fades in over the tray. One
    // light per skin bought (1, 5 or 10) pops from skin to skin at random (a
    // closed knife stack is one skin), never onto a skin just lit or already
    // landed on. A pop lights the skin up above the veil (a copy of its
    // picture drawn over the veil, so the real one stays dark) inside a glow of
    // its rarity colour in three layers with their own timing: a white-hot core
    // that flashes and dies first, the glow, and a wide halo that blooms
    // outward as it fades, so each pop goes from white to colour and grows as
    // it dies. The lights land one by one: the first CS_ROLL_FIRST s after the
    // click, then one every CS_ROLL_GAP s, each once its answer from csgo_gc is
    // in; over its last CS_ROLL_SLOW s a light slows to CS_ROLL_END_RATE pops a
    // second and its last pop is the landing. A landing chimes, the skin pops
    // larger and stays lit, the glow flares, a ring expands and fades, a light
    // streak crosses the skin, the veil deepens for a moment, and the glow and
    // halo then breathe slowly; a count shows where one comes more than once.
    // When all have landed the veil deepens a little, and after CS_ROLL_HOLD s
    // the stock reveal shows the rarest. Closing the popup stops it; the skins
    // are in the inventory either way. Anything throwing ends the roll at the
    // reveal.
    //
    // How it is built (what this Panorama does, learned in rounds 15-23):
    // - every effect is a keyframe animation restarted with TriggerClass (as
    //   Valve's own one-shot animations) or a class with a transition on both
    //   states; nothing is animated from inline styles
    // - nothing goes inside the tray: one overlay is appended to the tray's
    //   parent (no flow there) and everything on it is placed from the tiles'
    //   measured offsets; things put into the tiles moved them (round 21)
    // - wash-color and brightness on an ItemImage do nothing here, and the
    //   tiles' opacity only made them see-through (round 23): hence the veil
    //   and the copies
    // - a picture is only loaded once its panel shows, so the pictures are
    //   preloaded when the popup opens and rest at opacity 0.001, never 0
    // - a bare Label placed with x / y lands elsewhere: counts sit in a placed
    //   panel, the label aligned inside it
    // round 25 halved the pops (the owner: "make the radmon scrolling slower so its
    // less flickery"); round 28, with the limit below in place, makes them
    // quicker again and shorter (the owner: "with the limit now they can be faster
    // and change more often"): the limit keeps the tray from filling up
    var CS_ROLL_FLASHES = 24;
    var CS_ROLL_RATE = 12;
    var CS_ROLL_MIN_RATE = 5;
    var CS_ROLL_END_RATE = 4;
    var CS_ROLL_BUSY = 0.4;             // a skin popped this recently isn't picked again
    // round 27: at most about one skin in five glows at once, 1 to 5 by the
    // reward's size (the owner: "a limit on the number of glows rolling as it can
    // seem like the entire skin collection is lit up as once, maybe limit it
    // by the size of the collection"); a pop counts as glowing this long
    var CS_ROLL_LIT_PER = 5;
    var CS_ROLL_LIT_MAX = 5;
    var CS_ROLL_ACTIVE = 0.32;
    var CS_ROLL_LAND_TIME = 0.65;       // the landing animations' length (the CSS)
    var CS_ROLL_FIRST = 2.4;
    var CS_ROLL_FIRST_ONE = 1.6;        // round 30: one item (a music kit) lands sooner
    var CS_ROLL_REPOP_ONE = 0.62;       // and its pops wait for the last to fade (the halo's length)
    var CS_ROLL_GAP = 0.5;
    var CS_ROLL_SLOW = 1.0;
    var CS_ROLL_HOLD = 1.8;
    var CS_ROLL_IMG = 'file://{resources}/images/';
    // (round 26: no corner brackets, the owner: "just remove the square outline")
    var CS_ROLL_PICS = [ 'cs_roll_glow.png', 'cs_roll_core.png', 'cs_roll_ring.png', 'cs_roll_streak.png', 'cs_roll_spark.png' ];

    var _CsHex2 = function( a )
    {
        a = Math.max( 0, Math.min( 255, Math.round( a ) ) );
        return ( a < 16 ? '0' : '' ) + a.toString( 16 );
    };

    // colour c ("#rrggbb") mixed toward white by w (0..1)
    var _CsTowardWhite = function( c, w )
    {
        var out = '#';
        for ( var i = 1; i < 7; i += 2 )
        {
            var v = parseInt( c.substr( i, 2 ), 16 );
            out += _CsHex2( v + ( 255 - v ) * w );
        }
        return out;
    };

    var _CsRarityHex = function( id )
    {
        var c = ( ItemInfo.GetRarityColor( id ) || '' ).substr( 0, 7 );
        return /^#[0-9a-fA-F]{6}$/.test( c ) ? c : '#ffffff';
    };

    // The skins a light can be on: the tile that lights and the loot-list ids
    // it stands for (a knife stack: its top card, every finish of that knife)
    var _CsRollSlots = function( elTray )
    {
        var slots = [];
        elTray.Children().forEach( function( elChild )
        {
            if ( !elChild.visible )
                return;
            var m = /^id-lootlist-grp-(\\d+)$/.exec( elChild.id );
            if ( m && _m_aLootlistGroups )
            {
                var grp = _m_aLootlistGroups[ Number( m[ 1 ] ) ];
                if ( grp && elChild.GetChildCount() > 0 )
                    slots.push( { el: elChild.GetChild( 0 ), ids: _m_aLootist.slice( grp.idxBegin, grp.idxEnd ) } );
                return;
            }
            var id = elChild.GetAttributeString( 'cs_reward', '' );
            if ( id )
                slots.push( { el: elChild, ids: [ id ] } );
        } );
        return slots;
    };

    // The slot of a skin received: the loot-list id of its weapon and finish;
    // a glove by its picture (loot-list gloves carry no finish); then by name;
    // then by weapon. -1: none.
    var _CsRollSlotFor = function( slots, itemId )
    {
        var def = InventoryAPI.GetItemDefinitionIndex( itemId );
        var paint = Math.round( Number( InventoryAPI.GetItemAttributeValue( itemId, 'set item texture prefab' ) ) || 0 );
        var faux = String( InventoryAPI.GetFauxItemIDFromDefAndPaintIndex( def, paint ) );
        var img = InventoryAPI.GetItemInventoryImage( itemId ) || '';
        var name = InventoryAPI.GetItemName( itemId );
        var tests = [
            function( id ) { return String( id ) === faux; },
            function( id ) { var g = _CsGloveIcon( id ); return !!g && img.indexOf( g ) >= 0; },
            function( id ) { return !!name && InventoryAPI.GetItemName( id ) === name; },
            function( id ) { return InventoryAPI.GetItemDefinitionIndex( id ) === def; }
        ];
        for ( var t = 0; t < tests.length; ++t )
        {
            for ( var k = 0; k < slots.length; ++k )
            {
                if ( slots[ k ].ids.some( tests[ t ] ) )
                    return k;
            }
        }
        return -1;
    };

    // This Panorama loads a picture only once its panel shows, so the roll's
    // pictures are shown tiny and nearly clear in the tray's parent (no flow
    // there: no layout change) as soon as the popup opens
    var _CsRollPreload = function()
    {
        var elHost = _m_cp.FindChildInLayoutFile( 'id-op-inspect-all-models-container' );
        if ( !elHost || elHost.FindChildInLayoutFile( 'id-cs-op-roll-preload' ) )
            return;
        var elPre = $.CreatePanel( 'Panel', elHost, 'id-cs-op-roll-preload' );
        elPre.AddClass( 'cs-op-roll-preload' );
        elPre.hittest = false;
        CS_ROLL_PICS.forEach( function( name )
        {
            var elImg = $.CreatePanel( 'Image', elPre, '', { src: CS_ROLL_IMG + name, scaling: 'stretch' } );
            // (all five: the landing's sparks too)
            elImg.hittest = false;
            elImg.AddClass( 'cs-op-roll-preload__img' );
        } );
    };

    var _CsRollPlace = function( el, x, y, w, h )
    {
        el.style.x = x.toFixed( 1 ) + 'px';
        el.style.y = y.toFixed( 1 ) + 'px';
        el.style.width = w.toFixed( 1 ) + 'px';
        el.style.height = h.toFixed( 1 ) + 'px';
    };

    // a picture on the overlay, centred on (cx, cy), w x h, resting nearly clear
    var _CsRollPic = function( elParent, name, cls, cx, cy, w, h, wash )
    {
        var el = $.CreatePanel( 'Image', elParent, '', { src: CS_ROLL_IMG + name, scaling: 'stretch' } );
        el.hittest = false;
        el.AddClass( 'cs-op-roll-pic' );
        el.AddClass( cls );
        if ( wash )
            el.style.washColor = wash;
        _CsRollPlace( el, cx - w / 2, cy - h / 2, w, h );
        return el;
    };

    // false: nothing to roll over (the caller does the stock spinner)
    var _CsRoll = function( fnReveal )
    {
        var elExpanded = _m_cp.FindChildInLayoutFile( 'id-lootlist-grp-expanded' );
        if ( elExpanded && elExpanded.IsValid() )
            _RemoveGroupExpandedPanel();
        var elTray = _m_cp.FindChildInLayoutFile( 'id-op-inspect-rewards-tray-container' );
        var slots = elTray ? _CsRollSlots( elTray ) : [];
        if ( slots.length === 0 )
            return false;

        var bRevealed = false;
        var fnEnd = function()
        {
            if ( bRevealed || !_m_cp.IsValid() )
                return;
            bRevealed = true;
            fnReveal();
        };

        // the page as it is, the tray sharp (not the confirm blur), no clicks
        var elModels = _m_cp.FindChildInLayoutFile( 'id-op-inspect-all-models-container' );
        elModels.RemoveClass( 'in-confirm-mode' );
        elModels.hittestchildren = false;
        _m_cp.FindChildInLayoutFile( 'id-op-inspect-shop-get-confirm' ).AddClass( 'hide' );
        _CsRollPreload();

        // the overlay over the tray's parent, the veil first
        var elHost = elTray.GetParent();
        var sx = elHost.actualuiscale_x || 1;
        var sy = elHost.actualuiscale_y || 1;
        var elTop = $.CreatePanel( 'Panel', elHost, 'id-cs-op-roll' );
        elTop.AddClass( 'cs-op-roll-overlay' );
        elTop.hittest = false;
        var elVeil = $.CreatePanel( 'Panel', elTop, '' );
        elVeil.AddClass( 'cs-op-roll-veil' );
        elVeil.hittest = false;
        _CsRollPlace( elVeil, elTray.actualxoffset / sx, elTray.actualyoffset / sy, elTray.actuallayoutwidth / sx, elTray.actuallayoutheight / sy );

        // where each skin's picture is: the tray's, the stack's and the tile's offsets plus the picture's
        slots.forEach( function( slot )
        {
            var el = slot.el;
            slot.color = _CsRarityHex( slot.ids[ 0 ] );
            slot.state = 'idle';
            slot.tFlash = -100;
            slot.tHeld = 0;
            var elImg = el.FindChildInLayoutFile( 'id-op-store-inspect-rewards-tray-image' );
            var x = elTray.actualxoffset + el.actualxoffset;
            var y = elTray.actualyoffset + el.actualyoffset;
            var elGroup = el.GetParent();
            if ( elGroup && elGroup !== elTray )
            {
                x += elGroup.actualxoffset;
                y += elGroup.actualyoffset;
            }
            var w, h;
            if ( elImg )
            {
                x += elImg.actualxoffset;
                y += elImg.actualyoffset;
                w = elImg.actuallayoutwidth;
                h = elImg.actuallayoutheight;
            }
            else
            {
                w = el.actuallayoutwidth;
                h = el.actuallayoutheight * 0.8;
            }
            slot.pic = { x: x / sx, y: y / sy, w: w / sx, h: h / sy };
            slot.tile = { x: ( elTray.actualxoffset + el.actualxoffset + ( elGroup && elGroup !== elTray ? elGroup.actualxoffset : 0 ) ) / sx,
                y: ( elTray.actualyoffset + el.actualyoffset + ( elGroup && elGroup !== elTray ? elGroup.actualyoffset : 0 ) ) / sy,
                w: el.actuallayoutwidth / sx };
            slot.cx = slot.pic.x + slot.pic.w / 2;
            slot.cy = slot.pic.y + slot.pic.h / 2;
        } );
        // the glow layers, wide to narrow, then the copies above them all
        var lt = _CsTowardWhite;
        slots.forEach( function( slot )
        {
            slot.halo = _CsRollPic( elTop, 'cs_roll_glow.png', 'cs-op-roll-halo', slot.cx, slot.cy, slot.pic.w * 1.75, slot.pic.h * 2.0, lt( slot.color, 0.25 ) );
        } );
        slots.forEach( function( slot )
        {
            slot.glow = _CsRollPic( elTop, 'cs_roll_glow.png', 'cs-op-roll-glow', slot.cx, slot.cy, slot.pic.w * 1.2, slot.pic.h * 1.4, slot.color );
        } );
        slots.forEach( function( slot )
        {
            slot.core = _CsRollPic( elTop, 'cs_roll_core.png', 'cs-op-roll-core', slot.cx, slot.cy, slot.pic.w * 0.55, slot.pic.h * 0.62, lt( slot.color, 0.7 ) );
        } );
        slots.forEach( function( slot )
        {
            var id = slot.ids[ 0 ];
            var glove = _CsGloveIcon( id );
            var elCopy = $.CreatePanel( glove ? 'Image' : 'ItemImage', elTop, '', { scaling: 'stretch-to-fit-preserve-aspect' } );
            elCopy.hittest = false;
            elCopy.AddClass( 'op-store-inspect-rewards-tray-image' );
            elCopy.AddClass( 'cs-op-roll-copy' );
            if ( glove )
                elCopy.SetImage( 'file://{images_econ}/' + glove + '_large.png' );
            else
                elCopy.itemid = id;
            _CsRollPlace( elCopy, slot.pic.x, slot.pic.y, slot.pic.w, slot.pic.h );
            slot.copy = elCopy;
        } );
        $.Schedule( 0.0, function() { if ( elVeil.IsValid() ) elVeil.AddClass( 'cs-op-on' ); } );

        var N = slots.length;
        var n = Math.max( 1, _CsBuyCount );
        var rate = Math.max( CS_ROLL_MIN_RATE, Math.min( CS_ROLL_RATE, CS_ROLL_FLASHES / n ) );
        var endRate = Math.min( rate, CS_ROLL_END_RATE );
        var maxLit = Math.max( 1, Math.min( CS_ROLL_LIT_MAX, Math.round( N / CS_ROLL_LIT_PER ) ) );
        var t0 = Date.now() / 1000;
        // round 35: no fixed give-up (it was t0 + 6 + 0.25 per extra buy): _CsGiveUpAt, csgo_gc's own wait and more
        var tFirst = N === 1 ? CS_ROLL_FIRST_ONE : CS_ROLL_FIRST;
        var tPrevLand = t0 + tFirst - CS_ROLL_GAP;
        var tDone = 0;
        var tLastTick = 0;

        // how many skins (not landed ones) are glowing from a pop right now
        var fnLitNow = function( t )
        {
            var lit = 0;
            for ( var k = 0; k < N; ++k )
            {
                if ( slots[ k ].state !== 'picked' && t - slots[ k ].tFlash < CS_ROLL_ACTIVE )
                    ++lit;
            }
            return lit;
        };

        // a pop: every layer's flash animation starts again
        var fnFlash = function( slot, t )
        {
            slot.halo.TriggerClass( 'cs-op-flash' );
            slot.glow.TriggerClass( 'cs-op-flash' );
            slot.core.TriggerClass( 'cs-op-flash' );
            slot.copy.TriggerClass( 'cs-op-flash' );
            slot.tFlash = t;
        };

        var lights = [];
        for ( var i = 0; i < n; ++i )
            lights.push( { phase: 'seek', at: -1, tNext: t0 + 0.3 + Math.random() / rate } );

        // a random skin for a light's next pop: one not just popped and not
        // landed on; failing that any not landed on; failing that any
        var fnRandomSlot = function( light, t )
        {
            var tests = [
                function( k ) { return slots[ k ].state === 'idle' && t - slots[ k ].tFlash > CS_ROLL_BUSY; },
                function( k ) { return slots[ k ].state !== 'picked'; },
                function( k ) { return true; }
            ];
            for ( var q = 0; q < tests.length; ++q )
            {
                var free = [];
                for ( var k = 0; k < N; ++k )
                {
                    if ( k !== light.at && tests[ q ]( k ) )
                        free.push( k );
                }
                if ( free.length )
                    return free[ Math.floor( Math.random() * free.length ) ];
            }
            return light.at;
        };

        // time to a light's next pop: 1 / rate, slowing over its last
        // CS_ROLL_SLOW s to 1 / endRate
        var fnInterval = function( light, t )
        {
            if ( light.phase !== 'land' || t < light.tLand - CS_ROLL_SLOW )
                return 1 / rate;
            var x = Math.min( 1, ( t - ( light.tLand - CS_ROLL_SLOW ) ) / CS_ROLL_SLOW );
            return 1 / ( rate + ( endRate - rate ) * x );
        };

        // the landing's sparks and rings: a burst on the overlay (the sparks
        // fly out in eight directions, CsOpSpark0..7)
        var fnBurst = function( slot, c, bFull )
        {
            var sz = Math.max( 22, slot.pic.h * 0.2 );
            for ( var k = 0; k < 8; ++k )
            {
                var spark = _CsRollPic( elTop, 'cs_roll_spark.png', 'cs-op-roll-spark', slot.cx, slot.cy, sz, sz, _CsTowardWhite( c, 0.55 ) );
                spark.TriggerClass( 'cs-op-go' + k );
            }
            _CsRollPic( elTop, 'cs_roll_ring.png', 'cs-op-roll-ring', slot.cx, slot.cy, slot.pic.h * 1.5, slot.pic.h * 1.5, _CsTowardWhite( c, 0.35 ) ).TriggerClass( 'cs-op-go' );
            if ( !bFull )
                return;
            _CsRollPic( elTop, 'cs_roll_ring.png', 'cs-op-roll-ring2', slot.cx, slot.cy, slot.pic.h * 1.9, slot.pic.h * 1.9, c ).TriggerClass( 'cs-op-go' );
            _CsRollPic( elTop, 'cs_roll_streak.png', 'cs-op-roll-streak', slot.cx, slot.cy, slot.pic.w * 1.7, slot.pic.h * 0.34, _CsTowardWhite( c, 0.6 ) ).TriggerClass( 'cs-op-go' );
        };

        // a light has landed. The first time on a skin: the pop class comes
        // off every layer (it would play again once the burst ends: round 24's
        // reflicker), the layers burst (cs-op-land) and then hold, the bar
        // grows under the skin (round 26: no corner brackets), sparks and rings
        // go out and the veil deepens a moment. Again on the same skin (a
        // duplicate): it stays as it is; its count pops, with sparks and a ring.
        var fnPick = function( light, t )
        {
            var slot = slots[ light.target ];
            var bFirst = !slot.picked;
            if ( bFirst )
                slot.picked = { count: 0, best: light.item, label: null };
            var o = slot.picked;
            o.count++;
            if ( InventoryAPI.GetItemRarity( light.item ) > InventoryAPI.GetItemRarity( o.best ) )
                o.best = light.item;
            var c = _CsRarityHex( o.best );
            if ( bFirst )
            {
                slot.glow.style.washColor = c;
                slot.halo.style.washColor = _CsTowardWhite( c, 0.25 );
                slot.core.style.washColor = _CsTowardWhite( c, 0.7 );
                // round 29: the held state goes on NOW, under the burst (the burst's
                // rules come after the held ones, so it plays over them). Adding it
                // only when the burst was over left a moment with neither once
                // the burst class was gone: the momentary flicker after a landing.
                [ slot.halo, slot.glow, slot.core, slot.copy ].forEach( function( el )
                {
                    el.RemoveClass( 'cs-op-flash' );
                    el.AddClass( 'cs-op-held' );
                    el.TriggerClass( 'cs-op-land' );
                } );
                slot.bar = _CsRollPic( elTop, 'cs_roll_streak.png', 'cs-op-roll-bar', slot.cx, slot.pic.y + slot.pic.h + 6, slot.pic.w * 0.78, 14, _CsTowardWhite( c, 0.15 ) );
                slot.bar.AddClass( 'cs-op-held' );
                slot.bar.TriggerClass( 'cs-op-go' );
                fnBurst( slot, c, true );
                elVeil.TriggerClass( 'cs-op-dip' );
                slot.state = 'picked';
                slot.tHeld = t + CS_ROLL_LAND_TIME;
            }
            else
            {
                fnBurst( slot, c, false );
            }
            if ( o.count > 1 )
            {
                if ( !o.label )
                {
                    var elBox = $.CreatePanel( 'Panel', elTop, '' );
                    elBox.AddClass( 'cs-op-pick-count-box' );
                    elBox.hittest = false;
                    _CsRollPlace( elBox, slot.tile.x, slot.tile.y + 2, slot.tile.w - 6, 34 );
                    o.label = $.CreatePanel( 'Label', elBox, '' );
                    o.label.AddClass( 'cs-op-pick-count' );
                }
                o.label.text = '\\u00d7' + o.count;
                o.label.TriggerClass( 'cs-op-go' );
            }
        };

        // round 35: past CS_WAIT_SHOW s with a light still waiting for its item, a line under the skins says the
        // item is still coming (it goes again once every light has its item)
        var elWait = null;
        var fnWaitWords = function( bShow )
        {
            if ( bShow && !elWait )
            {
                elWait = $.CreatePanel( 'Panel', elTop, '' );
                elWait.AddClass( 'cs-op-roll-wait' );
                elWait.hittest = false;
                _CsRollPlace( elWait, elTray.actualxoffset / sx, ( elTray.actualyoffset + elTray.actuallayoutheight ) / sy - 64,
                    elTray.actuallayoutwidth / sx, 56 );
                var elWaitLabel = $.CreatePanel( 'Label', elWait, '' );
                elWaitLabel.AddClass( 'cs-op-roll-wait__label' );
                elWaitLabel.text = _CsWaitWords();
            }
            if ( elWait && elWait.IsValid() )
                elWait.SetHasClass( 'cs-op-on', bShow );
        };

        var fnFrame = function()
        {
            if ( !_m_cp.IsValid() || bRevealed )
                return;
            try
            {
                var t = Date.now() / 1000;
                var flashed = false;
                var landed = false;
                lights.forEach( function( light, idx )
                {
                    if ( light.phase === 'seek' )
                    {
                        // answers come in order, so landings are given out in order
                        if ( idx < _CsReceived.length && ( idx === 0 || lights[ idx - 1 ].phase !== 'seek' ) )
                        {
                            light.item = _CsReceived[ idx ];
                            light.target = _CsRollSlotFor( slots, light.item );
                            if ( light.target < 0 )
                            {
                                light.phase = 'gone';
                                return;
                            }
                            light.tLand = Math.max( t0 + tFirst, tPrevLand + CS_ROLL_GAP, t + CS_ROLL_SLOW + 0.4 );
                            tPrevLand = light.tLand;
                            light.phase = 'land';
                        }
                        else if ( t > _CsGiveUpAt() )
                        {
                            light.phase = 'gone';
                            return;
                        }
                    }
                    if ( light.phase === 'land' && t >= light.tLand )
                    {
                        // its last pop: the landing on the skin it got
                        light.at = light.target;
                        light.phase = 'done';
                        fnPick( light, t );
                        landed = true;
                        return;
                    }
                    if ( ( light.phase === 'seek' || light.phase === 'land' ) && t >= light.tNext )
                    {
                        // as many glowing as the reward's size allows: this light waits a moment
                        // (one item: until its last pop has faded, so a pop never cuts the one before)
                        if ( fnLitNow( t ) >= maxLit || ( N === 1 && t - slots[ 0 ].tFlash < CS_ROLL_REPOP_ONE ) )
                        {
                            light.tNext = t + 0.02 + Math.random() * 0.04;
                            if ( light.phase === 'land' && light.tNext > light.tLand - 0.5 / endRate )
                                light.tNext = light.tLand;
                            return;
                        }
                        light.at = fnRandomSlot( light, t );
                        var slot = slots[ light.at ];
                        if ( slot && slot.state !== 'picked' )
                            fnFlash( slot, t );
                        flashed = true;
                        light.tNext = t + fnInterval( light, t );
                        // no pop just before the landing: the landing is the next one
                        if ( light.phase === 'land' && light.tNext > light.tLand - 0.5 / endRate )
                            light.tNext = light.tLand;
                    }
                } );
                // a landing's burst over: its class comes off (the held state is
                // already on underneath, so nothing changes on screen)
                slots.forEach( function( slot )
                {
                    if ( slot.state === 'picked' && slot.tHeld && t >= slot.tHeld )
                    {
                        [ slot.halo, slot.glow, slot.core, slot.copy ].forEach( function( el )
                        {
                            el.RemoveClass( 'cs-op-land' );
                        } );
                        slot.tHeld = 0;
                    }
                } );
                if ( lights.some( function( light ) { return light.phase === 'seek'; } ) && t - t0 >= CS_WAIT_SHOW )
                    fnWaitWords( true );
                else if ( elWait )
                    fnWaitWords( false );
                if ( landed )
                {
                    $.DispatchEvent( 'PlaySoundEffect', 'UIPanorama.inventory_new_item', 'MOUSE' );
                }
                else if ( flashed && t - tLastTick >= 0.06 )
                {
                    tLastTick = t;
                    $.DispatchEvent( 'PlaySoundEffect', 'container_weapon_ticker', 'MOUSE' );
                }
                if ( !tDone && !lights.some( function( light ) { return light.phase === 'seek' || light.phase === 'land'; } ) )
                {
                    tDone = t;
                    if ( !slots.some( function( slot ) { return slot.state === 'picked'; } ) )
                    {
                        fnEnd();
                        return;
                    }
                    elVeil.AddClass( 'cs-op-done' );
                    $.Schedule( CS_ROLL_HOLD, fnEnd );
                }
            }
            catch ( e )
            {
                $.Msg( '[cs_operation] roll: ' + e + '\\n' );
                fnEnd();
                return;
            }
            $.Schedule( 0.02, fnFrame );
        };
        fnFrame();
        return true;
    };

''', 'operation_store_inspect.js (helpers)')

    js = sub(js, '''        else
        {
            elImage.itemid = rewardId;
            elImage.SetHasClass( 'graffiti', _m_rewardtype == "isGraffitiBox" );
''', '''        else if ( _CsGloveIcon( rewardId ) )
        {
            // CS:GO Project (cs_operation): a glove's own icon, not the bare hands model
            elImage.SetImage( 'file://{images_econ}/' + _CsGloveIcon( rewardId ) + '_large.png' );
        }
        else
        {
            elImage.itemid = rewardId;
            elImage.SetHasClass( 'graffiti', _m_rewardtype == "isGraffitiBox" );
''', 'operation_store_inspect.js (glove icons)')

    js = sub(js, '''                var isEnabled = false;
                var elGroup = fnMakeLootlistGroup( grp, elParent, index, isEnabled);
''', '''                var isEnabled = false;
                // CS:GO Project (cs_operation): a closed knife stack shows its
                // top 3 finishes; the click still opens all of them
                var grpFace = OperationUtil.IsCs2PortsOperation( _m_nSeasonAccess )
                    ? { idxBegin: grp.idxBegin, idxEnd: Math.min( grp.idxEnd, grp.idxBegin + 3 ) } : grp;
                var elGroup = fnMakeLootlistGroup( grpFace, elParent, index, isEnabled);
''', 'operation_store_inspect.js (knife stacks)')

    js = sub(js, '''        $.Schedule( .1, function()
        {
            var  tileWidth = elGroupExpanded.Children()[0].actuallayoutwidth/elGroupExpanded.actualuiscale_x;
''', '''        $.Schedule( .1, function()
        {
            // CS:GO Project (cs_operation): rows that fit, not one line off the screen
            if ( OperationUtil.IsCs2PortsOperation( _m_nSeasonAccess ) )
            {
                _CsLayoutExpanded( elGroupExpanded, elParent );
                return;
            }
            var  tileWidth = elGroupExpanded.Children()[0].actuallayoutwidth/elGroupExpanded.actualuiscale_x;
''', 'operation_store_inspect.js (opened stack rows)')

    js = sub(js, '''        OperationUtil.ValidateOperationInfo( _m_nSeasonAccess );
        var oStatus = OperationUtil.GetOperationInfo();
''', '''        OperationUtil.ValidateOperationInfo( _m_nSeasonAccess );
        var oStatus = OperationUtil.GetOperationInfo();

        // CS:GO Project (cs_operation): no Riptide background movie (operation_store.css)
        _m_cp.SetHasClass( 'cs-op-store', OperationUtil.IsCs2PortsOperation( _m_nSeasonAccess ) );
        // and the buy roll's glow pictures loaded now, not at the first flash (round 23)
        if ( OperationUtil.IsCs2PortsOperation( _m_nSeasonAccess ) )
            _CsRollPreload();
''', 'operation_store_inspect.js (page)')

    js = sub(js, '''            _m_cp.SetHasClass(
                'single-line',
                oReward.lootlist.length <= 8 );
            _m_cp.FindChildInLayoutFile('id-op-store-inspect-floor').visible = false;
''', '''            _m_cp.SetHasClass(
                'single-line',
                oReward.lootlist.length <= 8 );
            _CsFitTray( oReward );
            _m_cp.FindChildInLayoutFile('id-op-store-inspect-floor').visible = false;
''', 'operation_store_inspect.js (tray)')

    js = sub(js, '''        var elGetStars = _m_cp.FindChildInLayoutFile( 'id-op-store-inspect-get-more-points-btn_label' );
        if( !OperationUtil.GetOperationInfo().bPremiumUser )
        {
''', '''        var elGetStars = _m_cp.FindChildInLayoutFile( 'id-op-store-inspect-get-more-points-btn_label' );
        if ( OperationUtil.IsCs2PortsOperation( _m_nSeasonAccess ) )
        {
            // CS:GO Project (cs_operation): no pass and no Stars to buy
            _m_cp.FindChildInLayoutFile( 'id-op-store-inspect-get-more-points-btn' ).visible = false;
        }
        else if( !OperationUtil.GetOperationInfo().bPremiumUser )
        {
''', 'operation_store_inspect.js (upsell button)')

    js = sub(js, '''        _m_cp.FindChildInLayoutFile( 'id-op-inspect-shop-get-confirm-desc-label' ).text = bSingularReward ?
            $.Localize( 'op_stars_use_confirm_case', _m_cp) :
            $.Localize( 'op_stars_use_confirm_item', _m_cp );
''', '''        _m_cp.FindChildInLayoutFile( 'id-op-inspect-shop-get-confirm-desc-label' ).text = bSingularReward ?
            $.Localize( 'op_stars_use_confirm_case', _m_cp) :
            $.Localize( 'op_stars_use_confirm_item', _m_cp );

        // CS:GO Project (cs_operation): Buy 5 / Buy 10 on a collection
        if ( OperationUtil.IsCs2PortsOperation( _m_nSeasonAccess ) )
            _CsSetUpBuyMany();
''', 'operation_store_inspect.js (buy many buttons)')

    js = sub(js, '''    var OnActivateShowHideConfirm = function( bshow )
    {
''', '''    var OnActivateShowHideConfirm = function( bshow )
    {
        // CS:GO Project (cs_operation): the confirm row shows the whole price of a Buy 5 / 10,
        // or a StatTrak music kit's price and name (round 30)
        if ( !bshow )
        {
            _CsBuyCount = 1;
            _CsBuyStat = false;
        }
        var nCsCost = ( _CsBuyStat && _CsStatReward ) ? _CsStatReward.cost : _m_rewardCost;
        _m_cp.SetDialogVariable( "cost_stars", ( bshow ? _CsBuyCount : 1 ) * nCsCost );
        if ( OperationUtil.GetCs2PortsKind( { itempremium: { ids: [ _m_rewardId ] } } ) === 'mk' )
            _CsKitWords();
''', 'operation_store_inspect.js (buy many price)')

    js = sub(js, '''    var OnActivateConfirmReward = function()
    {
        MissionsAPI.ActionRedeemOperationGoods( _m_nSeasonAccess, _m_rewardIndex );
''', '''    var OnActivateConfirmReward = function()
    {
        // CS:GO Project (cs_operation): Buy 5 / Buy 10 send one redeem each, a quarter second apart;
        // a StatTrak music kit redeems its own reward (round 30)
        _CsReceived = [];
        _CsClickAt = _CsNow();      // round 35: the wait for the items runs from here
        _CsLastInAt = 0;
        _CsAnswerAtClick = _CsAnswerStart();   // round 36: refusals are counted from here
        _CsRefusedSeen = { n: 0, why: '' };
        _CsRefusedReadAt = 0;
        _m_recievedRewardId = '';   // round 36: an earlier buy's item is never shown for this one
        _CsSetArmoryBusy( true );   // round 32: no "new items" screen over the roll
        var nCsIndex = ( _CsBuyStat && _CsStatReward ) ? _CsStatReward.idx : _m_rewardIndex;
        MissionsAPI.ActionRedeemOperationGoods( _m_nSeasonAccess, nCsIndex );
        for ( var nb = 1; nb < _CsBuyCount; ++nb )
            $.Schedule( 0.25 * nb, function() { MissionsAPI.ActionRedeemOperationGoods( _m_nSeasonAccess, nCsIndex ); } );
''', 'operation_store_inspect.js (buy many redeem)')

    js = sub(js, '''        if ( type === 'reward_redeemed' )
        {
            _m_recievedRewardId = itemid;
''', '''        if ( type === 'reward_redeemed' )
        {
            _m_recievedRewardId = itemid;
            _CsReceived.push( itemid );
            _CsLastInAt = _CsNow();
''', 'operation_store_inspect.js (buy many received)')

    js = sub(js, '''            elThumbnail = MakeThumbnailImageForTray( elParent, rewardId, "RadioButton" );
            elThumbnail.SetPanelEvent( 'onactivate', _OnActivateOpenInSeperateInspect.bind( undefined, rewardId ) );
''', '''            elThumbnail = MakeThumbnailImageForTray( elParent, rewardId, "RadioButton" );
            elThumbnail.SetAttributeString( 'cs_reward', rewardId ); // CS:GO Project (cs_operation): the roll's stops
            elThumbnail.SetPanelEvent( 'onactivate', _OnActivateOpenInSeperateInspect.bind( undefined, rewardId ) );
''', 'operation_store_inspect.js (tray ids)')

    # the stock spinner moves to the end of _StartRevealAnim, after the roll had its chance
    js = sub(js, '''    var _StartRevealAnim = function()
    {
        _m_cp.FindChildInLayoutFile( 'id-store-inspect-container' ).AddClass( 'hide' );
        _m_cp.FindChildInLayoutFile( 'id-store-inspect-movie' ).AddClass( 'unblur' );
        _m_cp.FindChildInLayoutFile( 'id-store-inspect-loading' ).RemoveClass('hide');
''', '''    var _StartRevealAnim = function()
    {
        // CS:GO Project (cs_operation): the stock spinner is at the end, after the CS2 Ports roll (round 15)
''', 'operation_store_inspect.js (no spinner first)')

    js = sub(js, '''        $.Schedule( 4, function(){

            $.DispatchEvent( 'UIPopupButtonClicked', '' );
''', '''        // CS:GO Project (cs_operation): the stock reveal, run after the case
        // reel in the CS2 Ports Armory (round 14) or after the stock 4 s
        var fnReveal = function(){

            $.DispatchEvent( 'UIPopupButtonClicked', '' );

            // CS:GO Project (cs_operation): of a Buy 5 / 10, the rarest skin is the one shown
            if ( _CsReceived.length > 1 )
            {
                var best = _CsReceived[ 0 ];
                _CsReceived.forEach( function( id ) { if ( InventoryAPI.GetItemRarity( id ) > InventoryAPI.GetItemRarity( best ) ) best = id; } );
                _m_recievedRewardId = best;
            }

            // CS:GO Project (cs_operation, round 32): what was bought has been seen now (the roll and this
            // reveal), so it is acknowledged here and the inventory's "new items" screen never comes for it
            _CsAcknowledgeBought();
            _CsSetArmoryBusy( false );
''', 'operation_store_inspect.js (buy many reveal)')

    js = sub(js, '''        });

    };

    var _OnCancel = function()
''', '''        };

        // CS:GO Project (cs_operation): the CS2 Skins Armory rolls a light over the skins (round 15), but a music
        // kit goes straight to its reveal (round 32); anything else, or a page with nothing to roll over, gets the
        // stock spinner
        if ( OperationUtil.IsCs2PortsOperation( _m_nSeasonAccess ) &&
             OperationUtil.GetCs2PortsKind( { itempremium: { ids: [ _m_rewardId ] } } ) === 'mk' )
        {
            _CsRevealWhenIn( fnReveal );
            return;
        }
        if ( OperationUtil.IsCs2PortsOperation( _m_nSeasonAccess ) && _CsRoll( fnReveal ) )
            return;
        _m_cp.FindChildInLayoutFile( 'id-store-inspect-container' ).AddClass( 'hide' );
        _m_cp.FindChildInLayoutFile( 'id-store-inspect-movie' ).AddClass( 'unblur' );
        _m_cp.FindChildInLayoutFile( 'id-store-inspect-loading' ).RemoveClass('hide');
        // round 35: the stock 4 s (+ a quarter second per extra buy) at the least, then until the items are in
        _CsRevealWhenAll( fnReveal, 4 + 0.25 * ( _CsBuyCount - 1 ) );
    };

    var _OnCancel = function()
''', 'operation_store_inspect.js (roll or spinner)')

    # round 35: nothing came in the whole wait -- csgo_gc's own words, not the game's "unable to retrieve your item"
    js = sub(js, '''            else{

                UiToolkitAPI.ShowGenericPopupOk(
                    $.Localize( '#SFUI_SteamConnectionErrorTitle' ),
                    $.Localize( '#SFUI_InvError_Item_Not_Given' ),
''', '''            else if ( OperationUtil.IsCs2PortsOperation( _m_nSeasonAccess ) )
            {
                // CS:GO Project (cs_operation, round 35): nothing came in the whole wait (_CsGiveUpAt): what
                // csgo_gc tells the player in the chat, plainly, instead of the stock "unable to retrieve" error
                _CsShowNotHere();
            }
            else{

                UiToolkitAPI.ShowGenericPopupOk(
                    $.Localize( '#SFUI_SteamConnectionErrorTitle' ),
                    $.Localize( '#SFUI_InvError_Item_Not_Given' ),
''', 'operation_store_inspect.js (no item: plain words)')

    js = sub(js, '''                elGroup.Children().forEach( function( tile, index ){
                    tile.style.transform = "translateX("+offest+"px);";
''', '''                elGroup.Children().forEach( function( tile, index ){
                    // CS:GO Project (cs_operation): the cards under the top one show only their edge
                    if ( index > 0 && OperationUtil.IsCs2PortsOperation( _m_nSeasonAccess ) )
                        tile.AddClass( 'cs-op-stack-back' );
                    tile.style.transform = "translateX("+offest+"px);";
''', 'operation_store_inspect.js (stack backs)')

    return js.replace('%%GLOVE_ICONS%%', glove_icons_js())


INSPECT_CSS_ADD = '''

/* --- CS:GO Project: the CS2 Ports operation (cs_operation, pbin_operation.py)
   A reward of more than 16 skins draws on smaller tiles so all of them fit
   (scripts/operation/operation_store_inspect.js), and the tray scrolls if
   they still do not. */
.op-store-inspect-rewards-tray-container.cs-op-tray-many
{
    overflow: squish scroll;
}

.cs-op-tray-many .op-store-inspect-rewards-tray-btn
{
    margin: 0px 6px;
    padding-bottom: 16px;
}

.cs-op-tray-many .op-store-inspect-rewards-tray-image
{
    width: 150px;
}

/* no card behind the reward skins (4 Nov 2026, round 9: the owner, "remove the item
   tiles and just have a centered glow behind each item"); the padding and a
   clear 1 px edge stay, so the skins keep their places and the glow its room */
.cs-op-store .op-store-inspect-rewards-tray-btn
{
    background-color: #00000000;
    border: 1px solid #00000000;
    border-radius: 4px;
    padding: 6px 4px 18px 4px;
    box-shadow: none;
}

.cs-op-store .op-store-inspect-rewards-tray-container
{
    background-color: gradient( linear, 0% 0%, 0% 100%, from( #0b16224d ), to( #0b162200 ) );
}

.cs-op-store .op-store-inspect-rewards-tray-container--groups-expanded
{
    background-color: #0b162259;
}

/* a closed knife stack: the cards under the top one show only their edge (no
   ghost of their skin or rarity dot through the top card) */
.cs-op-stack-back #id-op-store-inspect-rewards-tray-image,
.cs-op-stack-back #id-store-inspect-rewards-tray-rarity
{
    opacity: 0;
}

/* hovering a skin lifts it a touch brighter */
.cs-op-store .op-store-inspect-rewards-tray-btn:hover
{
    brightness: 1.15;
}

/* Buy 5 / Buy 10 beside the stock button on a collection or a pin capsule */
.cs-op-buy-many
{
    margin-left: 12px;
}

/* round 30: a music kit's StatTrak button, in StatTrak orange (hover and
   disabled keep the stock look: those rules are more specific) */
.cs-op-buy-stattrak .op-store-inspect-purchase__text-icon,
.cs-op-buy-stattrak .op-store-progress__pass-upsell__text-btn
{
    background-color: #cf6a32;
}

/* round 30: a reward of one item (a music kit) draws it large */
.cs-op-tray-one .op-store-inspect-rewards-tray-image
{
    width: 320px;
}

/* the roll (rounds 15-24; operation_store_inspect.js _CsRoll). Everything is
   on one overlay over the tray's parent, placed by the script: the veil, the
   glow layers (halo, glow, core), the lit copies of the skins, the landing
   rings and streaks, the counts. Every effect is a keyframe animation started
   with TriggerClass, or a class with a transition on both of its states.
   Pictures rest at opacity 0.001, never 0 (a picture never shown isn't
   loaded here). */
.cs-op-roll-overlay
{
    width: 100%;
    height: 100%;
}

/* the pictures loaded when the popup opens: tiny and nearly clear */
.cs-op-roll-preload
{
    width: 4px;
    height: 4px;
    opacity: 0.01;
}

.cs-op-roll-preload__img
{
    width: 4px;
    height: 4px;
}

/* the veil over the tray: fades in, deepens for a moment at each landing
   (cs-op-dip, an animation), a little deeper when all have landed */
.cs-op-roll-veil
{
    background-color: #03070c;
    opacity: 0;
    transition-property: opacity;
    transition-duration: 0.45s;
    transition-timing-function: ease-out;
}

.cs-op-roll-veil.cs-op-on
{
    opacity: 0.66;
    transition-property: opacity;
    transition-duration: 0.45s;
    transition-timing-function: ease-out;
}

.cs-op-roll-veil.cs-op-on.cs-op-done
{
    opacity: 0.74;
    transition-property: opacity;
    transition-duration: 0.5s;
}

@keyframes 'CsOpVeilDip'
{
    0%
    {
        opacity: 0.66;
    }
    18%
    {
        opacity: 0.84;
    }
    100%
    {
        opacity: 0.66;
    }
}

.cs-op-roll-veil.cs-op-on.cs-op-dip
{
    animation-name: CsOpVeilDip;
    animation-duration: 0.6s;
    animation-timing-function: ease-out;
    animation-iteration-count: 1;
}

.cs-op-roll-pic,
.cs-op-roll-copy
{
    opacity: 0.001;
    transform-origin: 50% 50%;
}

/* a pop: the core flashes white-hot and dies first, the glow holds a beat
   longer, the halo blooms outward as it fades, the skin lights up above the
   veil and sinks back */
@keyframes 'CsOpCoreFlash'
{
    0%
    {
        opacity: 0.001;
        transform: scale3d( 0.35, 0.35, 1 );
    }
    14%
    {
        opacity: 0.9;
        transform: scale3d( 1.0, 1.0, 1 );
    }
    55%
    {
        opacity: 0.12;
        transform: scale3d( 0.8, 0.8, 1 );
    }
    100%
    {
        opacity: 0.001;
        transform: scale3d( 0.7, 0.7, 1 );
    }
}

@keyframes 'CsOpGlowFlash'
{
    0%
    {
        opacity: 0.001;
        transform: scale3d( 0.5, 0.5, 1 );
    }
    16%
    {
        opacity: 1;
        transform: scale3d( 1.06, 1.06, 1 );
    }
    40%
    {
        opacity: 0.8;
        transform: scale3d( 1.0, 1.0, 1 );
    }
    100%
    {
        opacity: 0.001;
        transform: scale3d( 0.82, 0.82, 1 );
    }
}

@keyframes 'CsOpHaloFlash'
{
    0%
    {
        opacity: 0.001;
        transform: scale3d( 0.6, 0.6, 1 );
    }
    22%
    {
        opacity: 0.55;
        transform: scale3d( 1.05, 1.05, 1 );
    }
    100%
    {
        opacity: 0.001;
        transform: scale3d( 1.4, 1.4, 1 );
    }
}

@keyframes 'CsOpCopyFlash'
{
    0%
    {
        opacity: 0.001;
        transform: scale3d( 1.0, 1.0, 1 );
    }
    12%
    {
        opacity: 1;
        transform: scale3d( 1.07, 1.07, 1 );
    }
    50%
    {
        opacity: 1;
        transform: scale3d( 1.04, 1.04, 1 );
    }
    100%
    {
        opacity: 0.001;
        transform: scale3d( 1.0, 1.0, 1 );
    }
}

.cs-op-roll-core.cs-op-flash
{
    animation-name: CsOpCoreFlash;
    animation-duration: 0.32s;
    animation-timing-function: linear;
    animation-iteration-count: 1;
}

.cs-op-roll-glow.cs-op-flash
{
    animation-name: CsOpGlowFlash;
    animation-duration: 0.45s;
    animation-timing-function: linear;
    animation-iteration-count: 1;
}

.cs-op-roll-halo.cs-op-flash
{
    animation-name: CsOpHaloFlash;
    animation-duration: 0.62s;
    animation-timing-function: ease-out;
    animation-iteration-count: 1;
}

.cs-op-roll-copy.cs-op-flash
{
    animation-name: CsOpCopyFlash;
    animation-duration: 0.42s;
    animation-timing-function: linear;
    animation-iteration-count: 1;
}

/* a landing: everything flares and settles (cs-op-land, 0.65 s), then holds
   and breathes slowly (cs-op-held); the ring expands and fades, the streak
   stretches across and fades */
@keyframes 'CsOpCoreLand'
{
    0%
    {
        opacity: 0.6;
        transform: scale3d( 0.5, 0.5, 1 );
    }
    18%
    {
        opacity: 1;
        transform: scale3d( 1.45, 1.45, 1 );
    }
    100%
    {
        opacity: 0.32;
        transform: scale3d( 0.85, 0.85, 1 );
    }
}

@keyframes 'CsOpGlowLand'
{
    0%
    {
        opacity: 0.6;
        transform: scale3d( 0.7, 0.7, 1 );
    }
    18%
    {
        opacity: 1;
        transform: scale3d( 1.28, 1.28, 1 );
    }
    100%
    {
        opacity: 0.9;
        transform: scale3d( 1.0, 1.0, 1 );
    }
}

@keyframes 'CsOpHaloLand'
{
    0%
    {
        opacity: 0.3;
        transform: scale3d( 0.8, 0.8, 1 );
    }
    25%
    {
        opacity: 0.75;
        transform: scale3d( 1.5, 1.5, 1 );
    }
    100%
    {
        opacity: 0.38;
        transform: scale3d( 1.15, 1.15, 1 );
    }
}

@keyframes 'CsOpCopyLand'
{
    0%
    {
        opacity: 1;
        transform: scale3d( 1.0, 1.0, 1 );
    }
    25%
    {
        opacity: 1;
        transform: scale3d( 1.18, 1.18, 1 );
    }
    55%
    {
        opacity: 1;
        transform: scale3d( 1.03, 1.03, 1 );
    }
    100%
    {
        opacity: 1;
        transform: scale3d( 1.06, 1.06, 1 );
    }
}





@keyframes 'CsOpGlowBreathe'
{
    0%
    {
        opacity: 0.9;
        transform: scale3d( 1.0, 1.0, 1 );
    }
    50%
    {
        opacity: 1;
        transform: scale3d( 1.07, 1.07, 1 );
    }
    100%
    {
        opacity: 0.9;
        transform: scale3d( 1.0, 1.0, 1 );
    }
}

@keyframes 'CsOpHaloBreathe'
{
    0%
    {
        opacity: 0.38;
        transform: scale3d( 1.15, 1.15, 1 );
    }
    50%
    {
        opacity: 0.55;
        transform: scale3d( 1.28, 1.28, 1 );
    }
    100%
    {
        opacity: 0.38;
        transform: scale3d( 1.15, 1.15, 1 );
    }
}

@keyframes 'CsOpCoreBreathe'
{
    0%
    {
        opacity: 0.32;
        transform: scale3d( 0.85, 0.85, 1 );
    }
    50%
    {
        opacity: 0.48;
        transform: scale3d( 0.95, 0.95, 1 );
    }
    100%
    {
        opacity: 0.32;
        transform: scale3d( 0.85, 0.85, 1 );
    }
}

.cs-op-roll-glow.cs-op-held
{
    opacity: 0.9;
    animation-name: CsOpGlowBreathe;
    animation-duration: 1.8s;
    animation-timing-function: ease-in-out;
    animation-iteration-count: infinite;
}

.cs-op-roll-halo.cs-op-held
{
    opacity: 0.38;
    transform: scale3d( 1.15, 1.15, 1 );
    animation-name: CsOpHaloBreathe;
    animation-duration: 1.8s;
    animation-timing-function: ease-in-out;
    animation-iteration-count: infinite;
}

.cs-op-roll-core.cs-op-held
{
    opacity: 0.32;
    transform: scale3d( 0.85, 0.85, 1 );
    animation-name: CsOpCoreBreathe;
    animation-duration: 1.8s;
    animation-timing-function: ease-in-out;
    animation-iteration-count: infinite;
}

.cs-op-roll-copy.cs-op-held
{
    opacity: 1;
    transform: scale3d( 1.06, 1.06, 1 );
}

/* the landing's burst plays over the held state (these come after the held
   rules on purpose: the held class is on from the landing, round 29) */
.cs-op-roll-core.cs-op-land
{
    animation-name: CsOpCoreLand;
    animation-duration: 0.65s;
    animation-timing-function: ease-out;
    animation-iteration-count: 1;
}

.cs-op-roll-glow.cs-op-land
{
    animation-name: CsOpGlowLand;
    animation-duration: 0.65s;
    animation-timing-function: ease-out;
    animation-iteration-count: 1;
}

.cs-op-roll-halo.cs-op-land
{
    animation-name: CsOpHaloLand;
    animation-duration: 0.65s;
    animation-timing-function: ease-out;
    animation-iteration-count: 1;
}

.cs-op-roll-copy.cs-op-land
{
    animation-name: CsOpCopyLand;
    animation-duration: 0.65s;
    animation-timing-function: ease-out;
    animation-iteration-count: 1;
}

@keyframes 'CsOpRing'
{
    0%
    {
        opacity: 0.95;
        transform: scale3d( 0.3, 0.3, 1 );
    }
    100%
    {
        opacity: 0.001;
        transform: scale3d( 1.9, 1.9, 1 );
    }
}

@keyframes 'CsOpStreak'
{
    0%
    {
        opacity: 0.001;
        transform: scale3d( 0.15, 1.0, 1 );
    }
    15%
    {
        opacity: 1;
        transform: scale3d( 1.0, 1.0, 1 );
    }
    100%
    {
        opacity: 0.001;
        transform: scale3d( 2.1, 0.6, 1 );
    }
}

.cs-op-roll-ring.cs-op-go
{
    animation-name: CsOpRing;
    animation-duration: 0.7s;
    animation-timing-function: ease-out;
    animation-iteration-count: 1;
}

.cs-op-roll-streak.cs-op-go
{
    animation-name: CsOpStreak;
    animation-duration: 0.6s;
    animation-timing-function: ease-out;
    animation-iteration-count: 1;
}

/* the selection (rounds 25-26): a glowing bar grows from the middle under
   the skin and stays; a second, wider ring a beat after the first; eight
   sparks burst out in a star and fade (round 25's corner brackets are gone:
   the owner, "just remove the square outline") */
@keyframes 'CsOpBar'
{
    0%
    {
        opacity: 0.001;
        transform: scale3d( 0.0, 1.0, 1 );
    }
    23%
    {
        opacity: 0.001;
        transform: scale3d( 0.0, 1.0, 1 );
    }
    46%
    {
        opacity: 1;
        transform: scale3d( 0.2, 1.0, 1 );
    }
    100%
    {
        opacity: 1;
        transform: scale3d( 1.0, 1.0, 1 );
    }
}


.cs-op-roll-bar.cs-op-held
{
    opacity: 1;
}

.cs-op-roll-bar.cs-op-go
{
    animation-name: CsOpBar;
    animation-duration: 0.52s;
    animation-timing-function: ease-out;
    animation-iteration-count: 1;
}

@keyframes 'CsOpRing2'
{
    0%
    {
        opacity: 0.001;
        transform: scale3d( 0.4, 0.4, 1 );
    }
    20%
    {
        opacity: 0.7;
        transform: scale3d( 0.65, 0.65, 1 );
    }
    100%
    {
        opacity: 0.001;
        transform: scale3d( 1.7, 1.7, 1 );
    }
}

.cs-op-roll-ring2.cs-op-go
{
    animation-name: CsOpRing2;
    animation-duration: 0.9s;
    animation-delay: 0.12s;
    animation-timing-function: ease-out;
    animation-iteration-count: 1;
}

@keyframes 'CsOpSpark0'
{
    0%
    {
        opacity: 1;
        transform: translateX( 0px ) translateY( 0px ) scale3d( 0.3, 0.3, 1 );
    }
    35%
    {
        opacity: 1;
        transform: translateX( 88px ) translateY( 0px ) scale3d( 1.0, 1.0, 1 );
    }
    100%
    {
        opacity: 0.001;
        transform: translateX( 130px ) translateY( 0px ) scale3d( 0.4, 0.4, 1 );
    }
}

.cs-op-roll-spark.cs-op-go0
{
    animation-name: CsOpSpark0;
    animation-duration: 0.75s;
    animation-timing-function: ease-out;
    animation-iteration-count: 1;
}

@keyframes 'CsOpSpark1'
{
    0%
    {
        opacity: 1;
        transform: translateX( 0px ) translateY( 0px ) scale3d( 0.3, 0.3, 1 );
    }
    35%
    {
        opacity: 1;
        transform: translateX( 50px ) translateY( -40px ) scale3d( 1.0, 1.0, 1 );
    }
    100%
    {
        opacity: 0.001;
        transform: translateX( 74px ) translateY( -59px ) scale3d( 0.4, 0.4, 1 );
    }
}

.cs-op-roll-spark.cs-op-go1
{
    animation-name: CsOpSpark1;
    animation-duration: 0.75s;
    animation-timing-function: ease-out;
    animation-iteration-count: 1;
}

@keyframes 'CsOpSpark2'
{
    0%
    {
        opacity: 1;
        transform: translateX( 0px ) translateY( 0px ) scale3d( 0.3, 0.3, 1 );
    }
    35%
    {
        opacity: 1;
        transform: translateX( 0px ) translateY( -56px ) scale3d( 1.0, 1.0, 1 );
    }
    100%
    {
        opacity: 0.001;
        transform: translateX( 0px ) translateY( -83px ) scale3d( 0.4, 0.4, 1 );
    }
}

.cs-op-roll-spark.cs-op-go2
{
    animation-name: CsOpSpark2;
    animation-duration: 0.75s;
    animation-timing-function: ease-out;
    animation-iteration-count: 1;
}

@keyframes 'CsOpSpark3'
{
    0%
    {
        opacity: 1;
        transform: translateX( 0px ) translateY( 0px ) scale3d( 0.3, 0.3, 1 );
    }
    35%
    {
        opacity: 1;
        transform: translateX( -50px ) translateY( -40px ) scale3d( 1.0, 1.0, 1 );
    }
    100%
    {
        opacity: 0.001;
        transform: translateX( -74px ) translateY( -59px ) scale3d( 0.4, 0.4, 1 );
    }
}

.cs-op-roll-spark.cs-op-go3
{
    animation-name: CsOpSpark3;
    animation-duration: 0.75s;
    animation-timing-function: ease-out;
    animation-iteration-count: 1;
}

@keyframes 'CsOpSpark4'
{
    0%
    {
        opacity: 1;
        transform: translateX( 0px ) translateY( 0px ) scale3d( 0.3, 0.3, 1 );
    }
    35%
    {
        opacity: 1;
        transform: translateX( -88px ) translateY( 0px ) scale3d( 1.0, 1.0, 1 );
    }
    100%
    {
        opacity: 0.001;
        transform: translateX( -130px ) translateY( 0px ) scale3d( 0.4, 0.4, 1 );
    }
}

.cs-op-roll-spark.cs-op-go4
{
    animation-name: CsOpSpark4;
    animation-duration: 0.75s;
    animation-timing-function: ease-out;
    animation-iteration-count: 1;
}

@keyframes 'CsOpSpark5'
{
    0%
    {
        opacity: 1;
        transform: translateX( 0px ) translateY( 0px ) scale3d( 0.3, 0.3, 1 );
    }
    35%
    {
        opacity: 1;
        transform: translateX( -50px ) translateY( 40px ) scale3d( 1.0, 1.0, 1 );
    }
    100%
    {
        opacity: 0.001;
        transform: translateX( -74px ) translateY( 59px ) scale3d( 0.4, 0.4, 1 );
    }
}

.cs-op-roll-spark.cs-op-go5
{
    animation-name: CsOpSpark5;
    animation-duration: 0.75s;
    animation-timing-function: ease-out;
    animation-iteration-count: 1;
}

@keyframes 'CsOpSpark6'
{
    0%
    {
        opacity: 1;
        transform: translateX( 0px ) translateY( 0px ) scale3d( 0.3, 0.3, 1 );
    }
    35%
    {
        opacity: 1;
        transform: translateX( 0px ) translateY( 56px ) scale3d( 1.0, 1.0, 1 );
    }
    100%
    {
        opacity: 0.001;
        transform: translateX( 0px ) translateY( 83px ) scale3d( 0.4, 0.4, 1 );
    }
}

.cs-op-roll-spark.cs-op-go6
{
    animation-name: CsOpSpark6;
    animation-duration: 0.75s;
    animation-timing-function: ease-out;
    animation-iteration-count: 1;
}

@keyframes 'CsOpSpark7'
{
    0%
    {
        opacity: 1;
        transform: translateX( 0px ) translateY( 0px ) scale3d( 0.3, 0.3, 1 );
    }
    35%
    {
        opacity: 1;
        transform: translateX( 50px ) translateY( 40px ) scale3d( 1.0, 1.0, 1 );
    }
    100%
    {
        opacity: 0.001;
        transform: translateX( 74px ) translateY( 59px ) scale3d( 0.4, 0.4, 1 );
    }
}

.cs-op-roll-spark.cs-op-go7
{
    animation-name: CsOpSpark7;
    animation-duration: 0.75s;
    animation-timing-function: ease-out;
    animation-iteration-count: 1;
}

/* the count on a skin got more than once: a panel placed over the tile's top
   edge by the script, the label in its top right corner, popping in */
.cs-op-pick-count-box
{
    horizontal-align: left;
    vertical-align: top;
}

@keyframes 'CsOpCountPop'
{
    0%
    {
        transform: scale3d( 0.6, 0.6, 1 );
    }
    40%
    {
        transform: scale3d( 1.2, 1.2, 1 );
    }
    100%
    {
        transform: scale3d( 1.0, 1.0, 1 );
    }
}

.cs-op-pick-count
{
    horizontal-align: right;
    vertical-align: top;
    height: 30px;
    padding: 2px 10px 0px 10px;
    border-radius: 12px;
    background-color: #000000c0;
    color: #ffffff;
    font-size: 22px;
    font-weight: bold;
    transform-origin: 50% 50%;
}

.cs-op-pick-count.cs-op-go
{
    animation-name: CsOpCountPop;
    animation-duration: 0.3s;
    animation-timing-function: ease-out;
    animation-iteration-count: 1;
}

/* round 35: "Getting your item..." under the skins while csgo_gc's answer is slow; fades in and out */
.cs-op-roll-wait
{
    horizontal-align: left;
    vertical-align: top;
    opacity: 0;
    transition-property: opacity;
    transition-duration: 0.4s;
    transition-timing-function: ease-out;
}

.cs-op-roll-wait.cs-op-on
{
    opacity: 1;
}

.cs-op-roll-wait__label
{
    horizontal-align: center;
    vertical-align: center;
    padding: 6px 18px 4px 18px;
    border-radius: 12px;
    background-color: #000000c0;
    color: #ffffff;
    font-size: 22px;
}
'''


def patch_inspect_css(css):
    return css.rstrip('\n') + tabs(INSPECT_CSS_ADD)


# ---------------------------------------------------------------------------
# Glove icons for the reward popup (4 Nov 2026). the owner: "gloves dont have icons
# in the armoury". The client builds a loot list's preview items without the
# glove finish, so the tray's ItemImage drew the plain hands item (its model:
# a white figure). The popup now shows each glove's own light icon, by its
# place in the loot list: reward def name -> [icon path or '' per skin].
# ---------------------------------------------------------------------------

GLOVE_ICONS = {}


def read_glove_icons(path):
    """{reward def name: [econ/default_generated/<def>_<finish>_light or '' ...]}
    for every CS2 Ports reward whose loot list (flattened, in order) holds gloves."""
    import re
    t = open(path, encoding='utf-8', errors='replace').read()

    def blocks(name):
        out = []
        for m in re.finditer(r'\n\t"%s"\s*\n\t\{' % name, t):
            out.append(t[m.end():t.find('\n\t}', m.end())])
        return out
    lists = {}
    for b in blocks('client_loot_lists'):
        for m in re.finditer(r'\n\t\t"([^"]+)"\s*\n\t\t\{(.*?)\n\t\t\}', b, re.S):
            lists[m.group(1)] = re.findall(r'\n\t\t\t"([^"]+)"\s+"[^"]*"', m.group(2))

    def flat(name, depth=0):
        out = []
        for e in lists.get(name, []):
            if e in lists and depth < 8:
                out += flat(e, depth + 1)
            else:
                out.append(e)
        return out
    icons = {}
    for b in blocks('items'):
        for m in re.finditer(r'\n\t\t"\d+"\s*\n\t\t\{\s*\n\t\t\t"name"\s+"(selfopeningitem_cs2ports_[a-z0-9_]+)"(.*?)\n\t\t\}', b, re.S):
            ll = re.search(r'"loot_list_name"\s+"([^"]+)"', m.group(2))
            if not ll:
                continue
            paths = []
            for e in flat(ll.group(1)):
                g = re.match(r'\[([a-z0-9_]+)\]([a-z_]+_gloves)$', e)
                paths.append('econ/default_generated/%s_%s_light' % (g.group(2), g.group(1)) if g else '')
            if any(paths):
                icons[m.group(1)] = paths
    return icons


def glove_icons_js():
    import json
    return json.dumps(GLOVE_ICONS, sort_keys=True)
