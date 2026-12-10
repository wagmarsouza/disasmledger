from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path


RECORD_RE = re.compile(r"(?ms)^### Record `([^`]+)`\s*$\n(.*?)(?=^### |^## |\Z)")
FORBIDDEN_HISTORY_RE = re.compile(r"(?im)^#{2,4}\s+.*(?:hist[oó]rico|activity log|wake log)")
REQUIRED_LEDGER_COLUMNS = (
    "target", "record_id", "state", "kind", "start", "size", "grade",
    "name", "claim", "evidence", "next_test",
)
VALID_STATES = {"SUSPECTED", "CONSOLIDATED", "RETRACTED"}


def validate(path: Path) -> dict[str, object]:
    text = path.read_text(encoding="utf-8")
    errors: list[str] = []
    ledger_path = path.with_suffix(".tsv")
    ledger_rows: list[dict[str, str]] = []
    records = RECORD_RE.findall(text)
    if not records:
        errors.append("mapa sem registros técnicos '### Record' por endereço/unidade")
    if FORBIDDEN_HISTORY_RE.search(text):
        errors.append("mapa contém seção de histórico/atividade; use memórias e digests")
    if "## Build and link recipe" not in text and "## Como recompilar" not in text:
        errors.append("mapa sem receita de build/link")
    if "## Shared ABI and type model" not in text and "## Modelo de tipos" not in text:
        errors.append("mapa sem modelo ABI/tipos")

    required = ("Raw bytes:", "Byte-range SHA-256:", "Evidence state:")
    for record_id, body in records:
        missing = [field for field in required if field not in body]
        if missing:
            errors.append(f"registro {record_id} sem: {', '.join(missing)}")

    if not ledger_path.is_file():
        errors.append(f"TSV irmão obrigatório ausente: {ledger_path}")
    else:
        try:
            with ledger_path.open("r", encoding="utf-8-sig", newline="") as stream:
                reader = csv.DictReader(stream, delimiter="\t")
                columns = tuple(reader.fieldnames or ())
                missing_columns = [column for column in REQUIRED_LEDGER_COLUMNS if column not in columns]
                if missing_columns:
                    errors.append(f"TSV sem colunas obrigatórias: {', '.join(missing_columns)}")
                ledger_rows = list(reader)
        except (OSError, UnicodeError, csv.Error) as exc:
            errors.append(f"TSV inválido: {exc}")

    seen: set[tuple[str, str]] = set()
    rendered_ids = {record_id for record_id, _ in records}
    for number, row in enumerate(ledger_rows, start=2):
        key = (row.get("target", "").strip(), row.get("record_id", "").strip())
        if not all(key):
            errors.append(f"TSV linha {number} sem target/record_id")
            continue
        if key in seen:
            errors.append(f"TSV chave duplicada: {key[0]}/{key[1]}")
        seen.add(key)
        state = row.get("state", "").strip().upper()
        if state not in VALID_STATES:
            errors.append(f"TSV linha {number} com state inválido: {state or '<vazio>'}")
        if key[1] not in rendered_ids:
            errors.append(f"TSV registro não renderizado no Markdown: {key[0]}/{key[1]}")
        else:
            matching_bodies = [
                body for record_id, body in records
                if record_id == key[1] and f"Target: `{key[0]}`" in body
            ]
            if not matching_bodies:
                errors.append(f"TSV registro sem target correspondente no Markdown: {key[0]}/{key[1]}")
            elif not any(f"Evidence state: `{state}`" in body for body in matching_bodies):
                errors.append(f"estado divergente entre TSV e Markdown: {key[0]}/{key[1]}")

    return {
        "format": "decompile-technical-map-validation-v2",
        "ok": not errors,
        "map": str(path.resolve()),
        "ledger": str(ledger_path.resolve()),
        "ledger_rows": len(ledger_rows),
        "records": len(records),
        "errors": errors,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate the self-sufficient technical-map contract.")
    parser.add_argument("--map", required=True, dest="map_path", type=Path)
    args = parser.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    result = validate(args.map_path.resolve())
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
