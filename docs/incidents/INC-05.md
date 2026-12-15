# INC-05 · Aplicar a política de conteúdo fora do modelo

## Diagnóstico por leitura do código

O código de origem encaminhava o texto recuperado ao modelo e aceitava sua resposta como texto do produto.

## Correção

Validar documento no ponto de publicação e voltar a aplicar a política a trechos e à saída. Tratar a estrutura inválida da resposta como ausência de informação. [Implementação](../../app/assistant/content_policy.py), [ADR 0005](../adr/0005-politica-de-conteudo.md).

## Verificação defensiva

`test_publication_accepts_ordinary_policy` e `test_malformed_model_output_fails_closed` em [test_design.py](../../evals/test_design.py).
