# ADR 0004 — Estruturar o prompt com prefixo estático e contexto temporal no sufixo dinâmico

Nível: software

## Contexto

No [INC-04](../incidents/INC-04.md), a fatura diária de IA mais que triplicou a partir de `2026-08-12` sem erros nem aumento de volume. Nessa data (`app/CHANGELOG.md`), `system_prompt()` passou a iniciar com `Data e hora atual: {now}\n\n{MANUAL}`. Como o prompt caching do provider opera por casamento exato de prefixo (mínimo de 1.024 tokens, em blocos de 128 tokens, com desconto de 90%), alterar os primeiros bytes a cada requisição reduziu `cached_tokens` a `0` em todas as chamadas.

## Opções consideradas

1. **Arredondar o timestamp no início do `system` prompt (ex.: por janela de 5 minutos):** melhora parcialmente o hit rate, mas quebra o cache a cada virada de janela e sacrifica precisão do horário.
2. **Manter o `MANUAL` estático na mensagem `system` e mover `Data e hora atual` para a mensagem `user`:** preserva um prefixo 100% determinístico acima de 1.400 tokens na mensagem `system` e entrega data/hora exatas ao modelo em toda chamada na seção dinâmica (`user`).

## Decisão

Adotar a opção 2 em `app/assistant/prompt.py`: `system_prompt()` retorna apenas `MANUAL`, e `build_messages()` injeta `Data e hora atual: {now}` na mensagem `user` junto à pergunta, empresa e contexto recuperado.

## Consequências

- Chamadas consecutivas ao modelo reaproveitam `1.408` tokens do prefixo (`>= 1.024`), reduzindo o custo por chamada de ~US$ 0,0045 para ~US$ 0,00135 e diminuindo a latência de entrada.
- A funcionalidade de `2026-08-12` permanece ativa em 100% das chamadas ao modelo.

## Evidência

- Item de incidente na suíte HTTP: `inc04-prefixo-cache-provider` (`cached_tokens: 0` e `FAIL` na `v1-baseline`; `cached_tokens: 1408` e `PASS` na `main` via `/admin/calls`).
- Verificação do envio de `Data e hora atual:` nas mensagens capturadas em `development`: `inc06-telemetria-sem-pii-e-estruturada`.
