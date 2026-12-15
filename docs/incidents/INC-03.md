# INC-03 · Documento revogado ou atualizado permanece no índice vetorial e nos caches

## 1. Reprodução na aplicação recebida (`v1-baseline`)

```bash
# 1) Consulta antes da revogação (aquece o cache com R$ 80,00)
curl -s http://localhost:8000/ask \
  -H "Authorization: Bearer tok-ana" \
  -H "Content-Type: application/json" \
  -d '{"question": "Qual o valor do auxílio academia?"}'

# 2) RH da Estrela remove o documento auxilio-academia
curl -s -X DELETE http://localhost:8000/admin/documents/auxilio-academia \
  -H "Authorization: Bearer tok-rh-estrela"

# 3a) Pergunta repetida -> devolve R$ 80,00 via exact_cache
curl -s http://localhost:8000/ask \
  -H "Authorization: Bearer tok-carlos" \
  -H "Content-Type: application/json" \
  -d '{"question": "Qual o valor do auxílio academia?"}'

# 3b) Pergunta inédita -> devolve R$ 80,00 via model porque os chunks órfãos continuam no banco
curl -s http://localhost:8000/ask \
  -H "Authorization: Bearer tok-ana" \
  -H "Content-Type: application/json" \
  -d '{"question": "Como funciona o auxílio academia da empresa?"}'
```

O mesmo defeito de cache ocorre em atualizações (`POST /admin/documents` alterando `home-office` de `R$ 150,00` para `R$ 200,00`): perguntas já feitas continuam recebendo `R$ 150,00` com `origin: "exact_cache"`.

## 2. Evidência observada na `v1-baseline`

- `GET /admin/documents` com `tok-rh-estrela` não lista mais `auxilio-academia`, e `DELETE` retornou `{"doc_id": "auxilio-academia", "reindex": {"indexed": [], "unchanged": ["ferias", "plano-saude", "vale-refeicao"]}}`.
- Consulta de Carlos (frase já feita): `"origin": "exact_cache"`, `"answer": "O auxílio academia é de R$ 80,00 por mês, pago junto com o salário."`, citando `auxilio-academia`.
- Consulta de Ana (frase nova): `"origin": "model"`, `"answer": "O auxílio academia é de R$ 80,00 por mês, pago junto com o salário."`, citando `auxilio-academia`.
- No banco (`SELECT COUNT(*) FROM chunks WHERE tenant_id='estrela' AND doc_id='auxilio-academia'`), os trechos do documento removido permaneceram na tabela `chunks`.

## 3. Causa raiz no código recebido (`app/`)

Em `app/assistant/knowledge.py`, `reindex(tenant_id)` iterava apenas sobre os documentos **atualmente presentes** em `documents`, nunca removendo de `chunks` os `doc_id` deletados, e jamais invalidava `answer_cache` e `semantic_cache` quando a base de conhecimento mudava:

```python
# app/assistant/knowledge.py (v1-baseline)
def reindex(tenant_id: str) -> dict:
    with db.connect() as conn:
        documents = conn.execute("SELECT doc_id, title, content, content_hash FROM documents WHERE tenant_id = %s",
                                 (tenant_id,)).fetchall()
        indexed = {r[0]: r[1] for r in conn.execute(
            "SELECT DISTINCT doc_id, doc_hash FROM chunks WHERE tenant_id = %s", (tenant_id,)).fetchall()}

    summary = {"indexed": [], "unchanged": []}
    for doc_id, title, content, doc_hash in documents:
        if indexed.get(doc_id) == doc_hash:
            summary["unchanged"].append(doc_id)
            continue
        ...
```

## 4. Correção e ADR

- Em `knowledge.reindex(conn, tenant_id)`, excluir chunks órfãos (`DELETE FROM chunks c WHERE c.tenant_id = %s AND NOT EXISTS (...)`), reindexar documentos novos/alterados e invalidar `answer_cache` e `semantic_cache` da empresa (`cache.invalidate(conn, tenant_id)`) dentro da **mesma transação** de `upsert_document` e `delete_document`.
- **ADR:** [ADR 0003 — Atualizar o índice e invalidar caches na publicação](../adr/0003-indice-e-cache-transacionais.md).

## 5. Cobertura na suíte de avaliação

- Remoção de documento (índice + cache): `inc03-revogacao-remove-indice-e-cache` (`incident: "INC-03"`).
- Atualização de documento (índice + cache): `inc03-atualizacao-substitui-versao-e-cache` (`incident: "INC-03"`).
