# INC-04 · Preservar o prefixo estável do prompt

## Diagnóstico por leitura do código

A montagem antiga colocava data e hora antes das instruções fixas. O cache do provedor compara o prefixo de chamadas próximas.

## Correção

Manter o manual no início. Incluir a data e hora atuais na mensagem dinâmica em cada chamada ao modelo. [Implementação](../../app/assistant/prompt.py), [ADR 0004](../adr/0004-prefixo-estavel.md).

## Verificação defensiva

Item `INC-04-prefixo` no [relatório da suíte HTTP](../../evals/check.py).
