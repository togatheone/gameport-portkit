# PortKit

**Idiomas:** [English (US)](README.md) · [Português (Brasil)](README.pt-BR.md) · [Español](README.es.md)

PortKit é um conjunto pequeno, sem dependências externas em tempo de execução, para equipes que fazem ports ou remasters de jogos. Ele acompanha progresso com evidências, inventaria e compara assets, cataloga mecânicas e mantém o histórico de planejamento e testes.

O percentual não é inferido por quantidade de código, commits ou horas. A equipe define o escopo, os pesos e os critérios observáveis; o PortKit calcula uma estimativa de implementação e mostra separadamente a cobertura de evidências, a profundidade da verificação e os bloqueios de lançamento. Ele pode ser usado junto de fluxos de vibe coding; não se conecta a assistentes de IA nem envia telemetria.

## Instalação

Requer Python 3.11 ou mais recente. No PowerShell, dentro desta pasta:

```powershell
python -m pip install -e .
portkit --help
$env:PORTKIT_LANGUAGE = "pt-BR"
portkit start . --name "Meu port"
```

O comando `start` cria os arquivos de prontidão, progresso, mecânicas, planejamento e matriz de testes. Revise os pesos e critérios de aceite para o escopo real antes de usar qualquer percentual. O comando menor `init` continua disponível para criar apenas progresso e mecânicas.

Se preferir não instalar o comando, execute `python -m portkit` no lugar de `portkit`.

Relatórios, prompts de prontidão e arquivos iniciais podem ser gerados em `en-US`, `pt-BR` ou `es`. Use, por exemplo, `portkit --language pt-BR progress report .portkit/progress.json` ou defina `$env:PORTKIT_LANGUAGE = "pt-BR"`. Os nomes dos comandos, campos JSON e valores de estado permanecem em inglês para manter compatibilidade entre idiomas.

## Antes de começar um port

Rode o assistente no diretório do projeto. Em um terminal interativo, ele começa perguntando se o alvo é Switch ou PS Vita; depois pergunta sobre pré-requisitos e cria a checklist, os modelos de progresso e o catálogo de mecânicas. A escolha também pode ser informada com `--target-platform`:

```powershell
portkit start "D:\Projetos\MeuPort" --name "Meu port" --approach native --source-platform PC --target-platform Switch
```

Responda `y`, `n`, `u` (desconhecido) ou `a` (não se aplica). As respostas ficam em `.portkit/readiness.json`, com um resumo legível em `.portkit/readiness.md`. Itens desconhecidos permanecem abertos; um pré-requisito marcado como bloqueio e respondido “não” sinaliza `HOLD`. Isso é uma autoavaliação para orientar a preparação, não uma certificação ou um percentual de progresso. `--non-interactive` cria a checklist com todas as respostas como desconhecidas.

Para atualizar o relatório depois de resolver itens:

```powershell
portkit readiness report "D:\Projetos\MeuPort\.portkit\readiness.json" --output "D:\Projetos\MeuPort\.portkit\readiness.md"
```

Se o projeto já tiver `.portkit` criado por uma versão anterior, use `portkit extend "D:\Projetos\MeuPort"`. Ele acrescenta apenas arquivos ausentes e preserva os manifestos existentes.

## Progresso verificável

```powershell
portkit progress validate .portkit/progress.json
portkit progress report .portkit/progress.json --output progresso.md
```

O relatório mostra quatro resultados separados:

- **Estimativa de implementação:** soma ponderada dos estados de cada requisito.
- **Cobertura de evidências:** peso coberto por evidência aprovada e recente.
- **Profundidade de verificação:** nível mais forte de evidência aprovada por requisito.
- **Critérios de bloqueio:** cada gate só passa quando o requisito está aceito, os critérios estão marcados como cumpridos e há evidência recente no escopo mínimo.

Os pesos devem somar 100. As evidências precisam incluir tipo, resultado, data, referência e escopo. Um teste mais novo substitui o resultado anterior do mesmo tipo e escopo; uma falha nova não é escondida por um passe antigo. O método completo está em [METHODOLOGY.pt-BR.md](METHODOLOGY.pt-BR.md), com versões em [inglês](METHODOLOGY.md) e [espanhol](METHODOLOGY.es.md).

## Publicar relatório no GitHub

O envio usa o utilitário oficial `gh` e cria um gist. Primeiro instale e autentique o GitHub CLI; o PortKit não recebe nem guarda tokens.

```powershell
portkit progress report .portkit/progress.json --output progresso.md
# Revise o arquivo, principalmente caminhos locais e informações internas.
portkit publish .portkit/progress.json --confirm-upload
```

