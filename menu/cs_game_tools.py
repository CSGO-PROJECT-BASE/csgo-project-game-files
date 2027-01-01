#!/usr/bin/env python3
"""CS:GO Project game file tools in one program (10 Nov 2026).

This is the source of cs-game-tools.exe. The exe has Python built into it, so
the Apply-...-To-Game.bat files work on a PC that has no Python installed.

    cs-game-tools.exe <tool> [what that tool needs]

for example

    cs-game-tools.exe operation "C:\\CSGO Project\\csgo\\panorama\\code.pbin"
    cs-game-tools.exe language "C:\\CSGO Project"
    cs-game-tools.exe list

Which copy of a tool runs: if the tool's .py file is in the same folder as
the exe (GC\\tools), that file runs, so a changed script is used straight
away with no rebuild. Only if the .py file is missing does the copy built
into the exe run. Pictures and other files the tools read (menu_icons,
stats_assets, killfeed_assets and so on) are read from beside the exe, the
same as when the scripts were run with Python.

A rebuild is only needed when a script starts using a part of Python the exe
does not have (it then says so plainly), or to refresh the built in copies.
See GAME-TOOLS-EXE-README.txt.
"""
import hashlib
import importlib.abc
import importlib.util
import os
import re
import sys
import traceback

# Short names the .bat files use, and the script each one runs.
TOOLS = {
    'operation': 'pbin_operation',
    'duel': 'pbin_duel',
    'killfeed': 'pbin_killfeed',
    'menu': 'pbin_menu',
    'ranks': 'pbin_ranks_xp',
    'replay': 'pbin_demo_ui',
    'stats': 'pbin_stats',
    'stickers': 'pbin_sticker_ui',
    'watermark': 'pbin_watermark',
    'language': 'lang_case_watch',
    'floats': 'pbin_item_floats',
    'console': 'pbin_console_fixes',
    'news': 'pbin_news',
    'watch': 'pbin_watch',
    'radar': 'pbin_radar_noise',
    'play': 'pbin_play_menu',
}

WHAT_THEY_DO = {
    'operation': 'the Armory operation shop (code.pbin)',
    'duel': 'honour duel buttons (code.pbin)',
    'killfeed': 'in-air kill icon in the kill feed (code.pbin)',
    'menu': 'main menu card, News column, blue HUD (code.pbin)',
    'ranks': 'ratings, tiers and scoreboard names (code.pbin)',
    'replay': 'replay control bar (code.pbin)',
    'stats': 'CS:GO Project Stats screen (code.pbin)',
    'stickers': 'ten-slot stickers and sticker placement (code.pbin)',
    'watermark': 'the watermark (takes the game folder)',
    'language': 'Case Watch words in every language (takes the game folder)',
    'floats': 'item float and pattern display (code.pbin)',
    'console': 'fixes behind console errors at start-up (takes code.pbin)',
    'news': 'News column shows the website news (code.pbin)',
    'watch': 'Case Watch panel and main menu pop-up (code.pbin)',
    'radar': 'noise rings on the radar (code.pbin)',
    'play': 'Play menu without Valve\'s servers, set-up maps (code.pbin)',
}

if getattr(sys, 'frozen', False):
    TOOLS_DIR = os.path.dirname(os.path.abspath(sys.executable))
    BUNDLE_DIR = os.path.join(getattr(sys, '_MEIPASS', TOOLS_DIR), 'bundled_scripts')
else:
    TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
    BUNDLE_DIR = os.path.join(TOOLS_DIR, 'cs_game_tools_build', 'bundled_scripts')

BUILD_INFO = os.path.join(os.path.dirname(BUNDLE_DIR), 'build_info.txt')


def running_under_wine():
    """Wine (used to build and test the exe on Linux) has no CopyFile2,
    which Python's shutil.copy2 uses on Windows, so it is switched off
    there. Real Windows is not affected."""
    try:
        import ctypes
        return hasattr(ctypes.WinDLL('ntdll'), 'wine_get_version')
    except Exception:
        return False


if sys.platform == 'win32' and running_under_wine():
    try:
        import _winapi
        del _winapi.CopyFile2
    except Exception:
        pass


def script_source(name):
    """Returns (path the script believes it is at, source bytes, where from)."""
    live = os.path.join(TOOLS_DIR, name + '.py')
    if os.path.isfile(live):
        with open(live, 'rb') as f:
            return live, f.read(), 'beside the exe'
    bundled = os.path.join(BUNDLE_DIR, name + '.py')
    if os.path.isfile(bundled):
        with open(bundled, 'rb') as f:
            # It still acts as if it sits in the menu folder, so its pictures and
            # other files are looked for there.
            return live, f.read(), 'built into the exe'
    return None, None, None


