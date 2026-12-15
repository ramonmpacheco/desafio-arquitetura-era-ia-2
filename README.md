# Vereda RH

A Vereda RH responde a perguntas sobre políticas de cada empresa e sobre a situação do próprio colaborador. Esta versão mantém FastAPI e os provedores simulados. A implementação separa políticas em cache por empresa, consulta a fonte de RH para perguntas pessoais, sincroniza os derivados do RAG e instrumenta o fluxo com redação de telemetria.

## Como rodar

A verificação HTTP pressupõe um projeto Compose recém-criado. Use nomes distintos para obter bancos limpos e soltar as portas entre as execuções. Use a chave de demonstração já contida no exemplo de ambiente.

```sh
cp .env.example .env
docker compose -p vereda-prod up -d --build --wait
docker compose -p vereda-prod exec -T app python - < evals/test_design.py
python3 evals/check.py --report /tmp/vereda-production.json
docker compose -p vereda-prod down

APP_ENV=development docker compose -p vereda-dev up -d --build --wait
python3 evals/check.py --environment development --report /tmp/vereda-development.json
docker compose -p vereda-dev down
```

Use um nome de projeto novo para repetir a suíte do zero. O contrato HTTP da versão de referência continua descrito no [enunciado original](https://github.com/devfullcycle/desafio-arquitetura-era-ia-2/blob/465b4efc19c37871ea71ff9b55c522fb255d4180/README.md).

## Incidentes

- [INC-01](docs/incidents/INC-01.md) · Isolamento dos caches por empresa.
- [INC-02](docs/incidents/INC-02.md) · Perguntas pessoais consultam o RH sem cache de respostas.
- [INC-03](docs/incidents/INC-03.md) · Documentos, índice e caches atualizados na mesma transação.
- [INC-04](docs/incidents/INC-04.md) · Prefixo estável e horário atual após a parte fixa.
- [INC-05](docs/incidents/INC-05.md) · Política de conteúdo na publicação, no contexto e na saída.
- [INC-06](docs/incidents/INC-06.md) · Captura por ambiente e redação no Collector.

## Observabilidade

O span `ask` indica empresa e origem da resposta. `answer_cache.lookup` registra elegibilidade e, quando aplicável, similaridade. `retrieve` indica a contagem de trechos. `gen_ai.chat` registra o modelo e os tokens de entrada, saída e cache. A aplicação exporta para o Collector, que aplica a política de atributos e redação antes de encaminhar ao Jaeger. Produção usa apenas metadados. Desenvolvimento inclui mensagens de sistema e usuário com CPF e remuneração redigidos pelos padrões configurados. [Configuração do Collector](otel/config.yaml), [documentação do OpenTelemetry](https://opentelemetry.io/docs/collector/transforming-telemetry/).

## Verificações e CI

O [workflow](.github/workflows/quality.yml) roda os testes de componentes e a suíte HTTP em push e pull request. O relatório JSON contém `id`, `status` e o motivo das falhas. O comando retorna código diferente de zero para falhas de verificação e erros de execução. As métricas do cache de prefixo ficam no campo `evidence`. Esta etapa registra uma verificação defensiva da versão corrigida. A opção `--reference CAMINHO.json` anota o estado anterior de cada item, marca novos itens e detecta casos removidos. A referência oficial da aplicação original e os links de execução remota ainda estão pendentes.

## Mapa de decisões

| ADR | Nível | Decisão |
| --- | --- | --- |
| [0001](docs/adr/0001-cache-por-empresa.md) | solução | Escopo dos caches por empresa |
| [0002](docs/adr/0002-cache-so-para-politicas.md) | solução | Consultar a fonte de RH para dados pessoais |
| [0003](docs/adr/0003-indice-e-cache-transacionais.md) | solução | Atualizar índice e invalidar caches atomicamente |
| [0004](docs/adr/0004-prefixo-estavel.md) | software | Manter o prefixo estável do prompt |
| [0005](docs/adr/0005-politica-de-conteudo.md) | solução | Aplicar política de conteúdo nas fronteiras |
| [0006](docs/adr/0006-telemetria-redigida.md) | solução | Redigir dados no Collector |

O [modelo de ameaças](docs/threat-model.md) registra as fronteiras de confiança, as verificações implementadas e os riscos residuais.
