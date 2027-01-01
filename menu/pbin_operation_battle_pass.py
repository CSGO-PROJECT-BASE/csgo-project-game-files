"""The Battle Pass page (operation_tiers).

Part of pbin_operation.py, which is the tool to run. Split out on 19 Dec 2026.
"""
from pbin_operation_edit import once, sub, tabs


# ---------------------------------------------------------------------------
# The Battle Pass (round 11, 4 Nov 2026): layout/operation/operation_tiers.xml,
# scripts/operation/operation_tiers.js and styles/operation/operation_tiers.css,
# Valve's reward track page, which no layout of this client opens. the owner: "could
# a battlepass progression bar/tab be added that shows where they are and how
# far from the next drop is?"
# ---------------------------------------------------------------------------

# (not csgostyles.css: gamestyles.css @imports it, and a second include fails the whole layout -- round 13)
TIERS_STYLES = '''        <include src="file://{resources}/styles/popups/popups_shared.css" />
        <include src="file://{resources}/styles/gamestyles.css" />
'''

TIERS_SCRIPTS = '''    </styles>

    <!-- CS:GO Project: the CS2 Ports Battle Pass (cs_operation, pbin_operation.py) -->
    <scripts>
        <include src="file://{resources}/scripts/common/iteminfo.js" />
        <include src="file://{resources}/scripts/common/characteranims.js" />
        <include src="file://{resources}/scripts/operation/operation_tiers.js" />
    </scripts>
'''

# A full-screen popup (PopupCustomLayout PopupPanel op-main, as Valve's popups -- a plain Panel root stays Hidden,
# round 12): our header, then
# Valve's page inside the panel its script looks for (id-op-tiers-panel).
TIERS_TOP = '''    <PopupCustomLayout class="PopupPanel op-main cs-pass Hidden" popupbackground="dim" onload="CsPass.Init();">
        <Panel class="cs-pass-page">
            <Panel class="cs-pass-top">
                <Panel class="cs-pass-top__titles">
                    <Label class="cs-pass-title stratum-font" text="#op_cs2ports_pass_title"/>
                    <Label id="id-cs-pass-desc" class="cs-pass-desc stratum-font" text="#op_cs2ports_pass_desc"/>
                </Panel>
                <Panel class="cs-pass-top__progress">
                    <Label id="id-cs-pass-lap" class="cs-pass-lap stratum-font" html="true" text=""/>
                    <Label id="id-cs-pass-progress" class="cs-pass-progress stratum-font" html="true" text=""/>
                    <Panel id="id-cs-pass-bar" class="cs-pass-bar"/>
                    <Label id="id-cs-pass-next" class="cs-pass-next stratum-font" html="true" text=""/>
                </Panel>
                <Button class="PopupButton cs-pass-back" onactivate="UiToolkitAPI.HideTextTooltip(); $.DispatchEvent( 'UIPopupButtonClicked', '' );">
                    <Label text="#SFUI_Back" html="true"/>
                </Button>
            </Panel>
            <Panel id="id-op-tiers-panel" class="cs-pass-body">
    <Panel class="full-width full-height">'''

TIERS_BOTTOM = '''            </Panel>
        </Panel>
    </PopupCustomLayout>
</root>'''


def patch_tiers_xml(xml):
    xml = once(xml, '<include src="file://{resources}/styles/gamestyles.css" />\n',
               tabs(TIERS_STYLES).lstrip('\t'), 'operation_tiers.xml (styles)')
    xml = sub(xml, '    </styles>\n', TIERS_SCRIPTS, 'operation_tiers.xml (scripts)')
    # (a stray '>' after this tag in Valve's file)
    xml = once(xml, 'acceptsfocus="true">>', 'acceptsfocus="true">', 'operation_tiers.xml (nav tag)')
    xml = sub(xml, '    <Panel class="full-width full-height">\n', TIERS_TOP + '\n', 'operation_tiers.xml (popup)')
    return once(xml, '</root>', tabs(TIERS_BOTTOM), 'operation_tiers.xml (end)')


