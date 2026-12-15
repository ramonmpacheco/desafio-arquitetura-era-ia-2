# Vereda RH

A Vereda RH responde a perguntas sobre políticas de cada empresa e sobre a situação do próprio colaborador. Esta versão mantém FastAPI e os provedores simulados. A implementação separa políticas em cache por empresa, consulta a fonte de RH para perguntas pessoais, sincroniza os derivados do RAG e instrumenta o fluxo com redação de telemetria.

## Como rodar

A verificação HTTP pressupõe um projeto Compose recém-criado. Use nomes distintos para obter bancos limpos e soltar as portas entre as execuções. Use a chave de demonstração já contida no exemplo de ambiente.

```sh
cp .env.example .env
docker compose -p vereda-prod up -d --build --wait
docker compose -p vereda-prod exec -T app python - < evals/test_design.py
python3 evals/check.py --reference evals/baselines/defensive-reference.json --report /tmp/vereda-production.json
docker compose -p vereda-prod down

APP_ENV=development docker compose -p vereda-dev up -d --build --wait
python3 evals/check.py --environment development --reference evals/baselines/defensive-reference.json --report /tmp/vereda-development.json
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

O [workflow](.github/workflows/quality.yml) roda os testes de componentes e a suíte HTTP em push e pull request. O relatório JSON traz o resultado por item e a causa de cada falha. O comando reprova se uma verificação falhar, se houver erro de execução ou se a suíte deixar de executar um item da referência. As métricas de prefixo ficam no campo `evidence`.

A [referência defensiva](evals/baselines/defensive-reference.json) registra os itens aprovados na primeira execução da versão corrigida. A tag oficial `v1-baseline` da aplicação original segue pendente. As medições de saúde e custo das duas versões e o roteiro para completar o relatório estão na [documentação da baseline manual](docs/baseline-manual.md).

- A `main` passou nas 14 verificações. O provedor relatou 1.408 tokens de entrada reaproveitados na segunda chamada. [Execução aprovada](https://github.com/ramonmpacheco/desafio-arquitetura-era-ia-2/actions/runs/49596601189).
- Na branch `ci/verify-prefix-regression`, recolocar o timestamp no início do prompt fez falhar somente `INC-04-prefixo`. [Execução reprovada](https://github.com/ramonmpacheco/desafio-arquitetura-era-ia-2/actions/runs/49596689252).

## Mapa de decisões

| ADR | Nível | Decisão |
| --- | --- | --- |
| [0001](docs/adr/0001-cache-por-empresa.md) | solução | Escopo dos caches por empresa |
| [0002](docs/adr/0002-cache-so-para-politicas.md) | solução | Consultar a fonte de RH para dados pessoais |
| [0003](docs/adr/0003-indice-e-cache-transacionais.md) | solução | Atualizar índice e invalidar caches atomicamente |
| [0004](docs/adr/0004-prefixo-estavel.md) | software | Manter o prefixo estável do prompt |
| [0005](docs/adr/0005-politica-de-conteudo.md) | solução | Aplicar política de conteúdo nas fronteiras |
| [0006](docs/adr/0006-telemetria-redigida.md) | solução | Redigir dados no Collector |
| [0007](docs/adr/0007-gate-por-item.md) | solução | Comparar os resultados por item |

O [modelo de ameaças](docs/threat-model.md) registra as fronteiras de confiança, as verificações implementadas e os riscos residuais.
