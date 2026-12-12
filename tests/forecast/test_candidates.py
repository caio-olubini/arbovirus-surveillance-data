"""Os quatro candidatos leem os mesmos tensores e emitem quantis ordenados.

Duas coisas podem dar errado em silêncio aqui, e as duas são testadas. A primeira
é a ordem dos quantis: uma cabeça linear sobre sete níveis não sabe que 0,025 tem
de ficar abaixo de 0,1, e quando ela erra, a largura de uma faixa fica negativa,
a cobertura daquele intervalo vira lixo e o WIS soma os dois sem levantar. A
segunda é a dimensão dos embeddings: um embedding de 28 unidades lendo um índice
de unidade fora do intervalo treina sem a identidade da série, que é metade do
motivo de o treino ser agrupado.
"""

from __future__ import annotations

import numpy as np
import pytest
import torch

from src.forecast.candidates import (
    CANDIDATES,
    CANDIDATE_NAMES,
    N_REGIONS,
    N_UNITS,
    build,
    check_against_pool,
    describe,
    n_parameters,
    pinball_loss,
    level_tensor,
)
from src.forecast.pool import LOOKBACK
from src.forecast.spec import QUANTILE_LEVELS


@pytest.fixture(scope="module")
def tensors():
    torch.manual_seed(0)
    rows = 64
    return (
        torch.randn(rows, LOOKBACK, 3),
        torch.stack(
            [
                torch.randint(0, N_UNITS, (rows,)),
                torch.randint(0, N_REGIONS, (rows,)),
            ],
            dim=1,
        ),
        torch.randn(rows, 2),
    )


@pytest.mark.parametrize("name", CANDIDATE_NAMES)
def test_every_candidate_returns_one_value_per_level(name, tensors):
    model = build(name).eval()
    with torch.no_grad():
        out = model(*tensors)
    assert out.shape == (64, len(QUANTILE_LEVELS))


@pytest.mark.parametrize("name", CANDIDATE_NAMES)
def test_the_quantiles_come_out_ordered(name, tensors):
    """A propriedade que o WIS pressupõe e que o avaliador não confere.

    Ele valida a grade de níveis, não os valores previstos. Uma inversão aqui não
    levanta em lugar nenhum.
    """
    model = build(name).eval()
    with torch.no_grad():
        out = model(*tensors)
    assert bool((out[:, :-1] <= out[:, 1:]).all())


@pytest.mark.parametrize("name", CANDIDATE_NAMES)
def test_the_gradients_reach_every_parameter(name, tensors):
    """Um candidato com uma peça desconectada treina como um candidato menor.

    A comparação entre arquiteturas viraria uma comparação entre as partes que
    por acaso recebem gradiente, e nada na saída diria isso.
    """
    model = build(name).train()
    loss = pinball_loss(model(*tensors), torch.randn(64), level_tensor())
    loss.backward()
    without_gradient = [
        parameter
        for parameter in model.parameters()
        if parameter.requires_grad and parameter.grad is None
    ]
    assert not without_gradient


def test_the_pinball_loss_is_the_mean_over_levels():
    """A perda é a média das sete perdas de quantil, e não a soma.

    A diferença importa porque ela é comparada entre candidatos ajustados com a
    mesma taxa de aprendizado: uma soma é sete vezes maior e mudaria o passo
    efetivo de todos eles igualmente, mas qualquer leitura do número como "erro
    por quantil" estaria errada por um fator de sete.
    """
    prediction = torch.tensor([[1.0, 2.0]])
    target = torch.tensor([1.5])
    levels = torch.tensor([[0.25, 0.75]])
    # 0.25 * 0.5 = 0.125 por superestimar no nível baixo;
    # 0.25 * 0.5 = 0.125 por subestimar no nível alto.
    assert pinball_loss(prediction, target, levels).item() == pytest.approx(0.125)


def test_the_control_is_the_only_candidate_that_is_not_adoptable():
    adoptable = {spec.name for spec in CANDIDATES if spec.adoptable}
    assert adoptable == {"tft", "gru", "tide"}
    assert "dlinear" in CANDIDATE_NAMES


def test_the_control_carries_far_fewer_parameters_than_the_networks():
    """O desempate da regra de decisão só significa alguma coisa se houver diferença.

    Se o controle tivesse a mesma ordem de grandeza das redes, "menos parâmetros"
    não distinguiria nada, e o empate do controle não seria um achado.
    """
    counts = {row["candidate"]: row["parameters"] for row in describe()}
    assert counts["dlinear"] < min(
        counts[name] for name in ("tft", "gru", "tide")
    )


def test_a_pool_of_the_wrong_shape_is_refused():
    """Um embedding construído para o painel errado treina sem a identidade dele."""
    check_against_pool(N_UNITS, N_REGIONS)
    with pytest.raises(ValueError):
        check_against_pool(N_UNITS + 1, N_REGIONS)
    with pytest.raises(ValueError):
        check_against_pool(N_UNITS, N_REGIONS - 1)


def test_the_parameter_count_is_positive_and_finite():
    for name in CANDIDATE_NAMES:
        count = n_parameters(build(name))
        assert 0 < count < 10**6
