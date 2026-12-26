"""The user's hand-written prefix pins — read by us, never written by us.

Written by a human, so it is the one file here that is config rather than state
or cache, and it lives beside the tool's own config where a user would look for
it. The keys are node paths and the values are that node's prefix at its own
level, matching the ledger:

    [shortcuts]
    run = "ru"
    "glue nightly" = "ni"

Nothing in here raises unless asked to. A tool that dies on a typo in an
optional config file is a tool this library broke, and the whole proposition is
that a CLI behaves identically with it attached. An unusable pin is dropped and
the prefix is computed as if it were absent — including a pin that is not a
prefix of the command's own name, which assignment rejects through the same
validity rule as everything else rather than through a special case.

Dropping a pin looks the same as having no pin file, so `strict` exists to tell
them apart. `attach` sets it when CLISTENO_DEBUG is set. Then a file that cannot
be read or parsed, a `shortcuts` value that is not a table, or a pin that is not
a string raises `PinFileUnusable` instead of being dropped. A file with no
`shortcuts` table holds no pins, and is not a failure.
"""

from __future__ import annotations

import tomllib
from pathlib import Path

from pyclisteno import paths


class PinFileUnusable(ValueError):
    """The pin file exists, and some of what it holds cannot be used as a pin."""

    def __init__(self, path: Path, reason: str) -> None:
        super().__init__(f'{path}: {reason}')
        self.path = path
        self.reason = reason


def load_pins(tool: str, strict: bool = False) -> dict[str, str]:
    path = paths.pins_path(tool)
    if not path.exists():
        return {}
    try:
        data = tomllib.loads(path.read_text())
    except (tomllib.TOMLDecodeError, OSError, UnicodeDecodeError) as error:
        if strict:
            raise PinFileUnusable(path, f'cannot be read as TOML: {error}') from error
        return {}
    if 'shortcuts' not in data:
        return {}
    shortcuts = data['shortcuts']
    if not isinstance(shortcuts, dict):
        if strict:
            raise PinFileUnusable(path, f'shortcuts is a {type(shortcuts).__name__}, not a table')
        return {}
    unusable = sorted(str(key) for key, value in shortcuts.items() if not isinstance(value, str))
    if strict and unusable:
        raise PinFileUnusable(path, f'pins that are not strings: {", ".join(unusable)}')
    return {str(key): value for key, value in shortcuts.items() if isinstance(value, str)}
