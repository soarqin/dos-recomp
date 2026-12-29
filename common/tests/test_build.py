"""Portable build checks without game data or network access."""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pygit2

import build


class BuildTests(unittest.TestCase):
    def test_incremental_generation_prunes_only_obsolete_pages_after_success(self):
        work = Path(self.enterContext(tempfile.TemporaryDirectory(dir=build.WORK)))
        output = work / "generated"
        output.mkdir()
        for name in ("code_100.c", "code_11a.c", "code_notes.c", "target.txt"):
            (output / name).write_bytes(b"original")
        stamp = (output / "code_100.c").stat().st_mtime_ns

        def generate(game, out):
            (out / "image.c").write_bytes(b"image")
            (out / "code_100.c").write_bytes(b"original")
            (out / "code_101.c").write_bytes(b"new")
            if not game:
                raise ValueError("invalid input")

        port = SimpleNamespace(generate=generate)
        with self.assertRaisesRegex(ValueError, "invalid input"):
            build.generate(port, None, work)
        self.assertTrue((output / "code_11a.c").exists())
        self.assertFalse((output / "code_101.c").exists())
        with patch.object(build, "midi_bank", return_value=""), patch.object(
            Path, "read_text", return_value="license"
        ):
            build.generate(port, work, work)
        self.assertFalse((output / "code_11a.c").exists())
        self.assertEqual((output / "code_101.c").read_bytes(), b"new")
        self.assertEqual((output / "code_100.c").stat().st_mtime_ns, stamp)
        for name in ("code_notes.c", "target.txt"):
            self.assertEqual((output / name).read_bytes(), b"original")

    def test_lock_with_custom_default_index(self):
        uv = os.environ.get("UV") or shutil.which("uv")
        if not uv:
            self.skipTest("uv is not available")
        result = subprocess.run(
            [uv, "lock", "--check", "--offline", "--python", sys.executable,
             "--default-index", "https://mirror.invalid/simple"],
            cwd=build.ROOT, capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_builder_without_test_files(self):
        argv = ["build.py", "angel2", "--game", str(build.ROOT)]
        with patch.object(build, "HAS_TESTS", False), patch.object(sys, "argv", argv):
            args = build.arguments()
            self.assertFalse(args.test or args.verify or args.coverage)
            for flag in ("--test", "--verify", "--coverage"):
                with self.subTest(flag=flag), patch.object(sys, "argv", [*argv, flag]):
                    with patch.object(sys, "stderr"), self.assertRaises(SystemExit):
                        build.arguments()

    def test_package_assets_without_compiling(self):
        work = Path(self.enterContext(tempfile.TemporaryDirectory(dir=build.WORK)))
        generated = work / "angel2" / "generated"
        generated.mkdir(parents=True)

        def stage(game, out):
            (out / "DATA.BIN").write_bytes(b"test")

        port = SimpleNamespace(TARGET="Angel2", package_assets=stage)
        argv = ["build.py", "angel2", "--game", str(work), "--generate-only", "--package-assets"]
        with (
            patch.object(sys, "argv", argv),
            patch.object(build, "WORK", work),
            patch.dict(sys.modules, {"games.angel2.generate": port}),
            patch.object(build, "prepare"),
            patch.object(build, "generate"),
            patch.object(build, "compile_game") as compile_game,
        ):
            build.main()
        compile_game.assert_not_called()
        self.assertEqual((generated / "assets/dosports.lst").read_bytes(), b"DATA.BIN\n")
        self.assertEqual((generated / "target.txt").read_text().strip(), port.TARGET)
        self.assertEqual({p.name for p in generated.iterdir()}, {"assets", "target.txt"})

    def test_verification_targets_are_opt_in(self):
        port = SimpleNamespace(TARGET="Angel2")
        self.enterContext(patch.dict(os.environ))
        self.enterContext(patch.dict(sys.modules, ziglang=SimpleNamespace(__file__=__file__)))
        configure = self.enterContext(patch.object(build, "configure"))
        run = self.enterContext(patch.object(subprocess, "run"))
        for flags, testing, coverage, extra in (
            (["--verify", "--coverage"], "ON", "ON", ["dos_verify"]),
            (["--verify"], "ON", "OFF", ["dos_verify"]),
            (["--test"], "OFF", "OFF", []),
            ([], "OFF", "OFF", []),
        ):
            argv = ["build.py", "angel2", "--game", str(build.ROOT), *flags]
            with self.subTest(flags=flags), patch.object(sys, "argv", argv):
                build.compile_game(build.arguments(), port, build.WORK)
                self.assertIn(f"-DBUILD_TESTING={testing}", configure.call_args.args)
                self.assertIn(f"-DDOS_COVERAGE={coverage}", configure.call_args.args)
                command = run.call_args.args[0]
                self.assertEqual(command[command.index("--target") + 1:], ["Angel2", *extra])

    def test_native_targets(self):
        for system, machine, target in (
            ("win32", "AMD64", "x86_64-windows-gnu"),
            ("linux", "aarch64", "aarch64-linux-gnu"),
            ("darwin", "arm64", "aarch64-macos"),
        ):
            with patch.object(sys, "platform", system), patch("platform.machine", return_value=machine):
                self.assertEqual(build.native_target(), target)

    def test_cross_build_rejects_host_tests_before_generation(self):
        target = next(t for t in build.TARGETS if t != build.native_target())
        for option in ("--test", "--verify", "--generate-only"):
            result = subprocess.run(
                [sys.executable, build.ROOT / "build.py", "angel2", "--game", build.ROOT,
                 "--target", target, option],
                capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertIn(option, result.stderr)


class CheckoutTests(unittest.TestCase):
    branch = "dos-recomp"

    def setUp(self):
        tmp = self.enterContext(tempfile.TemporaryDirectory(dir=build.WORK))
        self.upstream = Path(tmp) / "local origin"
        self.dest = Path(tmp) / "checkout"
        pygit2.init_repository(self.upstream, initial_head=self.branch).free()
        self.pin = self.commit(self.upstream, "pinned")
        self.later = self.commit(self.upstream, "later")
        self.checkout(self.pin)

    def commit(self, path, content):
        repo = pygit2.Repository(path)
        try:
            signature = pygit2.Signature("Test", "test@example.org")
            (path / "file").write_text(content)
            repo.index.add("file")
            repo.index.write()
            tree = repo.index.write_tree()
            parents = [] if repo.head_is_unborn else [repo.head.target]
            return repo.create_commit("HEAD", signature, signature, content, tree, parents)
        finally:
            repo.free()

    def checkout(self, revision, error=None):
        cmd = [sys.executable, build.ROOT / "cmake/checkout.py", self.upstream, self.branch,
               str(revision), self.dest]
        result = subprocess.run(cmd, env=dict(os.environ, PATH=""), capture_output=True, text=True)
        if error is None:
            self.assertEqual(result.returncode, 0, result.stderr)
        else:
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(error, result.stderr)

    def assert_checkout(self, revision, content, upstream=None):
        repo = pygit2.Repository(self.dest)
        try:
            self.assertEqual(repo.head.target, revision)
            self.assertEqual((self.dest / "file").read_text(), content)
            if upstream:
                self.assertEqual(repo.head.shorthand, self.branch)
                self.assertEqual(repo.branches[self.branch].upstream.target, upstream)
                self.assertFalse(repo.status())
        finally:
            repo.free()

    def test_upgrade_fetches_pin_and_reuses_cached_revisions_offline(self):
        self.assert_checkout(self.pin, "pinned", self.later)
        updated = self.commit(self.upstream, "updated")
        tip = self.commit(self.upstream, "newest")
        self.checkout(updated)
        self.assert_checkout(updated, "updated", tip)
        self.upstream.rename(self.upstream.with_name("offline"))
        self.checkout(self.pin)
        self.assert_checkout(self.pin, "pinned", tip)
        self.checkout(updated)
        self.assert_checkout(updated, "updated", tip)

    def test_local_edits_only_block_a_revision_change(self):
        (self.dest / "file").write_text("local edit")
        self.checkout(self.pin)
        self.checkout(self.later, error="local changes")
        self.assert_checkout(self.pin, "local edit")

    def test_untracked_files_block_update(self):
        extra = self.dest / "notes"
        extra.write_text("keep me")
        self.checkout(self.later, error="local changes")
        self.assert_checkout(self.pin, "pinned")
        self.assertEqual(extra.read_text(), "keep me")

    def test_local_commit_is_preserved(self):
        local = self.commit(self.dest, "unpublished")
        self.checkout(self.later, error="commits outside")
        self.assert_checkout(local, "unpublished", self.later)

    def test_missing_pin_leaves_checkout_intact(self):
        self.checkout("1" * 40, error="is not on origin/")
        self.assert_checkout(self.pin, "pinned", self.later)
