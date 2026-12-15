"""Benchmark optional-library probes and the sshfs import (BUG-348).

cryptography 51 warns when asyncssh (sshfs's transport) touches DSA at import.
The benchmark conftest imported sshfs at collection to build skip marks, so
under ``filterwarnings = error`` one optional library's import-time warning
failed the whole suite. These tests pin the two halves of the fix: collection
imports none of the modules its probes name, and the sshfs target suppresses
only asyncssh's DSA warning at its own import site.
"""

from __future__ import annotations

import os
import subprocess
import sys
import textwrap
from pathlib import Path
from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from collections.abc import Iterator

_REPO = Path(__file__).resolve().parents[2]
_FAKES = ("sshfs", "asyncssh", "asyncssh.crypto", "asyncssh.crypto.misc", "bench_probe_raises")
_DSA_MSG = "DSA is deprecated and support will be removed in a future release."


def _write(root: Path, rel: str, body: str) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(textwrap.dedent(body), encoding="utf-8")


def _fake_sshfs_over_asyncssh(root: Path) -> None:
    """A fake sshfs whose import reaches a fake asyncssh that warns as cryptography 51 does."""
    _write(root, "sshfs/__init__.py", "import asyncssh\nMARK = 'fake-sshfs'\n")
    _write(root, "asyncssh/__init__.py", "from .crypto import misc\n")
    _write(root, "asyncssh/crypto/__init__.py", "")
    _write(root, "asyncssh/crypto/misc.py", f"import warnings\nwarnings.warn({_DSA_MSG!r}, UserWarning)\n")


@pytest.fixture
def fake_root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    """Prepend ``tmp_path`` to ``sys.path`` and keep the fake module names out of ``sys.modules``."""
    saved = {name: sys.modules.pop(name) for name in _FAKES if name in sys.modules}
    monkeypatch.syspath_prepend(str(tmp_path))
    yield tmp_path
    for name in _FAKES:
        sys.modules.pop(name, None)
    sys.modules.update(saved)


# Every module name `benchmarks/conftest.py` passes to `installed()`, as the file a
# fake that raises at import occupies. `azure` and `azure.storage` are namespace
# packages, so the fake joins them as a portion and shadows only the leaf.
# `installed()` imports a dotted name's parents, so moto's fake parents are empty
# and only its leaf raises.
_PROBED = (
    "s3fs/__init__.py",
    "azure/storage/filedatalake/__init__.py",
    "paramiko/__init__.py",
    "pyarrow/__init__.py",
    "boto3/__init__.py",
    "moto/moto_server/threaded_moto_server.py",
    "sshfs/__init__.py",
    "adlfs/__init__.py",
)


class TestCollectionImportsNoProbedModule:
    # docker mode calls every probe but `_moto_available`, which only moto mode calls.
    @pytest.mark.parametrize("infra", ["docker", "moto"])
    def test_collection_survives_a_raising_import_of_every_probed_module(self, tmp_path: Path, infra: str) -> None:
        """Generalises the CI failure: no probed module may be imported while collecting."""
        # The conftest implements a pytest-benchmark hook, so it cannot load without the plugin.
        pytest.importorskip("pytest_benchmark")
        for rel in _PROBED:
            _write(tmp_path, rel, f"raise RuntimeError('collection imported {rel}')\n")
        _write(tmp_path, "moto/__init__.py", "")
        _write(tmp_path, "moto/moto_server/__init__.py", "")
        # An inherited PYTEST_XDIST_WORKER makes pytest-benchmark in the child warn that
        # xdist is active, which filterwarnings = error turns into a failed run.
        env = {k: v for k, v in os.environ.items() if not k.startswith("PYTEST_XDIST_")}
        env["PYTHONPATH"] = os.pathsep.join([str(tmp_path), os.environ.get("PYTHONPATH", "")])
        cmd = [sys.executable, "-m", "pytest", "benchmarks/", "--collect-only", "-q", "-p", "no:cacheprovider"]
        proc = subprocess.run(
            [*cmd, "--infra", infra],
            cwd=_REPO,
            env=env,
            capture_output=True,
            text=True,
            timeout=300,
            check=False,
        )
        out = proc.stdout + proc.stderr
        assert "collection imported" not in out, out
        assert proc.returncode == 0, out
        assert "sftp-sshfs" in out
        assert "azure-adlfs" in out


class TestInstalled:
    def test_present_module_is_found_without_importing_it(self, fake_root: Path) -> None:
        from benchmarks._installed import installed

        _write(fake_root, "bench_probe_raises.py", "raise RuntimeError('imported')\n")
        assert installed("bench_probe_raises") is True
        assert "bench_probe_raises" not in sys.modules

    def test_absent_module_and_absent_parent_are_not_found(self) -> None:
        from benchmarks._installed import installed

        assert installed("bench_probe_no_such_module") is False
        assert installed("bench_probe_no_such_parent.child") is False

    def test_all_named_modules_must_be_present(self, fake_root: Path) -> None:
        from benchmarks._installed import installed

        _write(fake_root, "bench_probe_raises.py", "")
        assert installed("bench_probe_raises", "bench_probe_no_such_module") is False


class TestImportSshfs:
    def test_asyncssh_dsa_warning_is_suppressed(self, fake_root: Path) -> None:
        from benchmarks.targets._fsspec import import_sshfs

        _fake_sshfs_over_asyncssh(fake_root)
        assert import_sshfs().MARK == "fake-sshfs"

    def test_other_import_warnings_still_raise(self, fake_root: Path) -> None:
        """The suppression is scoped to asyncssh's DSA message, not every import warning."""
        from benchmarks.targets._fsspec import import_sshfs

        _write(fake_root, "sshfs/__init__.py", "import warnings\nwarnings.warn('unrelated', UserWarning)\n")
        with pytest.raises(UserWarning, match="unrelated"):
            import_sshfs()

    def test_dsa_message_from_another_module_still_raises(self, fake_root: Path) -> None:
        from benchmarks.targets._fsspec import import_sshfs

        _write(fake_root, "sshfs/__init__.py", f"import warnings\nwarnings.warn({_DSA_MSG!r}, UserWarning)\n")
        with pytest.raises(UserWarning, match="DSA is deprecated"):
            import_sshfs()
