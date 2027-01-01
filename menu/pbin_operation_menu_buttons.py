"""The Armory and Battle Pass buttons on the main menu, and their pictures.

Part of pbin_operation.py, which is the tool to run. Split out on 19 Dec 2026.
"""
from pbin_operation_edit import tabs


# The Armory button's picture: a weapon crate with a rifle cut out of its
# front, white on transparent, 32x32 like the stock nav icons. Drawn for this
# project. A loose file in csgo/panorama/images ({resources}/images), the one
# place this build reads added pictures from (pbin_stats.py, 4 Oct 2026).
ICON_NAME = 'cs_armory.svg'
ICON_SVG = '''<?xml version="1.0" encoding="utf-8"?>
<!-- CS:GO Project: the Armory button of the CS2 Ports operation (pbin_operation.py). Drawn for this project, 4 Nov 2026. -->
<svg version="1.1" xmlns="http://www.w3.org/2000/svg" x="0px" y="0px" width="32px" height="32px" viewBox="0 0 32 32">
	<rect x="12" y="3.4" fill="#FFFFFF" width="8" height="1.7"/>
	<rect x="12" y="3.4" fill="#FFFFFF" width="1.7" height="3.6"/>
	<rect x="18.3" y="3.4" fill="#FFFFFF" width="1.7" height="3.6"/>
	<path fill="#FFFFFF" d="M3.2,7.4h25.6c0.66,0,1.2,0.54,1.2,1.2v2.7c0,0.66-0.54,1.2-1.2,1.2H3.2c-0.66,0-1.2-0.54-1.2-1.2V8.6C2,7.94,2.54,7.4,3.2,7.4z"/>
	<path fill="#FFFFFF" fill-rule="evenodd" d="M4.2,13.6h23.6c0.66,0,1.2,0.54,1.2,1.2v12.4c0,0.66-0.54,1.2-1.2,1.2H4.2c-0.66,0-1.2-0.54-1.2-1.2V14.8C3,14.14,3.54,13.6,4.2,13.6z
		M5.6,17.2L10.2,18H12V17.2H13.2V18H20V18.6H26.6V20H20V21H17.4L16.2,25H14.2L15,21H13.4L12.8,24H11.2L11.6,21H10.2L5.6,22z"/>
</svg>
'''
ICON_URL = 'file://{resources}/images/' + ICON_NAME

# The Battle Pass button's picture (round 14): a ticket with a star cut out of
# it and a perforation, white on transparent, 32x32. Drawn for this project.
# 14 Nov 2026: the rounded corners and the two notches are drawn with curves
# (C) instead of arcs (A). Panorama cannot draw SVG arcs: each one printed
# "Don't yet support elliptical arc rendering" in the console (six at every
# start) and was drawn as a straight line.
PASS_ICON_NAME = 'cs_pass.svg'
PASS_ICON_SVG = '''<?xml version="1.0" encoding="utf-8"?>
<!-- CS:GO Project: the Battle Pass button of the CS2 Ports operation (pbin_operation.py). Drawn for this project, 5 Nov 2026. -->
<svg version="1.1" xmlns="http://www.w3.org/2000/svg" x="0px" y="0px" width="32px" height="32px" viewBox="0 0 32 32">
	<path fill="#FFFFFF" fill-rule="evenodd" d="M3.5,7.5H28.5C29.328,7.5,30,8.172,30,9V13C28.343,13,27,14.343,27,16C27,17.657,28.343,19,30,19V23C30,23.828,29.328,24.5,28.5,24.5H3.5C2.672,24.5,2,23.828,2,23V19C3.657,19,5,17.657,5,16C5,14.343,3.657,13,2,13V9C2,8.172,2.672,7.5,3.5,7.5z
		M11.50,10.60L12.82,14.18L16.64,14.33L13.64,16.70L14.67,20.37L11.50,18.25L8.33,20.37L9.36,16.70L6.36,14.33L10.18,14.18z
		M20.4,9.6H21.8V12H20.4z M20.4,13.6H21.8V15.2H20.4z M20.4,16.8H21.8V18.4H20.4z M20.4,20H21.8V22.4H20.4z"/>
</svg>
'''
PASS_ICON_URL = 'file://{resources}/images/' + PASS_ICON_NAME


# ---------------------------------------------------------------------------
# scripts/mainmenu.js (shared with pbin_stats.py): a marked block in every copy
# ---------------------------------------------------------------------------

