"""The small text replacement helpers every page of pbin_operation.py uses.

Part of pbin_operation.py, which is the tool to run. Split out on 19 Dec 2026.
"""

def tabs(block):
    """The blocks below are written with four spaces per level; the game's
    files use tabs."""
    out = []
    for line in block.split('\n'):
        body = line.lstrip(' ')
        n = len(line) - len(body)
        out.append('\t' * (n // 4) + ' ' * (n % 4) + body)
    return '\n'.join(out)


def replace_once(text, old, new, where):
    """Replaces the one place `old` occurs in `text`, matching with the
    trailing whitespace of every line ignored (the archive's scripts carry
    blanked-out comments as lines of spaces). Same rule as
    pbin_sticker_ui.py."""
    lines = text.split('\n')
    stripped = [line.rstrip() for line in lines]
    want = [line.rstrip() for line in old.split('\n')]
    if want and want[-1] == '':
        want = want[:-1]
    hits = [i for i in range(len(stripped) - len(want) + 1) if stripped[i:i + len(want)] == want]
    if len(hits) != 1:
        raise SystemExit('%s: expected exactly one match for %r (found %d)' % (where, old.strip()[:70], len(hits)))
    start = hits[0]
    replacement = new.split('\n')
    if replacement and replacement[-1] == '':
        replacement = replacement[:-1]
    lines[start:start + len(want)] = replacement
    return '\n'.join(lines)


def sub(text, old, new, where):
    """replace_once with both sides written four-spaces-per-tab."""
    return replace_once(text, tabs(old), tabs(new), where)


def once(text, old, new, where):
    """A plain one-place replacement inside a line."""
    if text.count(old) != 1:
        raise SystemExit('%s: expected exactly one of %r (found %d)' % (where, old[:70], text.count(old)))
    return text.replace(old, new)
