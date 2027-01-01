#!/usr/bin/env python3
"""
Changes the game's words for CS:GO Project: Overwatch becomes Case
Watch, the XP lines say what the GC now sends, service medals become Prestige
medals and the old skill group words become rating words.

    python3 lang_case_watch.py <game folder> [--check] [--repair-control-characters]

    <game folder> is the folder that holds csgo, for example "C:\\CSGO Project".
    --check     work everything out and print it, but write nothing
    --repair-control-characters
                also put back the colour codes an earlier edit of
                csgo_english.txt lost (see REPAIR below); off unless asked

WHAT IT CHANGES
  csgo/resource/csgo_<language>.txt (every language, all 30 files)
    - Every player facing "Overwatch" text is now "Case Watch", and the
      help text, the verdict screen and the loading screen are rewritten for
      CS:GO Project in plain English: trusted players review reported
      matches, the reported player is shown as The Suspect and everyone else's
      name is hidden, staff check every verdict before any ban, and each case
      earns XP and a case. Two keys keep the word because they are not about
      the feature: SFUI_Map_overwatch (a map name) and PaintKit_gs_m249_combine
      (a Half-Life joke in a skin description).
    - The XP lines on the end of match screen: 2 "Earned XP (Rounds Won x 30)",
      52 "Earned XP (XP Overload)", 3 "Weekly XP Bonus", 4 "Case Watch
      Reward" (the SFUI_XP_Bonus_RankUp_* and XP_Bonus_RankUp_* strings), plus
      the other XP texts that said Overwatch or "reduced Earned XP".
    - Service medals become Prestige medals: 51 new strings
      CS_Prestige_Medal_<n> and CS_Prestige_Medal_<n>_Desc (one per medal
      level, see the table below), and the texts about getting or upgrading a
      medal now say Prestige and Rank 40 instead of Service Medal and Global
      General.
    - Skill group words (Skill Group hidden, Silver I ... The Global Elite and
      so on) become rating words, so no CS:GO rank name can show up even where
      the game itself still asks for one.
    The new text is English in every language for now (the old translations of
    these keys still said Overwatch, Service Medal or Silver). Keys that a
    language does not have fall back to English in the game, so only the 102
    new Prestige strings are added to every file.

  csgo/scripts/items/items_game.txt
    All levels of one year's medal used ONE name token (for example every 2016
    medal said "#CSGO_Collectible_GlobalGeneral2016"), so the levels cannot get
    different names from the language files alone. The 51 medal items get
    their own tokens instead: only the "item_name" and "item_description"
    values inside those 51 item blocks change, nothing else in the file.

HOW IT KEEPS THE FILES SAFE
  - Each file is read as UTF-16 with its byte order mark (items_game.txt as
    plain bytes). The tool only replaces the text between the quotes of the
    values it means to change, and adds the new Prestige keys just before the
    closing brace of "Tokens". Every other byte stays as it was, including the
    special colour characters (0x01 to 0x10) some strings use. Before writing
    it reads the result back and checks that every other key and value is
    unchanged, and that nothing was lost when turning the text back into bytes.
  - Before a file is changed a copy is written: to <game folder>\\.dev\\backups
    when that folder exists (it never ships to players), otherwise next to the
    file, named <file>.bak_pre_case_watch_<date and time>.
  - Running it again is safe: a file that already has the changes is not
    written again.

REPAIR (only with --repair-control-characters)
  An earlier edit of csgo_english.txt turned the 0x07 colour character into a
  space (77 places, for example the red "WARNING" chat lines) and the 0x0B one
  into a line break. With this option the tool takes those characters back
  from the clean copy in
  .dev\\old files 2026-09-30\\csgo\\resource\\csgo_english.txt.keysbak, but ONLY
  for strings that differ from the clean copy in exactly that way, so wanted
  edits made since then are kept.

THE PRESTIGE ORDER (the host code uses the same order)
  Prestige 1 to 9 are the first level of the 2015 to 2023 medals. After that it
  loops round the medals again and levels them up; a levelled medal is named
  with its medal number followed by how many times it has been levelled (medal
  1 levelled once is Prestige 11, medal 2 levelled twice is Prestige 22). A
  year with no more levels is skipped (2015 has 2 levels, 2016 has 6, 2017 has
  7, 2018 to 2023 have 6). 2017's seventh level is the last.

  Order  Name          Medal year  Level  Def index  items_game.txt name
  -----  ------------  ----------  -----  ---------  --------------------------
      1  Prestige 1          2015      1       1331  prestige coin 2015
      2  Prestige 2          2016      1       1339  prestige coin 2016
      3  Prestige 3          2017      1       1357  prestige coin 2017
      4  Prestige 4          2018      1       1367  prestige coin 2018
      5  Prestige 5          2019      1       1376  prestige coin 2019
      6  Prestige 6          2020      1       4674  prestige coin 2020
      7  Prestige 7          2021      1       4737  prestige coin 2021
      8  Prestige 8          2022      1       4819  prestige coin 2022
      9  Prestige 9          2023      1       4873  prestige coin 2023
     10  Prestige 11         2015      2       1332  prestige coin 2015 level 2
     11  Prestige 21         2016      2       1340  prestige coin 2016 level 2
     12  Prestige 31         2017      2       1358  prestige coin 2017 level 2
     13  Prestige 41         2018      2       1368  prestige coin 2018 level 2
     14  Prestige 51         2019      2       1377  prestige coin 2019 level 2
     15  Prestige 61         2020      2       4675  prestige coin 2020 level 2
     16  Prestige 71         2021      2       4738  prestige coin 2021 level 2
     17  Prestige 81         2022      2       4820  prestige coin 2022 level 2
     18  Prestige 91         2023      2       4874  prestige coin 2023 level 2
     19  Prestige 22         2016      3       1341  prestige coin 2016 level 3
     20  Prestige 32         2017      3       1359  prestige coin 2017 level 3
     21  Prestige 42         2018      3       1369  prestige coin 2018 level 3
     22  Prestige 52         2019      3       1378  prestige coin 2019 level 3
     23  Prestige 62         2020      3       4676  prestige coin 2020 level 3
     24  Prestige 72         2021      3       4739  prestige coin 2021 level 3
     25  Prestige 82         2022      3       4821  prestige coin 2022 level 3
     26  Prestige 92         2023      3       4875  prestige coin 2023 level 3
     27  Prestige 23         2016      4       1342  prestige coin 2016 level 4
     28  Prestige 33         2017      4       1360  prestige coin 2017 level 4
     29  Prestige 43         2018      4       1370  prestige coin 2018 level 4
     30  Prestige 53         2019      4       1379  prestige coin 2019 level 4
     31  Prestige 63         2020      4       4677  prestige coin 2020 level 4
     32  Prestige 73         2021      4       4740  prestige coin 2021 level 4
     33  Prestige 83         2022      4       4822  prestige coin 2022 level 4
     34  Prestige 93         2023      4       4876  prestige coin 2023 level 4
     35  Prestige 24         2016      5       1343  prestige coin 2016 level 5
     36  Prestige 34         2017      5       1361  prestige coin 2017 level 5
     37  Prestige 44         2018      5       1371  prestige coin 2018 level 5
     38  Prestige 54         2019      5       1380  prestige coin 2019 level 5
     39  Prestige 64         2020      5       4678  prestige coin 2020 level 5
     40  Prestige 74         2021      5       4741  prestige coin 2021 level 5
     41  Prestige 84         2022      5       4823  prestige coin 2022 level 5
     42  Prestige 94         2023      5       4877  prestige coin 2023 level 5
     43  Prestige 25         2016      6       1344  prestige coin 2016 level 6
     44  Prestige 35         2017      6       1362  prestige coin 2017 level 6
     45  Prestige 45         2018      6       1372  prestige coin 2018 level 6
     46  Prestige 55         2019      6       1381  prestige coin 2019 level 6
     47  Prestige 65         2020      6       4679  prestige coin 2020 level 6
     48  Prestige 75         2021      6       4742  prestige coin 2021 level 6
     49  Prestige 85         2022      6       4824  prestige coin 2022 level 6
     50  Prestige 95         2023      6       4878  prestige coin 2023 level 6
     51  Prestige 36         2017      7       1363  prestige coin 2017 level 7

  Each medal's name is its Prestige name ("Prestige 11") and its description
  is "Awarded for reaching Prestige 11 in CS:GO Project by earning Rank 40."
  The tool checks this table against the order it works out itself and stops
  if they ever differ.

The Panorama side (badges, the hard-coded words in the menus) is
pbin_ranks_xp.py.
"""

