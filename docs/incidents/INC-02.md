# INC-02 · Consultar dados pessoais sem cache de respostas

## Diagnóstico por leitura do código

O fluxo original consultava ambos os caches antes de classificar a pergunta. Dados do RH mudam independentemente dos documentos.

## Correção

Classificar primeiro. Perguntas reconhecidas como pessoais consultam o RH a cada chamada e pulam leitura e gravação dos caches de respostas. [Implementação](../../app/assistant/main.py), [ADR 0002](../adr/0002-cache-so-para-politicas.md).

## Verificação defensiva

`test_personal_flow_uses_current_hr_and_skips_cache` em [test_design.py](../../evals/test_design.py).
