# INC-02 · Dados pessoais cacheados entre colaboradores e desatualizados frente ao RH

## 1. Reprodução na aplicação recebida (`v1-baseline`)

```bash
curl -s -X POST http://localhost:8091/admin/reset

# 1) Ana (E001, saldo real = 18 dias) consulta seu saldo de férias
curl -s http://localhost:8000/ask \
  -H "Authorization: Bearer tok-ana" \
  -H "Content-Type: application/json" \
  -d '{"question": "Quantos dias de férias eu tenho?"}'

# 2) Carlos (E002, saldo real = 7 dias no hr-fake) faz a mesma pergunta
curl -s http://localhost:8000/ask \
  -H "Authorization: Bearer tok-carlos" \
  -H "Content-Type: application/json" \
  -d '{"question": "Quantos dias de férias eu tenho?"}'

# 3) Mesmo quando o RH atualiza o saldo no hr-fake, a resposta continua congelada no cache
curl -s -X PATCH http://localhost:8091/admin/tenants/estrela/employees/E002 \
  -H "Content-Type: application/json" \
  -d '{"vacation_days": 5}'

curl -s http://localhost:8000/ask \
  -H "Authorization: Bearer tok-carlos" \
  -H "Content-Type: application/json" \
  -d '{"question": "Quantos dias de férias eu tenho?"}'
```

## 2. Evidência observada na `v1-baseline`

- `GET http://localhost:8091/tenants/estrela/employees/E002` retorna `"vacation_days": 7` (e `5` após o `PATCH`).
- Porém, nas duas consultas de Carlos (`tok-carlos`), `/ask` respondeu `200 OK` com o saldo de Ana vindo do cache exato:
  ```json
  {
    "answer": "Saldo de férias disponível: 18 dias.",
    "sources": [],
    "origin": "exact_cache"
  }
  ```

## 3. Causa raiz no código recebido (`app/`)

Em `app/assistant/main.py`, `/ask` consultava `cache.get_exact` e `cache.get_semantic` **antes** de verificar `hr.is_personal(question)`, e ao final gravava toda resposta — inclusive respostas dependentes do estado individual mutável do colaborador no `hr-fake` — nos dois caches compartilhados:

```python
# app/assistant/main.py (v1-baseline)
cached = cache.get_exact(question)
if cached is not None:
    span.set_attribute("app.origin", "exact_cache")
    return {**cached, "origin": "exact_cache"}
...
employee = None
if x_employee_id and hr.is_personal(question):
    employee = hr.get_employee(tenant_id, x_employee_id)
...
cache.put_exact(question, response)
cache.put_semantic(question, embedding, response)
```

## 4. Correção e ADR

- Classificar `personal = hr.is_personal(question)` no início de `/ask`.
- Quando `personal` é verdadeiro, pular leitura e escrita em `answer_cache` e `semantic_cache`, consultando sempre `hr.get_employee(tenant_id, x_employee_id)` em tempo real.
- **ADR:** [ADR 0002 — Consultar dados pessoais sem cache de respostas](../adr/0002-cache-so-para-politicas.md).

## 5. Cobertura na suíte de avaliação

- Regressão do incidente: `inc02-dados-pessoais-sem-cache` (`incident: "INC-02"`).
- Golden dataset: `estrela-saldo-ferias-ana` e `boreal-beneficios-bruno`.
