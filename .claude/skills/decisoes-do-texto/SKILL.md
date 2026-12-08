---
name: decisoes-do-texto
description: >-
  Constrói ou revisa uma seção do manuscrito decisão por decisão, com o autor
  escolhendo cada uma. Modo construir: a lista de argumentos sai do brief e o
  texto só é escrito depois que os argumentos foram resolvidos. Modo revisar: a
  lista sai da leitura de um texto que já existe, e cada argumento é levado ao
  autor com as opções que existiam e o custo de cada uma. Toda escolha fica
  registrada em `texts/<seção>.decisoes.md`, com data, motivo e o commit contra
  o qual foi dada. Use quando o usuário disser "vamos escrever a seção X",
  "revisar a introdução decisão por decisão", "percorrer o texto", "coautoria",
  "o que eu já assinei desse texto", ou quando uma seção de `texts/` precisar
  ser construída ou conferida com o autor no circuito.
---

# Decisões do texto

Uma seção de `texts/` só passa a existir como texto assinado quando cada
argumento dela foi escolhido por você. Esta skill conduz essa escolha, um
argumento por vez, e grava o resultado ao lado do texto.

O problema que ela resolve tem nome e é medível: **texto morto** é o trecho pelo
qual você não conseguiria responder se a banca perguntasse "por que assim e não
de outro jeito?". A defesa é um passo do plano de entrega, e esta skill é o
mesmo exercício, por seção, meses antes.

Escreva seguindo a seção "How to write here" do [`AGENTS.md`](../../../AGENTS.md).
O texto da seção é inglês; tudo o mais — o registro, as perguntas, o chat — é
português.

## A unidade é o argumento, não a frase

**Argumento** é uma afirmação que a seção precisa sustentar. O teste: apague o
argumento. Se a seção continua fazendo o caso dela sem ele, o que saiu era
ornamento.

Na introdução atual são dezesseis, não quarenta. Frase a frase seria uma era de
perguntas e a maioria delas não vale resposta. Se você não consegue nomear o
argumento em uma linha, ele não está pronto para virar pergunta.

## As cinco regras

1. **Nenhum argumento vira texto antes de resolvido.** Vale nos dois modos. O
   texto é montado dos argumentos resolvidos, nunca o contrário.
2. **Toda opção vem com a consequência, não com o nome.** E a consequência
   inclui **o que quebra**: escolher B derruba qual frase deste texto, qual
   regra de `notes/00`–`06`, qual número de um README. Opção sem consequência
   declarada é uma palavra, não uma opção.
3. **Recomendar só quando não importa.** Onde as opções levam ao mesmo lugar,
   recomende e siga. Onde a escolha muda o que o paper afirma, **não recomende**:
   pergunte e espere o motivo vir de você. A recomendação deixa a conversa
   rápida e é exatamente o que transforma o registro em carimbo — pergunta com
   resposta pronta aumenta a satisfação e reduz o escrutínio.
4. **O registro é append-only, ao lado do texto, preso ao commit.** Nunca
   reescrito: cada ratificação é uma entrada nova, com data. Texto editado
   depois → a unidade volta a `aberta`, porque a ratificação era sobre outra
   versão.
5. **A ordem das perguntas é por impacto.** Primeiro o argumento que, respondido
   de outro jeito, mais mudaria o texto. Não a ordem dos parágrafos.

## Modo revisar

O caso de um texto que já existe.

1. **Leia e proponha o inventário.** Liste os argumentos da seção, um por linha,
   cada um com a escolha que já está feita no texto. Entregue a lista e pare.
   Nada de pergunta ainda: você risca, mantém ou acrescenta. Inventário revisado
   é mais barato que pergunta errada.
2. **Meça antes de perguntar o que é medível.** Números e marcadores de citação
   que não têm lastro em disco fora do próprio texto são pergunta obrigatória —
   e essa medição não se faz de memória. Rode a busca literal no repositório e
   diga o que achou.
3. **Abra um argumento por vez**, na ordem de impacto, no formato abaixo.
4. **Aplique a escolha.** Se for manter, o texto fica. Se for alterar, reescreva
   a passagem **e** liste o que mudou junto — frase que caiu, número que saiu,
   citação que ficou sem referente.
5. **Feche o registro da seção**: ratificado, aberto, alterado.

## Modo construir

A lista de argumentos sai do brief — notas, bullets, uma frase de pedido — em vez
de sair do texto. Os passos 3 a 5 são idênticos. O texto é escrito ao fim, dos
argumentos resolvidos, e não antes.

