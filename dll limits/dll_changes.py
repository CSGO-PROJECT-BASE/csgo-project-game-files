#!/usr/bin/env python3
"""
The few bytes we change in Valve's own DLLs, and why.

    python3 dll_changes.py <game folder>            put the changes in
    python3 dll_changes.py <game folder> --check    only say how the files are
    python3 dll_changes.py <game folder> --undo     put the game's own bytes back

No Valve file is in here. The tool reads YOUR copy of the file, checks that it
is exactly the build this was written for, and changes only the bytes listed
below. The size of the file never changes: a DLL must keep its size, because
every address inside it counts from the start. If your file is another build it
stops and changes nothing; "docs/WHAT EACH DLL DOES.md" says how to find the
same places in another build.

Files changed this way no longer match Valve's signature. The game itself does
not mind. An anti-cheat, or Steam's "verify files", does.
"""

import argparse
import hashlib
import os
import sys

# place in the file, the game's own bytes, our bytes, what it does
CHANGES = {
    'bin/panorama.dll': {
        'size': 2545000,
        'sha256': '789d51ab8569e97c005f01f21ecb597a9ada139cd8cdd505db451e60449d56f0',
        'places': [
            (0x13F907, '75', 'EB',
             'loads a changed code.pbin: the check of Valve\'s signature is still made, its answer no longer matters'),
        ],
    },
    'csgo/bin/client.dll': {
        'size': 16377192,
        'sha256': '183d42fac8a4ecc24dc02edf5f09122f37fe9e7533ca093a867718b25cfdeb03',
        'places': [
            (0x419353, '00008842', '00009642', 'viewmodel_fov: highest 68 becomes 75'),
            (0x419583, '00002040', '00004040', 'viewmodel_offset_x: highest 2.5 becomes 3'),
            (0x41958A, '000000C0', '000040C0', 'viewmodel_offset_x: lowest -2 becomes -3'),
            (0x4196A9, '00002040', '00004040', 'the same two: the game sets these limits in two places'),
            (0x4196B0, '000000C0', '000040C0', ''),
            (0x4197B3, '00000040', '00004040', 'viewmodel_offset_y: highest 2 becomes 3'),
            (0x4197BA, '000000C0', '000040C0', 'viewmodel_offset_y: lowest -2 becomes -3'),
            (0x4198D9, '00000040', '00004040', 'the same two: the game sets these limits in two places'),
            (0x4198E0, '000000C0', '000040C0', ''),
            (0x4199E3, '00000040', '00004040', 'viewmodel_offset_z: highest 2 becomes 3'),
            (0x4199EA, '000000C0', '000040C0', 'viewmodel_offset_z: lowest -2 becomes -3'),
            (0x419B09, '00000040', '00004040', 'the same two: the game sets these limits in two places'),
            (0x419B10, '000000C0', '000040C0', ''),
        ],
    },
}


# The file with every place set to our bytes, or to the game's own.
def with_places(data, places, ours):
    out = bytearray(data)
    for at, theirs, changed, _why in places:
        new = bytes.fromhex(changed if ours else theirs)
        out[at:at + len(new)] = new
    return bytes(out)


# Says how one file is: 'game' (untouched), 'ours', or why it can't be used.
def state_of(data, info):
    if len(data) != info['size']:
        return 'another build (its size is %d, not %d)' % (len(data), info['size'])
    if hashlib.sha256(with_places(data, info['places'], False)).hexdigest() != info['sha256']:
        return 'another build, or changed by something else'
    if data == with_places(data, info['places'], False):
        return 'game'
    if data == with_places(data, info['places'], True):
        return 'ours'
    return 'changed only in part'


def main():
    parser = argparse.ArgumentParser(description='The few bytes we change in the game\'s DLLs.')
    parser.add_argument('game', help='the game folder: the one with csgo and bin in it')
    parser.add_argument('--check', action='store_true', help='only say how the files are')
    parser.add_argument('--undo', action='store_true', help='put the game\'s own bytes back')
    args = parser.parse_args()

    wrong = 0
    for name, info in CHANGES.items():
        path = os.path.join(args.game, *name.split('/'))
        print(name)
        if not os.path.isfile(path):
            print('  not found at %s' % path)
            wrong += 1
            continue
        with open(path, 'rb') as f:
            data = f.read()
        state = state_of(data, info)
        words = {'game': 'the game\'s own file', 'ours': 'our changes are in'}
        print('  now: %s' % words.get(state, state))
        if state not in ('game', 'ours', 'changed only in part'):
            wrong += 1
            continue
        if args.check:
            for at, theirs, changed, why in info['places']:
                if why:
                    print('  0x%06X  %s to %s  %s' % (at, theirs, changed, why))
            continue
        new = with_places(data, info['places'], not args.undo)
        if new == data:
            print('  nothing to do')
            continue
        keep = path + '.original'
        if not os.path.exists(keep) and state == 'game':
            with open(keep, 'wb') as f:
                f.write(data)
            print('  kept the game\'s own file as %s' % os.path.basename(keep))
        with open(path, 'wb') as f:
            f.write(new)
        print('  %s' % ('put back' if args.undo else 'changed, the size is the same'))
    return 1 if wrong else 0


if __name__ == '__main__':
    sys.exit(main())
