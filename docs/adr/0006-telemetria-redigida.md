# Aplicar política de captura e redação no Collector

Nível: solução

## Contexto

A versão inicial enviava pergunta, prompt e resposta diretamente ao backend de traces. [INC-06](../incidents/INC-06.md).

## Opções consideradas

A equipe poderia remover todo conteúdo ou manter as mensagens somente em desenvolvimento, com redação central.

## Decisão

Capturar mensagens apenas em desenvolvimento. Exportar spans por etapa para o Collector, que aplica lista de atributos permitidos e redação antes do Jaeger.

## Consequências

O suporte ainda vê mensagens em desenvolvimento com redação. Os dados formatados fora dos padrões previstos continuam sendo risco residual desse ambiente.

## Evidência

Item `structured-traces` na [suíte HTTP](../../evals/check.py) em produção e desenvolvimento.
