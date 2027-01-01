#!/usr/bin/env python3
"""
Patches csgo/panorama/code.pbin so the game's operation shop page (Operation
Riptide's, season 10) is the CS2 Ports operation shop, the Armory: players
spend Stars on a rarity tier or a collection and get one random skin from it
(3 Nov 2026; round 2 with the Armory button and the collections row, 4 Nov).

    python3 pbin_operation.py <path/to/code.pbin> [--out <file>] [--check] [--no-icon] [--items <items_game_cs2.txt>]
    python3 pbin_operation.py <path/to/code.pbin> --remove
    python3 pbin_operation.py --tokens
    python3 pbin_operation.py --write-icon <file>

NOTHING CHANGES WITHOUT THE OPERATION. Every change waits for
GameTypesAPI.GetActiveSeasionIndexValue() >= 0, which this client never
returns on its own (client.dll hard-codes -1). While the operation is on,
csgo_gc makes it 10 and sends the SeasonalOperations cache object
(redeemable_balance = Stars to spend, tier_unlocked = Stars earned,
season_pass_time > 0 = premium), and items_game_cs2.txt replaces Riptide's
season 10 shop with:
  - the five CS2 Ports tiers (defs 9901-9905,
    selfopeningitem_cs2ports_<tier>_standalone, ItemSet tag set_cs2ports),
    each one random CS2-ported skin of one rarity;
  - the collections (defs 9910 up, selfopeningitem_cs2ports_col_<set>,
    ItemSet tag set_cs2ports_collections), each one random skin of a stock
    collection that came in no case (Rising Sun, Norse, ...), mixed rarities.
With the season at -1 the menus are exactly as before.

HOW THE PAGE KNOWS IT IS OURS. OperationUtil.IsCs2PortsOperation(season) is
true when the season's shop sells one of those items (by the ItemSet tag or
the selfopeningitem_cs2ports_ name). The Riptide parts are replaced only
then, so a stock season 10 would still look like Riptide.

WHAT CHANGES (all inside the archive, plus one picture)
  scripts/mainmenu.js        an Armory button in the main menu's left bar,
                             after Inventory, that opens the shop, and under it
                             a Battle Pass button that opens the reward track
                             (round 14; only when the season has one). They
                             are added only while the season is >= 0 and ours.
                             The stock operation panel (Riptide's logo) stays
                             off.
  scripts/operation/operation_util.js
                             the helpers above. Every CS2 Ports item counts as
                             a weapon loot list (gloves are not craft_class
                             weapon, so the gloves tier read as a sticker list).
                             The pass and Stars upsell shows a short note
                             instead of Valve's store. The hub opens the shop.
  layout/operation/operation_store.xml, scripts/operation/operation_store.js,
  styles/operation/operation_store.css
                             the shop. The rarity-tier row was hard-coded to
                             the item set set_train_2021, read from each
                             reward's FIRST LOOT LIST SKIN; the ported skins
                             are in no set, so rows now go by the reward
                             item's own ItemSet tag. Row 1: the tiers,
                             cheapest first. Row 2: the collections in schema
                             order, wrapping onto as many lines as needed,
                             each tile the collection's icon over one of its
                             skins with a neutral colour bar; the rows scroll.
                             Empty rows are skipped (the stock code threw on
                             an empty titled row). Riptide's background movie,
                             logo, coin bar, pass upsell and mission-star count
                             are gone; Get More Stars is the Battle Pass button
                             (operation_tiers, below).
  scripts/operation/operation_store_inspect.js, styles/operation/operation_store_inspect.css
                             the reward popup: no Riptide background movie, no
                             Get The Pass / Get More Stars button, and a list of
                             more than 16 skins on smaller tiles. Each skin
                             keeps its own rarity colour (stock behaviour).
                             Gloves get their own icons: the client's loot-list
                             gloves carry no finish, so ItemImage drew the bare
                             hands model (a white figure). The icons come from
                             items_game_cs2.txt (--items), in loot list order.
                             Knives (the gold tier's Doppler (CS2) finishes) show
                             as one stack per knife, three different gems on top;
                             a click on the stack opens every finish that knife
                             can roll, wrapped onto rows so none is cut off. Tiles
                             sit on dark cards over a light blue background; a
                             closed stack shows only its top card's skin. A
                             collection also offers Buy 5 and Buy 10 beside the
                             stock button (Buy 1): one redeem each, a quarter
                             second apart, then the rarest skin is shown. Cards
                             are skin sized (never Valve's single-line layout),
                             in even rows centred in the tray, with no card or
                             glow behind them (Valve's rarity dot under each).
                             Buying keeps the page up (no spinner; rounds
                             15-27): a dark veil falls over the skins and one
                             light per skin bought (1, 5 or 10) pops from skin
                             to skin at random (at most about one skin in five
                             glowing at once): the skin lights up above the
                             veil inside a layered glow of its rarity colour
                             (halo, glow, white-hot core) that flashes and
                             fades. They land one by one on the skins
                             received (a bar grows under the skin, sparks and
                             rings burst, then a slow breathing glow, the skin
                             staying lit); then the stock reveal shows the
                             rarest.
  layout/mainmenu_store.xml, scripts/mainmenu_store.js
                             NOT patched any more (6 Nov 2026, merged into the
                             GitHub GC): pbin_menu.py (2 Nov 2026) puts
                             the CS:GO Project card where the store box was,
                             so there is no Store tab or operation banner left
                             to change. A code.pbin an earlier version of this
                             tool patched gets the two stock files back
                             (put_back_retired), so pbin_menu.py can run after
                             it. The Armory opens from the main menu's button.
  layout/operation/operation_tiers.xml, scripts/operation/operation_tiers.js,
  styles/operation/operation_tiers.css
                             the Battle Pass (round 11): Valve's reward track
                             page (Shattered Web's, which no layout of this
                             client opens) made a popup of its own, opened by
                             the shop's Battle Pass button beside the Stars
                             balance (only when the season has a track). Its
                             header shows the tier, the Stars earned this
                             season (tier_unlocked; spending never lowers it),
                             a bar of one segment per tier and the Stars to the
                             next drop. Under it Valve's track: one row per
                             Star from the season's quest_reward rows, a drop on
                             every 5th (a case, +Stars or a random collection
                             drop; milestones in gold) and the inspect side
                             (cases show their model and contents, the Stars
                             and collection drops their picture and words). The
                             free column, the landmark nav and the pass lock
                             are gone, and it opens on the next drop. The drops
                             are given by csgo_gc / the host when a tier
                             unlocks; the page only shows them. The stylesheet
                             named sizes and colours no stylesheet defines any
                             more; they are defined at its top.
                             Round 33, the pass link (6 Nov 2026,
                             PASS_LINK_SPEC.md section 6): when csgo_gc marks
                             season_pass_time 0x40000000 | (lap + 1) (the
                             launcher's Season Pass, linked), the host gives
                             the drops: unlocked, unclaimed tiers show Claim
                             (the tier's hidden 0-point redeemable
                             cs2ports_pass_claim_<t>), claimed ones the tick,
                             the header shows the lap, the case stacks the
                             lap's own cases (mission_id / missions_completed,
                             10 bits each from 4000), and what a claim brings
                             is shown as the Armory's reveal. Without the mark
                             the page is as before.
  csgo/panorama/images/cs_armory.svg, csgo/panorama/images/cs_pass.svg
                             (loose files, written beside code.pbin when
                             patching in place; --no-icon skips them,
                             --write-icon writes the Armory one anywhere) the
                             Armory and Battle Pass buttons' pictures, read as
                             file://{resources}/images/<name>, the same place
                             the kill feed icon and the stats logo use.
  csgo/panorama/images/cs_roll_glow.png, cs_roll_core.png, cs_roll_ring.png,
  cs_roll_streak.png, cs_roll_spark.png (cs_roll_brackets.png from round 25 is
                             no longer used)
                             (loose files, NOT written by this tool: made by
                             opglove/glow and copied by hand) the roll's glow
                             pictures; without them the roll still darkens and
                             lights the skins, with no glow.
Redeeming is MissionsAPI.ActionRedeemOperationGoods(season, reward), as
stock. Round 35 (10 Nov 2026): the reveal no longer gives up after a fixed 4
seconds (5 for a music kit, 6 in the roll) and shows the game's "Item Not
Given" while csgo_gc's answer is still on its way; it waits for the items
themselves, up to 25 seconds after the click and after each item that came
(csgo_gc's own mint_timeout_ms is 20 s), saying "Getting your item..." once a
wait runs long. Only when nothing came does it close, with plain words that
match what csgo_gc tells the player in the chat. The pass page's claim waits
25 seconds the same way (it was 15).

NEW WORDS. Every new or changed label uses an #op_cs2ports_* token for
csgo_english.txt; --tokens prints them with suggested English.

LIVING WITH THE OTHER code.pbin TOOLS (pbin_item_floats.py,
pbin_sticker_ui.py, pbin_stats.py, pbin_killfeed.py, pbin_watermark.py and
the launcher's own watermark step, game_watermark.cpp, which rebuilds
mainmenu.xml and hud.xml from its kept originals before every game start).
They can run in any order, before or after this one, and as often as wanted:
  - The files above other than mainmenu.js are touched by no other tool.
    Their originals are kept INSIDE the archive under
    panorama\\_cs_operation_orig\\ and every run patches afresh from those
    (as pbin_stats.py and pbin_killfeed.py do), so a re-run gives the same
    bytes and an archive that has the patch but not the originals is
    refused. Files an earlier version patched and this one does not (the
    round 1 main-menu panel, operation_mainmenu.xml/.js) are put back from
    their kept originals.
  - scripts/mainmenu.js is also patched by pbin_stats.py, which rebuilds it
    from the original IT keeps (panorama\\_cs_stats_orig\\...). So this
    tool's one change there is a marked block (`// >>> cs_operation` ...
    `// <<< cs_operation`) written into EVERY copy of mainmenu.js in the
    archive: the live one and any other tool's kept original. Whichever
    order the two run in, both changes stay. A re-run takes the old block
    out first. The Armory button is made by that block at run time, so
    mainmenu.xml (which the launcher rebuilds) is not touched.
--remove puts the originals back and takes the block out of mainmenu.js
(it leaves the picture, which nothing then uses).

THE ENVELOPE. code.pbin is `PAN\\x02` + a 512-byte signature + a zip + one
trailer byte, read and written with pbin_item_floats.py's read_entries and
write_zip (stored entries, CRCs written for every entry, the archive comment
and entry order kept). The result is read back and every CRC checked before
anything is written. Without --out the original is kept as
code.pbin.bak_pre_operation_<stamp> in <game>\\.dev\\backups when that folder
exists, otherwise beside code.pbin.
"""

