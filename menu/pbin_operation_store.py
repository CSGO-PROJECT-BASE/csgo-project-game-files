"""The Armory shop page (operation_store), and the old Store tab banner.

Part of pbin_operation.py, which is the tool to run. Split out on 19 Dec 2026.
"""
from pbin_operation_edit import once, sub, tabs


# ---------------------------------------------------------------------------
# scripts/operation/operation_store.js, its layout and its stylesheet
# ---------------------------------------------------------------------------

STORE_HELPERS = '''    var _m_placeBarSegments = false;

    // --- CS:GO Project: the CS2 Ports operation (cs_operation, pbin_operation.py) ---
    // When the season's shop sells the CS2 Ports rewards (OperationUtil.
    // IsCs2PortsOperation) there is no pass, no Stars to buy, no coin and no
    // mission: those parts and Riptide's art are gone, the title is ours, and
    // the page has its rows: the rarity tiers, the collections, the pins and
    // the music kits (round 30). Any other season looks as it always did.
    var _m_bCsOperation = false;

    // The tier row's picture and set icon. There is no
    // images/operations/op11/set_cs2ports_row_bg.png, so an existing picture
    // is used; an empty icon hides the set icon (there is no
    // econ/set_icons/set_cs2ports.png either). The collections row has no
    // picture (the row's own colour), and its tiles a neutral colour bar,
    // since a collection mixes rarities.
    var CS_OP_ROW_BG = 'file://{images}/operations/op11/set_train_2021_row_bg.png';
    var CS_OP_ROW_ICON = '';
    var CS_OP_COL_ROW_BG = '';
    var CS_OP_COL_TILE_COLOUR = '#8d9aa5';

    var _CsHide = function( id )
    {
        var el = _m_cp.FindChildInLayoutFile( id );
        if ( el )
            el.visible = false;
    };

    // Round 11: Valve's Get More Stars button, beside the Stars balance, is the
    // Battle Pass button. It opens the season's reward track
    // (layout/operation/operation_tiers.xml) and shows only when the season
    // has one (quest_reward rows in items_game_cs2.txt).
    var _CsPassButton = function()
    {
        var elBtn = _m_cp.FindChildInLayoutFile( 'id-op-store-get-more-points-btn' );
        if ( !elBtn )
            return;
        var bTrack = MissionsAPI.GetSeasonalOperationTrackRewardsCount( _m_nSeasonAccess ) > 0;
        elBtn.visible = bTrack;
        if ( !bTrack )
            return;
        elBtn.text = $.Localize( '#op_cs2ports_pass_open' );
        elBtn.SetPanelEvent( 'onactivate', function()
        {
            var elPopup = UiToolkitAPI.ShowCustomLayoutPopupParameters( '', 'file://{resources}/layout/operation/operation_tiers.xml',
                'season_access=' + _m_nSeasonAccess );
            // round 14: as an int attribute too, the way Valve's operation popups get it
            if ( elPopup )
                elPopup.SetAttributeInt( 'season_access', _m_nSeasonAccess );
        } );
    };

    var _CsHideUpsells = function()
    {
        _CsHide( 'id-op-store-progress-pass-upsell' );
        _CsHide( 'id-store-pass-upsell-text-btn' );
        _CsHide( 'id-op-store-pass-missions-progress' );
        _CsPassButton();
    };

    var _CsSetUpPage = function()
    {
        // operation_store.css: no Riptide background movie, and the rows scroll
        _m_cp.AddClass( 'cs-op-store' );

        // the Riptide logo, the pass upsell, the mission-star count and the coin bar
        _CsHide( 'id-store-progress' );
        _CsHideUpsells();

        var elTitle = _m_cp.FindChildInLayoutFile( 'id-op-store-shop-title' );
        if ( elTitle )
            elTitle.text = $.Localize( '#op_cs2ports_shop_title' );
        var elSubtitle = _m_cp.FindChildInLayoutFile( 'id-op-store-shop-subtitle' );
        if ( elSubtitle )
            elSubtitle.text = $.Localize( '#op_cs2ports_shop_desc' );
    };

    var _CsSetUpRow = function( elRow, strBg, strIcon, strTitle, strDesc )
    {
        var elIcon = elRow.FindChildInLayoutFile( 'id-op-store-reward-row-bg-icon' );
        if ( strIcon )
            elIcon.SetImage( strIcon );
        else
            elIcon.visible = false;

        if ( strBg )
        {
            var elBg = elRow.FindChildInLayoutFile( 'id-op-store-reward-row-bg' );
            elBg.style.backgroundImage = 'url("' + strBg + '");';
            elBg.style.backgroundPosition = '0% 20%;';
            elBg.style.backgroundSize = 'cover;';
            elBg.style.backgroundImgOpacity = '.6;';
        }

        elRow.SetDialogVariable( 'title', $.Localize( strTitle ) );
        var elDesc = elRow.FindChildInLayoutFile( 'id-op-store-reward-row-desc' );
        if ( elDesc )
            elDesc.text = $.Localize( strDesc );
    };

    var _CsSetUpTierRow = function( elRow )
    {
        _CsSetUpRow( elRow, CS_OP_ROW_BG, CS_OP_ROW_ICON, '#op_cs2ports_row_title', '#op_cs2ports_row_desc' );
    };

    // About 37 collections: the tiles wrap onto as many lines as they need
    // (operation_store.css, cs-op-col-tiles) and the rows scroll. The pins
    // and the music kits (round 30, 4 and 67 tiles) are rows of the same kind.
    var _CsSetUpPlainRow = function( elRow, strTitle, strDesc )
    {
        _CsSetUpRow( elRow, CS_OP_COL_ROW_BG, '', strTitle, strDesc );
        elRow.AddClass( 'cs-op-col-row' );
        elRow.FindChildInLayoutFile( 'id-rewards-container' ).AddClass( 'cs-op-col-tiles' );
    };

    var _CsSetUpCollectionsRow = function( elRow )
    {
        _CsSetUpPlainRow( elRow, '#op_cs2ports_collections_title', '#op_cs2ports_collections_desc' );
    };

    // Round 36 (6 Nov 2026: "the last collection is weirdly pushed off screen if it doesnt fill its own
    // row", then, after round 35's spacers, "still sits off the end"): Panorama's right-wrap squeezed the row's
    // last tile into what was left of the line above (narrow, at the page's edge). The wrapping rows are now laid
    // out by hand, the way an opened knife stack is (_CsLayoutExpanded): as many tiles to a line as fit the row's
    // measured width, each placed by x / y, the row as tall as its lines. The row is hidden until it has been
    // laid out once (no frame of tiles piled at the corner) and laid out again a moment later, once the page has
    // settled, and whenever it is filled again.
    var CS_OP_TILE_W = 184;
    var CS_OP_GAP_X = 6;
    var CS_OP_GAP_Y = 8;
    var _CsLayRow = function( elTiles, nTry )
    {
        if ( !elTiles || !elTiles.IsValid() )
            return;
        var tiles = elTiles.Children();
        var sx = elTiles.actualuiscale_x || 1;
        var sy = elTiles.actualuiscale_y || 1;
        var w = elTiles.actuallayoutwidth / sx;
        if ( !tiles.length || !( w > 0 ) || !( tiles[ 0 ].actuallayoutheight > 0 ) )
        {
            if ( ( nTry || 0 ) < 60 )
                $.Schedule( 0.05, function() { _CsLayRow( elTiles, ( nTry || 0 ) + 1 ); } );
            else
                elTiles.AddClass( 'cs-op-laid' ); // never measured: shown as it is rather than not at all
            return;
        }
        var stepX = CS_OP_TILE_W + CS_OP_GAP_X;
        var stepY = tiles[ 0 ].actuallayoutheight / sy + CS_OP_GAP_Y;
        var perLine = Math.max( 1, Math.floor( ( w + CS_OP_GAP_X ) / stepX ) );
        tiles.forEach( function( tile, index )
        {
            tile.style.x = ( stepX * ( index % perLine ) ) + 'px;';
            tile.style.y = ( stepY * Math.floor( index / perLine ) ) + 'px;';
        } );
        elTiles.style.height = ( stepY * Math.ceil( tiles.length / perLine ) ) + 'px;';
        elTiles.AddClass( 'cs-op-laid' );
    };
    var _CsWrapSpacers = function( elRow )
    {
        var elTiles = elRow.FindChildInLayoutFile( 'id-rewards-container' );
        if ( !elTiles || !elTiles.BHasClass( 'cs-op-col-tiles' ) )
            return;
        // (round 35's spacers, should a row still have them)
        elTiles.Children().forEach( function( el )
        {
            if ( el.BHasClass( 'cs-op-wrap-spacer' ) )
                el.DeleteAsync( 0.0 );
        } );
        $.Schedule( 0.0, function() { _CsLayRow( elTiles, 0 ); } );
        $.Schedule( 0.5, function() { _CsLayRow( elTiles, 60 ); } );
    };

    // the rows with no picture behind them (nothing to blur behind the tiles)
    var _CsIsPlainRow = function( type )
    {
        return type === OperationUtil.GetCs2PortsCollectionsSetName() ||
            type === OperationUtil.GetCs2PortsPinsSetName() ||
            type === OperationUtil.GetCs2PortsMusicKitsSetName();
    };

    // Round 30: a music kit's tile is the kit itself, large, in its rarity's
    // colour (no reward icon over it: that is the same picture); a pin
    // capsule's is five of its pins, as Valve's capsule tiles, in the neutral
    // colour (a capsule mixes rarities). false: not one of those.
    var _CsSpecialTile = function( elReward, elImages, oRewardData )
    {
        if ( !_m_bCsOperation )
            return false;
        var strKind = OperationUtil.GetCs2PortsKind( oRewardData );
        if ( strKind === 'mk' )
        {
            var kitId = oRewardData.lootlist[ 0 ] || oRewardData.itempremium.ids[ 0 ];
            if ( !elImages.FindChildInLayoutFile( 'id-op-shop-tile-item' ) )
                LoadItemImage( elImages, kitId, 'id-op-shop-tile-item', 'op-store-item-tile__image center cs-op-mk-image' );
            _SetRarityColor( elReward, ItemInfo.GetRarityColor( kitId ) );
            return true;
        }
        if ( strKind === 'pin' )
        {
            if ( !elImages.Data().csPins )
            {
                elImages.Data().csPins = true;
                _SetMultiItemImages( elImages, oRewardData );
            }
            _SetRarityColor( elReward, CS_OP_COL_TILE_COLOUR );
            return true;
        }
        return false;
    };

    // Tiers cheapest first; collections, pins and music kits in the schema's
    // order (each row's all cost the same). The stock sort is on ui_order
    // alone, the same for all of them.
    var _CsRewardOrder = function( a, b )
    {
        var strKindA = OperationUtil.GetCs2PortsKind( a );
        if ( !strKindA || strKindA !== OperationUtil.GetCs2PortsKind( b ) )
            return 0;
        if ( strKindA === 'tier' )
            return ( Number( a.points ) - Number( b.points ) ) || ( a.idx - b.idx );
        return a.idx - b.idx;
    };
'''


