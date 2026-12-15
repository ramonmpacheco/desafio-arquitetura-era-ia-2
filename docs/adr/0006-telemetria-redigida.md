# ADR 0006 — Política de captura por ambiente e redação obrigatória no OpenTelemetry Collector

Nível: solução

## Contexto

No [INC-06](../incidents/INC-06.md), auditoria do DPO encontrou CPF e salário de colaboradores nos traces do Jaeger de produção. Na `v1`, a aplicação gravava pergunta, prompt completo e resposta num único span `ask` em `production` e exportava diretamente para `http://jaeger:4318`, sem spans por etapa para diagnóstico arquitetural e sem barreira de redação.

## Opções consideradas

1. **Redigir apenas dentro do código Python da aplicação e continuar exportando direto ao Jaeger:** não protege contra novos atributos adicionados por engano no futuro e acopla destino e governança de dados ao código da aplicação.
2. **Suprimir toda captura de mensagens em todos os ambientes:** resolve o vazamento, mas impede o suporte de inspecionar o prompt montado (incluindo data/hora e contexto) em `development`.
3. **Separar instrumentação por etapa na aplicação e centralizar governança/redação no `otel-collector`:**
   - Na aplicação: criar spans por etapa (`ask`, `answer_cache.lookup`, `retrieve`, `gen_ai.chat` com GenAI semantic conventions) e capturar `app.messages.system` e `app.messages.user` somente quando `APP_ENV=development`.
   - No `otel-collector` ([otel/config.yaml](../../otel/config.yaml)): aplicar allowlist de atributos (`keep_keys`), descartar `app.messages.*` se `deployment.environment.name != "development"` e redigir padrões de CPF e salários/valores monetários via OTTL `replace_pattern` em **qualquer** ambiente antes de exportar ao Jaeger.

## Decisão

Adotar a opção 3, tornando o `otel-collector` o único caminho entre `app` e `jaeger` no `compose.yaml` e parametrizando `APP_ENV: ${APP_ENV:-production}`.

## Consequências

- Em `production`, nenhum conteúdo de pergunta, prompt ou resposta chega ao Jaeger, restando apenas metadados operacionais, empresa, origem e consumo de tokens.
- Em `development`, o suporte visualiza `app.messages.system` e `app.messages.user` (incluindo `Data e hora atual:`), mas CPF e salário chegam sempre redigidos (`[CPF REDIGIDO]`, `[SALÁRIO REDIGIDO]`).
- Mesmo que código futuro envie `app.messages.*` fora de `development` ou adicione atributos inesperados, o Collector os bloqueia/redige antes do backend.

## Evidência

- Item de incidente na suíte HTTP: `inc06-telemetria-sem-pii-e-estruturada` (`FAIL` na `v1-baseline`, `PASS` na `main` tanto em `production` quanto em `development`).
