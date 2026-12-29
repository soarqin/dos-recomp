"""Build a fresh, private DOS resource tree for the browser and mobile hosts."""

import shutil
import tempfile
from fnmatch import fnmatchcase
from pathlib import Path

from common.dos import dos_file


def _copy(src, dest, skip, *, files=None, folders=(), uppercase=True):
    if src.is_symlink() or src.is_junction():
        raise ValueError(f"Linked resource directory: {src}")
    if dest.resolve().is_relative_to(src.resolve()):
        raise ValueError(f"Cannot copy resources into their source: {src}")
    dest.mkdir(parents=True, exist_ok=True)
    selected = set()
    for path in src.iterdir():
        name = path.name.upper()
        if name.startswith(".") or any(fnmatchcase(name, pat) for pat in skip):
            continue
        if path.is_symlink() or path.is_junction():
            continue
        folder = path.is_dir() and (files is None or name in folders)
        resource = path.is_file() and (files is None or any(fnmatchcase(name, pat) for pat in files))
        if not folder and not resource:
            continue
        if name in selected:
            raise ValueError(f"Duplicate DOS name in {src}: {name}")
        selected.add(name)
        target = dest / (name if uppercase else path.name)
        if folder:
            _copy(path, target, skip, uppercase=uppercase)
        else:
            shutil.copyfile(path, target)


def copy_assets(game, out, patterns, *, folders="", exclude=""):
    """Select DOS names case-insensitively and use uppercase destination names."""
    _copy(game, out, exclude.upper().split(), files=patterns.upper().split(),
          folders=folders.upper().split())


def copy_folders(game, out, names, *, exclude=""):
    """Copy required directories, preserving the spelling used by native file lookups."""
    skip = exclude.upper().split()
    for name in names.split():
        _copy(dos_file(game, name), out / name, skip, uppercase=False)


def copy_files(game, out, names, *, folder=""):
    """Require every named file and preserve spaces and case in disc track names."""
    source = dos_file(game, folder)
    if source.is_symlink() or source.is_junction():
        raise ValueError(f"Linked resource directory: {source}")
    dest = out / folder
    dest.mkdir(parents=True, exist_ok=True)
    for name in names:
        path = dos_file(source, name)
        if path.is_symlink():
            raise ValueError(f"Linked resource: {path}")
        shutil.copyfile(path, dest / name)


def package(port, game, generated):
    dest = generated / "assets"
    if dest.is_symlink() or dest.is_junction() or dest.resolve().parent != generated.resolve():
        raise ValueError(f"Invalid asset directory: {dest}")
    if game.resolve().is_relative_to(dest.resolve()):
        raise ValueError("The original installation cannot be inside the staging directory")
    with tempfile.TemporaryDirectory(dir=generated) as temp:
        assets = Path(temp) / "assets"
        assets.mkdir()
        port.package_assets(game, assets)
        seed = getattr(port, "seed_files", None)
        if seed:
            seed(game, assets)
        # Include directories, even empty save slots. Sort parents before children.
        paths = []
        seen = set()
        for entry in sorted(assets.rglob("*")):
            name = entry.relative_to(assets).as_posix()
            if (entry.is_symlink() or entry.is_junction() or name.casefold() in seen
                    or any(ch in name for ch in "\r\n\\:") or name.lower() == "dosports.lst"):
                raise ValueError(f"Invalid or duplicate DOS resource: {name}")
            seen.add(name.casefold())
            paths.append(name + ("/" if entry.is_dir() else ""))
        if not paths:
            raise ValueError("No DOS resources to package")
        (assets / "dosports.lst").write_text("\n".join(paths) + "\n", encoding="utf-8", newline="\n")
        old = Path(temp) / "previous"
        if dest.exists():
            dest.rename(old)
        try:
            assets.rename(dest)
        except OSError:
            if old.exists():
                old.rename(dest)
            raise
    (generated / "target.txt").write_text(port.TARGET + "\n", encoding="ascii")
