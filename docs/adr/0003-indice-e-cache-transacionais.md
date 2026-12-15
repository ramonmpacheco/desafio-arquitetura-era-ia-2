# Atualizar o índice e invalidar caches na publicação

Nível: solução

## Contexto

O índice antigo atualizava apenas documentos presentes. Retirar um documento podia deixar trechos órfãos e respostas derivadas. [INC-03](../incidents/INC-03.md).

## Opções consideradas

As opções foram reconstruir a base inteira ou reaproveitar trechos com o mesmo hash e limpar os trechos removidos.

## Decisão

Remover trechos órfãos, atualizar trechos de documentos cujo conteúdo mudou e invalidar ambos os caches da empresa na mesma transação da alteração.

## Consequências

Uma falha de embeddings cancela a publicação. Consultas em andamento mantêm uma janela de concorrência com alterações de conhecimento.

## Evidência

`test_index_contains_only_current_document_version` em [test_design.py](../../evals/test_design.py).