import argparse
import datetime
import os
import re
import shutil
import sys

# ---------------------------------------------------------------------------
# The Prestige medals
# ---------------------------------------------------------------------------
# Medal number, year, def index of each level (level 1 first).
MEDALS = [
    (1, 2015, [1331, 1332]),
    (2, 2016, [1339, 1340, 1341, 1342, 1343, 1344]),
    (3, 2017, [1357, 1358, 1359, 1360, 1361, 1362, 1363]),
    (4, 2018, [1367, 1368, 1369, 1370, 1371, 1372]),
    (5, 2019, [1376, 1377, 1378, 1379, 1380, 1381]),
    (6, 2020, [4674, 4675, 4676, 4677, 4678, 4679]),
    (7, 2021, [4737, 4738, 4739, 4740, 4741, 4742]),
    (8, 2022, [4819, 4820, 4821, 4822, 4823, 4824]),
    (9, 2023, [4873, 4874, 4875, 4876, 4877, 4878]),
]


def prestige_order():
    """[(order, name number as text, year, level, def index), ...] in Prestige order."""
    order = []
    level = 1
    while True:
        added = False
        for medal, year, defs in MEDALS:
            if level <= len(defs):
                number = str(medal) if level == 1 else '%d%d' % (medal, level - 1)
                order.append((len(order) + 1, number, year, level, defs[level - 1]))
                added = True
        if not added:
            return order
        level += 1