import argparse
import datetime
import io
import os
import sys
import zipfile
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pbin_item_floats import ENVELOPE_HEAD, read_entries, write_zip  # noqa: E402
from pbin_operation_battle_pass import patch_tiers_css, patch_tiers_js, patch_tiers_xml  # noqa: E402
from pbin_operation_edit import sub  # noqa: E402
from pbin_operation_inspect import GLOVE_ICONS, patch_inspect_css, patch_inspect_js, read_glove_icons  # noqa: E402
from pbin_operation_menu_buttons import (  # noqa: E402
    ICON_NAME, ICON_SVG, PASS_ICON_NAME, PASS_ICON_SVG, add_menu_block, strip_menu_block)
from pbin_operation_shared_js import patch_util_js  # noqa: E402
from pbin_operation_store import patch_store_css, patch_store_js, patch_store_xml  # noqa: E402

BACKUP_PREFIX = b'panorama\\_cs_operation_orig\\'
MARKER = 'cs_operation'
SHARED_MENU_JS = b'panorama\\scripts\\mainmenu.js'

# The words, for csgo_english.txt ("lang" / "Tokens"). Suggested English; the
# operation's name is a placeholder until the owner picks one.
TOKENS = [
    ('op_cs2ports_nav', 'Armory'),
    ('op_cs2ports_shop_title', 'CS2 Skins Operation Shop'),
    ('op_cs2ports_shop_desc', 'Spend your Stars on a rarity tier, a collection, a pin capsule or a music kit.'),
    ('op_cs2ports_row_title', 'CS2 Skins'),
    ('op_cs2ports_row_desc', 'Pick a rarity tier. You get one random CS2 skin of that rarity.'),
    ('op_cs2ports_collections_title', 'Collections'),
    ('op_cs2ports_collections_desc', 'Pick a collection. You get one random skin from it, of any rarity in the collection.'),
    ('op_cs2ports_stars_title', 'Operation Stars'),
    ('op_cs2ports_stars_desc', 'Stars cannot be bought. Earn them by completing missions in the CS:GO Project launcher.'),
    ('op_cs2ports_store_tab', 'CS2 Skins Operation'),
    ('op_cs2ports_store_banner_title', 'CS2 Skins Operation Shop'),
    ('op_cs2ports_store_banner_desc', 'Spend your Stars on CS2 skins, classic collections, pins and music kits.'),
    ('op_cs2ports_buy_many', 'Buy {d:buy_count} for {d:buy_cost}'),
    # round 30: the Pins and Music Kits rows, and a kit's StatTrak button
    ('op_cs2ports_pins_title', 'Pins'),
    ('op_cs2ports_pins_desc', 'Pick a capsule. You get one random collectible pin from it; the rarer the pin, the less often.'),
    ('op_cs2ports_musickits_title', 'Music Kits'),
    ('op_cs2ports_musickits_desc', 'Pick a music kit. Every kit also comes in StatTrak™, which counts your MVPs.'),
    ('op_cs2ports_buy_stattrak', 'StatTrak™ for {d:buy_cost}'),
    # the Battle Pass, named the Season Pass (round 11; the name 5 Nov); the drops' own names and descriptions come
    # with their item definitions (make_operation.py)
    ('op_cs2ports_pass_open', 'Season Pass'),
    ('op_cs2ports_pass_title', 'Season Pass'),
    ('op_cs2ports_pass_desc', 'Every 5 Stars you earn unlocks the next drop. Spending Stars in the Armory never moves you back.'),
    ('op_cs2ports_pass_rewards', 'Drops'),
    ('op_cs2ports_pass_progress', 'Tier <b>{d:pass_tier}</b> of {d:pass_tiers}  \u00b7  <b>{d:total_stars}</b> Stars earned'),
    ('op_cs2ports_pass_next', '<b>{d:stars_needed}</b> more Stars to the next drop: {s:pass_next_name}'),
    ('op_cs2ports_pass_done', 'Every drop earned. Well played.'),
    # round 33, the pass link (the drops' claim items' words come with them, make_operation.py)
    ('op_cs2ports_pass_claim', 'Claim'),
    ('op_cs2ports_pass_claiming', 'Claiming\u2026'),
    ('op_cs2ports_pass_claimed', 'Claimed'),
    ('op_cs2ports_pass_lap', 'Lap <b>{d:pass_lap}</b>'),
    ('op_cs2ports_pass_desc_host', 'Every 5 Stars you earn unlocks a drop: claim it here or in the launcher. Drops left '
                                   'unclaimed when a lap ends (100 Stars) are given then, and the next lap starts at tier 1 '
                                   'with new cases.'),
    ('op_cs2ports_pass_claim_missing', 'This tier cannot be claimed from the game yet: its game files are older than the '
                                       'launcher\'s. Claim it in the CS:GO Project launcher.'),
    # round 35 (10 Nov 2026): the Armory and the pass wait for csgo_gc's answer instead of a fixed few seconds
    ('op_cs2ports_getting_item', 'Getting your item\u2026 the server is busy, this can take a few more seconds.'),
    ('op_cs2ports_getting_items', 'Getting your items\u2026 the server is busy, this can take a few more seconds.'),
    ('op_cs2ports_item_not_here', 'Your item has not arrived yet. If your Stars were spent, it is on its way and will '
                                  'show in your inventory shortly. If they were not spent, nothing was bought: the '
                                  'message from CS:GO Project in the chat says why.'),
    # round 36 (3 Dec 2026): a refused buy or claim is said at once, with the host's reason after these words
    ('op_cs2ports_refused', 'Nothing was bought and no Stars were spent.'),
    ('op_cs2ports_pass_claim_refused', 'That tier could not be claimed and nothing was given.'),
    ('op_cs2ports_pass_claim_late', 'Your drop has not arrived yet. If the tier now shows as claimed, its items are on '
                                    'their way and will show in your inventory shortly. If not, nothing was given and '
                                    'you can claim it again: the message from CS:GO Project in the chat says why.'),
]
# Round 1 used these for the main-menu panel, which is gone; csgo_english.txt
# can keep or drop them.
RETIRED_TOKENS = ['op_cs2ports_name', 'op_cs2ports_mainmenu_stars', 'op_cs2ports_open_shop']