class BundledScriptFinder(importlib.abc.MetaPathFinder, importlib.abc.Loader):
    """Lets one tool import another (most import pbin_item_floats) from the
    copy built into the exe when the .py file is not beside the exe. It is
    asked only after the normal search, so a .py beside the exe wins."""

    def find_spec(self, fullname, path=None, target=None):
        if '.' in fullname or not os.path.isfile(os.path.join(BUNDLE_DIR, fullname + '.py')):
            return None
        return importlib.util.spec_from_loader(fullname, self, origin=os.path.join(TOOLS_DIR, fullname + '.py'))

    def create_module(self, spec):
        return None

    def exec_module(self, module):
        path, source, _ = script_source(module.__name__)
        module.__file__ = path
        exec(compile(source, path, 'exec'), module.__dict__)


def list_tools():
    print('CS:GO Project game file tools')
    print()
    print('  cs-game-tools.exe <tool> [what that tool needs]')
    print()
    for short, name in TOOLS.items():
        _, source, where = script_source(name)
        state = where if source else 'MISSING'
        print('  %-18s %s.py  %s  (%s)' % (short, name, WHAT_THEY_DO.get(short, ''), state))
    print()
    print('Any other script in this folder can be run by its name too,')
    print('for example: cs-game-tools.exe pbin_menu "<path to code.pbin>"')
    print('Add --help after a tool name to see what it takes.')
    if os.path.isfile(BUILD_INFO):
        print()
        with open(BUILD_INFO, encoding='utf-8') as f:
            print(f.read().rstrip())


def resolve(arg):
    key = arg.lower()
    if key in TOOLS:
        return TOOLS[key]
    if key.endswith('.py'):
        key = key[:-3]
    if not re.fullmatch(r'[a-z0-9_]+', key):
        return None
    if key in TOOLS.values() or os.path.isfile(os.path.join(TOOLS_DIR, key + '.py')) \
            or os.path.isfile(os.path.join(BUNDLE_DIR, key + '.py')):
        return key
    return None


def main():
    # Plain text that a Windows console cannot show must not stop a tool.
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors='replace')
        except Exception:
            pass
    sys.dont_write_bytecode = True

    args = sys.argv[1:]
    if not args or args[0].lower() in ('list', 'help', '--help', '-h', '/?'):
        list_tools()
        return 0
    if args[0].lower() in ('version', '--version'):
        if os.path.isfile(BUILD_INFO):
            with open(BUILD_INFO, encoding='utf-8') as f:
                print(f.read().rstrip())
        else:
            print('No build information (this is the .py, not the exe).')
        return 0

    name = resolve(args[0])
    if name is None:
        print('There is no tool called "%s".' % args[0])
        print('Run cs-game-tools.exe list to see the tools.')
        return 2
    path, source, where = script_source(name)
    if source is None:
        print('%s.py is not in %s and is not built into this exe.' % (name, TOOLS_DIR))
        return 2
    if where != 'beside the exe':
        print('Note: %s.py is not in %s, so the copy built into the exe is used.' % (name, TOOLS_DIR))

    sys.meta_path.append(BundledScriptFinder())
    sys.argv = [path] + args[1:]
    scope = {'__name__': '__main__', '__file__': path, '__builtins__': __builtins__,
             '__package__': None, '__spec__': None}
    try:
        exec(compile(source, path, 'exec'), scope)
    except SystemExit as e:
        code = e.code
        if code is None:
            return 0
        if isinstance(code, int):
            return code
        print(code, file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print('Stopped.')
        return 1
    except FileNotFoundError as e:
        print('Could not find %s' % (e.filename or e))
        print('Nothing more was done.')
        return 1
    except PermissionError as e:
        print('Windows would not let the tool open %s' % (e.filename or e))
        print('If the game or the launcher is open, close it and run this again.')
        return 1
    except ModuleNotFoundError as e:
        traceback.print_exc()
        print()
        print('%s.py needs the Python part "%s", which is not inside cs-game-tools.exe.'
              % (name, e.name))
        print('The exe needs rebuilding with it. See GAME-TOOLS-EXE-README.txt.')
        return 1
    except Exception:
        traceback.print_exc()
        print()
        print('%s.py stopped with the error above. Nothing more was done.' % name)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