# First in the script, so the header works even if Valve's code under it fails.
TIERS_JS_PASS = '''
// --- CS:GO Project: the CS2 Ports Battle Pass (cs_operation, pbin_operation.py round 11) ---
// This page is the CS2 Ports operation's Battle Pass, opened from the shop's
// Battle Pass button. The track is the season's quest_reward rows in
// items_game_cs2.txt (make_operation.py), one row per Star, a drop on every
// 5th. Progress is the Stars earned this season (tier_unlocked in the
// SeasonalOperations object csgo_gc sends), which spending never lowers. The
// drops are given by csgo_gc / the host when a tier unlocks; this page only
// shows them.
//
// Round 33, the pass link (6 Nov 2026, PASS_LINK_SPEC.md section 6): when the
// launcher's Season Pass is linked (inventory.txt's cs_operation block says
// host 1), the host gives the drops and csgo_gc packs the object for this page:
//   tier_unlocked       the Stars into the current lap (a lap: 20 tiers of 5)
//   premium_tiers       1 | claimed << 1 (bit t-1 of claimed: tier t claimed)
//   mission_id          the lap's case defs for slots 0-2, 10 bits each from
//                       4000 (0: the schema's case)
//   missions_completed  the same for slots 3-5
//   season_pass_time    0x40000000 | (lap + 1); without that mark (the old
//                       0x65928B00) the page is as it was
// The new track (20 Dec 2026, "4 - Armoury, Season Pass and mission Stars";
// csgo_gc ClientOperation::PassPremiumTiers): premium_tiers bit 21 says the
// season runs it. Then the schema's +5 Stars rows are shown as what the host
// gives: tiers 2, 8 and 15 ten of the lap's CS2 case (bits 22, 25, 28, three
// bits each: CS_PASS_CS2_CASES), tiers 5, 12 and 18 two collection skins.
// A case slot of 1019-1023 is one of those five CS2 cases (their defs are
// above 5023); old seasons keep their +5 Stars rows.
// Unlocked, unclaimed tiers show Claim, claimed ones the tick. Claim redeems
// the tier's hidden 0-point entry (cs2ports_pass_claim_<t>, make_operation.py),
// which csgo_gc sends to the host as mint_pass_claim; what comes back is shown
// and acknowledged as an Armory purchase is.
var CsPass = ( function()
{
    var _m_cp = $.GetContextPanel();
    var _m_nSeason = 0;
    var _m_nEarned = 0;
    var _m_aDrops = [];
    // round 31: the milestones are the Classified (level 50) and Covert (level 100) collection drops; the old
    // +20 / +100 Stars ones stay listed for a track that still has them
    var CS_PASS_MILESTONES = { cs2ports_pass_collection_legendary: true, cs2ports_pass_collection_ancient: true,
        cs2ports_pass_stars_20: true, cs2ports_pass_stars_100: true };

    // round 33: the pass link
    var CS_PASS_HOST_MARK = 0x40000000;
    var CS_PASS_STEP = 5;
    var CS_PASS_CLAIM_PREFIX = 'cs2ports_pass_claim_';
    var _m_oHost = null;          // { lap (1-based), claimed (mask), cases: [ 6 defs, 0 = the schema's ], track, cs2 } or null
    // the new track (20 Dec 2026): csgo_gc's Cs2CaseIndex 1-5, in this order
    var CS_PASS_CS2_CASES = [ 0, 4904, 7007, 7003, 5176, 5181 ];
    var CS_PASS_CS2_TIERS = { 2: 0, 8: 1, 15: 2 };   // tier -> CS2 slot
    var CS_PASS_DOUBLE_TIERS = { 5: true, 12: true, 18: true };
    var CS_PASS_CS2_COUNT = 10;
    var CS_PASS_DOUBLE_COUNT = 2;
    var CS_PASS_COLLECTION = 'cs2ports_pass_collection';
    var _m_oCaseSlot = {};        // case stack name -> its slot (0-5, track order)
    var _m_strSignature = '';
    var _m_bEvents = false;
    var _m_nClaimTier = 0;        // the tier being claimed, 0 = none
    var _m_nClaimStarted = 0;
    var _m_nClaimDoneAt = 0;
    var _m_nFirstIdAt = 0;
    var _m_aClaimIds = [];
    var _m_aUnackBefore = [];

    // round 31: a stack of cases, "cs2ports_pass_cases_<N>_<case>": { count, crate } or null
    var _CaseStack = function( strName )
    {
        var m = /^cs2ports_pass_cases_(\\d+)_(.+)$/.exec( strName || '' );
        return m ? { count: Number( m[ 1 ] ), crate: m[ 2 ] } : null;
    };

    // the rows that carry a drop, in track order: [ { idx, name } ]
    var _Drops = function()
    {
        var aDrops = [];
        var nSlot = 0;
        _m_oCaseSlot = {};
        var n = MissionsAPI.GetSeasonalOperationTrackRewardsCount( _m_nSeason );
        for ( var i = 0; i < n; i++ )
        {
            var strName = MissionsAPI.GetSeasonalOperationTrackRewardSchema( _m_nSeason, i, 'item_name' );
            if ( strName )
            {
                aDrops.push( { idx: i, name: strName } );
                if ( _CaseStack( strName ) && !_m_oCaseSlot.hasOwnProperty( strName ) )
                    _m_oCaseSlot[ strName ] = nSlot++;
            }
        }
        return aDrops;
    };

    // a field of this season's SeasonalOperations object, 0 when there is none
    var _SoField = function( strField )
    {
        var idx = InventoryAPI.GetCacheTypeElementIndexByKey( 'SeasonalOperations', _m_nSeason );
        if ( idx !== undefined && idx !== null
            && InventoryAPI.GetCacheTypeElementFieldByIndex( 'SeasonalOperations', idx, 'season_value' ) == _m_nSeason )
        {
            return Number( InventoryAPI.GetCacheTypeElementFieldByIndex( 'SeasonalOperations', idx, strField ) ) || 0;
        }
        return 0;
    };

    var _Earned = function()
    {
        return _SoField( 'tier_unlocked' );
    };

    // round 33: the host's pass, or null (not linked: the page as before)
    var _ReadHost = function()
    {
        var nTime = _SoField( 'season_pass_time' );
        if ( Math.floor( nTime / 0x10000 ) !== CS_PASS_HOST_MARK / 0x10000 )
            return null;
        var nA = _SoField( 'mission_id' );
        var nB = _SoField( 'missions_completed' );
        var aCases = [ nA, nA >>> 10, nA >>> 20, nB, nB >>> 10, nB >>> 20 ].map( function( v )
        {
            v = v & 1023;
            if ( v >= 1019 )
                return CS_PASS_CS2_CASES[ v - 1018 ] || 0;
            return v ? 4000 + v : 0;
        } );
        var nPremium = _SoField( 'premium_tiers' );
        var bNew = ( ( nPremium >>> 21 ) & 1 ) === 1;
        var aCs2 = [ 22, 25, 28 ].map( function( nBit )
        {
            return bNew ? ( CS_PASS_CS2_CASES[ ( nPremium >>> nBit ) & 7 ] || 0 ) : 0;
        } );
        return { lap: nTime % 0x10000, claimed: Math.floor( nPremium / 2 ) & 0xFFFFF, cases: aCases,
            track: bNew ? 2 : 1, cs2: aCs2 };
    };

    var _Signature = function()
    {
        return [ 'tier_unlocked', 'premium_tiers', 'mission_id', 'missions_completed', 'season_pass_time',
            'redeemable_balance' ].map( _SoField ).join( ',' );
    };

    var _FauxId = function( strName )
    {
        return InventoryAPI.GetFauxItemIDFromDefAndPaintIndex( InventoryAPI.GetItemDefinitionIndexFromDefinitionName( strName ), 0 );
    };

    var _IsPassItem = function( itemId )
    {
        var strDef = InventoryAPI.GetItemDefinitionName( itemId ) || '';
        return strDef.indexOf( 'cs2ports_pass_' ) === 0;
    };

    // round 33: a drop row's tier (1-20), 0 for a row between drops
    var _TierOf = function( d )
    {
        return ( d.idx + 1 ) % CS_PASS_STEP === 0 ? ( d.idx + 1 ) / CS_PASS_STEP : 0;
    };

    var _IsClaimed = function( nTier )
    {
        return !!_m_oHost && nTier > 0 && ( ( _m_oHost.claimed >>> ( nTier - 1 ) ) & 1 ) === 1;
    };

    // round 33: the lap's own case for a case stack (the host rolls six per lap), 0 = the schema's
    var _HostCase = function( strName )
    {
        if ( !_m_oHost || !_m_oCaseSlot.hasOwnProperty( strName ) )
            return 0;
        return _m_oHost.cases[ _m_oCaseSlot[ strName ] ] || 0;
    };

    // the new track (20 Dec 2026): what the host gives on a +5 Stars row of the schema, or null (as the schema
    // says). { count, def } for ten of a CS2 case (def 0: not known yet), { count, collection } for two skins.
    var _NewTrackDrop = function( nIdx, strName )
    {
        if ( !_m_oHost || _m_oHost.track !== 2 || !/^cs2ports_pass_stars_/.test( strName || '' ) )
            return null;
        var nTier = ( nIdx + 1 ) % CS_PASS_STEP === 0 ? ( nIdx + 1 ) / CS_PASS_STEP : 0;
        if ( CS_PASS_CS2_TIERS.hasOwnProperty( nTier ) )
            return { count: CS_PASS_CS2_COUNT, def: _m_oHost.cs2[ CS_PASS_CS2_TIERS[ nTier ] ] || 0 };
        if ( CS_PASS_DOUBLE_TIERS[ nTier ] )
            return { count: CS_PASS_DOUBLE_COUNT, collection: CS_PASS_COLLECTION };
        return null;
    };

    // the item a new-track row shows: the CS2 case, or the collection drop
    var _NewTrackItemId = function( oNew )
    {
        if ( oNew.collection )
            return _FauxId( oNew.collection );
        return oNew.def ? InventoryAPI.GetFauxItemIDFromDefAndPaintIndex( oNew.def, 0 ) : '';
    };

    var _NewTrackName = function( oNew )
    {
        var strWhat;
        if ( oNew.collection )
            strWhat = InventoryAPI.GetItemName( _FauxId( oNew.collection ) );
        else if ( oNew.def )
            strWhat = InventoryAPI.GetItemName( InventoryAPI.GetFauxItemIDFromDefAndPaintIndex( oNew.def, 0 ) );
        else
            strWhat = 'CS2 Case';
        return oNew.count + '× ' + strWhat;
    };

    // a drop's name; a stack of the lap's own case is "N× <that case>"; nIdx (the row) for the new track's rows
    var _DropName = function( strName, nIdx )
    {
        var oNew = ( nIdx === undefined ) ? null : _NewTrackDrop( nIdx, strName );
        if ( oNew )
            return _NewTrackName( oNew );
        var oStack = _CaseStack( strName );
        var nDef = oStack ? _HostCase( strName ) : 0;
        if ( nDef )
            return oStack.count + '× ' + InventoryAPI.GetItemName( InventoryAPI.GetFauxItemIDFromDefAndPaintIndex( nDef, 0 ) );
        return InventoryAPI.GetItemName( _FauxId( strName ) );
    };

    // the header: tier, Stars earned, the bar, Stars to the next drop (and, linked, the lap)
    var _UpdateHeader = function( aDrops )
    {
        var nTier = aDrops.filter( function( d ) { return d.idx < _m_nEarned; } ).length;
        var oNext = aDrops.filter( function( d ) { return d.idx >= _m_nEarned; } )[ 0 ];
        var nLapStars = CS_PASS_STEP * aDrops.length;

        _m_cp.SetDialogVariableInt( 'pass_tier', nTier );
        _m_cp.SetDialogVariableInt( 'pass_tiers', aDrops.length );
        _m_cp.SetDialogVariableInt( 'total_stars', _m_oHost ? Math.max( 0, _m_oHost.lap - 1 ) * nLapStars + _m_nEarned : _m_nEarned );
        _m_cp.FindChildInLayoutFile( 'id-cs-pass-progress' ).text = $.Localize( '#op_cs2ports_pass_progress', _m_cp );

        var elLap = _m_cp.FindChildInLayoutFile( 'id-cs-pass-lap' );
        if ( elLap )
        {
            elLap.visible = !!_m_oHost;
            if ( _m_oHost )
            {
                _m_cp.SetDialogVariableInt( 'pass_lap', _m_oHost.lap );
                elLap.text = $.Localize( '#op_cs2ports_pass_lap', _m_cp );
            }
        }
        var elDesc = _m_cp.FindChildInLayoutFile( 'id-cs-pass-desc' );
        if ( elDesc )
            elDesc.text = $.Localize( _m_oHost ? '#op_cs2ports_pass_desc_host' : '#op_cs2ports_pass_desc' );

        var elNext = _m_cp.FindChildInLayoutFile( 'id-cs-pass-next' );
        if ( oNext )
        {
            _m_cp.SetDialogVariableInt( 'stars_needed', oNext.idx + 1 - _m_nEarned );
            _m_cp.SetDialogVariable( 'pass_next_name', _DropName( oNext.name, oNext.idx ) );
            elNext.text = $.Localize( '#op_cs2ports_pass_next', _m_cp );
        }
        else
        {
            elNext.text = $.Localize( '#op_cs2ports_pass_done' );
        }

        // one segment per tier, filled by the Stars earned inside it
        var elBar = _m_cp.FindChildInLayoutFile( 'id-cs-pass-bar' );
        elBar.RemoveAndDeleteChildren();
        var nStart = 0;
        aDrops.forEach( function( d )
        {
            var nEnd = d.idx + 1;
            var elSeg = $.CreatePanel( 'Panel', elBar, '' );
            elSeg.AddClass( 'cs-pass-bar__seg' );
            elSeg.SetHasClass( 'cs-pass-milestone', !!CS_PASS_MILESTONES[ d.name ] );
            elSeg.SetHasClass( 'done', _m_nEarned >= nEnd );
            elSeg.SetHasClass( 'cs-pass-claimed', _IsClaimed( _TierOf( d ) ) );
            var elFill = $.CreatePanel( 'Panel', elSeg, '' );
            elFill.AddClass( 'cs-pass-bar__fill' );
            elFill.hittest = false;
            var f = Math.max( 0, Math.min( 1, ( _m_nEarned - nStart ) / Math.max( 1, nEnd - nStart ) ) );
            elFill.style.width = ( f * 100 ).toFixed( 1 ) + '%;';
            var strTip = _DropName( d.name, d.idx );
            elSeg.SetPanelEvent( 'onmouseover', function() { UiToolkitAPI.ShowTextTooltipOnPanel( elSeg, strTip ); } );
            elSeg.SetPanelEvent( 'onmouseout', function() { UiToolkitAPI.HideTextTooltip(); } );
            nStart = nEnd;
        } );
    };

    // the track, once: milestone rows in gold, case stacks' counts
    var _MarkRows = function( aDrops )
    {
        var elRows = _m_cp.FindChildInLayoutFile( 'id-tiers-list-rows' );
        if ( !elRows )
            return;
        aDrops.forEach( function( d )
        {
            var elRow = elRows.FindChildInLayoutFile( 'id-tiers-row-' + d.idx );
            if ( elRow )
                elRow.SetHasClass( 'cs-pass-milestone', !!CS_PASS_MILESTONES[ d.name ] );
        } );

        // round 31: a case stack's tile shows its count (the tile has no flow: the label sits over the picture)
        aDrops.forEach( function( d )
        {
            var oStack = _CaseStack( d.name );
            var elRow = oStack ? elRows.FindChildInLayoutFile( 'id-tiers-row-' + d.idx ) : null;
            var elImage = elRow ? elRow.FindChildInLayoutFile( 'id-tier-row-item-image' ) : null;
            if ( !elImage || elImage.GetParent().FindChildInLayoutFile( 'id-cs-pass-count' ) )
                return;
            var elCount = $.CreatePanel( 'Label', elImage.GetParent(), 'id-cs-pass-count' );
            elCount.AddClass( 'cs-pass-count' );
            elCount.hittest = false;
            elCount.text = '×' + oStack.count;
        } );
        _UpdateRows( aDrops, elRows );
    };

    // round 33: a drop row's Claim button (in the tier column, under the number), made the first time it is needed
    var _ClaimButton = function( elRow, nTier )
    {
        var elTier = elRow.FindChildInLayoutFile( 'id-tier-row-tier' );
        if ( !elTier )
            return null;
        var elBtn = elTier.FindChildInLayoutFile( 'id-cs-pass-claim' );
        if ( !elBtn )
        {
            elBtn = $.CreatePanel( 'Button', elTier, 'id-cs-pass-claim' );
            elBtn.AddClass( 'cs-pass-claim' );
            var elLabel = $.CreatePanel( 'Label', elBtn, 'id-cs-pass-claim-label' );
            elLabel.AddClass( 'cs-pass-claim__label' );
            elLabel.AddClass( 'stratum-font' );
            elLabel.hittest = false;
            elBtn.SetPanelEvent( 'onactivate', function() { _Claim( nTier ); } );
        }
        return elBtn;
    };

    // what changes while the page is open: the last Star earned marked, the lap's own cases on the case
    // stacks, Claim on an unlocked and unclaimed tier (linked), the tick on a claimed one
    var _UpdateRows = function( aDrops, elRows )
    {
        for ( var i = 0; ; i++ )
        {
            var elAny = elRows.FindChildInLayoutFile( 'id-tiers-row-' + i );
            if ( !elAny )
                break;
            elAny.SetHasClass( 'cs-pass-here', i === _m_nEarned - 1 );
        }
        aDrops.forEach( function( d )
        {
            var elRow = elRows.FindChildInLayoutFile( 'id-tiers-row-' + d.idx );
            if ( !elRow )
                return;

            var nCase = _HostCase( d.name );
            var elImage = nCase ? elRow.FindChildInLayoutFile( 'id-tier-row-item-image' ) : null;
            if ( elImage )
                elImage.itemid = InventoryAPI.GetFauxItemIDFromDefAndPaintIndex( nCase, 0 );
            _ShowNewTrackRow( d, elRow );

            var nTier = _TierOf( d );
            var bUnlocked = d.idx < _m_nEarned;
            var bClaimed = _IsClaimed( nTier );
            var bClaimable = !!_m_oHost && nTier > 0 && bUnlocked && !bClaimed;
            var bClaiming = bClaimable && _m_nClaimTier === nTier;
            elRow.SetHasClass( 'cs-pass-claimable', bClaimable );
            elRow.SetHasClass( 'cs-pass-claimed', bClaimed );
            elRow.SetHasClass( 'cs-pass-claiming', bClaiming );
            var elBtn = bClaimable ? _ClaimButton( elRow, nTier ) : elRow.FindChildInLayoutFile( 'id-cs-pass-claim' );
            if ( !elBtn )
                return;
            elBtn.visible = bClaimable;
            elBtn.enabled = bClaimable && !_m_nClaimTier;
            var elLabel = elBtn.FindChildInLayoutFile( 'id-cs-pass-claim-label' );
            if ( elLabel )
                elLabel.text = $.Localize( bClaiming ? '#op_cs2ports_pass_claiming' : '#op_cs2ports_pass_claim' );
        } );
    };

    // the new track (20 Dec 2026): a +5 Stars row of the schema shows the CS2 case or the collection drop, with its
    // count over the picture and its name as the tooltip; back to the schema's when the track is the old one
    var _ShowNewTrackRow = function( d, elRow )
    {
        if ( !/^cs2ports_pass_stars_/.test( d.name ) )
            return;
        var elImage = elRow.FindChildInLayoutFile( 'id-tier-row-item-image' );
        if ( !elImage )
            return;
        var oNew = _NewTrackDrop( d.idx, d.name );
        var strItem = oNew ? _NewTrackItemId( oNew ) : '';
        elImage.itemid = strItem || _FauxId( d.name );
        var elCount = elImage.GetParent().FindChildInLayoutFile( 'id-cs-pass-count' );
        if ( oNew && !elCount )
        {
            elCount = $.CreatePanel( 'Label', elImage.GetParent(), 'id-cs-pass-count' );
            elCount.AddClass( 'cs-pass-count' );
            elCount.hittest = false;
        }
        if ( elCount )
        {
            elCount.visible = !!oNew;
            elCount.text = oNew ? '×' + oNew.count : '';
        }
        var elButton = elImage.GetParent();
        if ( oNew )
        {
            var strTip = _NewTrackName( oNew );
            elButton.SetPanelEvent( 'onmouseover', function() { UiToolkitAPI.ShowTextTooltipOnPanel( elButton, strTip ); } );
            elButton.SetPanelEvent( 'onmouseout', function() { UiToolkitAPI.HideTextTooltip(); } );
        }
    };

    // round 33: Valve's rows take "unlocked" once, when they are made; a lap's Stars can move while the page is open
    var _UpdateUnlocked = function( elRows )
    {
        for ( var i = 0; ; i++ )
        {
            var elRow = elRows.FindChildInLayoutFile( 'id-tiers-row-' + i );
            if ( !elRow )
                break;
            var bUnlocked = i < _m_nEarned;
            var elPremium = elRow.FindChildInLayoutFile( 'id-tier-rewards-premium' );
            if ( elPremium )
                elPremium.SetHasClass( 'unlocked', bUnlocked );
            var elTier = elRow.FindChildInLayoutFile( 'id-tier-row-tier' );
            if ( elTier )
                elTier.SetHasClass( 'unlocked', bUnlocked );
        }
    };

    // round 33: read the object again and bring the header and the rows in line
    var _Refresh = function()
    {
        if ( !_m_cp.IsValid() )
            return;
        _m_oHost = _ReadHost();
        _m_nEarned = _Earned();
        _m_strSignature = _Signature();
        _UpdateHeader( _m_aDrops );
        var elRows = _m_cp.FindChildInLayoutFile( 'id-tiers-list-rows' );
        if ( elRows )
        {
            _UpdateUnlocked( elRows );
            _UpdateRows( _m_aDrops, elRows );
        }
    };

    // every 2 s while the page is open: csgo_gc sends the object again when the launcher's next write changes it
    var _Tick = function()
    {
        if ( !_m_cp.IsValid() )
            return;
        if ( !_m_nClaimTier && _Signature() !== _m_strSignature )
            _Refresh();
        $.Schedule( 2.0, _Tick );
    };

    // round 33: the hidden redeemable of a tier's Claim, or -1 (game files older than the launcher's)
    var _ClaimIndex = function( nTier )
    {
        var strWant = CS_PASS_CLAIM_PREFIX + nTier;
        var n = MissionsAPI.GetSeasonalOperationRedeemableGoodsCount( _m_nSeason );
        for ( var i = 0; i < n; i++ )
        {
            if ( String( MissionsAPI.GetSeasonalOperationRedeemableGoodsSchema( _m_nSeason, i, 'item_name' ) || '' ) === strWant )
                return i;
        }
        return -1;
    };

    var _Unacked = function()
    {
        var aIds = [];
        try
        {
            var n = InventoryAPI.GetUnacknowledgeItemsCount();
            for ( var i = 0; i < n; i++ )
                aIds.push( InventoryAPI.GetUnacknowledgeItemByIndex( i ) );
        }
        catch ( e ) {}
        return aIds;
    };

    // as the Armory (round 32): while a claim is in flight the inventory's "new items" screen waits
    var _SetBusy = function( bBusy )
    {
        try
        {
            var p = _m_cp;
            while ( p.GetParent() )
                p = p.GetParent();
            p.SetAttributeString( 'cs_armory_busy', bBusy ? String( Date.now() ) : '' );
        }
        catch ( e ) {}
    };

    var _Claim = function( nTier )
    {
        if ( _m_nClaimTier || !_m_oHost || _IsClaimed( nTier ) )
            return;
        var idx = _ClaimIndex( nTier );
        if ( idx < 0 )
        {
            UiToolkitAPI.ShowGenericPopupOk( $.Localize( '#op_cs2ports_pass_title' ), $.Localize( '#op_cs2ports_pass_claim_missing' ),
                '', function() {} );
            return;
        }
        _m_nClaimTier = nTier;
        _m_nClaimStarted = Date.now();
        _m_nClaimDoneAt = 0;
        _m_nFirstIdAt = 0;
        _m_aClaimIds = [];
        _m_aUnackBefore = _Unacked();
        _m_nAnswerAtClaim = _PassAnswerStart();   // round 36: a refusal is counted from here
        _SetBusy( true );
        MissionsAPI.ActionRedeemOperationGoods( _m_nSeason, idx );
        _Refresh();
        $.Schedule( 0.25, _PollClaim );
    };

    // Done once the host's answer has set the tier's bit (csgo_gc sends the object before the items'
    // notification), a moment later when items came; 25 s at the most (round 35, was 15 s: csgo_gc itself waits up
    // to 20 s for the launcher, so a slow answer still lands here and is shown). When nothing came at all in that
    // time the page says so plainly (csgo_gc tells the player in the chat what went wrong, if anything did).
    var CS_PASS_CLAIM_WAIT_MS = 25000;

    // Round 36 (3 Dec 2026): a refused buy stops the wait at once. csgo_gc puts every refusal into the
    // cs_armory_answer cvar ("x" + hex of "count|kind|reason", the count going up by one each time;
    // ClientProgress::SetOperationRefused). The page notes the count at the click, and once every buy has been
    // answered (an item or a refusal) with at least one refusal, it stops and shows the host's reason. Before
    // this a player was refused in 42 ms (the host had an older items_game.txt) and the reel rolled on for the
    // full 25 s. The page makes the cvar itself (setinfo) the first time; an older csgo_gc just never answers.
    var _PassAnswer = function()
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
    var _PassAnswerStart = function()
    {
        var o = _PassAnswer();
        if ( !o.raw )
        {
            try { GameInterfaceAPI.ConsoleCommand( 'setinfo cs_armory_answer ""' ); } catch ( e ) {}
        }
        return o.n;
    };

    var _m_nAnswerAtClaim = 0;

    // round 36: the host refused the claim -- said straight away, with its reason
    var _ClaimRefused = function( strWhy )
    {
        var strToken = '#op_cs2ports_pass_claim_refused';
        var strText = $.Localize( strToken );
        if ( !strText || strText === strToken || strText === strToken.replace( /^#/, '' ) || strText.charAt( 0 ) === '#' )
            strText = 'That tier could not be claimed and nothing was given.';
        UiToolkitAPI.ShowGenericPopupOk( $.Localize( '#op_cs2ports_pass_title' ),
            strText + ( strWhy ? ' ' + strWhy : '' ), '', function() {} );
    };
    var _ClaimLate = function()
    {
        var strToken = '#op_cs2ports_pass_claim_late';
        var strText = $.Localize( strToken );
        if ( !strText || strText === strToken || strText === strToken.replace( /^#/, '' ) || strText.charAt( 0 ) === '#' )
            strText = 'Your drop has not arrived yet. If the tier now shows as claimed, its items are on their way and ' +
                'will show in your inventory shortly. If not, nothing was given and you can claim it again: the ' +
                'message from CS:GO Project in the chat says why.';
        UiToolkitAPI.ShowGenericPopupOk( $.Localize( '#op_cs2ports_pass_title' ), strText, '', function() {} );
    };

    var _PollClaim = function()
    {
        if ( !_m_cp.IsValid() )
        {
            _SetBusy( false );
            return;
        }
        if ( !_m_nClaimTier )
            return;
        var nNow = Date.now();
        _m_oHost = _ReadHost();
        if ( !_m_nClaimDoneAt && _IsClaimed( _m_nClaimTier ) )
            _m_nClaimDoneAt = nNow;
        // round 36: the host said no and nothing came -- stop now and say why (it waited the full 25 s)
        if ( !_m_nClaimDoneAt && !_m_aClaimIds.length )
        {
            var oNo = _PassAnswer();
            if ( oNo.n > _m_nAnswerAtClaim )
            {
                _FinishClaim();
                _ClaimRefused( oNo.why );
                return;
            }
        }
        if ( ( _m_nClaimDoneAt && ( _m_aClaimIds.length || nNow - _m_nClaimDoneAt >= 750 ) )
            || ( _m_nFirstIdAt && nNow - _m_nFirstIdAt >= 1500 )
            || nNow - _m_nClaimStarted >= CS_PASS_CLAIM_WAIT_MS )
        {
            var bNothing = !_m_nClaimDoneAt && !_m_aClaimIds.length;
            _FinishClaim();
            if ( bNothing )
                _ClaimLate();
            return;
        }
        $.Schedule( 0.25, _PollClaim );
    };

    // what came is acknowledged (the ids the notification named and anything else new since the click: a stack
    // of cases is one notification naming the first) and the first of it shown, as the Armory's reveal
    var _FinishClaim = function()
    {
        var aIds = _m_aClaimIds.slice();
        _m_nClaimTier = 0;
        _m_nClaimDoneAt = 0;
        _m_nFirstIdAt = 0;
        _m_aClaimIds = [];
        var aAck = aIds.slice();
        _Unacked().forEach( function( id )
        {
            if ( _m_aUnackBefore.indexOf( id ) < 0 && aAck.indexOf( id ) < 0 )
                aAck.push( id );
        } );
        aAck.forEach( function( id )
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
        _SetBusy( false );
        _Refresh();
        // round 34 (6 Nov 2026: "cases dont need this item pop up when claiming"): a case or capsule
        // (crate_*) is only acknowledged, it shows in the inventory; a skin is shown, with the page blurred and
        // dimmed behind it (bluroperationpanel: the popup sends BlurOperationPanel as it opens and
        // UnblurOperationPanel as it closes, as on the Armory) -- it used to come up over the page as it was
        var revealId = aIds.filter( function( id )
        {
            return InventoryAPI.IsValidItemID( id ) &&
                !/^crate_/.test( String( InventoryAPI.GetItemDefinitionName( id ) || '' ) );
        } )[ 0 ];
        if ( revealId )
        {
            try
            {
                InventoryAPI.PrecacheCustomMaterials( revealId );
            }
            catch ( e ) {}
            UiToolkitAPI.ShowCustomLayoutPopupParameters(
                '',
                'file://{resources}/layout/popups/popup_inventory_inspect.xml',
                'itemid=' + revealId +
                '&' + 'inspectonly=true' +
                '&' + 'showequip=false' +
                '&' + 'bluroperationpanel=true',
                'none'
            );
        }
    };

    var _OnItemCustomizationNotification = function( numericType, type, itemid )
    {
        if ( type !== 'reward_redeemed' || !_m_nClaimTier || !_m_cp.IsValid() )
            return;
        if ( _m_aClaimIds.indexOf( itemid ) < 0 )
            _m_aClaimIds.push( itemid );
        if ( !_m_nFirstIdAt )
            _m_nFirstIdAt = Date.now();
    };

    var _OnInventoryUpdated = function()
    {
        if ( _m_cp.IsValid() && !_m_nClaimTier && _Signature() !== _m_strSignature )
            _Refresh();
    };

    // Valve's track opens on its first unlocked row; ours on the next drop
    // (the last one when all are earned). Asked by _SetScrollToDefaultTier.
    // Linked, the first tier still to claim comes before that.
    var _ScrollTarget = function( aRowsData )
    {
        var aDrops = aRowsData.filter( function( r )
        {
            return !r.isGap && r.itemLists.length > 0 && r.itemLists[ 0 ].itemIds.length > 0;
        } );
        if ( aDrops.length === 0 )
            return -1;
        if ( _m_oHost )
        {
            var aToClaim = aDrops.filter( function( r )
            {
                var nTier = _TierOf( r );
                return nTier > 0 && r.idx < _m_nEarned && !_IsClaimed( nTier );
            } );
            if ( aToClaim.length )
                return aToClaim[ 0 ].idx;
        }
        var aLocked = aDrops.filter( function( r ) { return !r.isUnlocked; } );
        return ( aLocked.length ? aLocked[ 0 ] : aDrops[ aDrops.length - 1 ] ).idx;
    };

    // the inspect side: the Stars and collection drops are a picture and their
    // words (no model, no loot list); cases and skins keep Valve's view
    var _InspectFix = function( itemId )
    {
        var elInspect = _m_cp.FindChildInLayoutFile( 'id-tiers-inspect' );
        if ( !elInspect || !_IsPassItem( itemId ) )
            return;
        var elModel = elInspect.FindChildInLayoutFile( 'id-tiers-inspect-model' );
        var elImage = elInspect.FindChildInLayoutFile( 'id-tiers-inspect-image' );
        elModel.visible = false;
        elImage.visible = true;
        elImage.itemid = itemId;
        elImage.GetParent().SetDialogVariable( 'item_name',
            $.Localize( '#op_' + InventoryAPI.GetItemDefinitionName( itemId ) + '_desc' ) );
    };

    var _Init = function()
    {
        _m_nSeason = _m_cp.GetAttributeInt( 'season_access', 0 );
        _m_aDrops = _Drops();
        _m_oHost = _ReadHost();
        _m_nEarned = _Earned();
        _m_strSignature = _Signature();
        var aDrops = _m_aDrops;
        _UpdateHeader( aDrops );

        _m_cp.FindChildrenWithClassTraverse( 'op-tiers__list__header__reward' ).forEach( function( el )
        {
            if ( !el.BHasClass( 'free' ) && el.GetChildCount() > 0 )
                el.GetChild( 0 ).text = $.Localize( '#op_cs2ports_pass_rewards' );
        } );

        if ( typeof OperationInspect !== 'undefined' && !OperationInspect.CsWrapped )
        {
            var fnUpdate = OperationInspect.Update;
            OperationInspect.Update = function( rewardId, type, rowData )
            {
                // round 31: a case stack shows its case (Valve's case view: the case and what it holds),
                // under the stack's own name ("15x Operation Hydra Case"); round 33: the lap's own case when linked
                var strDef = InventoryAPI.GetItemDefinitionName( rewardId );
                // the new track (20 Dec 2026): a +5 Stars row of the schema is the CS2 case or the collection drop
                var oNew = ( rowData && rowData.idx !== undefined ) ? _NewTrackDrop( rowData.idx, strDef ) : null;
                if ( oNew && oNew.def )
                {
                    var newCrateId = _NewTrackItemId( oNew );
                    var strNewName = _NewTrackName( oNew );
                    var fnGetNewName = ItemInfo.GetName;
                    ItemInfo.GetName = function( id ) { return id === newCrateId ? strNewName : fnGetNewName( id ); };
                    try
                    {
                        fnUpdate( newCrateId, type, rowData );
                    }
                    finally
                    {
                        ItemInfo.GetName = fnGetNewName;
                    }
                    return;
                }
                if ( oNew && oNew.collection )
                {
                    var collectionId = _NewTrackItemId( oNew );
                    fnUpdate( collectionId, type, rowData );
                    _InspectFix( collectionId );
                    $.Schedule( 0.05, function()
                    {
                        if ( _m_cp.IsValid() )
                            _InspectFix( collectionId );
                    } );
                    return;
                }
                var oStack = _CaseStack( strDef );
                if ( oStack )
                {
                    var nHostCase = _HostCase( strDef );
                    var crateId = nHostCase ? InventoryAPI.GetFauxItemIDFromDefAndPaintIndex( nHostCase, 0 ) : _FauxId( oStack.crate );
                    var strStackName = nHostCase ? _DropName( strDef ) : InventoryAPI.GetItemName( rewardId );
                    var fnGetName = ItemInfo.GetName;
                    ItemInfo.GetName = function( id ) { return id === crateId ? strStackName : fnGetName( id ); };
                    try
                    {
                        fnUpdate( crateId, type, rowData );
                    }
                    finally
                    {
                        ItemInfo.GetName = fnGetName;
                    }
                    return;
                }
                fnUpdate( rewardId, type, rowData );
                _InspectFix( rewardId );
                $.Schedule( 0.05, function()
                {
                    if ( _m_cp.IsValid() )
                        _InspectFix( rewardId );
                } );
            };
            OperationInspect.CsWrapped = true;
        }

        if ( typeof OperationTiers !== 'undefined' )
        {
            OperationTiers.Init( _m_nSeason );
            _MarkRows( aDrops );
        }

        if ( !_m_bEvents )
        {
            _m_bEvents = true;
            $.RegisterForUnhandledEvent( 'PanoramaComponent_Inventory_ItemCustomizationNotification', _OnItemCustomizationNotification );
            $.RegisterForUnhandledEvent( 'PanoramaComponent_MyPersona_InventoryUpdated', _OnInventoryUpdated );
            // round 34: behind a claim's reveal the page blurs and dims (the stock operation pages' events)
            $.RegisterForUnhandledEvent( 'BlurOperationPanel', function()
            {
                if ( _m_cp.IsValid() )
                    _m_cp.SetHasClass( 'blur', true );
            } );
            $.RegisterForUnhandledEvent( 'UnblurOperationPanel', function()
            {
                if ( _m_cp.IsValid() )
                    _m_cp.SetHasClass( 'blur', false );
            } );
            $.Schedule( 2.0, _Tick );
        }
    };

    return {
        Init: _Init,
        ScrollTarget: _ScrollTarget
    };
} )();
'''


