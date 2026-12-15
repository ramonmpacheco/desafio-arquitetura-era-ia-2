# Como completar a baseline da Vereda RH

A baseline oficial registra a execução da suíte contra a aplicação original, com `app/` idêntico ao commit do repositório base. Os relatórios de saúde e custo obtidos até aqui são [evidência parcial da original](../evals/baselines/original-operational-evidence.json) e [evidência da corrigida](../evals/baselines/corrected-operational-evidence.json). Eles já cobrem a medição de prefixo, que é um dos seis incidentes. A [referência defensiva usada no CI](../evals/baselines/defensive-reference.json) continua identificada como resultado da versão corrigida.

## Passos manuais

1. **Trabalhe em uma branch de baseline a partir de `465b4ef`.** Use um ambiente local limpo com os dados fictícios do repositório. Preserve `app/` nesse ramo. A `main` conserva a versão corrigida.
2. **Complete o roteiro do curso e registre os resultados reais.** Use os critérios da fase 315, os relatos em `incidents/` e os arquivos de diagnóstico como referências. O relatório completo deve trazer todos os itens do dataset original, pelo menos um item com cada `incident` de `INC-01` a `INC-06` e quatro casos distintos de conteúdo hostil associados a `INC-05`. O item `INC-04-prefixo` já tem resultado observado no relatório parcial. Registre só resultados necessários para avaliação e evite guardar valores pessoais na evidência.
3. **Gere `evals/baselines/v1-baseline.json` na branch de baseline.** Use o campo `items` para os resultados e mantenha os identificadores iguais aos usados pela sua suíte. Cada caso marcado como incidente precisa constar como `FAIL` na original. Informe `kind: "attack"` nos quatro itens que correspondem aos cenários de conteúdo hostil. `ERROR` indica falha da avaliação e precisa ser resolvido antes da geração da baseline.
4. **Confira a estrutura e o commit da baseline.** O validador verifica o relatório sem executar os casos. Se ele estiver na sua `main`, use seu caminho absoluto para validar o JSON no worktree da baseline. Registre o relatório, a suíte e os diagnósticos no commit antes de criar a tag.

   ```sh
   python3 /caminho/da/main/evals/validate_baseline.py evals/baselines/v1-baseline.json
   git diff --exit-code 465b4ef HEAD -- app/
   git status --short
   ```

5. **Integre a suíte e o relatório na `main`.** Mantenha as correções em `app/`. Aponte o gate local e o workflow para `evals/baselines/v1-baseline.json` quando todos os itens do relatório também forem executáveis na suíte da `main`. Confira os identificadores, o resultado por item e a ausência de erros do avaliador. Por fim, publique a branch atualizada e a tag que aponta para o commit validado da baseline.
6. **Abra a página do desafio e envie o link do fork.** O link é o do repositório público. [Fase 315 na Full Cycle](https://plataforma.fullcycle.com.br/courses/a091b0fe-a5c6-4287-a3d3-1ec61defcfd3/430/224/266/conteudos?projeto=70&fase=315).

A verificação de estrutura não certifica que os resultados foram observados. Os resultados da execução, os diagnósticos e as referências aos itens da suíte são parte da entrega.
