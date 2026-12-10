from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path


BAR_RE = re.compile(r"[█▒]{30}\s+\d+,\d%\s+\(\d+/\d+\)")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest().upper()


def validate(project: Path, wake: int, map_path: Path) -> dict[str, object]:
    project = project.resolve()
    wake_id = f"{wake:04d}"
    memory_dir = project / "Memoria"
    memories = sorted(memory_dir.glob(f"wake_{wake_id}*.md"), key=lambda path: path.stat().st_mtime)
    census = memory_dir / "Censo" / f"censo_wake_{wake_id}.md"
    map_path = map_path.resolve()
    errors: list[str] = []

    if not memories:
        errors.append(f"memoria wake_{wake_id} ausente")
    if not census.is_file():
        errors.append(f"censo ausente: {census}")
    if not map_path.is_file():
        errors.append(f"mapa ausente: {map_path}")

    bars: list[str] = []
    if census.is_file():
        text = census.read_text(encoding="utf-8")
        bars = BAR_RE.findall(text)
        if not bars:
            errors.append("censo sem barra ASCII/Unicode válida de largura 30")
        if "cobertura funcional" not in text.casefold():
            errors.append("censo não declara cobertura funcional ou sua indeterminação")

    return {
        "format": "wake-census-validation-v1",
        "ok": not errors,
        "wake": wake,
        "project": str(project),
        "memory": str(memories[-1]) if memories else None,
        "census": str(census),
        "map": str(map_path),
        "bars": bars,
        "hashes": {
            "memory": sha256(memories[-1]) if memories else None,
            "census": sha256(census) if census.is_file() else None,
            "map": sha256(map_path) if map_path.is_file() else None,
        },
        "errors": errors,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate mandatory per-wake census artifacts.")
    parser.add_argument("--project", required=True, type=Path)
    parser.add_argument("--wake", required=True, type=int)
    parser.add_argument("--map", required=True, dest="map_path", type=Path)
    args = parser.parse_args()

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    result = validate(args.project, args.wake, args.map_path)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