Comece pelo inventário mesmo aqui: um brief de dez linhas vira uma lista de
argumentos que você lê antes de qualquer redação.

## O formato de uma decisão

QOC, adaptado ao repositório: Pergunta, Opções, Critérios.

    **A3 — o alvo conta casos por semana de início de sintomas**
    No texto hoje: início de sintomas, com o motivo declarado em §5.

    A — manter início de sintomas.
        Cada caso fica na semana em que aconteceu; a série acompanha a
        transmissão. Custo: usar a coluna de início do SINAN, não a de
        notificação.
    B — passar para semana de notificação.
        É o padrão publicado e o que a vigilância usa no dia a dia. Custo: a
        série passa a retratar o fluxo de digitação, e cai a frase que justifica
        corrigir atraso de notificação — ela perde o referente.

    Sua escolha: ___

Regras do formato:

- **Uma pergunta por vez.** Ou um grupo pequeno e inseparável.
- **A opção "manter como está" é sempre uma opção**, e vem com o custo dela.
- **Toda consequência diz o que quebra**, não só o que melhora.
- **Opção que exigir medição nova não é escrita.** Número que o pipeline não
  produz, recorte que não foi rodado, boletim que não está no repositório: diga
  o que teria que ser rodado ou buscado, e deixe a unidade aberta. Nunca
  preencha com estimativa.
- **Nada avança com dúvida aberta.** Se a resposta não veio, a unidade fica
  aberta; não escolha por você.

## O registro

`texts/<seção>.decisoes.md`, ao lado do texto. Registro longe do texto vira
documento que ninguém abre.

    # Decisões — introduction

    Revisão de 2026-11-30, sobre o texto no commit `bb24ea8`.
    Argumentos: 14. Ratificados: 1. Abertos: 13.

    ## D01 — a contagem de casos é medição deste repositório
    - **Pergunta:** de onde vêm os 1.696.058 casos de 2023 e os 6.540.507 de 2024?
    - **No texto:** `texts/introduction.md`, primeiro parágrafo
    - **Opções:** A — manter os números declarando a regra de contagem e citando
      a fonte dos dados; B — tirar os números e manter só a citação; C — buscar
      boletim publicado que afirme o total de 2024.
    - **Escolhida:** A
    - **Motivo:** os números são medição deste repositório sobre o SINAN e o
      paper citado não publica total anual; sem a regra de contagem, a citação
      fica presa a uma afirmação que a fonte não faz.
    - **O que sustenta:** `data/epidemiological/SINAN/SINAN_dengue_cases.csv.gz`,
      somando `case_count` por ano de `ew_symptom_onset`.
    - **Ratificado:** 2026-11-30, por você, sobre `bb24ea8`.
    - **Estado:** fechada

O campo **O que sustenta** é o que o paper não carrega e a banca pergunta: a
medição, o caminho do arquivo, o comando. O texto cita a fonte dos dados; o
registro guarda a conta.

Estados possíveis, e eles discordam de propósito — como `fechado` e `provado` no
plano de entrega:

| Estado | Quer dizer |
|---|---|
| `aberta` | o argumento está no texto e ninguém perguntou |
| `ratificada` | você escolheu, com motivo, contra um commit |
| `alterada` | você escolheu diferente do que estava no texto, e o texto mudou |
| `confirmada em bloco` | você mandou considerar tudo confirmado sem pergunta. É um estado distinto de `ratificada`, e o registro diz qual foi |
| `pendente de medição` | a resposta exige rodar ou buscar algo que não existe no repositório |

## Regras duras

- **Você fecha, a skill não.** Nunca marque `ratificada` sem a escolha ter vindo
  de você, na conversa. Registro gravado não é autorização.
- **Nunca invente motivo, número ou referência.** Motivo sem resposta sua fica
  em branco e a unidade fica aberta.
- **Nunca edite `notes/00`–`06` nem `notes/plano.md`** por causa de uma decisão
  do texto. Diga o que mudou e proponha.
- **A escrita da seção segue a skill `scientific-writing`**: pelo menos quatro
  passadas e o linter, com zero falha dura, antes de a passagem revisada voltar
  ao arquivo.
- **Uma seção por vez.** Não percorra duas seções na mesma passada.
- **A contagem é o resultado principal do registro.** "9 de 14 ratificados" é a
  resposta à pergunta "quanto deste texto é meu?" — e ela só vale se os estados
  não forem inflados.
