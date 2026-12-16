"""O estado medido do plano: o que ele conta como prova, e o que ele se recusa a inventar.

O defeito caro deste script não é gritar demais — é o inverso, e é pior. Ele
alimenta a skill que decide a semana, e a skill acredita nele. Um ✅ falso faz o
plano declarar progresso que não houve, que é exatamente a mentira que este
arquivo existe para impedir. Por isso boa parte destes testes é sobre o que NÃO
vira prova: artefato ausente, token entre crases que nunca foi caminho, passo
que sumiu da contagem.

O segundo defeito caro é o silêncio: um plano de 14 passos lido como 5 passos não
produz erro nenhum, produz um relatório curto e confiante.

O terceiro é a acusação falsa. Um relatório que diz "falta" de um arquivo que
está lá ensina quem lê a ignorar o relatório inteiro — e aí a medição toda vira
decoração. Os testes de nome sem pasta e de crase fora do `confirma:` existem por
isso.
"""

from __future__ import annotations

import importlib.util
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]

_spec = importlib.util.spec_from_file_location(
    "estado_do_plano", REPO / "scripts" / "estado_do_plano.py"
)
estado = importlib.util.module_from_spec(_spec)
# `dataclass` procura o módulo da classe em `sys.modules` para resolver as
# anotações. Carregar por caminho não registra nada, então sem esta linha o
# próprio script estoura na importação — e o erro aparece como se fosse do
# script, não do teste.
sys.modules[_spec.name] = estado
_spec.loader.exec_module(estado)


# --- helpers -----------------------------------------------------------------

PLANO = """# Plano de entrega — paper

**Prazo:** 2027-02-19 (13 semanas).
**Defesa:** 2027-03-19.

## A lista

### Passo 0 — A barra em WIS · até 2026-11-21

- [x] a barra em WIS — confirma: `data/forecast/bar.parquet`.
      **Feito em 2026-11-20**, por você: a barra entrou

### Passo 1 — O harness único · até 2026-11-27

- [ ] o harness único — confirma: `data/forecast/harness.parquet`
- [x] a nota escrita — confirma: `notes/nota.md` e a `frase solta`

### Passo 2 — Meio período · meio período, até 2026-12-04

- [ ] o conjunto `histórico` no modelo simples — confirma: `data/forecast/grid/historico__*_metrics.parquet`

Depois do último passo vem prosa, e ela não é passo.
"""

REGUA = """# Forecast evaluation

| Stage | Entry point | Status |
|---|---|---|
| Target panel | `load_target` | **complete** |
| Order pilot | `choose_order` | **implemented** |
| "No text" model | — | next |

---

## 4. Open decisions

| Decision | Now | Why |
|---|---|---|
| Horizon | 1 week | Shortest path to a first number |
| Geography | BR | The comparison is honest at this grain |
"""


def _repo(tmp_path: Path) -> Path:
    """Um repositório mínimo: o plano, o avaliador, um caminho e as famílias.

    Monta o repositório e NADA MAIS — em particular, não cria artefato nenhum.
    Quem cria artefato é `_touch`, e a separação importa: um helper que monta e
    cria ao mesmo tempo reescreve o plano quando o teste só queria acrescentar
    um arquivo, e o teste passa a medir o plano errado (foi o que aconteceu).
    """
    (tmp_path / "notes").mkdir(parents=True, exist_ok=True)
    (tmp_path / "src" / "forecast").mkdir(parents=True, exist_ok=True)
    (tmp_path / "notes" / "plano.md").write_text(PLANO, encoding="utf-8")
    (tmp_path / "src" / "forecast" / "README.md").write_text(REGUA, encoding="utf-8")
    (tmp_path / "notes" / "01-lexico.md").write_text(
        "# 01 — Léxico\n\n**Estado:** testando — 2026-10-07\n\n"
        "## Pendências\n\n- [x] feita\n- [ ] aberta\n- [ ] outra aberta\n",
        encoding="utf-8",
    )
    familia = tmp_path / "articles" / "topicos"
    (familia / "fichas").mkdir(parents=True, exist_ok=True)
    (familia / "relatorio.md").write_text("# Relatório\n", encoding="utf-8")
    (familia / "fichas" / "a.json").write_text("{}", encoding="utf-8")
    return tmp_path