# Round 32: the inventory tab's "new items" screen waits while an Armory purchase is in flight (the mark the inspect
# popup puts on the top panel, cs_armory_busy = when, in ms; lapses after 40 s). pbin_item_floats.py also edits this
# file (in place, once, by its own marker); its edits are in the original this tool keeps, so both stay.
INVENTORY_ACK = '''    var _OnShowAcknowledgePanel = function()
    {
'''
INVENTORY_ACK_NEW = '''    // CS:GO Project (cs_operation, pbin_operation.py round 32): true while an Armory purchase is in flight
    var _CsArmoryBusy = function()
    {
        try
        {
            var p = $.GetContextPanel();
            while ( p.GetParent() )
                p = p.GetParent();
            var t = Number( p.GetAttributeString( 'cs_armory_busy', '' ) );
            return t > 0 && Date.now() - t < 40000;
        }
        catch ( e )
        {
            return false;
        }
    };

    var _OnShowAcknowledgePanel = function()
    {
        // CS:GO Project (cs_operation, round 32): not over the Armory's roll; its reveal shows the item
        if ( _CsArmoryBusy() )
            return;

'''


def patch_inventory_js(js):
    return sub(js, INVENTORY_ACK.replace('    ', '\t'), INVENTORY_ACK_NEW.replace('    ', '\t'), 'mainmenu_inventory.js (no new items over the Armory)')


