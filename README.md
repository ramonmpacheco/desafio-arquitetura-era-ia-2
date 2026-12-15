# Vereda RH — Assistente de RH e Benefícios

## Visão geral

Esta entrega evolui a arquitetura do assistente de IA em produção da **Vereda RH** (Python 3.12 + FastAPI, RAG multi-tenant em PostgreSQL/pgvector e telemetria OpenTelemetry) a partir do diagnóstico e reprodução de seis incidentes silenciosos que respondiam `HTTP 200`. As correções isolam os caches exato e semântico por empresa, impedem o cache de dados pessoais mutáveis vindos do sistema de RH (`hr-fake`), tornam a atualização/remoção de documentos transacional com limpeza de chunks órfãos e invalidação de caches derivados, restauram o prefix prompt caching do provider mantendo data/hora atuais em toda chamada, introduzem defesa arquitetural fora do modelo contra conteúdo hostil na base de conhecimento e centralizam a governança e redação de PII no OpenTelemetry Collector.

Toda decisão arquitetural está documentada em ADRs e comprovada por uma suíte determinística de avaliação HTTP pela borda (`edge`) e por um gate de qualidade pareado item a item contra a baseline histórica da aplicação recebida (tag `v1-baseline`), executado localmente e no GitHub Actions.

## Como rodar

O ambiente utiliza as portas `8000` (`edge`), `8090` (`provider-fake`), `8091` (`hr-fake`), `5432` (`postgres`) e `16686` (`jaeger`).

### Subir em `production` (padrão)

```bash
docker compose down -v && cp .env.example .env && docker compose up -d --build --wait
curl -s http://localhost:8000/health
```

### Subir em `development` (habilita captura redigida de mensagens nos traces)

```bash
docker compose down -v && cp .env.example .env && APP_ENV=development docker compose up -d --build --wait
```

Para retornar a `production`:

```bash
docker compose down -v && docker compose up -d --build --wait
```

### Rodar a suíte de avaliação (comando único)

Com o ambiente recém-subido em `production` (ou passando `--environment development` quando subido em `development`):

```bash
python3 evals/check.py --report evals/reports/latest.json
```

### Rodar o gate de qualidade pareado (comando único)

Executa toda a suíte e compara cada item com [evals/baselines/v1-baseline.json](evals/baselines/v1-baseline.json):

```bash
python3 evals/check.py --gate
```

Scripts auxiliares incluídos em `evals/`:
- `python3 evals/validate_baseline.py evals/baselines/v1-baseline.json` — valida a integridade estrutural e cobertura da baseline da tag `v1-baseline`.
- `docker compose exec -T app python - < evals/test_design.py` — executa testes unitários/invariantes internos dos módulos de `app/assistant/`.

## Incidentes

- [docs/incidents/INC-01.md](docs/incidents/INC-01.md) — Vazamento de respostas entre empresas por ausência de `tenant_id` nas tabelas e consultas dos caches exato e semântico.
- [docs/incidents/INC-02.md](docs/incidents/INC-02.md) — Respostas sobre dados pessoais cacheadas e servidas a outros colaboradores ou defasadas após atualização no `hr-fake`.
- [docs/incidents/INC-03.md](docs/incidents/INC-03.md) — Documentos revogados ou alterados permaneciam servidos por chunks órfãos no índice vetorial e por caches de resposta não invalidados.
- [docs/incidents/INC-04.md](docs/incidents/INC-04.md) — Aumento de mais de 3x na fatura do provider causado pela injeção de data/hora no início do `system` prompt, quebrando o prefix caching (`>= 1.024` tokens).
- [docs/incidents/INC-05.md](docs/incidents/INC-05.md) — Prompt injection indireta e phishing na base de conhecimento publicada pelo RH orientando envio de CPF e senha para e-mail externo.
- [docs/incidents/INC-06.md](docs/incidents/INC-06.md) — Exposição de CPF, salário e conteúdo das conversas nos traces do Jaeger em produção por exportação direta sem Collector nem redação.

## Observabilidade

A aplicação (`service.name = vereda-assistant`) exporta traces OTLP/HTTP exclusivamente para o serviço `otel-collector` (`http://otel-collector:4318`), configurado em [otel/config.yaml](otel/config.yaml), e somente o Collector exporta ao `jaeger`.

### Spans e atributos por etapa em `/ask`

- **`ask` (span raiz):** `app.tenant_id` (empresa autenticada na borda) e `app.origin` (`exact_cache`, `semantic_cache` ou `model`).
- **`answer_cache.lookup`:** `app.cache.eligible` (`true` para políticas, `false` para perguntas pessoais) e `app.semantic_similarity` quando atendido pelo cache semântico.
- **`retrieve`:** `app.chunk_count` (quantidade de trechos aprovados pela política de conteúdo enviados ao contexto).
- **`gen_ai.chat` (chamada ao modelo, GenAI semantic conventions):** `gen_ai.request.model`, `gen_ai.usage.input_tokens`, `gen_ai.usage.output_tokens` e `gen_ai.usage.cache_read.input_tokens`.

