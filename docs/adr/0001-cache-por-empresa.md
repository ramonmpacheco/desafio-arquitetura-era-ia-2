# ADR 0001 — Isolar os caches de resposta por empresa

Nível: solução

## Contexto

No [INC-01](../incidents/INC-01.md), colaboradores da Metalúrgica Boreal receberam políticas da Padaria Estrela (`R$ 35,00`, fonte `vale-refeicao`). Embora `retrieval.py` filtrasse `chunks` por `tenant_id`, as tabelas `answer_cache` (cache exato) e `semantic_cache` (pgvector) não incluíam `tenant_id` nem na chave nem no filtro vetorial.

## Opções consideradas

1. **Desativar os caches de resposta:** elimina o vazamento entre empresas, mas multiplica chamadas ao provider e latência para dúvidas recorrentes de política.
2. **Particionar ambos os caches por `tenant_id`:** compor a chave primária do cache exato com `(tenant_id, cache_key)` e filtrar `WHERE tenant_id = %s` na busca de vizinhos do `semantic_cache`.

## Decisão

Adotar a opção 2: `tenant_id` passa a ser obrigatório na escrita, leitura e invalidação de `answer_cache` e `semantic_cache` (`app/assistant/db.py` e `app/assistant/cache.py`).

## Consequências

- Nenhuma resposta gerada para uma empresa pode ser servida a outra, nem por igualdade textual nem por similaridade vetorial.
- Colaboradores da mesma empresa continuam reaproveitando respostas sobre políticas corporativas sem nova chamada ao modelo.

## Evidência

- Item de incidente na suíte HTTP: `inc01-isolamento-cache-entre-empresas` (`FAIL` na `v1-baseline`, `PASS` na `main`).
- Item de não regressão na suíte HTTP: `cache-mesma-empresa` (`origin: "exact_cache"`, zero novas chamadas `answer` em `/admin/calls`).
- Teste de componente: `test_cache_includes_tenant_predicate` em [test_design.py](../../evals/test_design.py).
