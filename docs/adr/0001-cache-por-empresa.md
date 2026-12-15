# Isolar o cache por empresa

Nível: solução

## Contexto

A base de documentos já aplicava o filtro por empresa. O cache exato usava apenas a pergunta e o semântico procurava vizinhos em todo o índice de respostas. [INC-01](../incidents/INC-01.md).

## Opções consideradas

As opções foram remover o cache compartilhado ou delimitar seu reaproveitamento por empresa. Preservar o reaproveitamento mantém o benefício de custo.

## Decisão

Usar chave composta de empresa e hash da pergunta no cache exato. Filtrar a empresa na consulta ao cache semântico e guardar a mesma empresa nas duas tabelas.

## Consequências

A mesma política pode ser reaproveitada entre colaboradores da mesma empresa. O volume antigo de cache precisa ser substituído na demonstração.

## Evidência

[Filtro SQL e parâmetros por empresa](../../evals/test_design.py) e item `policy-shared-within-tenant` da [suíte HTTP](../../evals/check.py).
