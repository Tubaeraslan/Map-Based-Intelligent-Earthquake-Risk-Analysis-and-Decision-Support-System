import hashlib
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from database import setup_local


def test_missing_local_env_is_created_with_private_random_password(tmp_path, monkeypatch):
    monkeypatch.setattr(setup_local, "ROOT", tmp_path)
    (tmp_path / ".env.example").write_text(
        "POSTGRES_PASSWORD=change-this-local-password\n",
        encoding="utf-8",
    )

    setup_local._ensure_local_env()
    env_path = tmp_path / ".env"
    first_content = env_path.read_text(encoding="utf-8")

    assert "change-this-local-password" not in first_content
    assert "POSTGRES_PASSWORD=" in first_content
    assert env_path.stat().st_mode & 0o777 == 0o600

    setup_local._ensure_local_env()
    assert env_path.read_text(encoding="utf-8") == first_content


def test_verify_asset_rejects_a_sha256_mismatch(tmp_path):
    asset = tmp_path / "asset.zip"
    asset.write_bytes(b"test asset")

    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        setup_local._verify_asset(asset, hashlib.sha256(b"different").hexdigest())
