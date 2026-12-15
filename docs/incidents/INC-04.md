# INC-04 · Preservar o prefixo estável do prompt

## Diagnóstico por leitura do código

A montagem antiga colocava data e hora antes das instruções fixas. O cache do provedor compara o prefixo de chamadas próximas.

## Correção

Manter o manual no início. Incluir a data e hora atuais na mensagem dinâmica em cada chamada ao modelo. [Implementação](../../app/assistant/prompt.py), [ADR 0004](../adr/0004-prefixo-estavel.md).

## Verificação defensiva

Item `INC-04-prefixo` no [relatório da suíte HTTP](../../evals/check.py).

## Medição na versão original

Os dois ambientes responderam HTTP 200. A segunda chamada na versão original registrou 0 tokens reaproveitados e custo simulado de US$ 0,0045175. Na corrigida, o provedor registrou 1.408 tokens reaproveitados e custo de US$ 0,0013495 para a mesma pergunta. [Original](../../evals/baselines/original-operational-evidence.json), [corrigida](../../evals/baselines/corrected-operational-evidence.json).