def check_table_in_docstring():
    rows = re.findall(r'^\s+(\d+)\s+Prestige (\d+)\s+(\d{4})\s+(\d)\s+(\d+)\s+prestige coin', __doc__, re.M)
    written = [(int(a), b, int(c), int(d), int(e)) for a, b, c, d, e in rows]
    if written != prestige_order():
        raise SystemExit('the Prestige table at the top of this file does not match prestige_order(); fix one of them')


def item_name(year, level):
    return 'prestige coin %d' % year + ('' if level == 1 else ' level %d' % level)


def name_token(number):
    return 'CS_Prestige_Medal_%s' % number


def desc_token(number):
    return 'CS_Prestige_Medal_%s_Desc' % number


def prestige_strings():
    out = {}
    for _order, number, _year, _level, _def in prestige_order():
        out[name_token(number)] = 'Prestige %s' % number
        out[desc_token(number)] = 'Awarded for reaching Prestige %s in CS:GO Project by earning Rank 40.' % number
    return out


# ---------------------------------------------------------------------------
# The new words. Written as they go between the quotes in the file: \\n is a
# new line, <b> is bold. Plain English, short sentences.
# ---------------------------------------------------------------------------
CW = 'Case Watch'

CHANGES = {
    # --- Overwatch becomes Case Watch --------------------------------------
    'SFUI_Overwatch_Title': CW,
    'tooltip_navbar_overwatch': CW,
    'SFUI_Overwatch_Faq_Link': 'Case Watch help',
    'SFUI_Overwatch_Download_Desc': 'You have a case to review.',
    'SFUI_Overwatch_Watch_Desc': 'A case takes about 10 minutes.',
    'SFUI_Overwatch_Tooltip':
        '<b>Welcome to Case Watch.</b>\\n\\n'
        'In Case Watch, trusted players review matches where someone was reported. '
        'You watch a replay of the match. The reported player is shown as The Suspect. '
        'Everyone else\'s name is hidden.\\n\\n'
        'At the end you give your verdict. Staff check every verdict before anyone is banned.\\n\\n'
        ' 1. Click DOWNLOAD EVIDENCE. The replay starts to download.\\n'
        ' 2. Click REVIEW EVIDENCE. Watch the replay.\\n'
        ' 3. At the end, pick your verdict for each part.\\n'
        ' 4. That\'s it!\\n\\n'
        'Every case you finish earns you <b>XP and a case</b>. '
        'Thank you for helping keep CS:GO Project fair.',
    'CSGO_LoadingScreen_Overwatch':
        'Case Watch Case\\n\\n'
        'At the end of the replay you will be\\n'
        'asked if The Suspect cheated or\\n'
        'griefed in any way.\\n\\n'
        'Staff check every verdict\\n'
        'before anyone is banned.\\n\\n'
        'Thank you for helping keep\\n'
        'CS:GO Project fair.',
    'Panorama_Overwatch_Welcome': 'Welcome to Case Watch',
    'Panorama_Overwatch_Review': 'A case takes about 10 minutes to review.',
    'Panorama_Overwatch_Tooltip_p1':
        'In Case Watch, trusted players review matches where someone was reported. '
        'You watch a replay of the match. The reported player is shown as <b>The Suspect</b>. '
        'Everyone else\'s name is hidden.\\n\\n'
        'At the end you give your verdict. Staff check every verdict before anyone is banned.',
    'Panorama_Overwatch_Tooltip_p2': 'Click <b>Download Evidence</b>. The replay starts to download.',
    'Panorama_Overwatch_Tooltip_p3': 'Click <b>Review Evidence</b>. Watch the replay.',
    'Panorama_Overwatch_Tooltip_p4': 'At the end, pick your verdict for each part.',
    'Panorama_Overwatch_Tooltip_p5':
        'That\'s it!\\n\\nEvery case you finish earns you <b>XP and a case</b>. '
        'Thank you for helping keep CS:GO Project fair.',
    'SFUI_Overwatch_Resolution_Title': 'Case Watch Verdict',
    'SFUI_Overwatch_Res_Instructions':
        'You have watched the replay. Now give your verdict for each part below. '
        'Start by thinking <b>The Suspect is innocent</b>. Only pick <b>Guilty</b> if you are sure of what you saw. '
        'If you are not sure, pick <b>Not Guilty</b>.\\n\\n'
        'Staff check every verdict before anyone is banned.\\n\\n'
        'If you could not watch closely, click <b>POSTPONE JUDGEMENT</b>. You can review the case later.',
    'SFUI_Overwatch_Res_Major_Label': 'Guilty',
    'SFUI_Overwatch_Res_NotGuilty_Label': 'Not Guilty',
    'SFUI_Overwatch_Res_Major_Desc':
        'You clearly saw The Suspect cheat, for example with <font color=\'#FFFFFF\'><b>aim cheats, '
        'wall hacks, speed hacks or other cheat programs</b></font>.',
    'SFUI_Overwatch_Res_Minor_Desc':
        'You did not see cheating, but you clearly saw The Suspect ruin the game on purpose, for example by '
        '<font color=\'#FFFFFF\'><b>hurting or blocking teammates</b></font>.',
    'SFUI_Overwatch_Res_NotGuilty_Desc':
        'You did not see anything wrong, or you are <font color=\'#FFFFFF\'><b>not sure</b></font> about what you saw.',
    'SFUI_Overwatch_Res_Griefing_Desc':
        'You clearly saw The Suspect <font color=\'#FFFFFF\'><b>ruin the game on purpose</b></font>. '
        'For example: hurting or blocking teammates, not playing for a long time, or trying to lose the match.',
    'SFUI_Overwatch_Res_AimHacking_Desc':
        'You clearly saw The Suspect <font color=\'#FFFFFF\'><b>use a cheat to help their aim</b></font>. '
        'For example: aim that locks onto players, or no recoil.',
    'SFUI_Overwatch_Res_WallHacking_Desc':
        'You clearly saw The Suspect <font color=\'#FFFFFF\'><b>use a cheat to see where enemies are</b></font>. '
        'For example: seeing through walls or smoke, or not being blinded by flashbangs.',
    'SFUI_Overwatch_Res_SpeedHacking_Desc':
        'You clearly saw The Suspect <font color=\'#FFFFFF\'><b>use some other cheat</b></font>. '
        'For example: speed hacks, jump scripts, or anything else that gives an unfair edge.',
    'SFUI_Overwatch_Submit_Thanks':
        'Your verdict has been sent.\\n\\nStaff check every verdict before anyone is banned. '
        'Thank you for helping with Case Watch.',
    'SFUI_PauseMenu_ExitGameConfirmation_TitleOverwatch': 'STOP CASE WATCH REVIEW?',
    'SFUI_PauseMenu_ExitGameConfirmation_MessageOverwatch':
        'Do you want to stop this Case Watch review and go back to the main menu? '
        'You can review the case later.',
    'SFUIHUD_Spectate_SpecMode_SuspectReview': 'Case Watch Case Review',
    'SFUI_LobbyPrompt_TitleOverwatch': 'Starting Case Watch Case',
    'SFUI_Lobby_StatusOverwatch': 'In Case Watch',
    'SFUI_CooldownExplanationReason_ConvictedForCheating': 'Banned after a Case Watch review - Cheating',
    'SFUI_CooldownExplanationReason_ConvictedForBehavior': 'Banned after a Case Watch review - Griefing',
    'SFUI_PersonaNotification_Title_4': 'Case Watch XP Reward',
    'SFUI_PersonaNotification_Msg_4':
        'Staff checked your Case Watch verdicts and you have earned an XP reward. '
        'You get it at the end of your next match. Thank you for helping keep CS:GO Project fair.',

    # --- XP ---------------------------------------------------------------------
    # Categories the GC sends: 2 Earned XP (rounds won), 52 Earned XP at the
    # reduced rate after 11,166 XP in a week ("XP Overload"), 3 Weekly XP
    # bonus, 4 Case Watch reward.
    'XP_Bonus_RankUp_2': 'Earned XP (Rounds Won x 30)',
    'XP_Bonus_RankUp_52': 'Earned XP (XP Overload)',
    'XP_Bonus_RankUp_3': 'Weekly XP Bonus',
    'XP_Bonus_RankUp_4': 'Case Watch Reward',
    'XP_Bonus_RankUp_5': 'Weekly XP Bonus (Case Watch)',
    'XP_Bonus_RankUp_54': 'Case Watch Reward (XP Overload)',
    'SFUI_XP_Bonus_RankUp_2': '<b> %s1 </b> Earned XP (Rounds Won x 30)',
    'SFUI_XP_Bonus_RankUp_52': '<b> %s1 </b> Earned XP (XP Overload)',
    'SFUI_XP_Bonus_RankUp_3': '<b> %s1 </b> Weekly XP Bonus',
    'SFUI_XP_Bonus_RankUp_4': '<b> %s1 </b> Case Watch Reward',
    'SFUI_XP_Bonus_RankUp_5': '<b> %s1 </b> Weekly XP Bonus (Case Watch)',
    'SFUI_XP_Bonus_RankUp_54': '<b> %s1 </b> Case Watch Reward (XP Overload)',
    'SFUI_XP_Bonus_3': 'XP Overload: you earn less XP until next week.',
    'SFUI_XP_Bonus_4': 'Case Watch XP reward ready!',
    'tooltip_xp_bonus_3': '- XP Overload: you earn less XP until next week.',
    'tooltip_xp_bonus_4': '- Case Watch XP reward ready!',

    # --- Prestige medals ----------------------------------------------------------
    'SFUI_InvUse_Upgrade_Medal': 'Well done, level up your Prestige medal!',
    'SFUI_InvUse_GetNew_Medal': 'Well done, get your new Prestige medal!',
    'SFUI_Redeem_Service_Medal': 'Get Prestige Medal',
    'SFUI_Redeem_Service_XpBarToolTip':
        'Well done, you reached Rank 40! You can now get a Prestige medal to show off. '
        'Getting it takes you back to Rank 1, so you can climb to Rank 40 again for your next Prestige.',
    'SFUI_Redeem_Service_Medal_NewYear': 'To get your next Prestige medal, please wait %s1 hours.',
    'popup_elevated_status_xp_desc':
        'Play and earn XP to level up your Rank. Reach Rank 40 to earn and level up a Prestige medal. '
        'Ranks and Prestige medals show on your profile and scoreboard.',
    'inv_context_getprestige': 'Get Prestige Medal',
    'popup_prestigecheck_title': 'Prestige Medal',
    'popup_prestigecheck_desc': 'Please wait while we check if you can get your Prestige medal...',
    'popup_prestigecheck_button': 'Get Prestige Medal',
    'popup_prestigeget_desc': 'Well done on reaching Rank 40!',
    'popup_prestigeget_button': 'Get Prestige Medal',
    'popup_prestigeupgrade_desc': 'Well done on reaching Rank 40!',
    'popup_prestigeupgrade_button': 'Level Up Prestige Medal',
    'tooltip_xp_have_max_current': 'Reached Rank 40!',
    'tooltip_xp_have_max_rank':
        'Well done, you reached Rank 40! You can now get a Prestige medal to show off. '
        'Getting it takes you back to Rank 1, so you can climb to Rank 40 again for your next Prestige.'
        '\\n\\nYour current XP is {s:xpcurrent}',

    # --- Skill group words become rating words --------------------------------------
    'skillgroup_0': 'Rating not shown yet',
    'skillgroup_expired': 'Rating not shown',
    'skillgroup_recalibrating': 'Rating not shown',
    'skillgroup_locked': 'Rating locked',
    'skillgroup_0wingman': 'Wingman rating not shown yet',
    'skillgroup_expiredwingman': 'Wingman rating not shown',
    'skillgroup_recalibratingwingman': 'Wingman rating not shown',
    'tooltip_skill_group_generic':
        'Your CS:GO Project rating goes up when you win and down when you lose. It is used to find fair matches.',
    'tooltip_skill_group_genericwingman':
        'Your Wingman rating goes up when you win and down when you lose. It is used to find fair matches.',
    'tooltip_skill_group_none': 'Play <b>{d:winsneeded}</b> more placement matches to get your rating.',
    'tooltip_skill_group_nonewingman': 'Play <b>{d:winsneeded}</b> more Wingman placement matches to get your rating.',
    'tooltip_skill_group_expired': 'Play 1 match to show your rating again.',
    'tooltip_skill_group_expiredwingman': 'Play 1 Wingman match to show your rating again.',
    'tooltip_skill_group_recalibrating': 'Play 1 match to show your rating again.',
    'tooltip_skill_group_recalibratingwingman': 'Play 1 Wingman match to show your rating again.',
    'tooltip_skill_group_locked': 'Your rating is locked.',
    'tooltip_skill_group_wins':
        '<img src=\'file://{images}/icons/ui/trophy.svg\'  vspace=\'6\' class=\'player-card-tooltip-icon\'/> '
        '{d:wins} Matches Played',
    'eom-skillgroup': 'RATING',
    'eom-skillgroup-win': '{s:eom_mode} Match Played',
    'eom-skillgroup-wins': '{s:eom_mode} Matches Played',
    'eom-skillgroup-needed-wins': 'Play {d:num_matches} more matches to get your rating',
    'eom-skillgroup-needed-win': 'Play {d:num_matches} more match to get your rating',
    'eom-skillgroup-expired': 'Play 1 {s:eom_mode} match to show your rating again',
    'eom-skillgroup-recalibrating': 'Play 1 {s:eom_mode} match to show your rating again',
    'eom-skillgroup-higher': 'New Tier',
    'eom-skillgroup-name': 'Your {s:eom_mode} Rating',
    'Scoreboard_skillgroup_tooltip': 'Rating',
    'CSGO_Watch_Rank': 'Highest Rating',
    'SFUI_Groups_AvgRank': 'Avg. Rating',
    'SFUI_MainMenu_SkillTooltip':
        'Your CS:GO Project rating goes up when you win and down when you lose. It is used to find fair matches.',
    'SFUI_XP_RankName_EarnedMax': 'Reached Rank 40!',
}

