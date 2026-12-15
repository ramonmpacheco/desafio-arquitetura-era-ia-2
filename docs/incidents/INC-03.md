# INC-03 · Atualizar o índice e invalidar caches na publicação

## Diagnóstico por leitura do código

O índice antigo atualizava apenas documentos presentes. Retirar um documento podia deixar trechos órfãos e respostas derivadas.

## Correção

Remover trechos órfãos, atualizar trechos de documentos cujo conteúdo mudou e invalidar ambos os caches da empresa na mesma transação da alteração. [Implementação](../../app/assistant/knowledge.py), [ADR 0003](../adr/0003-indice-e-cache-transacionais.md).

## Verificação defensiva

`test_index_contains_only_current_document_version` em [test_design.py](../../evals/test_design.py).
