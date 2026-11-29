# Tiques de texto gerado por IA, em português

Aplica-se a qualquer prosa em português que este projeto produza: notebooks,
READMEs, textos de método, mensagens longas. O texto do artigo é em inglês e
segue `style-traits.md`; o *método* de revisão é o mesmo, e as regras abaixo são
a versão em português dele.

## Como usar (leia antes das regras)

1. **Nenhum tique isolado prova autoria de máquina.** Os sinais valem lidos em
   conjunto e no contexto. A regra que decide é "revisar como leitor", não "caçar
   a palavra".
2. **Detector automático não reprova texto.** Liang et al. 2023 (*Patterns*)
   mostraram que detectores penalizam sistematicamente quem escreve fora do
   padrão canônico. O linter deste projeto, em `--lang pt`, **gera candidatos
   para revisão**; quem reprova é o revisor.
3. **Os tiques envelhecem.** "Mergulhar" foi marca de 2023 e caiu; o travessão
   varia por modelo. Regras estruturais duram mais que listas de palavras
   proibidas, que precisam ser recalibradas. As listas abaixo são ponto de
   partida, não escritura.
4. **Não escrever pior de propósito.** Ter poucos erros, pontuação correta e
   léxico rico não é sinal de máquina. O alvo é tirar o ritmo de máquina, não
   baixar o nível.

## 1. Tiques estruturais — fortes sozinhos

Um único caso já justifica reescrever a frase.

### 1.1 Negação em espelho

Anunciar o que a coisa *não* é antes de dizer o que ela é. É o tique mais
frequente em português: "não apenas" aparece 6,8× mais em texto de máquina, e
"não só… mas também" cobre 43,5% dos textos de máquina contra 10,8% dos humanos.

Padrões: `não é X, é Y` · `não apenas A, mas B` · `não só X, mas também Y` ·
`mais do que X, é Y` · `deixa de ser X e passa a ser Y`.

> Antes: "Um baseline que não é uma previsão, mas um nowcast."
> Depois: "O alvo é um nowcast." (ou: "A semana a prever não existe ainda.")

Uma correção de confusão real, uma vez, continua valendo. O defeito é o ritmo:
quando a negação vira o modo padrão de abrir a frase, o texto passa a corrigir
algo que o leitor não pensou.

### 1.2 Metalinguagem

O texto narrando o próprio texto.

Padrões: `este texto/artigo/documento argumenta` · `como vimos acima` ·
`conforme mencionado` · `a seguir apresentamos` · `vale ressaltar` ·
`cabe destacar` · `é importante notar` · `convém lembrar`.

> Antes: "Vale ressaltar que, como vimos acima, este documento apresenta três
> modelos."
> Depois: "Três modelos entram na comparação."

### 1.3 Conclusão que só resume

Fórmulas de fechamento que repetem o que já foi dito. Aparecem em 23,2% dos
textos de máquina contra 3,5% dos humanos.

Padrões: `em suma` · `em síntese` · `em resumo` · `em conclusão` ·
`conclui-se que` · `diante do exposto` · `em última análise` · `portanto` no fim
de seção.

> Termine em conteúdo: um número, uma consequência, o próximo passo.

### 1.4 Atribuição vaga e falsa amplitude

`Especialistas afirmam` · `estudos mostram` · `pesquisas indicam` sem fonte. E
`de X a Y` sem que X e Y delimitem nada.

> Antes: "Estudos mostram que os resultados variam de pequenos surtos a grandes
> epidemias."
> Depois: "Nos 153 semanas medidas, o erro mediano do SARIMA foi de 6.199 casos."

### 1.5 Análise superficial com gerúndio

Fechar a frase com um gerúndio que finge analisar: `destacando a importância
de` · `refletindo a necessidade de` · `contribuindo para` · `evidenciando` ·
`permitindo` · `garantindo`.

> Antes: "A busca melhora a cobertura, refletindo a importância de dados
> complementares."
> Depois: "A busca não melhorou a cobertura: 0,78 contra 0,95 prometidos."

## 2. Tiques de superfície — fracos sozinhos

Só aja se houver **dois ou mais na mesma vizinhança**. Um travessão isolado não
diz nada.

- **Travessão (—)** como pontuação. Substitua por vírgula, dois-pontos,
  parênteses ou ponto final.