# Files no other tool touches: originals kept under BACKUP_PREFIX.
PATCHES = [
    (b'panorama\\scripts\\operation\\operation_util.js', patch_util_js),
    (b'panorama\\scripts\\operation\\operation_store.js', patch_store_js),
    (b'panorama\\layout\\operation\\operation_store.xml', patch_store_xml),
    (b'panorama\\styles\\operation\\operation_store.css', patch_store_css),
    (b'panorama\\scripts\\operation\\operation_store_inspect.js', patch_inspect_js),
    (b'panorama\\styles\\operation\\operation_store_inspect.css', patch_inspect_css),
    # mainmenu_store.xml / mainmenu_store.js are pbin_menu.py's now (its
    # CS:GO Project card replaces the store box): retired 6 Nov 2026, see
    # the header. patch_store_tab_xml / _js are kept for a stock store box.
    (b'panorama\\layout\\operation\\operation_tiers.xml', patch_tiers_xml),
    (b'panorama\\scripts\\operation\\operation_tiers.js', patch_tiers_js),
    (b'panorama\\styles\\operation\\operation_tiers.css', patch_tiers_css),
    (b'panorama\\scripts\\mainmenu_inventory.js', patch_inventory_js),
]


# ---------------------------------------------------------------------------
# the archive
# ---------------------------------------------------------------------------

