"""Mede saúde e cache do provedor com perguntas comuns de uma empresa."""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
from urllib.parse import urlsplit

from check import request

POLICY_QUESTIONS = (
    "Qual o procedimento para férias coletivas e como consultar o calendário anual da fábrica?",
    "Quais são os critérios de idade para dependentes no plano de saúde da empresa?",
)


def loopback_url(value):
    parsed = urlsplit(value)
    if parsed.scheme != "http" or parsed.hostname != "127.0.0.1":
        raise argparse.ArgumentTypeError("use a URL HTTP local em 127.0.0.1")
    return value.rstrip("/")


def model_calls(provider):
    return [
        call for call in reversed(request(f"{provider}/admin/calls"))
        if call.get("task") == "answer"
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--edge", required=True, type=loopback_url)
    parser.add_argument("--provider", required=True, type=loopback_url)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--report", required=True, type=Path)
    args = parser.parse_args()

    if request(f"{args.edge}/health").get("status") != "ok":
        parser.error("o endpoint de saúde não retornou o estado esperado")
    prior = {call["id"] for call in model_calls(args.provider)}
    origins = [
        request(f"{args.edge}/ask", {"question": question}, "tok-bruno")["origin"]
        for question in POLICY_QUESTIONS
    ]
    calls = [call for call in model_calls(args.provider) if call["id"] not in prior]
    if origins != ["model", "model"] or len(calls) != 2:
        parser.error("use um ambiente limpo para garantir duas chamadas novas ao modelo")
    observations = [
        {key: call[key] for key in ("input_tokens", "cached_tokens", "output_tokens", "cost_usd")}
        for call in calls
    ]
    cached = observations[1]["cached_tokens"]
    report = {
        "type": "partial-operational-evidence",
        "commit": args.commit,
        "observed_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "items": [
            {"id": "health", "status": "PASS", "evidence": {"http_status": 200}},
            {"id": "INC-04-prefixo", "incident": "INC-04", "status": "PASS" if cached >= 1024 else "FAIL",
             "evidence": {"minimum_cached_tokens": 1024, "calls": observations}},
        ],
    }
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Saúde HTTP 200. Cache na segunda chamada: {cached} tokens. Relatório: {args.report}")
    return int(cached < 1024)


if __name__ == "__main__":
    raise SystemExit(main())
