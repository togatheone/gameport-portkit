# Método de progresso do PortKit, versão 1

## Antes da implementação: checklist de prontidão

Execute `portkit start <diretório> --name "..."` antes de programar para registrar plataformas de origem e destino, abordagem e uma primeira checklist. Ela pergunta sobre escopo, documentação de autorização dos materiais de origem, controle de versão e backup, ferramentas do alvo, forma de validação e informações de referência. As respostas são `yes`, `no`, `unknown` ou, quando aplicável, `not_applicable`, com uma nota de evidência opcional. Um `no` em item bloqueante gera `HOLD`; itens desconhecidos permanecem em aberto. É uma autoavaliação, não aconselhamento jurídico, certificação técnica ou percentual de entrega. Atualize com `portkit readiness report`.

O registro de planejamento guarda riscos, decisões e mudanças de escopo datadas. O PortKit não altera pesos silenciosamente quando uma mudança é registrada; atualize o manifesto deliberadamente e preserve o histórico. A matriz de testes relaciona casos a IDs de requisitos e mecânicas, registra cada execução e apresenta o resultado mais recente por teste/configuração sem apagar o histórico. Ela não é uma segunda medida de conclusão.

## 1. Congele o escopo antes de pontuar

Defina os requisitos antes da implementação substancial. Inclua trabalho de plataforma/motor, ciclo jogável, conteúdo, controles, renderização, áudio, salvamento e validação de lançamento que pertençam à primeira entrega. Cada requisito precisa de:

- ID estável, título curto e área;
- peso de importância; a soma deve ser 100;
- critérios de aceite observáveis;
- estado e registros de evidência;
- indicação `gate` para requisitos que bloqueiam um marco.

Altere pesos somente junto de uma revisão de escopo datada. Registre remoções; não reduza o denominador silenciosamente para elevar o percentual. Divida requisitos que misturem resultados independentes.

## 2. Estime o estado da implementação

| Estado | Coeficiente | Significado |
|---|---:|---|
| planned | 0,00 | Implementação não iniciada |
| in_progress | 0,25 | Trabalho iniciado, conclusão não demonstrada |
| implemented | 0,60 | A implementação existe numa build ou artefato |
| verified | 0,85 | O comportamento de aceite passou num escopo de teste identificado |
| accepted | 1,00 | Todos os critérios foram marcados como cumpridos e há evidência atual no escopo mínimo do gate |

`estimativa = soma(peso × coeficiente do estado) / soma dos pesos × 100`.

Não é probabilidade de lançamento nem afirma que o jogo está “60% jogável”. É uma estimativa de estado sobre requisitos definidos por pessoas.

## 3. Registre evidência com escopo

Cada evidência precisa de tipo, resultado, data, referência e escopo. Referências úteis incluem commit, build, log de teste, captura, issue ou execução em hardware. `fail` e `inconclusive` são preservados; não os apague para melhorar o percentual.

| Tipo de evidência | Profundidade |
|---|---:|
| design_review | 0,15 |
| source_reference | 0,25 |
| build | 0,35 |
| automated_test | 0,55 |
| emulator_test | 0,75 |
| device_test | 0,90 |
| release_acceptance | 1,00 |

Cobertura e profundidade são relatadas separadamente do estado de implementação. Emulador não equivale a dispositivo; validar o boot não valida uma missão. Por padrão, evidência com mais de 90 dias deixa de contar como atual, mas continua no histórico.

Na matriz de testes, resultados são separados por plataforma, dispositivo, controle, resolução e idioma. Uma execução mais nova substitui a anterior daquela configuração no resumo; todas as execuções permanecem no arquivo.

## 4. Trate gates como bloqueios de lançamento

Um gate só passa se o estado for `accepted`, todos os critérios estiverem cumpridos e houver evidência aprovada e atual que atenda ao nível mínimo indicado. Todos os gates precisam passar antes de o relatório indicar prontidão. Sem gates, o PortKit informa que nenhum foi definido; não deduz prontidão de uma média alta.

Um marco de primeira versão jogável pode exigir boot, entrada numa missão pelo fluxo normal, controle de personagem, conclusão de objetivo sem substituição por script, telas de sucesso/falha e salvamento/restauração. Uma campanha completa deve acrescentar gates para todas as missões e mecânicas críticas do escopo.

## 5. Revise a incerteza em cada marco

1. Compare cada estado com critérios de aceite e evidências.
2. Registre falhas e resultados inconclusivos; crie tarefas de acompanhamento.
3. Repita verificações antigas ou de alto risco na plataforma-alvo.
4. Revise o escopo congelado e registre alterações com justificativa.
5. Apresente todas as medidas e gates em aberto, não apenas o percentual principal.

Quando pesos ou critérios forem subjetivos, a equipe pode informar uma faixa aproximada, como ±5–10 pontos percentuais. O PortKit não inventa intervalo estatístico: os dados são uma decomposição de trabalho escrita por pessoas, não uma amostra aleatória.

## Limites conhecidos

- A ferramenta não decide se a lista de requisitos está completa ou se os pesos são justos.
- Estados amplos ou desonestos ainda podem produzir estimativas enganosas; evidências e gates apenas tornam isso mais visível.
- Profundidade é o nível de validação declarado, não uma medida universal de qualidade.
- Inventariar assets e catalogar mecânicas não comprova direitos, compatibilidade ou qualidade perceptual.
- Hashes de arquivos grandes podem demorar.