def patch_tiers_js(js):
    js = once(js, "'use strict';", "'use strict';\n" + TIERS_JS_PASS, 'operation_tiers.js (pass)')
    # no pass to own: an earned row is simply unlocked
    js = once(js, "elContainer.SetHasClass( 'unlocked', ( OperationMain.IsPremium() && rewardRowData.isUnlocked ) );",
              "elContainer.SetHasClass( 'unlocked', rewardRowData.isUnlocked ); // CS:GO Project (cs_operation): no pass to own",
              'operation_tiers.js (premium)')
    # open on the next drop (Valve's first row is a gap row on our track, and
    # its scroll threw on a row with no item)
    return once(js, 'var unlockedRow = m_allRowsData.filter( row => row.isUnlocked === true );',
                "var nCsRow = ( typeof CsPass !== 'undefined' ) ? CsPass.ScrollTarget( m_allRowsData ) : -1; // CS:GO Project (cs_operation)\n"
                "        if ( nCsRow >= 0 )\n"
                "        {\n"
                "            _ScrollToFitRow( nCsRow );\n"
                "            return;\n"
                "        }\n"
                "        var unlockedRow = m_allRowsData.filter( row => row.isUnlocked === true );",
                'operation_tiers.js (default row)')


# Valve's stylesheet names sizes and colours that no stylesheet defines any
# more (it came with Shattered Web's page); they are defined first.
TIERS_CSS_DEFINES = '''/* --- CS:GO Project: the CS2 Ports Battle Pass (cs_operation, pbin_operation.py round 11).
   The sizes and colours below are used under here but defined nowhere else in this client. */
@define rewardWidth: 230px;
@define rewardHeight: 150px;
@define rewardTierWidth: 100px;
@define inspectMargin: 32px;
@define opAccentColorGrey: #1d3247;
@define opAccentGradient: gradient( linear, 0% 0%, 100% 0%, from( #3f7fb0 ), to( #24496b ) );
@define opAccentGradientRight: gradient( linear, 100% 0%, 0% 0%, from( #4f9ad0 ), to( #24496b ) );

'''