Por padrão, o gist é secreto e não listado, mas **não é privado**: qualquer pessoa com o link pode acessá-lo. Para publicação pública listada, acrescente `--public` e confirme digitando `PUBLIC`. Nenhum envio acontece ao gerar ou validar um relatório.

Para mostrar o relatório no resumo de uma execução do GitHub Actions, adapte [`examples/port-progress.yml`](examples/port-progress.yml) ao repositório do jogo.

## Inventário de assets

```powershell
portkit assets scan "D:\Assets\originais" --output antes.json --hash
portkit assets scan "D:\Assets\processados" --output depois.json --hash
portkit assets compare antes.json depois.json --output diferencas.md
```

Registra caminhos, extensões e tamanhos; reconhece dimensões de PNG, BMP e GIF, propriedades básicas de WAV e, opcionalmente, hashes SHA-256 para encontrar duplicatas e alterações. O inventário é somente leitura e não modifica assets.

## Catálogo de mecânicas

```powershell
portkit mechanics validate .portkit/mechanics.json
portkit mechanics report .portkit/mechanics.json --output mecanicas.md --mermaid mecanicas.mmd
```

Cada mecânica pode registrar ativação, regras, entradas, saídas, feedback, dependências, fontes de observação e testes. O catálogo descreve o que foi observado; não afirma descobrir automaticamente todas as regras a partir do executável.

## Riscos, decisões e mudanças de escopo

O arquivo `.portkit/planning.json` guarda o registro do projeto. Cada inclusão é datada, e o relatório mostra riscos abertos, decisões e mudanças que explicam alterações no plano:

```powershell
portkit planning risk-add .portkit/planning.json --id RISK-01 --title "Formato de mapa desconhecido" --likelihood high --impact high --mitigation "Inspecionar arquivos e documentar o parser" --owner "Equipe port"
portkit planning risk-update .portkit/planning.json RISK-01 --status mitigated
portkit planning decision-add .portkit/planning.json --id ADR-01 --title "Renderização" --decision "Manter renderer 2D" --rationale "Preserva sprites e câmera isométrica" --alternative "Reescrever em 3D"
portkit planning scope-add .portkit/planning.json --id SCOPE-01 --change-type reweight --requirement-id presentation --description "Aumentar prioridade de escala e zoom" --rationale "Necessário para leitura no portátil" --weight-before 20 --weight-after 25
portkit planning report .portkit/planning.json --output .portkit/planning.md
```

Esses comandos registram o histórico; não alteram silenciosamente os pesos ou requisitos de `progress.json`. Ao mudar pesos, registre cada requisito afetado e atualize o manifesto mantendo a soma em 100.

## Matriz de testes por configuração

Defina cada teste uma vez, ligue-o a requisitos e mecânicas e registre execuções em aparelhos, controles, resoluções e idiomas diferentes. O resultado mais recente para o mesmo teste e configuração substitui o anterior no resumo, mas todo o histórico fica guardado.

```powershell
portkit matrix add .portkit/test-matrix.json --id touch-select --title "Selecionar personagem por toque" --category controls --priority high --step "Abrir uma missão" --step "Tocar em um personagem" --expected "O personagem fica selecionado" --requirement core-loop --mechanic unit-selection
portkit matrix record .portkit/test-matrix.json --test touch-select --platform Switch --device "Switch portátil" --build 0.1.0 --controller touchscreen --resolution 1280x720 --locale pt-BR --result pass --evidence "captures/touch-select.mp4"
portkit matrix validate .portkit/test-matrix.json --progress .portkit/progress.json --mechanics .portkit/mechanics.json
portkit matrix report .portkit/test-matrix.json --output .portkit/test-matrix.md
```

Os IDs citados no exemplo precisam existir nos manifestos correspondentes. Para ligar a mecânica de volta aos testes, inclua os mesmos IDs em `test_ids` na entrada correspondente em `.portkit/mechanics.json`; `portkit mechanics validate .portkit/mechanics.json --matrix .portkit/test-matrix.json` verifica esses vínculos. A matriz exibe o último resultado por configuração e mantém o histórico de execuções; ela não transforma cobertura de testes em percentual de conclusão.

## Limites e licença

O PortKit ajuda a tornar decisões e progresso auditáveis, mas não consegue provar que a lista de requisitos está completa ou que os pesos são justos. A ferramenta não envia telemetria. Exemplos são fictícios e não incluem dados de jogos comerciais.

O código do PortKit usa licença MIT. Essa licença não se estende a jogos ou assets que cada usuário catalogar.
