"""operation_util.js: what the Armory, the Battle Pass and the menu buttons all share.

Part of pbin_operation.py, which is the tool to run. Split out on 19 Dec 2026.
"""
from pbin_operation_edit import sub


# ---------------------------------------------------------------------------
# scripts/operation/operation_util.js
# ---------------------------------------------------------------------------

UTIL_HELPERS = '''    var m_passStoreId = 4758;

    // --- CS:GO Project: the CS2 Ports operation (cs_operation, pbin_operation.py) ---
    // csgo_gc turns an operation on by making the active season 10, and
    // items_game_cs2.txt replaces Riptide's season 10 shop with:
    //   the rarity tiers  selfopeningitem_cs2ports_<tier>_standalone, ItemSet
    //                     set_cs2ports, one random CS2-ported skin of a rarity;
    //   the collections   selfopeningitem_cs2ports_col_<set>, ItemSet
    //                     set_cs2ports_collections, one random skin of a stock
    //                     collection (mixed rarities);
    //   the pins          selfopeningitem_cs2ports_pin_<series>, ItemSet
    //                     set_cs2ports_pins, one random pin of a stock pin
    //                     capsule (round 30);
    //   the music kits    selfopeningitem_cs2ports_mk_<kit>, ItemSet
    //                     set_cs2ports_musickits, the one kit; and its StatTrak
    //                     version selfopeningitem_cs2ports_mkst_<kit>, ItemSet
    //                     set_cs2ports_musickits_st, which has no tile of its
    //                     own: the kit's page sells it (round 30).
    // The skins themselves are in no item set (or in their own), so the shop's
    // rows go by the reward item's own tag instead of its first skin's.
    var CS_OP_SET = 'set_cs2ports';
    var CS_OP_COL_SET = 'set_cs2ports_collections';
    var CS_OP_PIN_SET = 'set_cs2ports_pins';
    var CS_OP_MK_SET = 'set_cs2ports_musickits';
    var CS_OP_MKST_SET = 'set_cs2ports_musickits_st';
    var CS_OP_TIER_PREFIX = 'selfopeningitem_cs2ports_';
    var CS_OP_COL_PREFIX = 'selfopeningitem_cs2ports_col_';
    var CS_OP_PIN_PREFIX = 'selfopeningitem_cs2ports_pin_';
    var CS_OP_MK_PREFIX = 'selfopeningitem_cs2ports_mk_';
    var CS_OP_MKST_PREFIX = 'selfopeningitem_cs2ports_mkst_';
    // round 33 (the pass link): a pass tier's hidden 0-point Claim, cs2ports_pass_claim_<t>; the pass page
    // redeems it, the shop never shows it
    var CS_OP_CLAIM_PREFIX = 'cs2ports_pass_claim_';
    var m_csOpSeasons = {};

    // 'tier', 'col', 'pin', 'mk', 'mkst', 'claim' or '' (not ours) for a reward item id.
    var _GetCs2PortsKindOfItem = function( itemId )
    {
        if ( !itemId )
            return '';
        try
        {
            if ( String( InventoryAPI.GetItemDefinitionName( itemId ) || '' ).indexOf( CS_OP_CLAIM_PREFIX ) === 0 )
                return 'claim';
            var strTag = InventoryAPI.GetTag( itemId, 'ItemSet' );
            if ( strTag === CS_OP_COL_SET )
                return 'col';
            if ( strTag === CS_OP_SET )
                return 'tier';
            if ( strTag === CS_OP_PIN_SET )
                return 'pin';
            if ( strTag === CS_OP_MK_SET )
                return 'mk';
            if ( strTag === CS_OP_MKST_SET )
                return 'mkst';
            var strDefName = InventoryAPI.GetItemDefinitionName( itemId );
            if ( strDefName && strDefName.indexOf( CS_OP_COL_PREFIX ) === 0 )
                return 'col';
            if ( strDefName && strDefName.indexOf( CS_OP_PIN_PREFIX ) === 0 )
                return 'pin';
            if ( strDefName && strDefName.indexOf( CS_OP_MKST_PREFIX ) === 0 )
                return 'mkst';
            if ( strDefName && strDefName.indexOf( CS_OP_MK_PREFIX ) === 0 )
                return 'mk';
            if ( strDefName && strDefName.indexOf( CS_OP_TIER_PREFIX ) === 0 )
                return 'tier';
        }
        catch ( e )
        {
        }
        return '';
    };

    var _GetCs2PortsKind = function( oReward )
    {
        if ( !( oReward && oReward.itempremium && oReward.itempremium.ids && oReward.itempremium.ids.length > 0 ) )
            return '';
        return _GetCs2PortsKindOfItem( oReward.itempremium.ids[ 0 ] );
    };

    // Any CS2 Ports reward: a tier, a collection, a pin capsule or a music kit.
    var _IsCs2PortsReward = function( oReward )
    {
        return _GetCs2PortsKind( oReward ) !== '';
    };

    // The item set a shop reward's row is matched on: ours for a CS2 Ports
    // reward, otherwise the first loot list item's set, as the stock page did.
    var _GetRewardItemSet = function( oReward )
    {
        var strKind = _GetCs2PortsKind( oReward );
        var oSets = { tier: CS_OP_SET, col: CS_OP_COL_SET, pin: CS_OP_PIN_SET, mk: CS_OP_MK_SET, mkst: CS_OP_MKST_SET };
        if ( oSets.hasOwnProperty( strKind ) )
            return oSets[ strKind ];
        return InventoryAPI.GetTag( oReward.lootlist[ 0 ], 'ItemSet' );
    };

    // The set the shop's rarity-tier row shows: ours when the season sells
    // CS2 Ports rewards, otherwise Riptide's set_train_2021 as before.
    var _GetTierRowSet = function( aRewards )
    {
        var bOurs = false;
        ( aRewards || [] ).forEach( function( oReward )
        {
            if ( _IsCs2PortsReward( oReward ) )
                bOurs = true;
        } );
        return bOurs ? CS_OP_SET : 'set_train_2021';
    };

    // True when the season's shop sells CS2 Ports rewards. Read from the
    // schema alone, so it answers the same before the GC has sent anything.
    var _IsCs2PortsOperation = function( nSeason )
    {
        if ( nSeason === undefined )
            nSeason = m_nSeasonAccess;
        if ( nSeason === null || nSeason === undefined || !( nSeason >= 0 ) )
            return false;
        if ( m_csOpSeasons.hasOwnProperty( nSeason ) )
            return m_csOpSeasons[ nSeason ];

        var bOurs = false;
        var nGoods = 0;
        try
        {
            nGoods = MissionsAPI.GetSeasonalOperationRedeemableGoodsCount( nSeason );
            for ( var i = 0; i < nGoods && !bOurs; i++ )
            {
                var strNames = MissionsAPI.GetSeasonalOperationRedeemableGoodsSchema( nSeason, i, 'item_name' );
                var strName = strNames ? String( strNames ).split( ',' )[ 0 ] : '';
                if ( !strName || strName.indexOf( 'lootlist:' ) === 0 )
                    continue;
                if ( strName.indexOf( CS_OP_TIER_PREFIX ) === 0 )
                {
                    bOurs = true;
                    break;
                }
                var nDef = InventoryAPI.GetItemDefinitionIndexFromDefinitionName( strName );
                if ( nDef )
                    bOurs = _GetCs2PortsKindOfItem( InventoryAPI.GetFauxItemIDFromDefAndPaintIndex( nDef, 0 ) ) !== '';
            }
        }
        catch ( e )
        {
            bOurs = false;
        }
        if ( nGoods > 0 )
            m_csOpSeasons[ nSeason ] = bOurs;
        return bOurs;
    };
'''


