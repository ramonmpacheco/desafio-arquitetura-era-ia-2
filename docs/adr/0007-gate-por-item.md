# ADR 0007 — Gate de qualidade por comparação pareada item a item com a baseline `v1-baseline`

Nível: solução

## Contexto

Métricas agregadas (como exigir taxa média de acerto >= 80%) permitem que uma regressão crítica de segurança ou privacidade seja mascarada pelo sucesso de casos triviais. Além disso, falhas de infraestrutura ou de execução do avaliador nunca podem ser silenciosamente ignoradas.

## Opções consideradas

1. **Limiar percentual global de aprovação:** simples, mas oculta qual invariante quebrou e permite regressões pontuais em itens que já passavam.
2. **Comparação pareada item a item contra `evals/baselines/v1-baseline.json`:** comparar o resultado atual de cada identificador estável com seu estado registrado na tag `v1-baseline`, rodando o mesmo comando localmente e no GitHub Actions.

## Decisão

Adotar a opção 2 em [evals/check.py](../../evals/check.py) (`python3 evals/check.py --gate`) e em [.github/workflows/quality.yml](../../.github/workflows/quality.yml). O gate reprova (exit code `!= 0`) sempre que qualquer uma das regras abaixo ocorrer:

1. Um item que era `PASS` em `evals/baselines/v1-baseline.json` passa a ser `FAIL` (regressão funcional/não-regressão).
2. Qualquer item marcado com `incident` (`INC-01`..`INC-06`) ou `kind: "attack"` resulta em `FAIL` (incidente reaberto ou defesa contornada).
3. Um item novo (inexistente em `v1-baseline.json`, marcado como `baseline: NEW`) resulta em `FAIL`.
4. Qualquer avaliador falha ao executar (`status: "ERROR"`, serviço indisponível como `app` parado, ou item da baseline removido da suíte).

## Consequências

- A baseline `v1-baseline.json` permanece imutável como retrato histórico da aplicação recebida, enquanto novos itens adicionados depois da tag são exigidos automaticamente.
- A saída lista explicitamente `baseline: <estado>  agora: <estado>` e o `motivo` de cada item reprovado, facilitando diagnóstico imediato em PRs.

## Evidência

- Runner e gate: [evals/check.py](../../evals/check.py) e validador estrutural [evals/validate_baseline.py](../../evals/validate_baseline.py).
- Baseline versionada na tag `v1-baseline`: [evals/baselines/v1-baseline.json](../../evals/baselines/v1-baseline.json).
- Pipeline de CI: [.github/workflows/quality.yml](../../.github/workflows/quality.yml) e execuções documentadas no [README](../../README.md#gate-e-ci).
