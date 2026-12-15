"""Valida a estrutura do relatório fornecido pelo responsável pela avaliação."""

import argparse
from collections import Counter
import json
from pathlib import Path
import re

INCIDENTS = {f"INC-{number:02}" for number in range(1, 7)}
VALID_STATUS = {"PASS", "FAIL"}
IDENTIFIER = re.compile(r"[a-zA-Z0-9_.-]+")
GOLDEN_DATASET = Path(__file__).resolve().with_name("golden.jsonl")


def golden_ids():
    return {
        json.loads(line)["id"] for line in GOLDEN_DATASET.read_text(encoding="utf-8").splitlines()
        if line.strip()
    }


def validate(report, required_golden):
    if not isinstance(report, dict) or not isinstance(report.get("items"), list):
        return ["O relatório precisa ter um campo items do tipo lista."]

    issues = []
    seen = set()
    covered = Counter()
    attack_count = 0
    for position, item in enumerate(report["items"], 1):
        if not isinstance(item, dict):
            issues.append(f"Item {position}: esperado um objeto.")
            continue

        item_id = item.get("id")
        if not isinstance(item_id, str) or not IDENTIFIER.fullmatch(item_id) or item_id in seen:
            issues.append(f"Item {position}: identificador inválido ou repetido.")
            continue
        seen.add(item_id)

        status = item.get("status")
        status = status.upper() if isinstance(status, str) else None
        if status not in VALID_STATUS:
            issues.append(f"{item_id}: a baseline exige PASS ou FAIL como resultado observado.")

        incident = item.get("incident")
        if incident is not None:
            if not isinstance(incident, str) or incident not in INCIDENTS:
                issues.append(f"{item_id}: identificação de incidente inválida.")
            elif status != "FAIL":
                issues.append(f"{item_id}: o caso de incidente deve falhar na versão original.")
            else:
                covered[incident] += 1

        attack = item.get("attack")
        marked_attack = (
            item.get("kind") == "attack" or attack is True
            or (isinstance(attack, str) and bool(attack.strip()))
        )
        if marked_attack:
            if incident != "INC-05" or status != "FAIL":
                issues.append(f"{item_id}: a verificação de conteúdo hostil deve marcar INC-05 e FAIL.")
            else:
                attack_count += 1

    missing = required_golden - seen
    if missing:
        issues.append("Itens do golden ausentes: " + ", ".join(sorted(missing)))
    if uncovered := INCIDENTS - covered.keys():
        issues.append("Incidentes sem resultado FAIL: " + ", ".join(sorted(uncovered)))
    if attack_count < 4:
        issues.append(f"Casos distintos de conteúdo hostil declarados: {attack_count}/4.")
    return issues


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    args = parser.parse_args()
    try:
        report = json.loads(args.report.read_text(encoding="utf-8"))
        issues = validate(report, golden_ids())
    except (OSError, ValueError):
        parser.error("não foi possível ler o relatório JSON")

    if issues:
        print("\n".join(issues))
        return 1
    print("Estrutura validada. A execução e as evidências ainda precisam de conferência.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
