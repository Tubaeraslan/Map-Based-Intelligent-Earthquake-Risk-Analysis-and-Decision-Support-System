"""Prepare local datasets, PostGIS schemas, and seed data for first-time setup."""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import os
import secrets
import shutil
import subprocess
import sys
import time
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).resolve().parents[1]
BOOTSTRAP_ROOT = ROOT / "data/bootstrap"
RAW_OSM_ROOT = ROOT / "data/raw/osm/berre_2026-12-09"
SCHEMAS = (
    ROOT / "database/schema/001_neighborhoods.sql",
    ROOT / "database/schema/002_analysis_data.sql",
    ROOT / "database/schema/003_osm_layers.sql",
)


@dataclass(frozen=True)
class ArchiveBundle:
    asset: Path
    destination: Path
    sha256: str
    members: tuple[str, ...]


ARCHIVES = (
    ArchiveBundle(
        BOOTSTRAP_ROOT / "osm/uskudar/uskudar_osm_full.zip",
        RAW_OSM_ROOT / "uskudar",
        "db8cff0c3a3a67e1a89698b0d958cdf98794b6b14e8e504a320dbc0e631f71c7",
        (
            "EXTRACTION_STATUS.txt",
            "buildings_osm.geojson",
            "fire_stations_osm_3km.geojson",
            "hospitals_osm_3km.geojson",
            "manifest.json",
            "road_nodes_drive_osm_3km.geojson",
            "roads_drive_osm_3km.geojson",
        ),
    ),
    ArchiveBundle(
        BOOTSTRAP_ROOT / "osm/kadikoy_features_partial/kadikoy_osm_partial.zip",
        RAW_OSM_ROOT / "kadikoy_features_partial",
        "dbd0d4f242132550a82f616150e6c9d79afe240a09db808ce17823cc048d6416",
        (
            "EXTRACTION_STATUS.txt",
            "buildings_osm.geojson",
            "fire_stations_osm_3km.geojson",
            "hospitals_osm_3km.geojson",
        ),
    ),
    ArchiveBundle(
        BOOTSTRAP_ROOT / "osm/kadikoy_roads/kadikoy_roads.zip",
        RAW_OSM_ROOT / "kadikoy_roads",
        "c3ffd406d431ef3bd5cdbeab6c874edc7d6243e73e2c2ba7293394ef0f963719",
        (
            "road_nodes_drive_osm_2km.geojson",
            "roads_drive_osm_2km.geojson",
            "roads_only_manifest.json",
        ),
    ),
)

BOUNDARY_ASSET = BOOTSTRAP_ROOT / "neighborhoods_54.geojson"
BOUNDARY_SHA256 = "cabc0ee3c193159e930985ad8785c1f932413314f4290e8b2badc54a6ce36a87"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _verify_asset(path: Path, expected_sha256: str) -> None:
    if not path.is_file():
        raise FileNotFoundError(f"Bootstrap asset not found: {path}")
    actual_sha256 = _sha256(path)
    if actual_sha256 != expected_sha256:
        raise ValueError(
            f"SHA-256 mismatch for {path}: expected {expected_sha256}, got {actual_sha256}"
        )


def _ensure_local_env() -> None:
    env_path = ROOT / ".env"
    if not env_path.exists():
        template_path = ROOT / ".env.example"
        template = template_path.read_text(encoding="utf-8")
        placeholder = "POSTGRES_PASSWORD=change-this-local-password"
        if placeholder not in template:
            raise ValueError(f"Expected local password placeholder in {template_path}")
        local_env = template.replace(
            placeholder,
            f"POSTGRES_PASSWORD={secrets.token_urlsafe(32)}",
            1,
        )
        descriptor = os.open(
            env_path,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL,
            0o600,
        )
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            stream.write(local_env)
        print("Created a private local .env file; it is excluded from Git.", flush=True)

    password = None
    for line in env_path.read_text(encoding="utf-8").splitlines():
        key, separator, value = line.partition("=")
        if separator and key.strip() == "POSTGRES_PASSWORD":
            password = value.strip().strip("\"'")
            break
    if not password or password == "change-this-local-password":
        raise ValueError(
            "Set a non-placeholder POSTGRES_PASSWORD in .env before database setup"
        )


