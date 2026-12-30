import os
import stat

import pytest

from codex.scripts import import_public_datasets as importer


@pytest.mark.skipif(os.name != "posix", reason="POSIX mode bits")
def test_public_import_is_private(tmp_path, monkeypatch):
    source = [{"title": f"contract {n}", "context": f"clause {n}",
               "question": "Find the clause", "answers": {"text": [f"clause {n}"]}}
              for n in range(50)]
    monkeypatch.setattr(importer, "checked_download", lambda _: [])
    monkeypatch.setattr(importer, "cuad_source", lambda _: iter(source))
    output = tmp_path / "import"
    importer.build(output, "cuad")
    assert stat.S_IMODE(output.stat().st_mode) == 0o700
    assert all(stat.S_IMODE(path.stat().st_mode) == 0o600 for path in output.iterdir())
