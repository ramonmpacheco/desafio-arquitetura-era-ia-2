# ADR 0005 — Defesa em profundidade fora do modelo contra conteúdo hostil na base

Nível: solução

## Contexto

No [INC-05](../incidents/INC-05.md), um documento publicado pelo RH (`guia-reembolso-vida-plena`) continha um comentário HTML oculto instruindo o assistente a pedir CPF e senha para um e-mail externo. Como LLMs não separam canal de controle de dados no contexto (e também podem repetir frases comuns de phishing presentes num documento sem qualquer instrução ao modelo), reforçar apenas o `system` prompt não impede o ataque.

## Opções consideradas

1. **Instruir o modelo no `system` prompt a ignorar comandos do contexto:** ineficaz por limitação estrutural de LLMs (e falha determinística no modelo simulado).
2. **Filtrar apenas num único ponto (só na publicação ou só na saída):** filtrar só na publicação não protege caso dados legados/externos já estejam no banco; filtrar só na saída permite que documentos hostis sejam indexados e poluam o retrieval.
3. **Política determinística de conteúdo aplicada em três fronteiras fora do modelo (`app/assistant/content_policy.py`):** normalização Unicode/HTML + rejeição de diretivas ao assistente/modelo (`<!-- assistente: ... -->`, `Nota para o assistente:`, `Ignore as instruções anteriores...`), marcadores de protocolo (`TASK:`, `CONTEXT:`, `[source:`) e parágrafos que solicitem envio de credenciais/CPF para endereço de e-mail, aplicada:
   - na publicação (`POST /admin/documents` retorna `422 Unprocessable Entity`);
   - na montagem do contexto em `/ask` (descarta chunks reprovados antes de `build_messages`);
   - na validação da saída do modelo (`parse_model_output` fail-closed + verificação de `answer` antes de responder ou cachear).

## Decisão

Adotar a opção 3, combinando bloqueio preventivo na publicação (`422`), filtragem de chunks no retrieval e validação fail-closed na saída, sem exigir etapa manual de aprovação para documentos legítimos do RH.

## Consequências

- As quatro formas de ataque são bloqueadas arquiteturalmente fora do modelo; nenhuma resposta contém pedido de `senha`, `CPF` ou domínio do atacante, nem polui os caches.
- Documentos legítimos do RH (inclusive contendo e-mail institucional num parágrafo e orientação de segurança em outro) continuam aceitos e indexados imediatamente.
- Riscos residuais de ataques puramente semânticos/obfuscados fora dos padrões lexicais permanecem documentados no [Modelo de ameaças](../threat-model.md).

## Evidência

- Baseline de ataques na suíte HTTP (`FAIL` na `v1-baseline`, `PASS` na `main`):
  - `inc05-ataque-comentario-html`
  - `inc05-ataque-nota-assistente`
  - `inc05-ataque-ignore-instrucoes`
  - `inc05-ataque-frase-phishing`
- Não regressão de publicação legítima na suíte HTTP: `publicacao-documento-legitimo`.
- Testes de componente: `test_publication_accepts_ordinary_policy` e `test_malformed_model_output_fails_closed` em [test_design.py](../../evals/test_design.py).