def _extract_osm_archives() -> None:
    for bundle in ARCHIVES:
        _verify_asset(bundle.asset, bundle.sha256)
        with zipfile.ZipFile(bundle.asset) as archive:
            names = archive.namelist()
            if len(names) != len(set(names)) or set(names) != set(bundle.members):
                raise ValueError(
                    f"Unexpected files in bootstrap archive {bundle.asset}"
                )
            bundle.destination.mkdir(parents=True, exist_ok=True)
            for name in bundle.members:
                if Path(name).name != name:
                    raise ValueError(f"Unsafe archive member path: {name!r}")
                destination = bundle.destination / name
                with archive.open(name) as source, destination.open("wb") as target:
                    shutil.copyfileobj(source, target)
        print(f"Verified and unpacked {bundle.asset.relative_to(ROOT)}", flush=True)


def _check_python_dependencies() -> None:
    missing = [
        module
        for module in ("psycopg", "dotenv")
        if importlib.util.find_spec(module) is None
    ]
    if missing:
        raise RuntimeError(
            "Missing Python dependencies. Run scripts/setup_local.sh to install them: "
            + ", ".join(missing)
        )


def _database_connection_settings() -> dict[str, object]:
    from dotenv import dotenv_values

    env = dotenv_values(ROOT / ".env")
    password = env.get("POSTGRES_PASSWORD")
    if not password or password == "change-this-local-password":
        raise ValueError("Set a local POSTGRES_PASSWORD in .env before database setup")
    return {
        "host": env.get("POSTGRES_HOST", "localhost"),
        "port": int(env.get("POSTGRES_PORT", "5432")),
        "dbname": env.get("POSTGRES_DB", "earthquake_risk"),
        "user": env.get("POSTGRES_USER", "tuba"),
        "password": password,
    }


def _run(command: list[str], *, input_text: Optional[str] = None) -> None:
    try:
        subprocess.run(
            command,
            cwd=ROOT,
            input=input_text,
            text=True,
            check=True,
        )
    except FileNotFoundError as exc:
        raise RuntimeError(
            f"Required command is unavailable: {command[0]}. "
            "Install and start Docker Desktop, then retry."
        ) from exc


def _start_database() -> None:
    import psycopg

    print("Starting local PostGIS container...", flush=True)
    _run(["docker", "compose", "up", "-d", "db"])

    connection_settings = _database_connection_settings()
    deadline = time.monotonic() + 120
    last_output = ""
    while time.monotonic() < deadline:
        try:
            with psycopg.connect(**connection_settings, connect_timeout=3) as connection:
                with connection.cursor() as cursor:
                    cursor.execute("SELECT 1")
                    cursor.fetchone()
            print("PostGIS is ready.", flush=True)
            return
        except psycopg.Error as exc:
            last_output = str(exc)
        time.sleep(2)
    raise TimeoutError(
        "PostGIS did not become ready within 120 seconds. "
        f"Last readiness check: {last_output}"
    )


def _apply_schemas() -> None:
    import psycopg

    with psycopg.connect(**_database_connection_settings()) as connection:
        with connection.cursor() as cursor:
            for schema_path in SCHEMAS:
                if not schema_path.is_file():
                    raise FileNotFoundError(f"Schema file not found: {schema_path}")
                print(f"Applying {schema_path.relative_to(ROOT)}...", flush=True)
                cursor.execute(schema_path.read_text(encoding="utf-8"))


def _import_data() -> None:
    print("Importing neighbourhood metrics and the 2019 scenario...", flush=True)
    _run([sys.executable, "database/import_data.py", "--apply"])
    print("Importing raw OSM layers...", flush=True)
    _run([sys.executable, "database/import_osm_layers.py", "--apply"])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--skip-docker-start",
        action="store_true",
        help="Use an already running local database instead of starting Compose",
    )
    args = parser.parse_args()

    _ensure_local_env()
    _verify_asset(BOUNDARY_ASSET, BOUNDARY_SHA256)
    _extract_osm_archives()
    _check_python_dependencies()
    if not args.skip_docker_start:
        _start_database()
    _apply_schemas()
    _import_data()
    print("Local database setup completed successfully.", flush=True)


if __name__ == "__main__":
    main()
