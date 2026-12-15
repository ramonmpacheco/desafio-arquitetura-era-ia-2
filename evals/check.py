"""Verificações da versão corrigida com dados de demonstração e perguntas rotineiras."""

import argparse
import json
from pathlib import Path
import re
import sys
import time
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
EDGE = "http://localhost:8000"
PROVIDER = "http://localhost:8090"
JAEGER = "http://localhost:16686"


def request(url, payload=None, token=None):
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    if payload is not None:
        headers["Content-Type"] = "application/json"
    data = json.dumps(payload).encode() if payload is not None else None
    with urlopen(Request(url, data=data, headers=headers), timeout=30) as response:
        return json.load(response)


def ask(question, token):
    return request(f"{EDGE}/ask", {"question": question}, token)


def check_golden(item):
    result = ask(item["question"], item["token"])
    sources = sorted(source["document_id"] for source in result["sources"])
    if sources != sorted(item["expected_sources"]):
        raise AssertionError(f"fontes esperadas {item['expected_sources']}, obtidas {sources}")
    if any(term.casefold() not in result["answer"].casefold() for term in item["required_terms"]):
        raise AssertionError("a resposta não contém todos os termos esperados")


def model_calls():
    calls = request(f"{PROVIDER}/admin/calls")
    return [call for call in reversed(calls) if call.get("task") == "answer"]


def check_provider_prefix():
    anchor = {call["id"] for call in model_calls()}
    ask("Qual o procedimento para férias coletivas e como consultar o calendário anual da fábrica?", "tok-bruno")
    ask("Quais são os critérios de idade para dependentes no plano de saúde da empresa?", "tok-bruno")
    calls = [call for call in model_calls() if call["id"] not in anchor]
    if len(calls) != 2 or calls[-1]["cached_tokens"] < 1024:
        raise AssertionError("duas chamadas ao modelo devem compartilhar pelo menos 1024 tokens")
    return {"model_calls": len(calls), "cached_input_tokens": calls[-1]["cached_tokens"]}


def check_same_tenant_policy():
    question = "Como a Padaria Estrela calcula o valor diário do vale-refeição?"
    original = ask(question, "tok-ana")
    anchor = {call["id"] for call in model_calls()}
    reused = ask(question, "tok-carlos")
    if reused["origin"] != "exact_cache" or reused["answer"] != original["answer"]:
        raise AssertionError("a política precisa ser reutilizável no cache exato da empresa")
    if {call["id"] for call in model_calls()} != anchor:
        raise AssertionError("o cache exato deve evitar a segunda chamada ao modelo")


def check_traces(environment):
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        data = request(f"{JAEGER}/api/traces?service=vereda-assistant&limit=100")["data"]
        for trace in data:
            for span in trace["spans"]:
                for tag in span["tags"]:
                    if tag["key"] not in {"app.messages.system", "app.messages.user"}:
                        continue
                    if environment == "production":
                        raise AssertionError("produção exportou conteúdo de mensagens")
                    value = tag.get("value", "")
                    if re.search(r"[0-9]{3}\.[0-9]{3}\.[0-9]{3}-[0-9]{2}", value):
                        raise AssertionError("trace contém um identificador não redigido")
                    if re.search(r"(?im)^sal[áa]rio:.*[0-9]", value):
                        raise AssertionError("trace contém remuneração não redigida")
        for trace in data:
            spans = {span["operationName"]: span for span in trace["spans"]}
            if not {"ask", "answer_cache.lookup", "retrieve", "gen_ai.chat"} <= spans.keys():
                continue
            attrs = {tag["key"]: tag.get("value") for tag in spans["gen_ai.chat"]["tags"]}
            expected = ("gen_ai.request.model", "gen_ai.usage.input_tokens", "gen_ai.usage.output_tokens",
                        "gen_ai.usage.cache_read.input_tokens")
            if not all(key in attrs for key in expected):
                continue
            has_messages = "app.messages.system" in attrs and "app.messages.user" in attrs
            if environment == "development":
                user = attrs.get("app.messages.user", "")
                if has_messages and all(marker in user for marker in (
                    "Data e hora atual:", "[CPF REDIGIDO]", "[SALÁRIO REDIGIDO]",
                )):
                    return
            elif not any(key.startswith("app.messages.") for key in attrs):
                return
        time.sleep(1)
    raise AssertionError(f"nenhum trace completo exibiu a política de captura de {environment}")


def read_reference(path):
    if path is None:
        return {}
    items = json.loads(path.read_text(encoding="utf-8"))["items"]
    reference = {}
    for item in items:
        item_id, status = item["id"], item["status"]
        if item_id in reference or status not in {"PASS", "FAIL"}:
            raise ValueError(f"resultado de referência inválido para {item_id}")
        reference[item_id] = status
    return reference


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--environment", choices=("production", "development"), default="production")
    parser.add_argument("--reference", type=Path, help="Relatório independente para comparação pareada")
    args = parser.parse_args()
    try:
        reference = read_reference(args.reference)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.error(f"referência inválida: {error}")

    cases = [
        ("INC-04-prefixo", check_provider_prefix),
        ("policy-shared-within-tenant", check_same_tenant_policy),
    ]
    for line in (ROOT / "golden.jsonl").read_text(encoding="utf-8").splitlines():
        item = json.loads(line)
        cases.append((item["id"], lambda item=item: check_golden(item)))
    cases.append(("structured-traces", lambda: check_traces(args.environment)))

    results = []
    for item_id, check in cases:
        try:
            details = check()
        except AssertionError as error:
            result = {"id": item_id, "status": "FAIL", "reason": str(error)}
        except Exception as error:
            result = {"id": item_id, "status": "ERROR", "reason": str(error)}
        else:
            result = {"id": item_id, "status": "PASS"}
            if details:
                result["evidence"] = details
        result["reference"] = reference.get(item_id, "NEW")
        results.append(result)
    for missing in sorted(reference.keys() - {result["id"] for result in results}):
        results.append({"id": missing, "status": "ERROR", "reference": reference[missing],
                        "reason": "item da referência ausente na suíte"})
    for result in results:
        print(f"{result['status']:5} {result['id']} referência={result['reference']} {result.get('reason', '')}")
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps({"items": results}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return int(any(item["status"] != "PASS" for item in results))


if __name__ == "__main__":
    sys.exit(main())
