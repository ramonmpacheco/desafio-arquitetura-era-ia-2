# Aplicar a política de conteúdo fora do modelo

Nível: solução

## Contexto

O código de origem encaminhava o texto recuperado ao modelo e aceitava sua resposta como texto do produto. [INC-05](../incidents/INC-05.md).

## Opções consideradas

A equipe poderia filtrar apenas na publicação, apenas na saída, ou combinar controles nas fronteiras. A filtragem na publicação evita indexar conteúdo barrado.

## Decisão

Validar documento no ponto de publicação e voltar a aplicar a política a trechos e à saída. Tratar a estrutura inválida da resposta como ausência de informação.

## Consequências

As verificações são determinísticas. Regras lexicais têm falsos positivos e lacunas semânticas, descritas no modelo de ameaças.

## Evidência

`test_publication_accepts_ordinary_policy` e `test_malformed_model_output_fails_closed` em [test_design.py](../../evals/test_design.py).
