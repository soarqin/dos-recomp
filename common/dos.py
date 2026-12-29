"""Locate and validate DOS game files."""

import hashlib
import struct


def word(data, pos):
    return struct.unpack_from("<H", data, pos)[0]


def dos_file(game, name):
    """Resolve the spelling of every DOS path component, including driver directories."""
    path = game
    for part in name.replace("\\", "/").split("/"):
        exact = path / part
        if not exact.exists() and path.is_dir():
            wanted = part.upper()
            exact = next((p for p in path.iterdir() if p.name.upper() == wanted), exact)
        path = exact
    return path


def checked_file(game, name, hashes):
    data = dos_file(game, name).read_bytes()
    if hashlib.sha256(data).hexdigest() != hashes[name]:
        raise ValueError(f"Unsupported game version: {name}")
    return data
