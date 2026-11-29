"""O ponto de entrada: de onde ele lê os caminhos, e em que ordem ele ordena.

Nada aqui ajusta modelo ou lê dado — o que se checa é a resolução de caminho,
que é onde um erro não levanta: um `out_dir` lido do bloco errado devolve o
caminho padrão, e o resultado disso é o arquivo antigo sendo lido em silêncio.
"""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from src.forecast.__main__ import resolve_baselines, resolve_trends


def _config(tmp_path: Path, *, pipeline_out: str | None, source_out: str | None) -> Path:
    """Um config.yml mínimo, com os dois blocos que nomeiam o mesmo diretório."""
    raw: dict = {"data_dir": "data", "sources": {}, "pipeline": {}}
    if source_out is not None:
        raw["sources"]["gt_search"] = {"out_dir": source_out}
    if pipeline_out is not None:
        raw["pipeline"]["gtrends"] = {"out_dir": pipeline_out}
    path = tmp_path / "config.yml"
    path.write_text(yaml.safe_dump(raw), encoding="utf-8")
    return path


# --- de onde sai a série de busca -------------------------------------------


def test_the_configured_output_directory_is_honoured(tmp_path: Path):
    """O `out_dir` do transformador é o que decide onde o parquet está.

    Isto já esteve lendo o bloco `gt_search`, que é o nome da *coleta* em
    `sources` e não existe em `pipeline`. A consulta devolvia um dicionário
    vazio, o valor configurado era ignorado e o caminho padrão entrava no lugar.
    """
    destino = tmp_path / "movido" / "google_trends"
    config = _config(tmp_path, pipeline_out=str(destino), source_out=None)

    assert resolve_trends(None, config) == destino / "GoogleTrends_search_EW.parquet"


def test_the_collector_directory_does_not_decide_it(tmp_path: Path):
    """Mover a coleta não move o arquivo que o transformador escreve.

    São dois blocos distintos: um diz de onde baixar, o outro onde
    gravar o que foi remodelado. Se mover o primeiro mudasse a resposta, os dois
    estariam sendo tratados como a mesma coisa.
    """
    coletor = tmp_path / "coleta"
    produtor = tmp_path / "transformador"
    config = _config(tmp_path, pipeline_out=str(produtor), source_out=str(coletor))

    resolvido = resolve_trends(None, config)
    assert resolvido == produtor / "GoogleTrends_search_EW.parquet"
    assert coletor not in resolvido.parents


def test_without_the_pipeline_block_the_default_path_stands(tmp_path: Path):
    config = _config(tmp_path, pipeline_out=None, source_out=None)

    resolvido = resolve_trends(None, config)
    assert resolvido.name == "GoogleTrends_search_EW.parquet"
    assert resolvido.parent.name == "google_trends"


def test_an_explicit_path_wins_over_the_config(tmp_path: Path):
    """A flag é o último recurso de quem tem o arquivo em outro lugar."""
    escolhido = tmp_path / "outro.parquet"
    config = _config(tmp_path, pipeline_out=str(tmp_path / "configurado"), source_out=None)

    assert resolve_trends(escolhido, config) == escolhido


# --- quais baselines rodam --------------------------------------------------


def test_no_selection_runs_the_two_naives():
    assert resolve_baselines(None) == ("persistence", "seasonal_naive")


def test_all_runs_every_declared_baseline():
    assert resolve_baselines(["all"]) == (
        "persistence",
        "seasonal_naive",
        "sarima",
        "sarimax_trends",
        "trends_only",
    )


def test_the_order_is_the_declared_one_and_not_the_typed_one():
    """Uma tabela cuja ordem das linhas depende de como a flag foi escrita não
    é comparável consigo mesma."""
    assert resolve_baselines(["trends_only", "persistence"]) == (
        "persistence",
        "trends_only",
    )


def test_an_unknown_name_is_refused():
    with pytest.raises(ValueError, match="unknown baseline"):
        resolve_baselines(["persistencia"])