def _plano(root: Path, texto: str) -> None:
    (root / "notes" / "plano.md").write_text(texto, encoding="utf-8")


def _touch(root: Path, *relativos: str) -> None:
    for rel in relativos:
        caminho = root / rel
        caminho.parent.mkdir(parents=True, exist_ok=True)
        caminho.write_text("x", encoding="utf-8")


def _report(root: Path, hoje: str = "2026-11-20") -> dict:
    return estado.build_report(root, date.fromisoformat(hoje), 7)


def _git(root: Path, *args: str) -> None:
    """Git de verdade, sem assinatura e sem identidade global.

    A distinção entre "existe" e "está no git" é do git; um dublê testaria a
    fiação, não a medição.
    """
    base = ["git", "-c", "user.email=t@t", "-c", "user.name=t", "-c", "commit.gpgsign=false"]
    subprocess.run([*base, *args], cwd=root, check=True, capture_output=True)


def _passo(report: dict, numero: int) -> dict:
    return next(p for p in report["passos"] if p["numero"] == numero)


def _item(report: dict, passo: int, indice: int) -> dict:
    return _passo(report, passo)["itens"][indice]


# --- o prazo e os dois marcos ------------------------------------------------


def test_o_prazo_e_a_defesa_vem_do_cabecalho(tmp_path: Path) -> None:
    report = _report(_repo(tmp_path))
    assert report["entrega"] == "2027-02-19"
    assert report["defesa"] == "2027-03-19"
    assert report["dias_para_entrega"] == 91
    assert report["dias_para_defesa"] == 119


def test_um_plano_sem_defesa_declarada_nao_quebra(tmp_path: Path) -> None:
    """O marco da defesa foi acrescentado depois. Plano antigo tem que continuar lendo."""
    root = _repo(tmp_path)
    _plano(root, PLANO.replace("**Defesa:** 2027-03-19.\n", ""))
    report = _report(root)
    assert report["defesa"] is None and report["dias_para_defesa"] is None
    assert report["entrega"] == "2027-02-19"


# --- a leitura dos passos ----------------------------------------------------


def test_todos_os_passos_sao_lidos(tmp_path: Path) -> None:
    """O silêncio é o defeito que não levanta erro: 3 passos lidos como 1 passa no teste do 1."""
    report = _report(_repo(tmp_path))
    assert [p["numero"] for p in report["passos"]] == [0, 1, 2]


def test_a_data_e_a_contagem_de_itens_vem_do_cabecalho(tmp_path: Path) -> None:
    passo = _passo(_report(_repo(tmp_path)), 1)
    assert passo["vence"] == "2026-11-27"
    assert passo["total"] == 2
    assert passo["fechados"] == 1


def test_a_nota_da_semana_de_meio_periodo_e_lida_e_a_data_nao_gruda_nela(tmp_path: Path) -> None:
    passo = _passo(_report(_repo(tmp_path)), 2)
    assert passo["nota"] == "meio período"
    assert passo["vence"] == "2026-12-04"


def test_prosa_depois_do_ultimo_passo_nao_vira_item(tmp_path: Path) -> None:
    """A frase solta no fim do documento não é item de trabalho."""
    passo = _passo(_report(_repo(tmp_path)), 2)
    assert passo["total"] == 1


def test_o_registro_de_fechamento_e_lido(tmp_path: Path) -> None:
    item = _item(_report(_repo(tmp_path)), 0, 0)
    assert item["feito_em"] == "2026-11-20"
    assert item["marcado"] is True


# --- fechado é o `[x]`, e não a medição --------------------------------------


def test_o_passo_fechado_e_o_que_esta_marcado(tmp_path: Path) -> None:
    """Artefato nenhum foi criado: o passo 0 fecha porque você marcou."""
    passo = _passo(_report(_repo(tmp_path)), 0)
    assert passo["acabou"] is True
    assert passo["fechados"] == passo["total"] == 1


def test_passo_marcado_nao_e_anunciado_como_proximo(tmp_path: Path) -> None:
    """O defeito que isto conserta apareceu no plano real.

    Um passo fechado um dia antes do prazo continuava sendo anunciado como
    "próximo" — o relatório mandava fazer o que já estava feito.
    """
    assert _report(_repo(tmp_path))["proximo_passo"] == 1


