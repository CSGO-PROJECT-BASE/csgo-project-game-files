# The first step of the refund in the buy menu, for a code.pbin that never had
# it. It adds the small script that reads the setting "cs_refund", which the GC
# fills in with what the player can sell back, and asks again a few times a
# second. pbin_item_floats.py builds the badges and the new buy menu on top of
# it, and calls this by itself, so there is nothing to run here.

BASE_JS = '''var BuyMenuRefund = ( function() {

    var m_last = null;

    var _Poll = function()
    {
        try
        {
            var raw = GameInterfaceAPI.GetSettingString( 'cs_refund' );
            if ( typeof raw !== 'string' )
                raw = '';

            if ( raw !== m_last ) { m_last = raw; _Rebuild( raw ); }
        }
        catch ( e )
        {
            // the cvar does not exist until the server sends it
        }

        $.Schedule( 0.25, _Poll );
    }

    return {Poll:_Poll};
} )();

( function ()
{
    $.RegisterForUnhandledEvent( "BuyMenu_UpdateCharacter", BuyMenu.UpdateCharacter );
    BuyMenuRefund.Poll();
} )();
'''

# What the game's own file ends with: the one line that starts the buy menu.
START = '$.RegisterForUnhandledEvent( "BuyMenu_UpdateCharacter", BuyMenu.UpdateCharacter );'


def add_refund_base(js):
    """The buy menu script with the refund script at its end. A file that has
    it already is given back as it was."""
    if 'BuyMenuRefund' in js:
        return js
    at = js.rfind(START)
    begin = js.rfind('(function ()', 0, at)
    if at < 0 or begin < 0 or js[at + len(START):].strip() != '})();':
        raise SystemExit('buymenu.js does not end the way the game ships it; use a code.pbin that was never changed')
    return js[:begin].rstrip() + '\n\n' + BASE_JS
