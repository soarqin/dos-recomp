"""Build a fresh, private DOS resource tree for the browser and mobile hosts."""

import shutil
import tempfile
from fnmatch import fnmatchcase
from pathlib import Path


def copy_assets(game, out, patterns, *, folders="", exclude=""):
    """Select DOS names case-insensitively. Never follow links into other trees."""
    out.mkdir(parents=True, exist_ok=True)
    files, dirs, skip = patterns.split(), folders.split(), exclude.split()

    def copy(src, dest, nested=False):
        selected = set()
        for p in src.iterdir():
            name = p.name.upper()
            if name.startswith(".") or any(fnmatchcase(name, pat) for pat in skip):
                continue
            if p.is_symlink() or p.is_junction():
                continue
            folder = p.is_dir() and (nested or name in dirs)
            resource = p.is_file() and (nested or any(fnmatchcase(name, pat) for pat in files))
            if not folder and not resource:
                continue
            if name in selected:
                raise ValueError(f"Duplicate DOS name in {src}: {name}")
            selected.add(name)
            if folder:
                (dest / name).mkdir(exist_ok=True)
                copy(p, dest / name, True)
            else:
                shutil.copyfile(p, dest / name)

    copy(game, out)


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
    title = getattr(port, "PACKAGE_TITLE", port.TARGET)
    (generated / "title.txt").write_text(title + "\n", encoding="utf-8")
