import json
import tempfile
from pathlib import Path

import pytest

from chaoscraft.data.loader import load_affixes


def test_load_sample():
    # The sample file is in src/chaoscraft/data/affixes/poe2_sample.json
    # We expect it to be loaded correctly by default
    affixes = load_affixes()
    assert len(affixes) > 0
    # Check that the first element has the required structure instead of a hardcoded ID
    first_affix = affixes[0]
    assert "id" in first_affix
    assert "text" in first_affix
    assert "type" in first_affix

def test_load_invalid_json():
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir) / "invalid.json"
        # Missing "text" field in one of the affixes
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump({
                "affixes": [
                    {"id": "1", "type": "prefix"} 
                ]
            }, f)
        
        with pytest.raises(ValueError):
            load_affixes(tmp_path)

def test_load_affixes_external(tmp_path, monkeypatch):
    # 1. Setup: Create a dummy external file
    external_file = tmp_path / "poe2_current.json"
    dummy_data = {"affixes": [{"id": "test", "text": "Test Affix", "type": "prefix"}]}
    with open(external_file, "w", encoding="utf-8") as f:
        json.dump(dummy_data, f)

    # 2. Patch get_user_affix_path in loader module to return our tmp file
    monkeypatch.setattr("chaoscraft.data.loader.get_user_affix_path", lambda: external_file)

    # 3. Test loading from external file
    affixes = load_affixes()
    assert len(affixes) == 1
    assert affixes[0]["id"] == "test"

    # 4. Test fallback when external file is missing
    monkeypatch.setattr("chaoscraft.data.loader.get_user_affix_path", lambda: tmp_path / "non_existent.json")
    affixes = load_affixes()
    assert len(affixes) > 0  # Should fall back to bundled/sample