# The year tokens were shared by every level of a year's medal. items_game.txt
# no longer uses them for the medals, but anything else that asks for them
# gets a Prestige word too.
for _medal, _year, _defs in MEDALS:
    CHANGES['CSGO_Collectible_GlobalGeneral%d' % _year] = 'Prestige Medal'
    CHANGES['CSGO_Collectible_Desc_GlobalGeneral%d' % _year] = \
        'Awarded for reaching Prestige in CS:GO Project by earning Rank 40.'

# The CS:GO skill group names, in case the game itself ever asks for one.
for _n in range(1, 19):
    for _key in ('skillgroup_%d', 'RankName_%d', 'SFUI_ELO_RankName_%d'):
        CHANGES[_key % _n] = 'CS:GO Project Rating'

NEW_KEYS = prestige_strings()
ALL_CHANGES = dict(CHANGES)
ALL_CHANGES.update(NEW_KEYS)

# Keys allowed to keep the word Overwatch (they are not about the feature).
OVERWATCH_ALLOWED = {'SFUI_Map_overwatch', 'PaintKit_gs_m249_combine'}


# ---------------------------------------------------------------------------
# Reading a language file without touching anything else
# ---------------------------------------------------------------------------

def tokens(text):
    """Yields (kind, start, end). For a quoted string start/end cover the text
    between the quotes. A backslash keeps the next character inside the string."""
    i, n = 0, len(text)
    while i < n:
        c = text[i]
        if c in ' \t\r\n\ufeff':
            i += 1
        elif text.startswith('//', i):
            j = text.find('\n', i)
            i = n if j < 0 else j
        elif c == '"':
            j = i + 1
            while j < n and text[j] != '"':
                j += 2 if text[j] == '\\' else 1
            yield ('str', i + 1, min(j, n))
            i = j + 1
        elif c in '{}':
            yield (c, i, i + 1)
            i += 1
        elif c == '[':
            j = text.find(']', i)
            j = n if j < 0 else j + 1
            yield ('cond', i, j)
            i = j
        else:
            j = i
            while j < n and text[j] not in ' \t\r\n"{}':
                j += 1
            yield ('word', i, j)
            i = j