def patch_util_js(js):
    js = sub(js, '    var m_passStoreId = 4758;\n', UTIL_HELPERS, 'operation_util.js (helpers)')

    js = sub(js, '''    var _GetContainerTypeForReward = function( oRewardData )
    {
        var rewardId = oRewardData.itempremium.ids[ 0 ];
''', '''    var _GetContainerTypeForReward = function( oRewardData )
    {
        // CS:GO Project (cs_operation): every CS2 Ports skin reward, the
        // gloves tier too, is a weapon loot list. Gloves are not craft_class
        // weapon, so the gloves tier would read as a sticker list and draw as
        // one. A pin capsule or a music kit is drawn as a sticker list (round 30:
        // the page's tray of items; the shop draws their tiles itself).
        var strCsKind = _GetCs2PortsKind( oRewardData );
        if ( strCsKind === 'pin' || strCsKind === 'mk' || strCsKind === 'mkst' || strCsKind === 'claim' )
        {
            return 'isStickerLootlist';
        }
        if ( strCsKind )
        {
            return 'isWeaponLootlist';
        }

        var rewardId = oRewardData.itempremium.ids[ 0 ];
''', 'operation_util.js (container type)')

    js = sub(js, '''    var _GetContainerTypeForReward = function( oRewardData )
    {
''', '''    // CS:GO Project (cs_operation, 4 Nov 2026): the gold tier rolls every
    // knife x Doppler (CS2) finish. Shown one by one that is 148 tiles, so the
    // knives become one group per knife (the popup's own loot-list groups: a
    // stacked tile that opens on click), three gems on top; anything else (the
    // gloves) stays first, one per group, in its own order. Only the display
    // changes: the roll is the loot list's, as before.
    var _CsGroupKnives = function( oRewardData )
    {
        var list = oRewardData.lootlist;
        var others = [];
        var byDef = {};
        var defOrder = [];
        for ( var i = 0; i < list.length; ++i )
        {
            var id = list[ i ];
            if ( InventoryAPI.GetSlot( id ) === 'melee' )
            {
                var def = InventoryAPI.GetItemDefinitionName( id );
                if ( !byDef[ def ] )
                {
                    byDef[ def ] = [];
                    defOrder.push( def );
                }
                byDef[ def ].push( id );
            }
            else
            {
                others.push( id );
            }
        }
        if ( defOrder.length === 0 )
            return;

        var out = [];
        var groups = [];
        others.forEach( function( id )
        {
            groups.push( { idxBegin: out.length, idxEnd: out.length + 1 } );
            out.push( id );
        } );
        // The top of each stack is three different gems (Ruby, Sapphire, Emerald,
        // Black Pearl), the order turned one step per knife so the stacks differ.
        var gems = [ '_ruby_', '_sapphire_', '_emerald_', '_blackpearl_' ];
        defOrder.forEach( function( def, defIndex )
        {
            var ids = byDef[ def ];
            var face = [];
            for ( var g = 0; g < gems.length && face.length < 3; ++g )
            {
                var gem = gems[ ( g + defIndex ) % gems.length ];
                for ( var k = 0; k < ids.length; ++k )
                {
                    var img = InventoryAPI.GetItemInventoryImage( ids[ k ] ) || '';
                    if ( img.indexOf( gem ) >= 0 && face.indexOf( ids[ k ] ) < 0 )
                    {
                        face.push( ids[ k ] );
                        break;
                    }
                }
            }
            ids = face.concat( ids.filter( function( id ) { return face.indexOf( id ) < 0; } ) );
            var begin = out.length;
            ids.forEach( function( id ) { out.push( id ); } );
            groups.push( { idxBegin: begin, idxEnd: out.length } );
        } );
        oRewardData.lootlist = out;
        oRewardData.lootlistGroups = groups;
    };

    var _GetContainerTypeForReward = function( oRewardData )
    {
''', 'operation_util.js (knife groups helper)')

    js = sub(js, '''            else
            {
                _rewardData.lootlist = _GetLootListForReward( _rewardData.itempremium.ids[ 0 ] );
            }
            _rewardData.containerType = _GetContainerTypeForReward( _rewardData );
''', '''            else
            {
                _rewardData.lootlist = _GetLootListForReward( _rewardData.itempremium.ids[ 0 ] );
                // CS:GO Project (cs_operation): one stack per knife
                if ( _IsCs2PortsReward( _rewardData ) )
                    _CsGroupKnives( _rewardData );
            }
            _rewardData.containerType = _GetContainerTypeForReward( _rewardData );
''', 'operation_util.js (knife groups)')

    js = sub(js, '''    function _OpenPopupCustomLayoutOperationHub ( rewardIdxToSetWhenOpen )
    {
        var nActiveSeason = GameTypesAPI.GetActiveSeasionIndexValue();
        if ( nActiveSeason < 0 )
            return;
''', '''    function _OpenPopupCustomLayoutOperationHub ( rewardIdxToSetWhenOpen )
    {
        var nActiveSeason = GameTypesAPI.GetActiveSeasionIndexValue();
        if ( nActiveSeason < 0 )
            return;

        // CS:GO Project (cs_operation): the CS2 Ports operation is a shop
        // with no reward track, so its hub is the shop.
        if ( _IsCs2PortsOperation( nActiveSeason ) )
        {
            _OpenPopupCustomLayoutOperationStore();
            return;
        }
''', 'operation_util.js (hub)')

    js = sub(js, '''        var nActiveSeason = GameTypesAPI.GetActiveSeasionIndexValue();
        if ( nActiveSeason < 0 )
        {
            _IfOperationEndedGetExtendedSeasonWithRedeemableBalance( true );
            return;
        }
''', '''        var nActiveSeason = GameTypesAPI.GetActiveSeasionIndexValue();
        if ( nActiveSeason < 0 )
        {
            _IfOperationEndedGetExtendedSeasonWithRedeemableBalance( true );
            return;
        }

        // CS:GO Project (cs_operation): there is no pass and no Stars to buy
        // in the CS2 Ports operation (Stars come from the launcher's missions),
        // so no store purchase of Valve's pass or star items.
        if ( _IsCs2PortsOperation( nActiveSeason ) )
        {
            UiToolkitAPI.ShowGenericPopup( '#op_cs2ports_stars_title', '#op_cs2ports_stars_desc', '' );
            return;
        }
''', 'operation_util.js (upsell)')

    js = sub(js, '''        GetMissionCardEarnedPoints: _GetMissionCardEarnedPoints,
    };
''', '''        GetMissionCardEarnedPoints: _GetMissionCardEarnedPoints,
        IsCs2PortsOperation: _IsCs2PortsOperation,
        IsCs2PortsReward: _IsCs2PortsReward,
        GetCs2PortsKind: _GetCs2PortsKind,
        GetRewardItemSet: _GetRewardItemSet,
        GetTierRowSet: _GetTierRowSet,
        GetCs2PortsSetName: function() { return CS_OP_SET; },
        GetCs2PortsCollectionsSetName: function() { return CS_OP_COL_SET; },
        GetCs2PortsPinsSetName: function() { return CS_OP_PIN_SET; },
        GetCs2PortsMusicKitsSetName: function() { return CS_OP_MK_SET; },
    };
''', 'operation_util.js (exports)')
    return js
