#!/usr/bin/env python3
"""
CS:GO Project, 13 Dec 2026: patches csgo/panorama/code.pbin so the radar
shows CS2's noise ring (a ring round you the size of how far your footstep or
landing carries).

    python3 pbin_radar_noise.py <path/to/code.pbin> [--out <file>]

hud/hudradar.xml gets a <scripts> section with the include, and the script
itself (radar_noise_assets/cs_radar_noise.js) goes into the archive under
panorama/scripts/hud/. The GC (silent_reload.cpp) feeds it through the cvar
cs_radar_noise. hudradar.xml's original is kept INSIDE the archive under
panorama\\_cs_radarnoise_orig\\, so a re-run starts from the original.
"""
import argparse, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pbin_item_floats import ENVELOPE_HEAD, read_entries, write_zip  # noqa: E402

TARGET = b'panorama\\layout\\hud\\hudradar.xml'
SCRIPTS = [b'cs_radar_noise.js']
BACKUP = b'panorama\\_cs_radarnoise_orig\\' + TARGET
ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'radar_noise_assets')


def patch_xml(xml):
    if '</styles>' not in xml or xml.count('</styles>') != 1:
        raise SystemExit('hudradar.xml: </styles> was not found exactly once')
    if '<scripts>' in xml:
        raise SystemExit('hudradar.xml already has a <scripts> section; check it by hand')
    includes = ''.join('\t\t<include src="file://{resources}/scripts/hud/%s" />\n' % name.decode() for name in SCRIPTS)
    return xml.replace('</styles>', '</styles>\n\t<scripts>\n' + includes + '\t</scripts>', 1)


# Puts the noise rings on the radar.
def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('pbin')
    ap.add_argument('--out')
    a = ap.parse_args()
    blob = open(a.pbin, 'rb').read()
    if blob[:4] != b'PAN\x02':
        raise SystemExit('not a code.pbin')
    head, trailer = blob[:ENVELOPE_HEAD], blob[-1:]
    entries, comment = read_entries(blob[ENVELOPE_HEAD:-1])
    names = [e[0] for e in entries]
    if TARGET not in names:
        raise SystemExit('hudradar.xml is not in the archive')
    i = names.index(TARGET)
    if BACKUP in names:
        original = entries[names.index(BACKUP)][1]
    else:
        original = entries[i][1]
        if b'cs_radar_noise' in original or b'cs_radar_probe' in original:
            raise SystemExit('hudradar.xml is already changed but its original is not in the archive; '
                             'run this on a code.pbin from a backup')
        e = entries[i]
        entries.append((BACKUP, original, e[2], e[3], e[4]))
    text = original.decode('utf-8')
    crlf = '\r\n' in text
    work = patch_xml(text.replace('\r\n', '\n'))
    if crlf:
        work = work.replace('\n', '\r\n')
    e = entries[i]
    entries[i] = (e[0], work.encode('utf-8'), e[2], e[3], e[4])
    for name in SCRIPTS:
        path = b'panorama\\scripts\\hud\\' + name
        js = open(os.path.join(ASSETS, name.decode()), 'rb').read()
        names = [x[0] for x in entries]
        if path in names:
            j = names.index(path)
            entries[j] = (path, js, entries[j][2], entries[j][3], entries[j][4])
        else:
            entries.append((path, js, e[2], e[3], e[4]))
    out = a.out or a.pbin
    open(out, 'wb').write(head + write_zip(entries, comment) + trailer)
    print('code.pbin: the radar noise ring is in (%s)' % out)


if __name__ == '__main__':
    main()