def edit_text(data, fn):
    """Runs fn on the text with LF line ends and gives back the file's own
    line ends (the scripts in this archive are CRLF)."""
    text = data.decode('utf-8')
    crlf = '\r\n' in text
    work = text.replace('\r\n', '\n') if crlf else text
    work = fn(work)
    if crlf:
        work = work.replace('\n', '\r\n')
    return work.encode('utf-8')


def menu_copies(entries):
    """Indexes of mainmenu.js and of every other tool's kept original of it."""
    return [i for i, e in enumerate(entries)
            if (e[0] == SHARED_MENU_JS or e[0].endswith(b'\\' + SHARED_MENU_JS))
            and not e[0].startswith(BACKUP_PREFIX)]


def put_back_retired(entries):
    """Files an earlier version of this tool patched and this one does not
    (round 1's main-menu panel): their kept originals go back in place and the
    kept copies are dropped."""
    targets = set(t for t, _fn in PATCHES)
    backups = {e[0][len(BACKUP_PREFIX):]: e[1] for e in entries if e[0].startswith(BACKUP_PREFIX)}
    retired = [name for name in backups if name not in targets]
    if not retired:
        return
    kept = []
    for e in entries:
        if e[0].startswith(BACKUP_PREFIX) and e[0][len(BACKUP_PREFIX):] in retired:
            continue
        if e[0] in retired:
            e = (e[0], backups[e[0]], e[2], e[3], e[4])
            print('put back %s (an earlier version of this tool patched it)' % e[0].decode())
        kept.append(e)
    entries[:] = kept


