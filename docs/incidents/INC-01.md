# INC-01 · Isolar o cache por empresa

## Diagnóstico por leitura do código

A base de documentos já aplicava o filtro por empresa. O cache exato usava apenas a pergunta e o semântico procurava vizinhos em todo o índice de respostas.

## Correção

Usar chave composta de empresa e hash da pergunta no cache exato. Filtrar a empresa na consulta ao cache semântico e guardar a mesma empresa nas duas tabelas. [Implementação](../../app/assistant/cache.py), [ADR 0001](../adr/0001-cache-por-empresa.md).

## Verificação defensiva

[Filtro SQL e parâmetros por empresa](../../evals/test_design.py) e item `policy-shared-within-tenant` da [suíte HTTP](../../evals/check.py).
