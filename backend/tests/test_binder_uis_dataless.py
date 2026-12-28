"""Dataless iCloud Vault files must materialise+retry, never 500."""
import errno
from pathlib import Path
from unittest.mock import patch

from app.api import binder_uis_api as m


def test_read_retries_after_edeadlk(tmp_path):
    f = tmp_path / "week.md"; f.write_text("hello")
    real = Path.read_text; calls = {"n": 0}
    def flaky(self, *a, **k):
        calls["n"] += 1
        if calls["n"] == 1:
            raise OSError(errno.EDEADLK, "Resource deadlock avoided")
        return open(self).read()
    with patch.object(Path, "read_text", flaky), patch.object(m, "_materialise") as mat, patch.object(m.time, "sleep", lambda *_: None):
        assert m._read(f) == "hello"
    assert mat.called

def test_write_retries_after_edeadlk(tmp_path):
    f = tmp_path / "week.md"; real = Path.write_text; calls = {"n": 0}
    def flaky(self, *a, **k):
        calls["n"] += 1
        if calls["n"] == 1:
            raise OSError(errno.EDEADLK, "Resource deadlock avoided")
        open(self,"w").write(a[0])
    with patch.object(Path, "write_text", flaky), patch.object(m, "_materialise"), patch.object(m.time, "sleep", lambda *_: None):
        m._write(f, "dinners")
    assert f.read_text() == "dinners"
