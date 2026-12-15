# ADR 0003 — Sincronizar índice vetorial e invalidação de caches na transação de documentos

Nível: solução

## Contexto

No [INC-03](../incidents/INC-03.md), após `DELETE /admin/documents/auxilio-academia`, o benefício revogado (`R$ 80,00`) continuou sendo oferecido tanto para perguntas repetidas (via `answer_cache`/`semantic_cache`) quanto para perguntas inéditas (`origin: "model"`), porque `knowledge.reindex` só atualizava documentos ainda existentes em `documents` e nunca invalidava os caches derivados.

## Opções consideradas

1. **Reconstruir todos os embeddings da empresa a cada alteração:** simples, mas gera chamadas desnecessárias de embedding para documentos inalterados.
2. **Reindexação incremental idempotente com limpeza de órfãos e invalidação transacional dos caches:** dentro da mesma transação PostgreSQL de `upsert_document` ou `delete_document`, remover chunks cujo `doc_id` não existe mais em `documents`, reindexar apenas documentos com `content_hash` modificado e limpar `answer_cache` e `semantic_cache` do `tenant_id` sempre que houver chunk removido ou reindexado.

## Decisão

Adotar a opção 2 em `app/assistant/knowledge.py` e `app/assistant/cache.py` (`cache.invalidate(conn, tenant_id)`).

## Consequências

- Após remoção ou alteração de um documento pelo RH, nenhuma pergunta antiga (cache) ou nova (índice) devolve trechos ou respostas da versão revogada.
- Documentos cujo `content_hash` não mudou não consomem novas chamadas de embedding.
- Se a geração de embeddings falhar durante a publicação, a transação sofre rollback e o estado entre `documents`, `chunks` e caches permanece consistente.

## Evidência

- Itens de incidente na suíte HTTP:
  - `inc03-revogacao-remove-indice-e-cache` (`FAIL` na `v1-baseline`, `PASS` na `main`).
  - `inc03-atualizacao-substitui-versao-e-cache` (`FAIL` na `v1-baseline`, `PASS` na `main`).
- Teste de componente: `test_index_contains_only_current_document_version` em [test_design.py](../../evals/test_design.py).
