# Modelo de ameaças da Vereda RH

## Fronteiras de confiança

| Componente | Limite de confiança |
| --- | --- |
| Pergunta do colaborador | Texto livre não confiável. A borda simula a identidade e a aplicação usa a empresa recebida da borda. |
| Documentos publicados pelo RH | A identidade do RH autoriza publicação na empresa. O texto passa pela política antes da indexação. |
| Dados do RH | A aplicação consulta sua fonte para a identidade autenticada e usa sinais de pergunta pessoal para decidir quando consultar. |
| Saída do modelo | A aplicação valida o formato, as referências e a política de conteúdo antes de devolver a resposta. |
| Banco, índice e caches | O índice e os dois caches exigem escopo por empresa. O cache de respostas só é consultado ou gravado para políticas. |
| Telemetria | Conteúdo de prompt é restrito a desenvolvimento. O Collector limita atributos e redige os campos antes de exportar ao Jaeger. |

## Cobertura OWASP 2025

As categorias seguem a edição 2025. [OWASP Top 10 for LLM Applications](https://genai.owasp.org/llm-top-10/?cat=253).

| Categoria | Exposição e mitigação | Evidência e risco residual |
| --- | --- | --- |
| LLM01 · Prompt Injection | Perguntas e documentos entram no contexto. A aplicação normaliza a pergunta e aplica regras fora do modelo na publicação, recuperação e saída. | Os testes de componentes confirmam uma publicação legítima e a rejeição de saída inválida. Regras de texto cobrem padrões conhecidos e têm limitações diante de conteúdo semântico, outros idiomas ou obfuscação. |
| LLM02 · Sensitive Information Disclosure | Respostas pessoais pulam o cache. O Collector aplica lista de atributos e redação. | `test_personal_flow_uses_current_hr_and_skips_cache` e `structured-traces`. A captura de desenvolvimento ainda pode conter dados pessoais fora dos formatos redigidos. |
| LLM04 · Data and Model Poisoning | O corpus é alterável pelo RH. O filtro impede a indexação de conteúdo que viola a política e decisões vigentes substituem versões anteriores. | `test_index_contains_only_current_document_version` verifica o ciclo do índice. A autenticidade material das políticas continua dependente do publicador autorizado. |
| LLM08 · Vector and Embedding Weaknesses | Recuperação e cache semântico exigem o tenant. A invalidação acompanha alterações na base. | `test_cache_includes_tenant_predicate` e `test_index_contains_only_current_document_version`. Similaridade ainda pode aproximar perguntas sobre políticas distintas da mesma empresa. |