def test_passo_marcado_cuja_prova_sumiu_e_apontado(tmp_path: Path) -> None:
    """A discordância que esta leitura existe para mostrar: marcado, e a prova não está lá."""
    item = _item(_report(_repo(tmp_path)), 1, 1)  # marcado, confirma `notes/nota.md`
    assert item["marcado"] is True
    assert item["prova_ausente"] is True
    assert item["falta"] == ["notes/nota.md"]


# --- o que conta como prova --------------------------------------------------


def test_artefato_que_existe_e_encontrado(tmp_path: Path) -> None:
    root = _repo(tmp_path)
    _touch(root, "data/forecast/harness.parquet")
    item = _item(_report(root), 1, 0)
    assert item["existe"] == ["data/forecast/harness.parquet"]
    assert item["medida"] == "existe"


def test_artefato_ausente_vira_falta_e_diz_qual(tmp_path: Path) -> None:
    item = _item(_report(_repo(tmp_path)), 1, 0)
    assert item["medida"] == "não existe"
    assert item["falta"] == ["data/forecast/harness.parquet"]


def test_glob_conta_como_existe_quando_ha_mais_de_um_arquivo(tmp_path: Path) -> None:
    root = _repo(tmp_path)
    _touch(
        root,
        "data/forecast/grid/historico__gb_metrics.parquet",
        "data/forecast/grid/historico__lstm_metrics.parquet",
    )
    item = _item(_report(root), 2, 0)
    assert item["medida"] == "existe"
    assert item["existe"] == ["data/forecast/grid/historico__*_metrics.parquet"]


def test_crase_que_nao_e_caminho_nao_vira_prova_nem_falta(tmp_path: Path) -> None:
    """`git status` é markdown, não arquivo. Acusar falta disso ensina a ignorar o relatório."""
    root = _repo(tmp_path)
    _plano(
        root,
        PLANO.replace(
            "confirma: `data/forecast/harness.parquet`",
            "confirma: esses caminhos fora do `git status`",
        ),
    )
    item = _item(_report(root), 1, 0)
    assert item["provas"] == []
    assert item["falta"] == []


def test_nome_de_conjunto_entre_crases_nao_vira_prova(tmp_path: Path) -> None:
    """`histórico` é o nome de um conjunto de features. Procurá-lo no disco acusaria falta de um arquivo que nunca existiu."""
    item = _item(_report(_repo(tmp_path)), 2, 0)
    assert item["provas"] == ["data/forecast/grid/historico__*_metrics.parquet"]


def test_caminho_fora_do_confirma_conta_como_prova(tmp_path: Path) -> None:
    """O item que diz onde o manuscrito fica nomeia o artefato antes do `confirma:`."""
    root = _repo(tmp_path)
    _plano(
        root,
        PLANO.replace(
            "- [ ] o harness único — confirma: `data/forecast/harness.parquet`",
            "- [ ] o manuscrito em `texts/multimodal_forecasting.md`",
        ),
    )
    item = _item(_report(root), 1, 0)
    assert item["provas"] == ["texts/multimodal_forecasting.md"]
    assert item["falta"] == ["texts/multimodal_forecasting.md"]


def test_nome_sem_pasta_e_procurado_em_qualquer_pasta(tmp_path: Path) -> None:
    """O plano escreve `00-protocolo-comparacao.md` sem a pasta. Acusar falta disso seria falso."""
    root = _repo(tmp_path)
    _plano(
        root,
        PLANO.replace(
            "confirma: `notes/nota.md` e a `frase solta`", "confirma: `nota.md` aceito"
        ),
    )
    _touch(root, "notes/nota.md")
    item = _item(_report(root), 1, 1)
    assert item["medida"] == "existe"
    assert item["falta"] == []


def test_a_crase_com_espaco_ao_lado_do_caminho_nao_conta(tmp_path: Path) -> None:
    """`frase solta` vem na mesma confirmação que `notes/nota.md`, e não é prova."""
    root = _repo(tmp_path)
    _touch(root, "notes/nota.md")
    item = _item(_report(root), 1, 1)
    assert item["provas"] == ["notes/nota.md"]
    assert item["medida"] == "existe"