def parse_tokens_block(text):
    """Returns (entries, close) where entries is [(key, (value_start, value_end))]
    inside "Tokens" and close is the offset of its closing brace."""
    toks = list(tokens(text))
    start = None
    for k in range(len(toks) - 1):
        kind, a, b = toks[k]
        if kind == 'str' and text[a:b].lower() == 'tokens' and toks[k + 1][0] == '{':
            start = k + 2
            break
    if start is None:
        raise SystemExit('no "Tokens" block found')
    entries = []
    k = start
    depth = 0
    while k < len(toks):
        kind, a, b = toks[k]
        if kind == '}':
            if depth == 0:
                return entries, a
            depth -= 1
            k += 1
        elif kind == '{':
            depth += 1
            k += 1
        elif kind == 'str' and depth == 0 and k + 1 < len(toks) and toks[k + 1][0] == 'str':
            entries.append((text[a:b], (toks[k + 1][1], toks[k + 1][2])))
            k += 2
        else:
            k += 1
    raise SystemExit('the "Tokens" block has no closing brace')


def read_utf16(path):
    data = open(path, 'rb').read()
    if data[:2] != b'\xff\xfe':
        raise SystemExit('%s does not start with the UTF-16 byte order mark' % path)
    text = data[2:].decode('utf-16-le')
    if b'\xff\xfe' + text.encode('utf-16-le') != data:
        raise SystemExit('%s does not turn back into the same bytes; not touching it' % path)
    return data, text