def patch_store_js(js):
    js = sub(js, '    var _m_placeBarSegments = false;\n', STORE_HELPERS, 'operation_store.js (helpers)')

    js = sub(js, '''        if( !OperationUtil.ValidateCoinAndSeasonIndex( _m_nSeasonAccess, oStatus.nCoinRank ) )
        {
            return;
        }

        _FillOutStoreTiles();
''', '''        if( !OperationUtil.ValidateCoinAndSeasonIndex( _m_nSeasonAccess, oStatus.nCoinRank ) )
        {
            return;
        }

        // CS:GO Project (cs_operation): the CS2 Ports operation's page
        _m_bCsOperation = OperationUtil.IsCs2PortsOperation( _m_nSeasonAccess );
        if ( _m_bCsOperation )
        {
            _CsSetUpPage();
        }

        _FillOutStoreTiles();
''', 'operation_store.js (status)')

    js = sub(js, '''    var _UpdateProgressBar = function ( totalStarsAvailiable )
    {
        var elParent = _m_cp.FindChildInLayoutFile( 'id-op-store-progress-bar' );
''', '''    var _UpdateProgressBar = function ( totalStarsAvailiable )
    {
        if ( _m_bCsOperation )
        {
            return; // CS:GO Project (cs_operation): no coin, so no coin bar
        }

        var elParent = _m_cp.FindChildInLayoutFile( 'id-op-store-progress-bar' );
''', 'operation_store.js (progress bar)')

    js = sub(js, '''    var _FillOutStoreTiles = function ()
    {
        var aRewards = OperationUtil.GetRewardsData();
        var aRowTypes = [ 'isCharacterLootlist', 'set_train_2021', [ 'isWeaponLootlist', 'isWeaponsCase', 'isStickerLootlist', 'isGraffitiBox' ] ];
        var bHasTitle = false;

        aRowTypes.forEach((type, index) => {
            var aRow = [];

            aRewards.forEach( ( reward, index ) =>
            {
                var strSetName = InventoryAPI.GetTag( reward.lootlist[ 0 ], 'ItemSet' );

                if ( strSetName === type )
                {
                    aRow.push( reward );
                    bHasTitle = true;
                }
                else if( strSetName !== 'set_train_2021' && Array.isArray( type ) && type.indexOf( reward.containerType) !== -1  )
                {
                    aRow.push( reward );
                    bHasTitle = false;
                }
                else if( reward.containerType === type )
                {
                    aRow.push( reward );
                    bHasTitle = true;
                }
            });

            var elRow = _AddRewardRow( index, bHasTitle );
            _UpdateRowDescPanel( elRow, aRow,  bHasTitle );
            var aRewardPanels = _AddRewards( elRow, aRow );
            if( bHasTitle )
            {
''', '''    var _FillOutStoreTiles = function ()
    {
        var aRewards = OperationUtil.GetRewardsData();
        // CS:GO Project (cs_operation): the rows matched on an item set are
        // the CS2 Ports tiers and then the CS2 Ports collections when the
        // season sells them (matched on the reward item's own ItemSet tag),
        // otherwise Riptide's set_train_2021 as before. Each row works out its
        // own title, and a row with nothing in it is left out (the stock code
        // threw on an empty titled row).
        var strTierSet = OperationUtil.GetTierRowSet( aRewards );
        var aSetRows = [ strTierSet ];
        if ( _m_bCsOperation )
        {
            // round 30: the pins before the music kits (4 tiles, then 67)
            aSetRows.push( OperationUtil.GetCs2PortsCollectionsSetName() );
            aSetRows.push( OperationUtil.GetCs2PortsPinsSetName() );
            aSetRows.push( OperationUtil.GetCs2PortsMusicKitsSetName() );
        }
        var aRowTypes = [ 'isCharacterLootlist' ].concat( aSetRows, [ [ 'isWeaponLootlist', 'isWeaponsCase', 'isStickerLootlist', 'isGraffitiBox' ] ] );

        aRowTypes.forEach((type, index) => {
            var aRow = [];
            var bHasTitle = false;

            aRewards.forEach( ( reward, index ) =>
            {
                // (a StatTrak music kit has no tile: its kit's page sells it; nor has a pass tier's
                // hidden Claim, round 33)
                var strCsSkip = OperationUtil.GetCs2PortsKind( reward );
                if ( strCsSkip === 'mkst' || strCsSkip === 'claim' )
                {
                    return;
                }
                var strSetName = OperationUtil.GetRewardItemSet( reward );

                if ( strSetName === type )
                {
                    aRow.push( reward );
                    bHasTitle = true;
                }
                else if( aSetRows.indexOf( strSetName ) === -1 && Array.isArray( type ) && type.indexOf( reward.containerType) !== -1  )
                {
                    aRow.push( reward );
                    bHasTitle = false;
                }
                else if( reward.containerType === type )
                {
                    aRow.push( reward );
                    bHasTitle = true;
                }
            });

            if ( aRow.length === 0 )
            {
                return;
            }

            var elRow = _AddRewardRow( index, bHasTitle );
            _UpdateRowDescPanel( elRow, aRow,  bHasTitle );
            var aRewardPanels = _AddRewards( elRow, aRow );
            _CsWrapSpacers( elRow );
            // (the collections, pins and music kits rows have no picture to blur behind their tiles)
            if( bHasTitle && !_CsIsPlainRow( type ) )
            {
''', 'operation_store.js (rows)')

    js = sub(js, '''        var setName =  InventoryAPI.GetTag( aRow[0].lootlist[ 0 ], 'ItemSet' );
        if( setName )
''', '''        var setName = OperationUtil.GetRewardItemSet( aRow[0] );
        // CS:GO Project (cs_operation): our two rows
        if ( setName === OperationUtil.GetCs2PortsSetName() )
        {
            _CsSetUpTierRow( elRow );
            return;
        }
        if ( setName === OperationUtil.GetCs2PortsCollectionsSetName() )
        {
            _CsSetUpCollectionsRow( elRow );
            return;
        }
        if ( setName === OperationUtil.GetCs2PortsPinsSetName() )
        {
            _CsSetUpPlainRow( elRow, '#op_cs2ports_pins_title', '#op_cs2ports_pins_desc' );
            return;
        }
        if ( setName === OperationUtil.GetCs2PortsMusicKitsSetName() )
        {
            _CsSetUpPlainRow( elRow, '#op_cs2ports_musickits_title', '#op_cs2ports_musickits_desc' );
            return;
        }

        if( setName )
''', 'operation_store.js (row title)')

    js = sub(js, '''        aRow = aRow.sort(function(a, b) {
            return a.uiOrder - b.uiOrder;
        } );
''', '''        aRow = aRow.sort(function(a, b) {
            return ( a.uiOrder - b.uiOrder ) || _CsRewardOrder( a, b );
        } );
''', 'operation_store.js (tile order)')

    js = sub(js, '''        var elImagesContainer = elReward.FindChildInLayoutFile( 'id-op-store-item-tile-images');

        if( oRewardData.containerType === 'isCharacterLootlist' )
''', '''        var elImagesContainer = elReward.FindChildInLayoutFile( 'id-op-store-item-tile-images');

        // CS:GO Project (cs_operation): a music kit's or a pin capsule's own tile (round 30)
        if ( _CsSpecialTile( elReward, elImagesContainer, oRewardData ) )
        {
        }
        else if( oRewardData.containerType === 'isCharacterLootlist' )
''', 'operation_store.js (kit and pin tiles)')

    js = sub(js, '''            var strSetName = InventoryAPI.GetTag( oRewardData.lootlist[ 0 ], 'ItemSet' );

            if ( strSetName ==="set_train_2021" )
''', '''            var strSetName = OperationUtil.GetRewardItemSet( oRewardData );

            if ( strSetName === OperationUtil.GetCs2PortsCollectionsSetName() )
            {
                // CS:GO Project (cs_operation): a collection mixes rarities, so
                // its tile gets a neutral colour bar, and the collection's icon
                // shows over one of its skins (operation_store.css)
                _SetRarityColor( elReward, CS_OP_COL_TILE_COLOUR );
            }
            else if ( strSetName ==="set_train_2021" || strSetName === OperationUtil.GetCs2PortsSetName() )
''', 'operation_store.js (tile colour)')

    js = sub(js, '''    var _SetPurchaseBtns = function( totalStarsAvailiable )
    {
        var elUpSell = $.GetContextPanel().FindChildInLayoutFile( 'id-store-pass-upsell-text-btn' );
''', '''    var _SetPurchaseBtns = function( totalStarsAvailiable )
    {
        if ( _m_bCsOperation )
        {
            _CsHideUpsells(); // CS:GO Project (cs_operation): no pass, no Stars to buy (the Battle Pass button instead)
            return;
        }

        var elUpSell = $.GetContextPanel().FindChildInLayoutFile( 'id-store-pass-upsell-text-btn' );
''', 'operation_store.js (upsell buttons)')
    return js


