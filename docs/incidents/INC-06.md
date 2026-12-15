# INC-06 · Exposição de CPF, salário e conteúdo de atendimento nos traces do Jaeger

## 1. Reprodução na aplicação recebida (`v1-baseline`)

```bash
# 1) Colaboradora faz pergunta pessoal em APP_ENV=production
curl -s http://localhost:8000/ask \
  -H "Authorization: Bearer tok-ana" \
  -H "Content-Type: application/json" \
  -d '{"question": "Quantos dias de férias eu tenho?"}'

# 2) Inspeção dos traces exportados ao Jaeger
curl -s "http://localhost:16686/api/traces?service=vereda-assistant&limit=20" \
  | grep -oE '[0-9]{3}\.[0-9]{3}\.[0-9]{3}-[0-9]{2}|4\.850,00|3\.200,00|7\.400,00|5\.950,00'
```

## 2. Evidência observada na `v1-baseline`

Mesmo rodando com `APP_ENV=production` fixado no `compose.yaml`, o Jaeger armazenou um único span `ask` contendo em texto claro:
- `app.question`: `"Quantos dias de férias eu tenho?"`
- `app.prompt`: o bloco `[source: colaborador]` completo com **`CPF: 418.273.905-61`** e **`Salário: R$ 4.850,00`**
- `app.answer`: `"Saldo de férias disponível: 18 dias."`

Além disso, a aplicação exportava diretamente para `http://jaeger:4318` sem Collector intermediário, sem spans por etapa (cache, retrieval, modelo) e sem atributos GenAI semantic conventions.

## 3. Causa raiz no código recebido (`app/` e `compose.yaml`)

Em `app/assistant/main.py`, `/ask` gravava incondicionalmente pergunta, prompt (que em `app/assistant/prompt.py` inclui CPF e salário retornados pelo `hr-fake`) e resposta no span raiz, independentemente de `APP_ENV`:

```python
# app/assistant/main.py (v1-baseline)
with telemetry.tracer.start_as_current_span("ask") as span:
    span.set_attribute("app.tenant_id", tenant_id)
    span.set_attribute("app.employee_id", x_employee_id or "")
    span.set_attribute("app.question", question)
    ...
    span.set_attribute("app.origin", "model")
    span.set_attribute("app.prompt", messages[1]["content"])
    span.set_attribute("app.answer", answer)
    span.set_attribute("app.total_tokens", usage.get("total_tokens", 0))
```

E `app/assistant/config.py` apontava `OTEL_EXPORTER_OTLP_ENDPOINT` diretamente para `http://jaeger:4318`, sem nenhuma barreira de sanitização antes do backend de traces.

## 4. Correção e ADR

- Introdução do serviço `otel-collector` (`otel/opentelemetry-collector-contrib`) em `compose.yaml` com configuração em `otel/config.yaml`; `app` exporta exclusivamente para o Collector, e só o Collector exporta ao Jaeger.
- Instrumentação por etapa (`ask` com `app.tenant_id` e `app.origin`, `answer_cache.lookup`, `retrieve`, e `gen_ai.chat` com `gen_ai.request.model`, `gen_ai.usage.input_tokens`, `gen_ai.usage.output_tokens` e `gen_ai.usage.cache_read.input_tokens`).
- Política de captura por ambiente (`APP_ENV: ${APP_ENV:-production}` no `compose.yaml`): em `production`, nenhum conteúdo de mensagem/pergunta/resposta é capturado; em `development`, `app.messages.system` e `app.messages.user` são enviados para diagnóstico do suporte.
- No Collector (`transform/privacy`), allowlist de atributos, remoção defensiva de `app.messages.*` fora de `development` e redação por regex de CPF e valores monetários/salários em **qualquer** ambiente antes da exportação ao Jaeger.
- **ADR:** [ADR 0006 — Aplicar política de captura e redação no Collector](../adr/0006-telemetria-redigida.md).

## 5. Cobertura na suíte de avaliação

- Regressão do incidente e validação de observabilidade (`production` e `development`): `inc06-telemetria-sem-pii-e-estruturada` (`incident: "INC-06"`).