def repair_control_characters(text, clean_text):
    """Puts back 0x07 and 0x0B where the current value is the clean value with
    exactly those characters turned into a space and a line break."""
    clean = {}
    for key, (a, b) in parse_tokens_block(clean_text)[0]:
        clean.setdefault(key, clean_text[a:b])
    edits = []
    for key, (a, b) in parse_tokens_block(text)[0]:
        value = text[a:b]
        good = clean.get(key)
        if good is None or good == value or ('\x07' not in good and '\x0b' not in good):
            continue
        if good.replace('\x07', ' ').replace('\x0b', '\r\n') == value:
            edits.append((a, b, good))
    for a, b, good in sorted(edits, reverse=True):
        text = text[:a] + good + text[b:]
    return text, len(edits)


def change_language_text(text, english):
    """Returns (new text, number of values changed, number of keys added)."""
    entries, close = parse_tokens_block(text)
    present = set()
    edits = []
    for key, (a, b) in entries:
        plain = key[len('[english]'):] if key.lower().startswith('[english]') else key
        if plain in ALL_CHANGES:
            present.add(plain)
            if text[a:b] != ALL_CHANGES[plain]:
                edits.append((a, b, ALL_CHANGES[plain]))
    for a, b, new in sorted(edits, reverse=True):
        text = text[:a] + new + text[b:]

    # The new Prestige keys go just before the closing brace of "Tokens".
    missing = [k for k in NEW_KEYS if k not in present]
    if missing:
        entries, close = parse_tokens_block(text)
        newline = '\r\n' if '\r\n' in text else '\n'
        line_start = text.rfind('\n', 0, close) + 1
        block = ['', '\t\t// CS:GO Project Prestige medals (lang_case_watch.py)']
        for key in missing:
            block.append('\t\t"%s"\t\t"%s"' % (key, NEW_KEYS[key]))
        insert = newline.join(block) + newline
        if text[line_start:close].strip() == '':
            text = text[:line_start] + insert.lstrip('\r\n') + text[line_start:]
        else:
            text = text[:close] + newline + insert + text[close:]
    return text, len(edits), len(missing)


