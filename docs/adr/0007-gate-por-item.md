# Avaliar cada item no gate local e no CI

Nível: solução

## Contexto

Uma média de aprovação pode ocultar a falha de uma verificação importante. O mesmo conjunto de verificações deve orientar a reprodução local e o workflow.

## Opções consideradas

Usar uma nota agregada produziria um único indicador com pouca informação sobre a falha. Comparar os resultados por identificador preserva a causa e o estado anterior de cada item.

## Decisão

Rodar verificações determinísticas e gerar um relatório JSON com identificador, estado e motivo. Falhas de verificação, erros de execução e itens removidos de uma referência fornecida reprovam o comando. O mesmo runner é executado localmente e no GitHub Actions.

## Consequências

A investigação de uma falha aponta para um item e sua evidência. A comparação depende de uma referência independente com os mesmos identificadores. Sem o relatório oficial da aplicação original, o gate verifica os resultados atuais e pode pareá-los com uma referência de verificação defensiva.

## Evidência

[Runner](../../evals/check.py), [workflow](../../.github/workflows/quality.yml), [execuções no README](../../README.md#verificações-e-ci).
