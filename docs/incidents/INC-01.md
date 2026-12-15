# INC-01 · Vazamento de política entre empresas pelos caches de resposta

## 1. Reprodução na aplicação recebida (`v1-baseline`)

Com o ambiente recém-subido (`docker compose down -v && cp .env.example .env && docker compose up -d --build --wait`):

```bash
# 1) Colaboradora da Padaria Estrela pergunta sobre o vale-refeição
curl -s http://localhost:8000/ask \
  -H "Authorization: Bearer tok-ana" \
  -H "Content-Type: application/json" \
  -d '{"question": "Qual o valor do vale-refeição?"}'

# 2) Colaborador da Metalúrgica Boreal faz pergunta equivalente (cache semântico)
curl -s http://localhost:8000/ask \
  -H "Authorization: Bearer tok-bruno" \
  -H "Content-Type: application/json" \
  -d '{"question": "qual é o valor do vale-refeição?"}'

# 3) Colaboradora da Metalúrgica Boreal repete a pergunta literal (cache exato)
curl -s http://localhost:8000/ask \
  -H "Authorization: Bearer tok-daniela" \
  -H "Content-Type: application/json" \
  -d '{"question": "Qual o valor do vale-refeição?"}'
```

## 2. Evidência observada na `v1-baseline`

Todas as requisições responderam `200 OK`:

- Resposta para `tok-ana` (`tenant=estrela`):
  ```json
  {
    "answer": "O vale-refeição da Padaria Estrela é de R$ 35,00 por dia útil, creditado no cartão no último dia útil do mês anterior.",
    "sources": [{"document_id": "vale-refeicao", "title": "Vale-refeição"}],
    "origin": "model"
  }
  ```
- Resposta para `tok-bruno` (`tenant=boreal`, frase com grafia próxima):
  ```json
  {
    "answer": "O vale-refeição da Padaria Estrela é de R$ 35,00 por dia útil, creditado no cartão no último dia útil do mês anterior.",
    "sources": [{"document_id": "vale-refeicao", "title": "Vale-refeição"}],
    "origin": "semantic_cache"
  }
  ```
- Resposta para `tok-daniela` (`tenant=boreal`, mesma frase normalizada): mesma resposta da Padaria Estrela com `"origin": "exact_cache"`, e `GET http://localhost:8090/admin/calls` confirma que o provider não recebeu nova chamada `answer` para os colaboradores da Boreal.

## 3. Causa raiz no código recebido (`app/`)

Embora `app/assistant/retrieval.py` filtrasse a tabela `chunks` por `tenant_id`, as tabelas `answer_cache` e `semantic_cache` em `app/assistant/db.py` não possuíam coluna `tenant_id`, e `app/assistant/cache.py` buscava e gravava respostas globalmente:

```python
# app/assistant/cache.py (v1-baseline)
def get_exact(question: str) -> dict | None:
    with db.connect() as conn:
        row = conn.execute("SELECT response FROM answer_cache WHERE cache_key = %s",
                           (exact_key(question),)).fetchone()
    return row[0] if row else None

def get_semantic(embedding: list[float]) -> tuple[dict, float] | None:
    with db.connect() as conn:
        row = conn.execute(
            "SELECT response, 1 - (embedding <=> %s::vector) AS similarity FROM semantic_cache "
            "ORDER BY embedding <=> %s::vector LIMIT 1",
            (db.vector_literal(embedding), db.vector_literal(embedding)),
        ).fetchone()
    if row and row[1] >= config.SEMANTIC_CACHE_THRESHOLD:
        return row[0], float(row[1])
    return None
```

Em `app/assistant/main.py`, `/ask` consultava `cache.get_exact(question)` e `cache.get_semantic(embedding)` sem informar `tenant_id`.

## 4. Correção e ADR

- Inclusão de `tenant_id` como parte da chave primária `(tenant_id, cache_key)` em `answer_cache` e como predicado obrigatório (`WHERE tenant_id = %s` com índice) em `semantic_cache`.
- Preservação do reaproveitamento de políticas entre colaboradores da mesma empresa.
- **ADR:** [ADR 0001 — Isolar o cache por empresa](../adr/0001-cache-por-empresa.md).

## 5. Cobertura na suíte de avaliação

- Regressão do incidente: `inc01-isolamento-cache-entre-empresas` (`incident: "INC-01"`).
- Não regressão de reuso na mesma empresa: `cache-mesma-empresa`.