def test_uma_prova_sim_e_outra_nao_vira_parcial(tmp_path: Path) -> None:
    root = _repo(tmp_path)
    _plano(
        root,
        PLANO.replace(
            "confirma: `data/forecast/harness.parquet`",
            "confirma: `notes/nota.md` e `data/forecast/harness.parquet`",
        ),
    )
    _touch(root, "notes/nota.md")
    item = _item(_report(root), 1, 0)
    assert item["medida"] == "parcial"
    assert item["falta"] == ["data/forecast/harness.parquet"]


def test_item_sem_confirma_nao_tem_prova_e_nao_e_falta(tmp_path: Path) -> None:
    """Metade do plano é escrita, e escrever ainda não tem artefato. Isso é declarado, não acusado."""
    root = _repo(tmp_path)
    _plano(
        root,
        PLANO.replace(
            "- [ ] o harness único — confirma: `data/forecast/harness.parquet`",
            "- [ ] Trabalho relacionado: juntar as quatro famílias",
        ),
    )
    item = _item(_report(root), 1, 0)
    assert item["provas"] == []
    assert item["medida"] == "sem prova declarada"


# --- existir não basta: o artefato precisa estar no git -----------------------


def test_artefato_no_disco_e_fora_do_git_nao_conta_como_no_lugar(tmp_path: Path) -> None:
    """O caso que criou esta regra: o passo 0 do plano real É colocar no git.

    Com ✅ por existência, ele apareceria pronto no dia em que nasceu, listando
    como prova exatamente os arquivos que ainda estão fora do git — e o relatório
    diria "ficou pronto" e "está em risco" na mesma linha.
    """
    if shutil.which("git") is None:
        pytest.skip("sem git não há o que medir")
    root = _repo(tmp_path)
    _touch(root, "data/forecast/harness.parquet")
    _git(root, "init", "-q")

    item = _item(_report(root), 1, 0)
    assert item["medida"] == "no disco, fora do git"
    assert item["nao_commitado"] == ["data/forecast/harness.parquet"]


def test_artefato_no_git_esta_no_lugar(tmp_path: Path) -> None:
    if shutil.which("git") is None:
        pytest.skip("sem git não há o que medir")
    root = _repo(tmp_path)
    _touch(root, "data/forecast/harness.parquet")
    _git(root, "init", "-q")
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "coloca no git")

    assert _item(_report(root), 1, 0)["medida"] == "existe"


# --- o marcador: existir não é o mesmo que dizer ---------------------------------


def test_marcador_presente_vira_existe(tmp_path: Path) -> None:
    root = _repo(tmp_path)
    _plano(root, PLANO.replace("`data/forecast/harness.parquet`", "`notes/nota.md#WIS`"))
    (root / "notes" / "nota.md").write_text("a barra agora é WIS", encoding="utf-8")
    assert _item(_report(root), 1, 0)["medida"] == "existe"


def test_arquivo_que_existe_sem_o_marcador_nao_esta_no_lugar(tmp_path: Path) -> None:
    """É o defeito que o marcador veio consertar: documento velho contando como prova."""
    root = _repo(tmp_path)
    _plano(root, PLANO.replace("`data/forecast/harness.parquet`", "`notes/nota.md#WIS`"))
    (root / "notes" / "nota.md").write_text("ainda fala em MAE", encoding="utf-8")
    item = _item(_report(root), 1, 0)
    assert item["medida"] == "não existe"
    assert item["falta"] == ["notes/nota.md#WIS"]


def test_marcador_em_arquivo_binario_nao_quebra(tmp_path: Path) -> None:
    """`.parquet` não é texto. Procurar marcador nele tem que devolver não, não estourar."""
    root = _repo(tmp_path)
    _plano(
        root,
        PLANO.replace("`data/forecast/harness.parquet`", "`data/forecast/bar.parquet#WIS`"),
    )
    alvo = root / "data" / "forecast" / "bar.parquet"
    alvo.parent.mkdir(parents=True, exist_ok=True)
    alvo.write_bytes(b"\x00\x01\x02\xff\xfe")
    assert _item(_report(root), 1, 0)["medida"] == "não existe"


# --- o atraso: a data do passo contra hoje ------------------------------------