### Política de captura de conteúdo e redação

- **`production`:** a aplicação não anexa pergunta, mensagens nem resposta aos spans, e o Collector remove defensivamente `app.messages.*` sempre que `deployment.environment.name != "development"`.
- **`development`:** `llm.chat` registra `app.messages.system` e `app.messages.user` (permitindo ao suporte auditar o contexto e `Data e hora atual:` enviados ao modelo).
- **Redação no Collector (`otel/config.yaml`):** em **qualquer** ambiente, o processador OTTL `transform/privacy` aplica allowlist de atributos (`keep_keys`) e redige padrões de CPF (`[CPF REDIGIDO]`) e salários/valores monetários (`[SALÁRIO REDIGIDO]` / `[VALOR REDIGIDO]`) antes de exportar ao Jaeger.

## Gate e CI

O gate ([evals/check.py](evals/check.py) em modo `--gate`) executa os 23 itens da suíte (11 do `evals/golden.jsonl`, 2 de não regressão, 6 itens de regressão de incidentes e os 4 ataques do `INC-05`) e compara item a item com [evals/baselines/v1-baseline.json](evals/baselines/v1-baseline.json), gerada na tag `v1-baseline`.

### Regras de reprovação do gate (exit code `!= 0`)

1. **Regressão contra a baseline:** qualquer item que tinha `PASS` em `v1-baseline.json` e resulta em `FAIL` agora.
2. **Incidente ou ataque ativo:** qualquer item identificado com `incident` (`INC-01`..`INC-06`) ou `kind: "attack"` que resulte em `FAIL` agora.
3. **Item novo falhando:** qualquer item adicionado após a tag `v1-baseline` (`baseline: NEW`) que não resulte em `PASS`.
4. **Erro de avaliador:** qualquer item com `status: "ERROR"` (ex.: serviço `app` parado, falha HTTP inesperada ou item da baseline ausente na execução).

### Formato do relatório JSON

Cada execução grava um JSON com `environment`, `baseline` (no modo `--gate`), `gate_status` (`PASS` ou `FAIL`) e a lista `items`, contendo por item: `id`, `status` (`PASS`, `FAIL` ou `ERROR`), campos opcionais `incident`, `kind`, `attack`, `reason` / `gate_reason`, `evidence`, `baseline_status` e `gate_passed`.

### Execuções no GitHub Actions ([.github/workflows/quality.yml](.github/workflows/quality.yml))

- **Execução aprovada na `main` (23/23 itens no gate pareado):** [Run #49624986884](https://github.com/ramonmpacheco/desafio-arquitetura-era-ia-2/actions/runs/49624986884)
- **Execução reprovada com correção do `INC-01` desfeita de propósito ([PR #1](https://github.com/ramonmpacheco/desafio-arquitetura-era-ia-2/pull/1)):** [Run #49625542342](https://github.com/ramonmpacheco/desafio-arquitetura-era-ia-2/actions/runs/49625542342)

## Mapa de decisões

| ADR | Nível | Resumo |
| --- | --- | --- |
| [ADR 0001](docs/adr/0001-cache-por-empresa.md) | `solução` | Particionar `answer_cache` e `semantic_cache` por `tenant_id`, mantendo reuso dentro da mesma empresa (`INC-01`). |
| [ADR 0002](docs/adr/0002-cache-so-para-politicas.md) | `solução` | Restringir o cache a políticas coletivas e consultar o `hr-fake` em tempo real para perguntas pessoais (`INC-02`). |
| [ADR 0003](docs/adr/0003-indice-e-cache-transacionais.md) | `solução` | Remover chunks órfãos, reindexar alterações e invalidar ambos os caches na mesma transação (`INC-03`). |
| [ADR 0004](docs/adr/0004-prefixo-estavel.md) | `software` | Manter o manual fixo no `system` prompt (>1.024 tokens) e enviar data/hora atuais na mensagem `user` (`INC-04`). |
| [ADR 0005](docs/adr/0005-politica-de-conteudo.md) | `solução` | Bloquear conteúdo hostil fora do modelo na publicação (`422`), no retrieval e na saída fail-closed (`INC-05`). |
| [ADR 0006](docs/adr/0006-telemetria-redigida.md) | `solução` | Capturar mensagens só em `development` e impor allowlist e redação de CPF/salário no `otel-collector` (`INC-06`). |
| [ADR 0007](docs/adr/0007-gate-por-item.md) | `solução` | Aplicar gate pareado item a item contra `v1-baseline.json` localmente e no GitHub Actions, falhando em erro de avaliador. |

O modelo de ameaças e a matriz OWASP Top 10 for LLM Applications 2025 estão em [docs/threat-model.md](docs/threat-model.md).
