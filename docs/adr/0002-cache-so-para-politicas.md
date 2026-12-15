# ADR 0002 — Restringir o cache de respostas a perguntas de política corporativa

Nível: solução

## Contexto

No [INC-02](../incidents/INC-02.md), o colaborador Carlos (`E002`, saldo real de 7 dias) recebeu o saldo de férias de Ana (`E001`, 18 dias) com `origin: "exact_cache"`, e alterações de cadastro no `hr-fake` não apareciam em novas consultas. Na `v1`, `/ask` consultava e alimentava os caches antes de avaliar se a pergunta dependia de estado individual do colaborador.

## Opções consideradas

1. **Incluir `employee_id` na chave do cache com TTL curto ou webhook de invalidação:** evita vazamento entre colegas, mas exige protocolo de invalidação acoplado ao sistema de RH ou janela de inconsistência até expirar o TTL.
2. **Não cachear perguntas pessoais:** classificar a elegibilidade antes da leitura do cache (`personal = hr.is_personal(question)`); perguntas pessoais pulam leitura/gravação nos dois caches e sempre consultam `hr-fake`.

## Decisão

Adotar a opção 2: `answer_cache` e `semantic_cache` armazenam exclusivamente respostas sobre políticas coletivas da empresa (`not personal`). Perguntas pessoais consultam `hr-fake` em toda requisição e registram `app.cache.eligible = false` no span `answer_cache.lookup`.

## Consequências

- Eliminam-se tanto o vazamento de dados pessoais entre colaboradores da mesma empresa quanto respostas defasadas após atualizações no `hr-fake`.
- Perguntas pessoais sempre invocam o modelo (mitigadas em custo pelo cache de prefixo do provider definido no [ADR 0004](0004-prefixo-estavel.md)).
- Risco residual: a detecção `hr.is_personal` por palavras-chave (`eu`, `meu`, `minha`, `meus`, `minhas`) vem do código legado e pode não capturar paráfrases indiretas sem pronomes em primeira pessoa.

## Evidência

- Item de incidente na suíte HTTP: `inc02-dados-pessoais-sem-cache` (`FAIL` na `v1-baseline`, `PASS` na `main`, cobrindo isolamento Ana vs Carlos e `PATCH` em tempo real no `hr-fake`).
- Teste de componente: `test_personal_flow_uses_current_hr_and_skips_cache` em [test_design.py](../../evals/test_design.py).