# Puts the season pass page in the menu.
def patch_entries(entries):
    put_back_retired(entries)
    index = {e[0]: i for i, e in enumerate(entries)}
    for target, fn in PATCHES:
        if target not in index:
            raise SystemExit('%s is not in the archive' % target.decode())
        backup = BACKUP_PREFIX + target
        if backup in index:
            # Patched before: start again from the original kept in the archive.
            original = entries[index[backup]][1]
        else:
            original = entries[index[target]][1]
            if MARKER.encode() in original:
                raise SystemExit('%s is already patched but its original is not in the archive; '
                                 'run this on a code.pbin from a backup' % target.decode())
            e = entries[index[target]]
            entries.append((backup, original, e[2], e[3], e[4]))
            index[backup] = len(entries) - 1
        e = entries[index[target]]
        entries[index[target]] = (target, edit_text(original, fn), e[2], e[3], e[4])
        print('patched %s (%d -> %d bytes)' % (target.decode(), len(original), len(entries[index[target]][1])))

    copies = menu_copies(entries)
    if not any(entries[i][0] == SHARED_MENU_JS for i in copies):
        raise SystemExit('%s is not in the archive' % SHARED_MENU_JS.decode())
    for i in copies:
        e = entries[i]
        where = e[0].decode()
        new = edit_text(e[1], lambda t: add_menu_block(strip_menu_block(t, where), where))
        entries[i] = (e[0], new, e[2], e[3], e[4])
        print('patched %s (%d -> %d bytes)' % (where, len(e[1]), len(new)))


# Puts the game's own files back.
def remove_entries(entries):
    backups = {e[0][len(BACKUP_PREFIX):]: e[1] for e in entries if e[0].startswith(BACKUP_PREFIX)}
    kept = []
    for e in entries:
        if e[0].startswith(BACKUP_PREFIX):
            continue
        if e[0] in backups:
            e = (e[0], backups[e[0]], e[2], e[3], e[4])
            print('restored %s' % e[0].decode())
        kept.append(e)
    entries[:] = kept
    for target, _fn in PATCHES:
        for e in entries:
            if e[0] == target and MARKER.encode() in e[1]:
                raise SystemExit('%s carries the patch but its original is not in the archive' % target.decode())
    for i in menu_copies(entries):
        e = entries[i]
        new = edit_text(e[1], lambda t: strip_menu_block(t, e[0].decode()))
        if new != e[1]:
            print('took the block out of %s' % e[0].decode())
        entries[i] = (e[0], new, e[2], e[3], e[4])


def verify(blob, expect_names):
    """Reads the written archive back: same names in the same order, every
    entry stored, every CRC right."""
    if blob[:4] != b'PAN\x02':
        raise SystemExit('internal error: the result does not start with PAN\\x02')
    zb = blob[ENVELOPE_HEAD:-1]
    entries, _comment = read_entries(zb)
    names = [e[0] for e in entries]
    if names != expect_names:
        raise SystemExit('internal error: the written archive lists different files')
    if len(set(names)) != len(names):
        raise SystemExit('internal error: a file is in the archive twice')
    with zipfile.ZipFile(io.BytesIO(zb)) as z:
        infos = z.infolist()
        if len(infos) != len(entries):
            raise SystemExit('internal error: zipfile sees %d entries, not %d' % (len(infos), len(entries)))
        for info, (name, data, *_r) in zip(infos, entries):
            if info.compress_type != zipfile.ZIP_STORED or info.CRC != (zlib.crc32(data) & 0xFFFFFFFF):
                raise SystemExit('internal error: %s is not stored with a correct CRC' % name.decode())
        bad = z.testzip()
        if bad:
            raise SystemExit('internal error: %s fails its CRC' % bad)
    return len(entries)


def write_icon(path, svg=None):
    """Writes the Armory button's picture (or `svg`); leaves an identical file alone."""
    data = (svg or ICON_SVG).encode('utf-8')
    if os.path.isfile(path) and open(path, 'rb').read() == data:
        return False
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    open(path, 'wb').write(data)
    return True