def verify(before, after, path, repaired_keys=()):
    """Every key and value that was not meant to change must be the same."""
    old = parse_tokens_block(before)[0]
    new = parse_tokens_block(after)[0]
    old_pairs = [(k, before[a:b]) for k, (a, b) in old]
    new_pairs = [(k, after[a:b]) for k, (a, b) in new]
    added = new_pairs[len(old_pairs):]
    if len(new_pairs) < len(old_pairs):
        raise SystemExit('%s: keys were lost; nothing written' % path)
    for (k1, v1), (k2, v2) in zip(old_pairs, new_pairs):
        plain = k1[len('[english]'):] if k1.lower().startswith('[english]') else k1
        if k1 != k2:
            raise SystemExit('%s: key %s moved; nothing written' % (path, k1))
        if plain in ALL_CHANGES:
            if v2 != ALL_CHANGES[plain]:
                raise SystemExit('%s: %s did not get its new text; nothing written' % (path, k1))
        elif v1 != v2 and k1 not in repaired_keys:
            raise SystemExit('%s: %s changed but should not have; nothing written' % (path, k1))
    for k, v in added:
        if k not in NEW_KEYS or v != NEW_KEYS[k]:
            raise SystemExit('%s: unexpected new key %s; nothing written' % (path, k))


def leftover_overwatch(text):
    out = []
    for key, (a, b) in parse_tokens_block(text)[0]:
        if 'overwatch' in text[a:b].lower() and key not in OVERWATCH_ALLOWED and not key.startswith('['):
            out.append(key)
    return out


# ---------------------------------------------------------------------------
# items_game.txt
# ---------------------------------------------------------------------------

def change_items_game(data):
    """Points the 51 medal items at their own name and description tokens.
    Returns (new bytes, number of values changed)."""
    changed = 0
    for _order, number, year, level, def_index in prestige_order():
        name_line = b'"name"\t\t"' + item_name(year, level).encode() + b'"'
        found = [m.start() for m in re.finditer(re.escape(name_line), data)]
        if len(found) != 1:
            raise SystemExit('items_game.txt: expected one item named "%s", found %d' % (item_name(year, level), len(found)))
        head = data.rfind(b'\n\t\t"%d"\n\t\t{\n' % def_index, 0, found[0])
        if head < 0 or data.find(b'\n\t\t}\n', head + 1) < found[0]:
            raise SystemExit('items_game.txt: "%s" is not in item %d' % (item_name(year, level), def_index))
        end = data.find(b'\n\t\t}\n', found[0])
        block = data[head:end]
        new_block = block
        for field, token in ((b'item_name', name_token(number)), (b'item_description', desc_token(number))):
            pattern = re.compile(rb'("' + field + rb'"[ \t]+")([^"\r\n]*)(")')
            matches = pattern.findall(new_block)
            if len(matches) != 1:
                raise SystemExit('items_game.txt: item %d has %d "%s" lines' % (def_index, len(matches), field.decode()))
            want = b'#' + token.encode()
            if matches[0][1] != want:
                new_block = pattern.sub(lambda m: m.group(1) + want + m.group(3), new_block)
                changed += 1
        data = data[:head] + new_block + data[end:]
    return data, changed