def patch_store_xml(xml):
    xml = once(xml, '<Label class="stratum-font op-store-reward-row__desc" text="#op_store_row_desc"/>',
               '<Label id="id-op-store-reward-row-desc" class="stratum-font op-store-reward-row__desc" text="#op_store_row_desc"/>',
               'operation_store.xml (row description)')
    xml = once(xml, '<Label class="op-store-shop-title stratum-font',
               '<Label id="id-op-store-shop-title" class="op-store-shop-title stratum-font',
               'operation_store.xml (title)')
    xml = once(xml, '<Label class="op-store-shop-subtitle stratum-font',
               '<Label id="id-op-store-shop-subtitle" class="op-store-shop-subtitle stratum-font',
               'operation_store.xml (subtitle)')
    # The marker, so an archive patched without its kept originals is seen.
    return sub(xml, '''    <snippets>
''', '''    <snippets>
        <!-- CS:GO Project: ids for the CS2 Ports operation (cs_operation, pbin_operation.py) -->
''', 'operation_store.xml (marker)')


STORE_CSS_ADD = '''

/* --- CS:GO Project: the CS2 Ports operation (cs_operation, pbin_operation.py)
   Only with the class cs-op-store, which scripts/operation/operation_store.js
   and operation_store_inspect.js set for the CS2 Ports operation. */

/* no Riptide underwater movie behind the shop and its reward popup: a light
   blue (4 Nov 2026: "can the background be a light blue") */
.cs-op-store .op-main-movie
{
    background-image: none;
    background-color: gradient( linear, 0% 0%, 0% 100%, from( #7fb6e0 ), color-stop( 0.55, #4f86b4 ), to( #2b5277 ) );
}

/* the rows scroll inside the page instead of running off it */
.cs-op-store .op-store-reward-rows-container
{
    overflow: squish scroll;
}

/* the collections row: about 37 tiles wrapping onto as many lines as needed */
.cs-op-col-row .op-store-reward-row__title-block
{
    vertical-align: top;
}

/* (fill-parent-flow: the space right of the row title, so the lines are
   inside the row). Round 36: no right-wrap -- the script places the tiles
   (_CsLayRow) and sets the height; hidden until it has */
.op-store-reward-row-elements .cs-op-col-tiles
{
    width: fill-parent-flow( 1.0 );
    flow-children: none;
    opacity: 0;
}

.op-store-reward-row-elements .cs-op-col-tiles.cs-op-laid
{
    opacity: 1;
}

.cs-op-col-tiles .op-store-reward-tile-container
{
    width: 184px;
    margin: 0px;
}

.show-row-title .cs-op-col-tiles .op-store-reward-tile__images-container
{
    height: 124px;
}

/* each tile: the collection's icon over one of its skins (the icon fades on
   hover to show the skin, as on Riptide's collection tiles) */
.show-row-title .cs-op-col-tiles .op-store-item-tile__icon
{
    visibility: visible;
    width: 64%;
    height: 64%;
}

.cs-op-col-tiles .op-store-reward-tile__info-block__name
{
    font-size: 15px;
    height: 38px;
    text-overflow: shrink;
}

/* round 30: a music kit's tile is the kit, a little smaller than the tile,
   growing a touch on hover (the stock centre picture shrank to half, for the
   capsule tiles' pins behind it; a kit has nothing behind it) */
.cs-op-store .op-store-item-tile__image.cs-op-mk-image
{
    transform: scale3d( .82, .82, 1 );
    img-shadow: 0px 6px 14px 2.0 #00000066;
}

.cs-op-store .op-store-reward-tile-container:hover .op-store-item-tile__image.cs-op-mk-image
{
    transform: scale3d( .9, .9, 1 );
}
'''