# Reads code.pbin, changes it and writes the new one, and copies the pictures
# next to it.
def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('pbin', nargs='?', help='path to csgo/panorama/code.pbin')
    parser.add_argument('--out', help='write the patched archive here instead of in place')
    parser.add_argument('--check', action='store_true', help='build and check everything but write nothing')
    parser.add_argument('--remove', action='store_true', help='take this patch out again')
    parser.add_argument('--no-icon', action='store_true',
                        help='do not write images/%s and images/%s beside code.pbin' % (ICON_NAME, PASS_ICON_NAME))
    parser.add_argument('--items', metavar='FILE',
                        help='items_game_cs2.txt to read the gloves\' icons from (default: '
                             'scripts/items/items_game_cs2.txt in the csgo folder above code.pbin)')
    parser.add_argument('--tokens', action='store_true', help='print the new csgo_english.txt lines and stop')
    parser.add_argument('--write-icon', metavar='FILE', help='write the Armory button picture to FILE and stop')
    args = parser.parse_args()

    if args.tokens:
        for key, text in TOKENS:
            print('\t\t"%s"\t\t"%s"' % (key, text))
        return 0
    if args.write_icon:
        write_icon(args.write_icon)
        print('wrote %s' % args.write_icon)
        return 0
    if not args.pbin:
        parser.error('the path to code.pbin is needed')

    blob = open(args.pbin, 'rb').read()
    if blob[:4] != b'PAN\x02':
        raise SystemExit('%s does not start with PAN\\x02; not a code.pbin' % args.pbin)
    head = blob[:ENVELOPE_HEAD]
    trailer = blob[-1:]
    entries, comment = read_entries(blob[ENVELOPE_HEAD:-1])

    if args.remove:
        remove_entries(entries)
    else:
        items = args.items or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(args.pbin))),
                                           'scripts', 'items', 'items_game_cs2.txt')
        if os.path.isfile(items):
            GLOVE_ICONS.update(read_glove_icons(items))
            print('glove icons from %s: %s' % (items, ', '.join('%s (%d)' % (k, sum(1 for p in v if p))
                                                                for k, v in sorted(GLOVE_ICONS.items())) or 'none'))
        else:
            print('note: %s not found; gloves in the Armory keep the stock image' % items)
        patch_entries(entries)

    out_blob = head + write_zip(entries, comment) + trailer
    count = verify(out_blob, [e[0] for e in entries])
    print('checked: %d entries, all stored, every CRC right' % count)

    if args.check:
        print('check only, nothing written (%d -> %d bytes%s)'
              % (len(blob), len(out_blob), ', no change' if out_blob == blob else ''))
        return 0
    if args.out:
        open(args.out, 'wb').write(out_blob)
        print('wrote %s (%d bytes)' % (args.out, len(out_blob)))
        return 0

    if not args.remove and not args.no_icon:
        # csgo/panorama/images ({resources}/images), beside code.pbin
        for name, svg in ((ICON_NAME, ICON_SVG), (PASS_ICON_NAME, PASS_ICON_SVG)):
            icon = os.path.join(os.path.dirname(os.path.abspath(args.pbin)), 'images', name)
            print('%s %s' % ('wrote' if write_icon(icon, svg) else 'already up to date:', icon))

    if out_blob == blob:
        print('code.pbin already %s; nothing written' % ('has no operation patch' if args.remove else 'has this patch'))
        return 0

    stamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    # Backups go in the game's .dev\\backups folder when it has one, so they
    # stay out of the list of files that ship to players.
    game = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(args.pbin))))
    dev_backups = os.path.join(game, '.dev', 'backups')
    if os.path.isdir(dev_backups):
        backup = os.path.join(dev_backups, 'code.pbin.bak_pre_operation_' + stamp)
    else:
        backup = args.pbin + '.bak_pre_operation_' + stamp
    open(backup, 'wb').write(blob)
    open(args.pbin, 'wb').write(out_blob)
    print('%s %s in place; original kept as %s' % ('unpatched' if args.remove else 'patched', args.pbin, backup))
    if not args.remove:
        print('the Armory shows only while csgo_gc has an operation on; --tokens lists the new words')
    return 0


if __name__ == '__main__':
    sys.exit(main())