TIERS_CSS_ADD = '''

/* --- CS:GO Project: the CS2 Ports Battle Pass (cs_operation, pbin_operation.py round 11) */

/* the page: blue, as the Armory, a little darker so the dark tiles read */
.PopupPanel.cs-pass
{
    background-color: gradient( linear, 0% 0%, 0% 100%, from( #5f97c4 ), color-stop( 0.5, #3a6a96 ), to( #1b3854 ) );
    transition-property: brightness, blur;
    transition-duration: 0.2s;
    transition-timing-function: ease-in-out;
}

/* round 34: behind a claimed skin's reveal (popup_inventory_inspect) the page blurs and dims */
.PopupPanel.op-main.cs-pass.blur
{
    blur: fastgaussian( 6, 6, 4 );
    brightness: 0.35;
}

.cs-pass-page
{
    width: 100%;
    height: 100%;
    flow-children: down;
}

.cs-pass-top
{
    width: 100%;
    height: fit-children;
    flow-children: right;
    padding: 20px 32px 14px 48px;
    background-color: #0a1a2acc;
    border-bottom: 1px solid #ffffff40;
}

.cs-pass-top__titles
{
    width: 30%;
    flow-children: down;
    vertical-align: center;
}

.cs-pass-title
{
    font-size: 32px;
    font-weight: medium;
    color: #ffffff;
    text-transform: uppercase;
}

.cs-pass-desc
{
    margin-top: 4px;
    font-size: 15px;
    color: #cfe0ee;
}

.cs-pass-top__progress
{
    width: fill-parent-flow( 1.0 );
    margin: 0px 40px;
    flow-children: down;
    vertical-align: center;
}

.cs-pass-progress
{
    font-size: 21px;
    color: #ffffff;
}

.cs-pass-next
{
    font-size: 16px;
    color: #e2f1ff;
}

/* the bar: one segment per tier, milestones edged in gold */
.cs-pass-bar
{
    width: 100%;
    height: 16px;
    margin: 8px 0px;
    flow-children: right;
}

.cs-pass-bar__seg
{
    width: fill-parent-flow( 1.0 );
    height: 100%;
    margin-right: 3px;
    background-color: #0b1c2ccc;
    border: 1px solid #ffffff33;
}

.cs-pass-bar__seg:hover
{
    border: 1px solid #ffffffaa;
}

.cs-pass-bar__seg.cs-pass-milestone
{
    border: 1px solid #ffd76a;
}

.cs-pass-bar__fill
{
    width: 0%;
    height: 100%;
    background-color: gradient( linear, 0% 0%, 0% 100%, from( #d6f9ff ), to( #93eefb ) );
}

.cs-pass-bar__seg.cs-pass-milestone .cs-pass-bar__fill
{
    background-color: gradient( linear, 0% 0%, 0% 100%, from( #fff3c4 ), to( #ffd76a ) );
}

.cs-pass-back
{
    vertical-align: center;
    horizontal-align: right;
}

.cs-pass-body
{
    width: 100%;
    height: fill-parent-flow( 1.0 );
}

/* Valve's track: no free column, no landmark nav, a narrower list */
.cs-pass .op-tier__nav-container,
.cs-pass .op-tier__reward-container.free,
.cs-pass .op-tiers__list__header__reward.free
{
    visibility: collapse;
}

.cs-pass .op-tiers__list
{
    width: 380px;
}

.cs-pass .op-tiers__list__header__reward
{
    background-color: #93eefb;
}

.cs-pass .op-tiers__list__header__label
{
    color: #0a2333;
}

.cs-pass .op-tier__reward-container.empty
{
    background-color: #0b1c2c55;
}

.cs-pass .op-tier__reward-tier__label
{
    color: #b8c8d6;
}

.cs-pass .unlocked .op-tier__reward-tier__label
{
    opacity: 1;
    color: #93eefb;
}

/* the milestones (round 31: the Classified and Covert collection drops) */
.cs-pass-milestone .op-tier__reward
{
    border: 2px solid #ffd76a;
}

.cs-pass-milestone .op-tier__reward-tier__label
{
    color: #ffd76a;
}

/* the last Star earned: you are here */
.cs-pass-here .op-tier__reward-tier
{
    border-bottom: 3px solid #93eefb;
    background-color: #93eefb22;
}

/* round 31: a case stack's count, over the bottom right of its tile */
.cs-pass-count
{
    horizontal-align: right;
    vertical-align: bottom;
    margin: 0px 10px 6px 0px;
    font-size: 30px;
    font-weight: bold;
    color: #ffffff;
    text-shadow: 0px 0px 4px 2.0 #000000cc;
    z-index: 5;
}

/* round 33, the pass link: the lap over the progress line */
.cs-pass-lap
{
    font-size: 18px;
    color: #93eefb;
    text-transform: uppercase;
    margin-bottom: 2px;
}

/* Claim, in the tier column under the number, on an unlocked tier still to claim */
.cs-pass-claim
{
    horizontal-align: center;
    vertical-align: bottom;
    margin-bottom: 12px;
    padding: 4px 12px;
    border-radius: 2px;
    background-color: gradient( linear, 0% 0%, 0% 100%, from( #d6f9ff ), to( #93eefb ) );
    box-shadow: #93eefb88 0px 0px 8px 1px;
    z-index: 5;
}

.cs-pass-claim:hover
{
    brightness: 1.25;
}

.cs-pass-claim:disabled
{
    opacity: 0.55;
}

.cs-pass-claim__label
{
    horizontal-align: center;
    font-size: 16px;
    font-weight: bold;
    color: #0a2333;
    text-transform: uppercase;
}

/* a tier to claim glows and has no tick yet; a claimed one keeps Valve's tick */
.cs-pass-claimable .op-tier__reward
{
    box-shadow: #93eefbcc 0px 0px 10px 2px;
    opacity: 1;
}

.cs-pass-claimable .op-tier__reward__status-icon.check
{
    visibility: collapse;
}

.cs-pass-bar__seg.done.cs-pass-claimed
{
    border: 1px solid #ffffffcc;
}
'''


def patch_tiers_css(css):
    return TIERS_CSS_DEFINES + css.rstrip('\n') + TIERS_CSS_ADD