MENU_LINE = '\t\tvar bFeaturedPanelIsActive = false;'
BLOCK_BEGIN = '// >>> cs_operation'
BLOCK_END = '// <<< cs_operation'
MENU_BLOCK = tabs('''        // >>> cs_operation (pbin_operation.py): the CS2 Ports operation's Armory
        // button in the left bar, after Inventory, opening the operation shop,
        // and the Battle Pass button under it (round 14) when the season has a
        // reward track. They are made only while an operation is on (csgo_gc makes the active
        // season >= 0) and that season's shop is the CS2 Ports one, and looked
        // at again whenever the main menu shows or the inventory changes. With
        // the season at -1, as in every client without the operation, the menu
        // is exactly as before. The stock operation panel stays off. Re-runs
        // replace everything up to the end mark.
''').rstrip('\n') + '\n' + MENU_LINE + '\n' + tabs('''        var fnCsArmoryButton = function()
        {
            try
            {
                var nSeason = GameTypesAPI.GetActiveSeasionIndexValue();
                var bShow = nSeason >= 0 && OperationUtil.IsCs2PortsOperation( nSeason );
                var elNavBar = $.FindChildInContext( '#JsMainMenuNavBar' );
                if ( !elNavBar )
                    return;
                var elBtn = elNavBar.FindChildInLayoutFile( 'MainMenuNavBarCsArmory' );
                if ( !elBtn )
                {
                    if ( !bShow )
                        return;
                    elBtn = $.CreatePanel( 'Button', elNavBar, 'MainMenuNavBarCsArmory', {
                        class: 'mainmenu-navbar__btn-small MainMenuModeOnly'
                    } );
                    $.CreatePanel( 'Image', elBtn, 'MainMenuNavBarCsArmoryIcon', {
                        src: '%s',
                        textureheight: '32',
                        texturewidth: '-1'
                    } );
                    elBtn.SetPanelEvent( 'onactivate', function()
                    {
                        UiToolkitAPI.HideTextTooltip();
                        OperationUtil.OpenPopupCustomLayoutOperationStore();
                    } );
                    var elBtnForTooltip = elBtn;
                    elBtn.SetPanelEvent( 'onmouseover', function()
                    {
                        UiToolkitAPI.ShowTextTooltipOnPanel( elBtnForTooltip, $.Localize( '#op_cs2ports_nav' ) );
                    } );
                    elBtn.SetPanelEvent( 'onmouseout', function()
                    {
                        UiToolkitAPI.HideTextTooltip();
                    } );
                    var elInventory = $.FindChildInContext( '#MainMenuNavBarInventory' );
                    if ( elInventory )
                        elNavBar.MoveChildAfter( elBtn, elInventory );
                }
                elBtn.SetHasClass( 'mainmenu-navbar__btn-small--hidden', !bShow );

                // The Battle Pass button, right under the Armory one: the
                // season's reward track (layout/operation/operation_tiers.xml)
                var bPass = bShow && MissionsAPI.GetSeasonalOperationTrackRewardsCount( nSeason ) > 0;
                var elPass = elNavBar.FindChildInLayoutFile( 'MainMenuNavBarCsPass' );
                if ( !elPass )
                {
                    if ( !bPass )
                        return;
                    elPass = $.CreatePanel( 'Button', elNavBar, 'MainMenuNavBarCsPass', {
                        class: 'mainmenu-navbar__btn-small MainMenuModeOnly'
                    } );
                    $.CreatePanel( 'Image', elPass, 'MainMenuNavBarCsPassIcon', {
                        src: '%s',
                        textureheight: '32',
                        texturewidth: '-1'
                    } );
                    elPass.SetPanelEvent( 'onactivate', function()
                    {
                        UiToolkitAPI.HideTextTooltip();
                        $.DispatchEvent( 'ContextMenuEvent', '' );
                        var nPassSeason = GameTypesAPI.GetActiveSeasionIndexValue();
                        if ( nPassSeason < 0 )
                            return;
                        var elPopup = UiToolkitAPI.ShowCustomLayoutPopupParameters( '',
                            'file://{resources}/layout/operation/operation_tiers.xml', 'season_access=' + nPassSeason );
                        if ( elPopup )
                            elPopup.SetAttributeInt( 'season_access', nPassSeason );
                        $.DispatchEvent( 'PlaySoundEffect', 'tab_mainmenu_inventory', 'MOUSE' );
                    } );
                    var elPassForTooltip = elPass;
                    elPass.SetPanelEvent( 'onmouseover', function()
                    {
                        UiToolkitAPI.ShowTextTooltipOnPanel( elPassForTooltip, $.Localize( '#op_cs2ports_pass_open' ) );
                    } );
                    elPass.SetPanelEvent( 'onmouseout', function()
                    {
                        UiToolkitAPI.HideTextTooltip();
                    } );
                    elNavBar.MoveChildAfter( elPass, elBtn );
                }
                elPass.SetHasClass( 'mainmenu-navbar__btn-small--hidden', !bPass );
            }
            catch ( e )
            {
                $.Msg( '[cs_operation] Armory / Battle Pass buttons: ' + e + '\\n' );
            }
        };
        fnCsArmoryButton();
        $.RegisterForUnhandledEvent( 'CSGOShowMainMenu', fnCsArmoryButton );
        $.RegisterForUnhandledEvent( 'PanoramaComponent_MyPersona_InventoryUpdated', fnCsArmoryButton );
        // <<< cs_operation''' % (ICON_URL, PASS_ICON_URL))


def strip_menu_block(text, where):
    """Takes this tool's block out of mainmenu.js (any version of it), leaving
    the original line it kept inside."""
    lines = text.split('\n')
    begins = [i for i, line in enumerate(lines) if line.strip().startswith(BLOCK_BEGIN)]
    if not begins:
        return text
    if len(begins) != 1:
        raise SystemExit('%s: more than one cs_operation block' % where)
    begin = begins[0]
    ends = [i for i in range(begin, len(lines)) if lines[i].strip().startswith(BLOCK_END)]
    if not ends:
        raise SystemExit('%s: the cs_operation block has no end mark; start from an unpatched code.pbin' % where)
    end = ends[0]
    kept = [i for i in range(begin, end) if lines[i].rstrip() == MENU_LINE]
    if len(kept) != 1:
        raise SystemExit('%s: the cs_operation block is damaged; start from an unpatched code.pbin' % where)
    lines[begin:end + 1] = [lines[kept[0]]]
    return '\n'.join(lines)


def add_menu_block(text, where):
    lines = text.split('\n')
    hits = [i for i, line in enumerate(lines) if line.rstrip() == MENU_LINE]
    if len(hits) != 1:
        raise SystemExit('%s: expected exactly one line %r (found %d)' % (where, MENU_LINE.strip(), len(hits)))
    lines[hits[0]:hits[0] + 1] = MENU_BLOCK.split('\n')
    return '\n'.join(lines)