def test_o_atraso_conta_dias_desde_o_vencimento(tmp_path: Path) -> None:
    report = _report(_repo(tmp_path), hoje="2026-11-30")  # o passo 1 venceu em 27/11
    assert _passo(report, 1)["atraso_dias"] == 3
    assert report["atrasados"] == [{"numero": 1, "dias": 3}]


def test_o_passo_fechado_nao_conta_atraso(tmp_path: Path) -> None:
    """O passo 0 venceu em 21/11 e está marcado. Data vencida não é atraso de quem fechou."""
    assert _passo(_report(_repo(tmp_path), hoje="2026-11-30"), 0)["atraso_dias"] == 0


def test_o_passo_que_ainda_nao_venceu_nao_conta_atraso(tmp_path: Path) -> None:
    assert _passo(_report(_repo(tmp_path), hoje="2026-11-30"), 2)["atraso_dias"] == 0


# --- as outras medições ------------------------------------------------------


def test_a_regua_le_a_palavra_e_nao_so_o_emoji(tmp_path: Path) -> None:
    regua = _report(_repo(tmp_path))["regua"]
    assert [(r["estagio"], r["estado"]) for r in regua] == [
        ("Target panel", "✅"),
        ("Order pilot", "✅"),
        ('"No text" model', "⬜"),
    ]


def test_o_estagio_construido_mas_nao_ratificado_mantem_a_palavra(tmp_path: Path) -> None:
    """`implemented` não é `complete`. Os dois marcam, e a palavra crua fica ao lado."""
    pilot = next(r for r in _report(_repo(tmp_path))["regua"] if r["estagio"] == "Order pilot")
    assert pilot["palavra"] == "implemented"


def test_a_segunda_tabela_do_documento_nao_vira_estagio(tmp_path: Path) -> None:
    """O README do avaliador tem uma tabela de decisões em aberto, também com 3 colunas.

    Sem parar no fim da primeira tabela, "Horizon" e "Geography" entram como
    estágios — e o avaliador aparece com decisões que ele não tem.
    """
    estagios = [r["estagio"] for r in _report(_repo(tmp_path))["regua"]]
    assert "Horizon" not in estagios
    assert "Geography" not in estagios


def test_as_pendencias_de_cada_caminho_sao_contadas(tmp_path: Path) -> None:
    caminhos = _report(_repo(tmp_path))["caminhos"]
    assert len(caminhos) == 1
    assert caminhos[0]["arquivo"] == "01-lexico.md"
    assert caminhos[0]["estado"] == "testando"
    assert (caminhos[0]["abertas"], caminhos[0]["fechadas"]) == (2, 1)


def test_a_literatura_conta_as_fichas(tmp_path: Path) -> None:
    literatura = _report(_repo(tmp_path))["literatura"]
    topicos = next(f for f in literatura if f["familia"] == "topicos")
    assert topicos["relatorio"] is True
    assert topicos["ranking"] is False
    assert topicos["fichas"] == 1


def test_produto_ausente_nao_quebra_a_medicao(tmp_path: Path) -> None:
    produtos = _report(_repo(tmp_path))["produtos"]
    assert produtos and all(p["existe"] is False for p in produtos)


# --- a leitura e o formato ---------------------------------------------------


def test_o_render_sai_e_aponta_o_proximo_passo(tmp_path: Path) -> None:
    texto = estado.render(_report(_repo(tmp_path)))
    assert "PLANO — notes/plano.md" in texto
    assert "próximo passo: 1" in texto
    assert "AVALIADOR (src/forecast/README.md)" in texto


def test_o_render_diz_o_que_esta_fechado_e_o_que_atrasou(tmp_path: Path) -> None:
    """A visão macro: quantos passos fecharam, e qual venceu sem fechar."""
    texto = estado.render(_report(_repo(tmp_path), hoje="2026-11-30"))
    assert "1 de 3 passos fechados" in texto
    assert "venceu há 3 dias" in texto


def test_o_render_separa_marcado_de_provado(tmp_path: Path) -> None:
    """Um item marcado cuja prova não está no disco tem que aparecer como tal."""
    texto = estado.render(_report(_repo(tmp_path)))
    assert "marcado, e a prova não está no lugar" in texto
    assert "notes/nota.md" in texto
