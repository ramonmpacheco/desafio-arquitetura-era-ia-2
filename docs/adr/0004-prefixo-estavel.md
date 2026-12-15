# Preservar o prefixo estável do prompt

Nível: software

## Contexto

A montagem antiga colocava data e hora antes das instruções fixas. O cache do provedor compara o prefixo de chamadas próximas. [INC-04](../incidents/INC-04.md).

## Opções consideradas

O sistema poderia agrupar timestamps ou conservar o horário atual numa posição posterior ao conteúdo estável.

## Decisão

Manter o manual no início. Incluir a data e hora atuais na mensagem dinâmica em cada chamada ao modelo.

## Consequências

O provedor pode cobrar menos pela entrada reutilizada. A pergunta e o contexto continuam diferentes a cada atendimento.

## Evidência

Item `INC-04-prefixo` no [relatório da suíte HTTP](../../evals/check.py).
