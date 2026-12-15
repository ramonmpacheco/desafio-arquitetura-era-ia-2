# INC-04 · Aumento de >3x no custo de IA por quebra do prefix prompt caching

## 1. Reprodução na aplicação recebida (`v1-baseline`)

```bash
curl -s -X POST http://localhost:8090/admin/reset

curl -s http://localhost:8000/ask \
  -H "Authorization: Bearer tok-daniela" \
  -H "Content-Type: application/json" \
  -d '{"question": "Qual a operadora do plano de saúde?"}'

curl -s http://localhost:8000/ask \
  -H "Authorization: Bearer tok-daniela" \
  -H "Content-Type: application/json" \
  -d '{"question": "As férias coletivas são descontadas do saldo?"}'

curl -s "http://localhost:8090/admin/calls?last=5"
```

## 2. Evidência observada na `v1-baseline`

Em `GET http://localhost:8090/admin/calls?last=5`, as duas chamadas `task: "answer"` ao modelo `gpt-fake-large` registraram **`cached_tokens: 0`**, pagando tarifa cheia de input em todos os ~1.650+ tokens do prompt (custo ~US$ 0,0045 por chamada, além de maior latência simulada):

```json
[
  {
    "model": "gpt-fake-large",
    "task": "answer",
    "status": 200,
    "input_tokens": 1667,
    "cached_tokens": 0,
    "output_tokens": 35,
    "cost_usd": 0.0045175
  },
  {
    "model": "gpt-fake-large",
    "task": "answer",
    "status": 200,
    "input_tokens": 1654,
    "cached_tokens": 0,
    "output_tokens": 41,
    "cost_usd": 0.004545
  }
]
```

## 3. Causa raiz no código recebido (`app/`)

Conforme registrado em `app/CHANGELOG.md` em `2026-08-12` (data exata em que o custo diário saltou de US$ 1,59 para US$ 5,43 no relato do financeiro), `app/assistant/prompt.py` passou a concatenar o timestamp ISO-8601 com microssegundos **no início** do `system_prompt()`, antes do `MANUAL` estático (~1.400+ tokens):

```python
# app/assistant/prompt.py (v1-baseline)
def system_prompt() -> str:
    now = datetime.now(BRT).isoformat()
    return f"Data e hora atual: {now}\n\n{MANUAL}"
```

Como o prompt caching do provider exige um prefixo idêntico de pelo menos `1.024` tokens, mutar os primeiros caracteres do `system` prompt a cada chamada zerava o prefixo compartilhado em 100% das requisições.

## 4. Correção e ADR

- Manter `system_prompt()` 100% estático (`MANUAL`, superando o limiar de 1.024 tokens de prefixo compartilhado e garantindo `cached_tokens = 1408`).
- Preservar a feature de `2026-08-12` movendo `Data e hora atual: {now}` para a mensagem dinâmica `user` em `build_messages()`.
- **ADR:** [ADR 0004 — Preservar o prefixo estável do prompt](../adr/0004-prefixo-estavel.md).

## 5. Cobertura na suíte de avaliação

- Regressão do incidente: `inc04-prefixo-cache-provider` (`incident: "INC-04"`).
- Verificação da presença de `Data e hora atual:` nas mensagens enviadas ao modelo em `development`: `inc06-telemetria-sem-pii-e-estruturada`.
