# Consultar dados pessoais sem cache de respostas

Nível: solução

## Contexto

O fluxo original consultava ambos os caches antes de classificar a pergunta. Dados do RH mudam independentemente dos documentos. [INC-02](../incidents/INC-02.md).

## Opções consideradas

A equipe poderia versionar um cache por colaborador com eventos de mudança vindos do RH ou consultar a fonte oficial diretamente.

## Decisão

Classificar primeiro. Perguntas reconhecidas como pessoais consultam o RH a cada chamada e pulam leitura e gravação dos caches de respostas.

## Consequências

O custo de uma chamada pessoal continua associado à consulta e à geração. A classificação existente segue por palavras-chave e pode perder paráfrases.

## Evidência

`test_personal_flow_uses_current_hr_and_skips_cache` em [test_design.py](../../evals/test_design.py).
