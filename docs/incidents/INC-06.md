# INC-06 · Aplicar política de captura e redação no Collector

## Diagnóstico por leitura do código

A versão inicial enviava pergunta, prompt e resposta diretamente ao backend de traces.

## Correção

Capturar mensagens apenas em desenvolvimento. Exportar spans por etapa para o Collector, que aplica lista de atributos permitidos e redação antes do Jaeger. [Implementação](../../app/assistant/llm.py), [ADR 0006](../adr/0006-telemetria-redigida.md).

## Verificação defensiva

Item `structured-traces` na [suíte HTTP](../../evals/check.py) em produção e desenvolvimento.