- **Exclamação e interrogação quase ausentes.** Humano usa muito mais; a
  ausência de ambas num texto inteiro é suspeita.
- **Ponto e vírgula ausente.** Idem.
- **Ritmo uniforme.** Desvio-padrão do tamanho das frases baixo, e nenhuma frase
  curta num texto longo.
- **Mesma abertura repetida.** Dois ou mais parágrafos consecutivos começando
  com as mesmas duas palavras.
- **Negrito decorativo, títulos e listas em prosa corrida.**
- **Trio forçado** — "rápido, robusto e escalável" — quando só dois atributos
  existem e o terceiro preenche.
- **Markdown residual em prosa** (`**`, `##`), emoji, aspas curvas misturadas com
  retas.

## 3. Palavras e expressões, por força

Ordenadas pela frequência relativa em português (quantas vezes mais aparecem em
texto de máquina que humano). **Não são proibidas**: sinalize quando aparecerem
duas ou mais no mesmo parágrafo, ou combinadas com um tique estrutural.

| Força | Termos |
|---|---|
| Muito forte | `contribui para` (33×) · `fortalecer` (28×) · `equilíbrio` (20×) · `essencial para` (14×) · `é fundamental` (13,5×) · `para garantir` (10×) · `panorama` · `cenário` · `cada vez mais` (3,5×) |
| Forte | `fundamental` · `essencial` · `crucial` · `vital` · `robusto` · `dinâmico` · `desempenha um papel` · `é um marco` · `testamento` · `alavancar` · `potencializar` · `impulsionar` · `fomentar` · `aprimorar` · `desvendar` |
| Média | `além disso` (4,5×) · `além` (2,8×) · `podem` (2,8×) · `pode` (2,1×) · `especialmente` (7×) · `desafios` (6,6×) · `importante` (2,7×) · `destacar` · `ressaltar` · `enfatizar` · `mergulhar` · `jornada` |

O tique de fundo que a tabela não captura: texto de máquina em português é mais
**formal, estruturado, positivo e motivacional**, com menos marcadores
cognitivos e afetivos e menos termos negativos que o humano (Rodrigues, Sturm &
Pinheiro 2026, *iScience*). Fica liso demais. Onde o dado é incômodo, o texto
deve ficar incômodo.

## 4. Verbos e expressões de marketing

`alavancar` · `endereçar` · `impactar` · `performar` · `otimizar` · `mitigar` ·
`viabilizar` · `proporcionar` · `orquestrar` · `suportar` (no sentido de
permitir). Português tem verbo simples: usar, tratar, melhorar, permitir,
reduzir.

## 5. Como revisar

Quatro passadas, na ordem, depois de escrever:

1. **Fidelidade.** Todo número, data e nome de arquivo tem origem. Nada
   inventado.
2. **Arquitetura.** O ponto de cada parágrafo está na primeira frase. Parágrafos
   de tamanhos diferentes. Nenhum parágrafo termina resumindo a si mesmo.
3. **Léxico e padrão.** Rode `python3 .claude/skills/scientific-writing/scripts/lint_prose.py ARQUIVO --lang pt`.
   Corrija cada apontamento reescrevendo a frase, não trocando sinônimo no mesmo
   molde.
4. **Leitura fria.** Releia como quem lê uma vez e vai embora: sobrou explicação
   que o leitor não pediu? A ordem faz o leitor rolar até o que interessa?

## Fontes

- Wikipédia, *Signs of AI writing* (WikiProject AI Cleanup) —
  <https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing>
- Rodrigues, Sturm & Pinheiro (2026), *iScience* —
  doi:10.1016/j.isci.2026.114976 (comparação humano vs máquina em português)
- *The words that give AI away, in seven languages* (2026, pré-print, Zenodo) —
  tabelas de frequência por idioma, incluindo português
- Liang et al. (2023), *Patterns* — arXiv:2304.02819 (viés dos detectores)
- Pangram Labs, *9 Signs of AI Writing* e Graphite, *AI Tells* — dados de
  fornecedor de detector, usados só como ordem de grandeza
- *The Economist* (2026), cobertura em *Fast Company* — o travessão deixou de ser
  sinal; os novos são pontuação escassa e nominalização
- `blader/humanizer` — modelo de estrutura de skill (tique forte sozinho vs fraco
  sozinho)