def patch_store_css(css):
    return css.rstrip('\n') + tabs(STORE_CSS_ADD)


# ---------------------------------------------------------------------------
# the Store tab's operation banner: layout/mainmenu_store.xml + scripts/mainmenu_store.js
# ---------------------------------------------------------------------------

def patch_store_tab_xml(xml):
    xml = once(xml, '<Label class="store-panel__operation-title" html="true"',
               '<Label id="id-store-operation-title" class="store-panel__operation-title" html="true"',
               'mainmenu_store.xml (banner title)')
    xml = once(xml, '<Label class="store-panel__operation-desc" html="true"',
               '<Label id="id-store-operation-desc" class="store-panel__operation-desc" html="true"',
               'mainmenu_store.xml (banner words)')
    return sub(xml, '''        <snippet name="OperationStore">
''', '''        <!-- CS:GO Project: ids for the CS2 Ports operation (cs_operation, pbin_operation.py) -->
        <snippet name="OperationStore">
''', 'mainmenu_store.xml (marker)')


def patch_store_tab_js(js):
    js = sub(js, '''                        if( isPremium )
                        {
                            m_elStore.SetDialogVariableInt( "your_stars", nBalance );
                        }
                    }
''', '''                        if( isPremium )
                        {
                            m_elStore.SetDialogVariableInt( "your_stars", nBalance );
                        }

                        // CS:GO Project (cs_operation): the banner's words for the CS2
                        // Ports operation, and no Riptide underwater movie behind it
                        if ( OperationUtil.IsCs2PortsOperation( nSeasonIndex ) )
                        {
                            var elTitle = elpanel.FindChildInLayoutFile( 'id-store-operation-title' );
                            if ( elTitle )
                                elTitle.text = $.Localize( '#op_cs2ports_store_banner_title' );
                            var elDesc = elpanel.FindChildInLayoutFile( 'id-store-operation-desc' );
                            if ( elDesc )
                                elDesc.text = $.Localize( '#op_cs2ports_store_banner_desc' );
                            var elBanner = elpanel.BHasClass( 'store-panel__operation-banner' ) ? elpanel :
                                elpanel.FindChildrenWithClassTraverse( 'store-panel__operation-banner' )[ 0 ];
                            if ( elBanner )
                            {
                                elBanner.style.backgroundImage = 'none';
                                elBanner.style.backgroundColor = 'gradient( linear, 0% 0%, 0% 100%, from( #2c3742 ), to( #11161b ) )';
                            }
                        }
                    }
''', 'mainmenu_store.js (banner)')

    js = sub(js, '''        elBtn.FindChildInLayoutFile( 'StoreTabLabel' ).SetLocalizationString( '#store_tab_' + type );
''', '''        // CS:GO Project (cs_operation): the CS2 Ports operation's own tab name
        var strTabToken = '#store_tab_' + type;
        if ( type === 'operation' && OperationUtil.IsCs2PortsOperation( GameTypesAPI.GetActiveSeasionIndexValue() ) )
        {
            strTabToken = '#op_cs2ports_store_tab';
        }
        elBtn.FindChildInLayoutFile( 'StoreTabLabel' ).SetLocalizationString( strTabToken );
''', 'mainmenu_store.js (tab name)')
    return js