# ---------------------------------------------------------------------------

def backup_path(game, path):
    stamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    folder = os.path.join(game, '.dev', 'backups')
    name = os.path.basename(path) + '.bak_pre_case_watch_' + stamp
    return os.path.join(folder, name) if os.path.isdir(folder) else path + '.bak_pre_case_watch_' + stamp


def write_with_backup(game, path, old_bytes, new_bytes, check):
    if new_bytes == old_bytes:
        print('  already done, not written')
        return False
    if check:
        print('  would write (--check)')
        return False
    backup = backup_path(game, path)
    shutil.copyfile(path, backup)
    if open(backup, 'rb').read() != old_bytes:
        raise SystemExit('the backup of %s did not come out the same; nothing written' % path)
    open(path, 'wb').write(new_bytes)
    if open(path, 'rb').read() != new_bytes:
        raise SystemExit('%s did not read back the same after writing; restore it from %s' % (path, backup))
    print('  written; the old file is kept as %s' % backup)
    return True


# Adds the Case Watch words to the game's language files. Works everything out
# first and writes only when every file is good.
def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('game', help='the game folder, the one that holds csgo')
    parser.add_argument('--check', action='store_true', help='work everything out but write nothing')
    parser.add_argument('--repair-control-characters', action='store_true',
                        help='also put back the 0x07 / 0x0B colour characters csgo_english.txt lost')
    parser.add_argument('--keysbak', help='the clean csgo_english.txt copy for the repair (found by itself)')
    args = parser.parse_args()

    check_table_in_docstring()
    game = os.path.abspath(args.game)
    resource = os.path.join(game, 'csgo', 'resource')
    items = os.path.join(game, 'csgo', 'scripts', 'items', 'items_game.txt')
    if not os.path.isdir(resource) or not os.path.isfile(items):
        raise SystemExit('%s does not look like the game folder (no csgo\\resource or items_game.txt)' % game)

    files = sorted(f for f in os.listdir(resource) if re.fullmatch(r'csgo_[a-z]+\.txt', f))
    if 'csgo_english.txt' not in files:
        raise SystemExit('csgo_english.txt is missing in %s' % resource)

    # Work everything out first, write nothing until every file is good.
    plans = []
    for name in files:
        path = os.path.join(resource, name)
        old_bytes, text = read_utf16(path)
        work = text
        repaired = []
        if name == 'csgo_english.txt' and args.repair_control_characters:
            keysbak = args.keysbak or os.path.join(game, '.dev', 'old files 2026-09-30', 'csgo', 'resource',
                                                   'csgo_english.txt.keysbak')
            if not os.path.isfile(keysbak):
                raise SystemExit('the clean copy for the repair was not found: %s' % keysbak)
            _b, clean_text = read_utf16(keysbak)
            before_keys = {k: work[a:b] for k, (a, b) in parse_tokens_block(work)[0]}
            work, count = repair_control_characters(work, clean_text)
            after_keys = {k: work[a:b] for k, (a, b) in parse_tokens_block(work)[0]}
            repaired = [k for k in before_keys if before_keys[k] != after_keys.get(k)]
            print('%s: colour characters put back in %d string(s)' % (name, count))
        work, changed, added = change_language_text(work, name == 'csgo_english.txt')
        verify(text, work, path, repaired)
        new_bytes = b'\xff\xfe' + work.encode('utf-16-le')
        if b'\xff\xfe' + new_bytes[2:].decode('utf-16-le').encode('utf-16-le') != new_bytes:
            raise SystemExit('%s: the new text does not turn into bytes cleanly; nothing written' % path)
        if name == 'csgo_english.txt':
            left = leftover_overwatch(work)
            if left:
                print('NOTE: these English strings still say Overwatch: %s' % ', '.join(left))
        plans.append((path, old_bytes, new_bytes, '%s: %d value(s) changed, %d Prestige key(s) added'
                      % (name, changed, added)))

    old_items = open(items, 'rb').read()
    new_items, item_changes = change_items_game(old_items)
    plans.append((items, old_items, new_items, 'items_game.txt: %d medal name/description value(s) changed'
                  % item_changes))

    written = 0
    for path, old_bytes, new_bytes, summary in plans:
        print(summary)
        written += write_with_backup(game, path, old_bytes, new_bytes, args.check)
    print('done: %d file(s) written' % written)
    return 0


if __name__ == '__main__':
    sys.exit(main())
