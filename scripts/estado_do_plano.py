#!/usr/bin/env python3
"""Estado medido do plano de entrega — o que a skill `plano-entrega` lê antes de opinar.

O plano (`notes/plano.md`) diz o que fecha em cada passo e qual artefato prova
que fechou. Este script mede a segunda metade — o artefato existe? está no git? —
e mede também o resto do repositório: o estado declarado de cada caminho em
`notes/`, os estágios do avaliador em `src/forecast/README.md`, as famílias de
literatura em `articles/`, os produtos em `data/`, e o que foi commitado.

POR QUE SCRIPT E NÃO AGENTE. A parte que se mede não pode ser lembrada de
cabeça. Um agente que "lê o repositório" relata o que esperava encontrar, e
relata na mesma voz confiante quando erra; um `Path.exists()` não tem expectativa.
O que sobra para o agente é o JULGAMENTO — o que andou, o que não andou, e qual é
a próxima entrega — que é justamente a parte que nenhuma medição decide.

O SCRIPT NÃO ESCREVE NADA. Não marca passo como concluído, não edita o plano.
Quem edita é a skill, depois de ler isto e depois de você confirmar. Um script
que se autodeclara concluído é um script que mente: a existência de um arquivo
não é o mesmo que o passo estar fechado, e a diferença entre as duas é o que se
quer enxergar.

FECHADO E PROVADO SÃO DUAS COLUNAS, e elas discordam. Fechado é o `[x]` que você
escreveu na lista. Provado é o que a medição achou no disco. Um item marcado cuja
prova sumiu, e uma prova no lugar certo sem marca, são as duas coisas que esta
leitura existe para mostrar — por isso as duas viajam separadas até a saída.

O QUE ELE NÃO CONSEGUE VER, e por isso não finge ver:

  - Se o NÚMERO dentro do artefato é o número certo. Ele vê que a tabela de
    métricas existe; se ela tem 150 semanas ou 557, quem lê confere.
  - Se o passo fez o que prometia. Existir não é o mesmo que estar correto.
  - O que está na sua cabeça. Prazo que mudou, decisão tomada numa conversa.

O FORMATO QUE ELE LÊ é o do plano em vigor, e não uma tabela:

    ### Passo 3 — Os quatro baselines que faltam · até 2026-12-11

    - [x] SARIMA e SARIMAX com busca — confirma: `data/forecast/baselines/*.parquet`.
          **Feito em 2026-11-29**, por você: os dois sobre a ordem congelada.

Um passo é um cabeçalho `### Passo N — título · até AAAA-MM-DD`; os itens são as
linhas `- [ ]` e `- [x]` abaixo dele, e cada item continua nas linhas indentadas.
A prova de um item é o que vier depois de `confirma:`, e só o que estiver entre
crases sem espaço conta como caminho. Item sem `confirma:`, ou com um `confirma:`
que não traz caminho, sai como sem prova — e a saída mostra a frase que você
escreveu ali, em vez de adivinhar o arquivo.

Uso:
    uv run python scripts/estado_do_plano.py
    uv run python scripts/estado_do_plano.py --hoje 2026-12-05   # simula outra data
    uv run python scripts/estado_do_plano.py --json
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

PLAN_PATH = "notes/plano.md"
RULER_DOC = "src/forecast/README.md"

# Cada família de produto é um rótulo e um glob, não um nome de arquivo exato:
# o nome do produto muda quando o recorte muda (por horizonte, por nível), e um
# script que quebra a cada renomeação é um script que você para de rodar.
PRODUCTS: list[tuple[str, str]] = [
    ("SINAN — série de casos", "data/epidemiological/SINAN/SINAN_*_cases.parquet"),
    ("Clima — UF × EW", "data/climate/era5/ERA5_UF_EW.parquet"),
    ("GT busca — EW", "data/google_trends/GoogleTrends_search_EW.parquet"),
    ("GT related — mensal", "data/google_trends/GoogleTrends_related_query_monthly.parquet"),
    ("Notícia — corpus de texto", "data/pipeline/news/EBC_dengue_text.parquet"),
    ("Notícia — léxico (braço 01)", "data/pipeline/news/EBC_dengue_lexicon_EW.parquet"),
    ("Notícia — embeddings (braço 02)", "data/pipeline/news/EBC_dengue_embeddings_EW.parquet"),
    ("Notícia — tópicos (braço 03)", "data/pipeline/news/EBC_dengue_topics_EW.parquet"),
    ("Previsão — previsões", "data/forecast/*predictions.parquet"),
    ("Previsão — métricas", "data/forecast/*metrics.parquet"),
    ("Previsão — quantis", "data/forecast/*quantiles.parquet"),
    ("Previsão — faixas centrais", "data/forecast/*intervals.parquet"),
]

BACKTICK = re.compile(r"`([^`]+)`")
DATE = re.compile(r"\b(\d{4}-\d{2}-\d{2})\b")
STEP_HEADING = re.compile(r"^###\s*Passo\s+(\d+)\s*[—–-]\s*(.+?)\s*$")
CHECK_ITEM = re.compile(r"^-\s*\[([ xX])\]\s*(.*)$")
CONFIRMA = re.compile(r"confirma:", re.IGNORECASE)
FEITO_EM = re.compile(r"\*\*Feito em\s+(\d{4}-\d{2}-\d{2})\*\*", re.IGNORECASE)
ESTADO = re.compile(r"\*\*Estado:\*\*\s*([^—\n]+)")
CHECKBOX_OPEN = re.compile(r"^\s*-\s*\[ \]")
CHECKBOX_DONE = re.compile(r"^\s*-\s*\[x\]", re.IGNORECASE)
STAGE_ROW = re.compile(r"^\|")


# --------------------------------------------------------------------------- #
# o plano: passos, itens, provas
# --------------------------------------------------------------------------- #


@dataclass
class Item:
    """Uma linha de trabalho dentro de um passo: o que fazer, e o que prova que foi feito."""

    texto: str
    marcado: bool
    confirma: str = ""
    provas: list[str] = field(default_factory=list)
    feito_em: date | None = None
    nota_feito: str = ""
    encontrado: list[str] = field(default_factory=list)
    faltando: list[str] = field(default_factory=list)
    fora_do_git: list[str] = field(default_factory=list)

    @property
    def sem_prova(self) -> bool:
        """Nenhum caminho declarado. Não é erro: metade dos itens do plano é escrita."""
        return not self.provas

    @property
    def prova_ausente(self) -> bool:
        """Declarou caminho e o caminho não está lá — ou está fora do git."""
        return bool(self.faltando or self.fora_do_git)

    @property
    def medida(self) -> str:
        if self.sem_prova:
            return "sem prova declarada"
        if self.faltando and self.encontrado:
            return "parcial"
        if self.faltando:
            return "não existe"
        if self.fora_do_git:
            return "no disco, fora do git"
        return "existe"


@dataclass
class Step:
    """Um passo do plano: uma semana, uma data, e os itens que ele fecha."""

    numero: int
    titulo: str
    vence: date | None
    nota: str = ""
    itens: list[Item] = field(default_factory=list)

    @property
    def fechados(self) -> int:
        return sum(1 for i in self.itens if i.marcado)

    @property
    def total(self) -> int:
        return len(self.itens)

    @property
    def acabou(self) -> bool:
        return bool(self.itens) and self.fechados == self.total

    def abertos(self) -> list[Item]:
        return [i for i in self.itens if not i.marcado]

    def marcados_sem_prova(self) -> list[Item]:
        """Você marcou, e o caminho que o item declara não está no disco ou está fora do git."""
        return [i for i in self.itens if i.marcado and i.prova_ausente]

    def sem_prova_declarada(self) -> list[Item]:
        return [i for i in self.itens if i.sem_prova]

    def atraso(self, hoje: date) -> int:
        """Dias desde o vencimento, ou 0 se o passo acabou ou ainda não venceu."""
        if self.acabou or self.vence is None or self.vence >= hoje:
            return 0
        return (hoje - self.vence).days


@dataclass
class Plan:
    entrega: date | None
    defesa: date | None
    passos: list[Step]

    def proximo(self, hoje: date) -> Step | None:
        """O primeiro passo que ainda não fechou. É o que fazer agora.

        Passo fechado sai da conta mesmo que a data dele ainda não tenha passado.
        Sem isso, um passo concluído um dia antes do prazo continua sendo
        anunciado como "próximo" até o prazo vencer — e o relatório manda fazer o
        que já está feito.
        """
        for s in self.passos:
            if not s.acabou:
                return s
        return None

    def atrasados(self, hoje: date) -> list[tuple[Step, int]]:
        return [(s, d) for s in self.passos if (d := s.atraso(hoje)) > 0]


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.is_file() else ""


def header_date(texto: str, rotulo: str) -> date | None:
    """`**Prazo:**` ou `**Defesa:**` no cabeçalho do plano."""
    m = re.search(rf"\*\*{rotulo}:\*\*[^\n]*?(\d{{4}}-\d{{2}}-\d{{2}})", texto)
    return date.fromisoformat(m.group(1)) if m else None


def parse_plan(plan_file: Path) -> Plan:
    """Lê o plano. O que não estiver no formato esperado é ignorado, não adivinhado."""
    texto = read(plan_file)
    passos: list[Step] = []
    corpo: list[str] | None = None
    atual: Step | None = None

    def fecha() -> None:
        nonlocal corpo, atual
        if atual is not None:
            atual.itens = parse_items(corpo or [])
            passos.append(atual)
        corpo, atual = None, None

    for linha in texto.splitlines():
        m = STEP_HEADING.match(linha)
        if m:
            fecha()
            titulo, nota, vence = parse_step_heading(m.group(2))
            atual, corpo = Step(numero=int(m.group(1)), titulo=titulo, vence=vence, nota=nota), []
            continue
        if linha.startswith("#"):
            fecha()  # o passo acabou; o que vem depois é outra seção do documento
            continue
        if corpo is not None:
            corpo.append(linha)
    fecha()

    return Plan(
        entrega=header_date(texto, "Prazo"),
        defesa=header_date(texto, "Defesa"),
        passos=passos,
    )


def parse_step_heading(resto: str) -> tuple[str, str, date | None]:
    """`Clima e busca entram · meio período, até 2026-12-25`
    → (`Clima e busca entram`, `meio período`, 2026-12-25).
    """
    partes = [p.strip() for p in resto.split("·")]
    titulo = partes[0]
    nota = ", ".join(partes[1:]) if len(partes) > 1 else ""
    datas = DATE.findall(resto)
    vence = date.fromisoformat(datas[-1]) if datas else None
    nota = re.sub(r",?\s*até\s+\d{4}-\d{2}-\d{2}", "", nota).strip(" ,")
    return titulo, nota, vence


def parse_items(linhas: list[str]) -> list[Item]:
    """Os itens de um passo. A continuação é a linha indentada; o resto é ignorado."""
    itens: list[Item] = []
    atual: list[str] | None = None
    marcado = False

    def fecha() -> None:
        nonlocal atual
        if atual is not None:
            itens.append(build_item(atual, marcado))
        atual = None

    for linha in linhas:
        m = CHECK_ITEM.match(linha)
        if m:
            fecha()
            marcado = m.group(1).lower() == "x"
            atual = [m.group(2)]
        elif atual is not None and linha[:1].isspace() and linha.strip():
            atual.append(linha.strip())
    fecha()
    return itens


def build_item(partes: list[str], marcado: bool) -> Item:
    """Um item, já separado em tarefa / confirmação / registro de fechamento."""
    bruto = re.sub(r"\s+", " ", " ".join(p.strip() for p in partes)).strip()

    feito_em, nota_feito = None, ""
    m = FEITO_EM.search(bruto)
    if m:
        feito_em = date.fromisoformat(m.group(1))
        nota_feito = re.sub(r"\s+", " ", bruto[m.end() :]).strip(" :,.")
        bruto = bruto[: m.start()].strip()

    m = CONFIRMA.search(bruto)
    if m:
        texto, confirma = bruto[: m.start()], bruto[m.end() :].strip()
    else:
        texto, confirma = bruto, ""

    return Item(
        texto=texto.strip(" —-–,"),
        marcado=marcado,
        confirma=confirma.strip(" —-–,"),
        provas=parse_proofs(texto, confirma),
        feito_em=feito_em,
        nota_feito=nota_feito,
    )


def parse_proofs(texto: str, confirma: str) -> list[str]:
    """As provas de um item, juntando as duas formas que o plano usa.

    Depois de `confirma:` vale qualquer trecho entre crases sem espaço: é a
    declaração que você escreveu, e ela pode nomear o documento sem a pasta
    (`00-protocolo-comparacao.md`). Fora do `confirma:`, só o que tem barra conta
    — `texts/multimodal_forecasting.md` é onde o item diz que o manuscrito fica, e
    sem esta parte ele sairia como item sem prova. Um token sem barra fora do
    `confirma:` é nome de coisa, não arquivo: `histórico` é o nome de um conjunto
    de features, e procurá-lo no disco acusaria falta de um arquivo que nunca
    existiu.
    """
    provas = parse_proof(confirma) + [t for t in parse_proof(texto) if "/" in t]
    return list(dict.fromkeys(provas))


def parse_proof(cell: str) -> list[str]:
    """Só o que pode ser caminho conta como prova.

    A confirmação é markdown, e markdown usa crase para mais do que caminho: um
    `comando`, um `nome de coluna`. Tomar todo trecho entre crases por caminho
    faria o script anunciar como FALTA algo que nunca foi um arquivo — e um
    relatório que acusa falta onde não há é um relatório que você aprende a
    ignorar. Caminho não tem espaço; prosa tem.
    """
    return [token for token in BACKTICK.findall(cell) if token and not re.search(r"\s", token)]


def measure_steps(plan: Plan, root: Path) -> None:
    """Para cada item: os artefatos que ele declara existem? estão no git?

    A prova aceita duas formas, porque nem todo item se prova por existência.
    `caminho` prova que o artefato foi produzido; `caminho#marcador` prova que ele
    diz o que o item prometia — o README do avaliador que passou a descrever o
    WIS, o protocolo que passou a declarar a janela pontuada. Sem a segunda
    forma, todo documento que já existe apareceria como passo fechado no dia em
    que foi criado, e o item nunca teria como fechar.

    Continua sendo prova fraca: o marcador mostra que a palavra está lá, não que
    o número ao lado dela está certo. Quem fecha o passo é quem lê.
    """
    for passo in plan.passos:
        for item in passo.itens:
            for token in item.provas:
                hits, marker = resolve(token, root)
                if not hits or (marker and not any(contains(p, marker) for p in hits)):
                    item.faltando.append(token)
                    continue
                item.encontrado.append(token)
                if any(is_uncommitted(p, root) for p in hits):
                    item.fora_do_git.append(token)


def resolve(token: str, root: Path) -> tuple[list[Path], str]:
    """Onde procurar o caminho que o item declara.

    Caminho com barra (`notes/x.md`) é procurado a partir da raiz, que é onde o
    plano escreve os caminhos. Nome sem barra (`00-protocolo-comparacao.md`) é
    procurado pelo nome, em qualquer pasta: o plano escreve assim quando o
    documento é conhecido pelo nome, e procurá-lo na raiz acusaria falta de um
    arquivo que está em `notes/`. Um relatório que acusa falta onde não há é um
    relatório que você aprende a ignorar — que é o defeito caro aqui.
    """
    pattern, marker = split_proof(token)
    if not pattern:
        return [], marker
    if "/" in pattern:
        return sorted(p for p in root.glob(pattern) if p.is_file()), marker
    return sorted(p for p in root.rglob(pattern) if p.is_file()), marker


def split_proof(token: str) -> tuple[str, str]:
    """`data/forecast/*.parquet#WIS` → (`data/forecast/*.parquet`, `WIS`)."""
    path, _, marker = token.partition("#")
    return path, marker


def contains(path: Path, marker: str) -> bool:
    """Marcador em arquivo de texto. Binário não tem marcador — e não é erro."""
    try:
        return marker in path.read_text(encoding="utf-8", errors="strict")
    except (OSError, UnicodeDecodeError):
        return False


def is_uncommitted(path: Path, root: Path) -> bool:
    """Artefato que existe no disco e não está no git. Trabalho em risco."""
    try:
        rel = path.relative_to(root).as_posix()
    except ValueError:
        return False
    out = git(["status", "--porcelain", "--", rel], root)
    return bool(out.strip())


# --------------------------------------------------------------------------- #
# o resto do repositório
# --------------------------------------------------------------------------- #


def measure_paths(root: Path) -> list[dict[str, object]]:
    """O estado declarado de cada caminho de pesquisa, e quantas pendências restam."""
    rows: list[dict[str, object]] = []
    for f in sorted((root / "notes").glob("[0-9][0-9]-*.md")):
        text = read(f)
        estado = ESTADO.search(text)
        rows.append(
            {
                "arquivo": f.name,
                "estado": estado.group(1).strip() if estado else "(sem estado declarado)",
                "abertas": sum(1 for line in text.splitlines() if CHECKBOX_OPEN.match(line)),
                "fechadas": sum(1 for line in text.splitlines() if CHECKBOX_DONE.match(line)),
            }
        )
    return rows


def measure_ruler(root: Path) -> list[dict[str, str]]:
    """Os estágios do avaliador, lidos da tabela do próprio README dele.

    Três armadilhas, as três encontradas rodando isto:

    1. O README escreve o estágio em palavra (`complete`, `implemented`, `next`),
       não em emoji — o emoji é a leitura, não a fonte.
    2. O mesmo documento tem uma SEGUNDA tabela, de decisões em aberto, também
       com três colunas. Sem parar no fim da primeira, "Horizon" e "Level"
       entram como se fossem estágios do avaliador — e uma seção que inventa
       estágios é uma seção que você aprende a pular.
    3. Uma palavra nova de estado aparecia como `?`. O estágio construído mas
       ainda não ratificado (`implemented`) é uma leitura legítima: ele sai
       marcado, com a palavra crua ao lado, para que a diferença entre construído
       e aprovado continue visível em vez de virar um "?" que ninguém lê.
    """
    rows: list[dict[str, str]] = []
    started = False
    for line in read(root / RULER_DOC).splitlines():
        if not STAGE_ROW.match(line):
            if started:
                break  # a tabela de estágios acabou; o que vem depois é outra coisa
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) != 3 or set(cells[0].strip("`")) <= {"-"}:
            continue
        if cells[0] in {"Stage"} or cells[0].strip("`") == "Stage":
            started = True
            continue
        palavra = cells[2].strip("*").lower()
        if "✅" in palavra or "complete" in palavra or "implemented" in palavra:
            mark = "✅"
        elif "⬜" in palavra or "next" in palavra or "todo" in palavra:
            mark = "⬜"
        else:
            mark = "?"
        rows.append({"estagio": cells[0].strip("`"), "estado": mark, "palavra": palavra})
    return rows


def measure_literature(root: Path) -> list[dict[str, object]]:
    """As famílias de literatura: o relatório existe? quantas fichas foram escritas?"""
    rows: list[dict[str, object]] = []
    for d in sorted((root / "articles").iterdir()):
        if not d.is_dir():
            continue
        rows.append(
            {
                "familia": d.name,
                "relatorio": (d / "relatorio.md").is_file(),
                "ranking": (d / "ranking.md").is_file(),
                "fichas": len(list((d / "fichas").glob("*.json"))) if (d / "fichas").is_dir() else 0,
            }
        )
    return rows


def measure_products(root: Path) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for label, pattern in PRODUCTS:
        hits = sorted(root.glob(pattern))
        rows.append(
            {
                "produto": label,
                "existe": bool(hits),
                "arquivos": len(hits),
                "nao_commitado": any(is_uncommitted(p, root) for p in hits),
            }
        )
    return rows


def measure_git(root: Path, since_days: int) -> dict[str, object]:
    log = git(
        ["log", f"--since={since_days} days ago", "--pretty=%ad %s", "--date=short"], root
    )
    commits = [line for line in log.splitlines() if line.strip()]
    dirty = [line for line in git(["status", "--porcelain"], root).splitlines() if line.strip()]
    return {
        "commits_na_janela": len(commits),
        "commits": commits,
        "nao_commitado": len(dirty),
    }


def git(args: list[str], root: Path) -> str:
    """Git é opcional: fora de um repositório ou sem o binário, a medição continua."""
    try:
        return subprocess.run(
            ["git", *args],
            cwd=root,
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        ).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


# --------------------------------------------------------------------------- #
# leitura
# --------------------------------------------------------------------------- #


def build_report(root: Path, hoje: date, since_days: int) -> dict[str, object]:
    plan = parse_plan(root / PLAN_PATH)
    measure_steps(plan, root)

    def dias(alvo: date | None) -> int | None:
        return (alvo - hoje).days if alvo else None

    def item_json(i: Item) -> dict[str, object]:
        return {
            "texto": i.texto,
            "marcado": i.marcado,
            "feito_em": i.feito_em.isoformat() if i.feito_em else None,
            "confirma": i.confirma,
            "provas": i.provas,
            "existe": i.encontrado,
            "falta": i.faltando,
            "nao_commitado": i.fora_do_git,
            "medida": i.medida,
            "prova_ausente": i.prova_ausente,
        }

    proximo = plan.proximo(hoje)
    atrasados = plan.atrasados(hoje)
    return {
        "hoje": hoje.isoformat(),
        "entrega": plan.entrega.isoformat() if plan.entrega else None,
        "defesa": plan.defesa.isoformat() if plan.defesa else None,
        "dias_para_entrega": dias(plan.entrega),
        "dias_para_defesa": dias(plan.defesa),
        "passos": [
            {
                "numero": s.numero,
                "titulo": s.titulo,
                "nota": s.nota,
                "vence": s.vence.isoformat() if s.vence else None,
                "fechados": s.fechados,
                "total": s.total,
                "acabou": s.acabou,
                "atraso_dias": s.atraso(hoje),
                "itens": [item_json(i) for i in s.itens],
            }
            for s in plan.passos
        ],
        "proximo_passo": proximo.numero if proximo else None,
        "passos_fechados": sum(1 for s in plan.passos if s.acabou),
        "passos_total": len(plan.passos),
        "atrasados": [{"numero": s.numero, "dias": d} for s, d in atrasados],
        "caminhos": measure_paths(root),
        "regua": measure_ruler(root),
        "literatura": measure_literature(root),
        "produtos": measure_products(root),
        "git": measure_git(root, since_days),
        "janela_dias": since_days,
    }


def corta(texto: str, limite: int) -> str:
    """Corta na palavra, não no caractere. Um título partido ao meio não se lê."""
    if len(texto) <= limite:
        return texto
    return texto[:limite].rsplit(" ", 1)[0].rstrip(" ,;:—–-") + "…"


def render(report: dict[str, object]) -> str:
    passos = report["passos"]
    caminhos = report["caminhos"]
    regua = report["regua"]
    literatura = report["literatura"]
    produtos = report["produtos"]
    git_info = report["git"]
    assert isinstance(passos, list) and isinstance(caminhos, list)
    assert isinstance(regua, list) and isinstance(literatura, list) and isinstance(produtos, list)
    assert isinstance(git_info, dict)

    out: list[str] = []
    out.append(f"PLANO — {PLAN_PATH}")
    linha = f"  hoje {report['hoje']}"
    for rotulo, chave, dias_chave in (
        ("entrega", "entrega", "dias_para_entrega"),
        ("defesa", "defesa", "dias_para_defesa"),
    ):
        if report[chave]:
            linha += f"   {rotulo} {report[chave]}"
            if report[dias_chave] is not None:
                linha += f" (faltam {report[dias_chave]} dias)"
    out.append(linha)
    out.append(
        f"  {report['passos_fechados']} de {report['passos_total']} passos fechados"
        f"   ·   fechado é o que você marcou; a prova é conferida no disco e no git"
    )

    out.append("")
    out.append("PASSOS")
    limite, mostrados = 46, 3
    for s in passos:
        if s["acabou"]:
            mark = "✅"
        elif s["atraso_dias"]:
            mark = "⚠️"
        elif s["fechados"]:
            mark = "◐"
        else:
            mark = "⬜"
        nota = f"  ({s['nota']})" if s["nota"] else ""
        atraso = f"   venceu há {s['atraso_dias']} dias" if s["atraso_dias"] else ""
        out.append(
            f"  {mark} {s['numero']:>2}  {s['vence'] or '----------'}  "
            f"{s['fechados']}/{s['total']}  {corta(str(s['titulo']), limite)}{nota}{atraso}"
        )

        marcado_sem_prova = [i for i in s["itens"] if i["marcado"] and i["prova_ausente"]]
        if marcado_sem_prova:
            out.append("        marcado, e a prova não está no lugar:")
            for i in marcado_sem_prova:
                out.append(f"          {corta(i['texto'], 70)}")
                for token in [*i["falta"], *i["nao_commitado"]]:
                    out.append(f"            {token}")

        for i in s["itens"]:
            if not i["marcado"] and i["falta"]:
                out.append(f"        falta: {', '.join(i['falta'])}")
            elif not i["marcado"] and i["nao_commitado"]:
                out.append(f"        no disco e FORA do git: {', '.join(i['nao_commitado'])}")

        sem_prova = [i for i in s["itens"] if not i["marcado"] and not i["provas"]]
        if sem_prova:
            out.append(
                f"        sem caminho de prova ({len(sem_prova)} de {s['total']}):"
            )
            for i in sem_prova[:mostrados]:
                out.append(f"          {corta(i['texto'], 70)}")
            if len(sem_prova) > mostrados:
                out.append(f"          e mais {len(sem_prova) - mostrados}")

    proximo = report["proximo_passo"]
    out.append(
        f"  → próximo passo: {proximo if proximo is not None else '(nenhum: a lista acabou)'}"
    )
    atrasados = report["atrasados"]
    if atrasados:
        out.append(
            "  atrasados: "
            + ", ".join(f"passo {a['numero']} há {a['dias']} dias" for a in atrasados)
        )

    out.append("")
    out.append("GIT")
    out.append(
        f"  commits nos últimos {report['janela_dias']} dias: {git_info['commits_na_janela']}"
    )
    for c in git_info["commits"][:10]:
        out.append(f"    {c}")
    out.append(f"  arquivos não commitados: {git_info['nao_commitado']}")

    out.append("")
    out.append("CAMINHOS (notes/)")
    for p in caminhos:
        out.append(
            f"  {str(p['arquivo'])[:34]:<34} {str(p['estado'])[:28]:<28}"
            f" abertas {p['abertas']}  fechadas {p['fechadas']}"
        )

    out.append("")
    out.append(f"AVALIADOR ({RULER_DOC}) — a medição de todo modelo")
    for r in regua:
        palavra = f"  ({r['palavra']})" if r["estado"] == "✅" and r["palavra"] != "complete" else ""
        out.append(f"  {r['estado']}  {r['estagio']}{palavra}")

    out.append("")
    out.append("LITERATURA (articles/)")
    for lit in literatura:
        rel = "relatório ✅" if lit["relatorio"] else "relatório ⬜"
        rank = "ranking ✅" if lit["ranking"] else "ranking ⬜"
        out.append(f"  {str(lit['familia']):<18} {rel}  {rank}  fichas {lit['fichas']}")

    out.append("")
    out.append("PRODUTOS (data/)")
    for prod in produtos:
        mark = "✅" if prod["existe"] else "⬜"
        danger = "  · FORA do git" if prod["nao_commitado"] else ""
        out.append(f"  {mark}  {prod['produto']}{danger}")

    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", type=Path, default=ROOT, help="raiz do repositório")
    parser.add_argument("--hoje", type=date.fromisoformat, default=None, help="AAAA-MM-DD (para simular)")
    parser.add_argument("--janela", type=int, default=7, help="dias de histórico do git")
    parser.add_argument("--json", action="store_true", help="saída em JSON")
    args = parser.parse_args(argv)

    hoje = args.hoje or date.today()
    report = build_report(args.root, hoje, args.janela)

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2, default=str))
    else:
        print(render(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
