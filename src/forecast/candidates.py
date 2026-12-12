"""Os quatro candidatos a modelo sequencial, lendo os mesmos tensores.

O [piloto de arquitetura](../../notes/piloto-arquitetura.md) decidiu que o modelo
sequencial das oito células da grade não se escolhe por argumento. Quem ganha uma
competição de previsão é escolhido pelo conjunto de dados: o M4 foi ganho por uma
híbrida de suavização exponencial com rede recorrente, o M5 por gradient boosting
tabular, e as arquiteturas de atenção que dominaram a literatura entre 2021 e
2022 perderam para uma camada linear quando alguém refez a comparação sem o
vazamento da janela de avaliação. Então o piloto mede quatro candidatos no nosso
problema e escolhe por uma regra escrita antes do primeiro número sair.

**Três entram na disputa e um é controle.** O DLinear é uma decomposição em
tendência e sazonalidade seguida de uma camada linear, e ele existe para
responder a uma pergunta específica: se ele empatar com as três arquiteturas de
rede, isso é um resultado sobre o que o braço sequencial demonstra, e o braço
deixa de ser caixa preta. Ele não é adotável — quem vence o piloto é o melhor
dos três de rede. A regra está escrita antes do número, para que a resposta não
seja decidida depois de ver o resultado.

**Todos leem os mesmos tensores.** É o que torna a comparação uma comparação
entre arquiteturas: mesma janela de leitura, mesmos identificadores, mesmo
calendário, mesmo alvo, mesmo número de saídas. O que muda é só como cada um
transforma a janela até a saída.

**Uma redução declarada, e ela é a mesma nos três.** Estas são versões pequenas
das arquiteturas publicadas, dimensionadas para cerca de dez mil linhas de treino
e setenta e oito origens, e não para os conjuntos em que os artigos as mediram.
As três mantêm a codificação da janela, o estado que a resume e a cabeça de
quantis; o TFT perde a seleção de variáveis, que com três canais de entrada não
tem entre o que escolher, e o TiDE perde a sua versão de vários passos à frente,
porque o horizonte aqui é uma semana e a saída são sete quantis.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import torch
import torch.nn.functional as F
from torch import Tensor, nn

from .pool import LOOKBACK, SEQUENCE_CHANNELS
from .spec import QUANTILE_LEVELS

N_LEVELS = len(QUANTILE_LEVELS)
MEDIAN_INDEX = QUANTILE_LEVELS.index(0.5)

# Quantos valores distintos de região e de unidade existem. Vêm de `pool`, e
# estão repetidos aqui como literais porque mudá-los sem mudar o painel seria um
# erro que só apareceria no ajuste — `check_against_pool` fecha essa porta.
N_UNITS = 28
N_REGIONS = 6

EMBED_UNIT = 4
EMBED_REGION = 2
N_NUMERIC = 2  # seno e cosseno da semana-alvo
N_STATIC = EMBED_UNIT + EMBED_REGION + N_NUMERIC

DROPOUT = 0.1
GRU_HIDDEN = 32
TFT_HIDDEN = 32
TIDE_HIDDEN = 64
TIDE_RESIDUAL = 32
TIDE_BLOCKS = 2
DLINEAR_KERNEL = 25


@dataclass(frozen=True)
class CandidateSpec:
    """Um candidato: como construí-lo, e se ele pode ser adotado."""

    name: str
    build: Callable[[], nn.Module]
    adoptable: bool
    what: str


def check_against_pool(n_units: int, n_regions: int) -> None:
    """Confere que as dimensões dos embeddings descrevem o painel que existe.

    Um embedding de 28 linhas lendo um índice de unidade 30 não levanta no
    PyTorch: ele é construído e nunca consultado, e o modelo treina sem a
    identidade da série, que é metade do motivo de o treino ser agrupado.
    """
    if (n_units, n_regions) != (N_UNITS, N_REGIONS):
        raise ValueError(
            f"The candidates embed {N_UNITS} units and {N_REGIONS} regions, and "
            f"the pool holds {n_units} and {n_regions}. An embedding built for "
            "the wrong shape trains without the identity it was meant to carry."
        )


def n_parameters(model: nn.Module) -> int:
    """Parâmetros ajustáveis. É o desempate da regra de decisão."""
    return sum(p.numel() for p in model.parameters() if p.requires_grad)


# --------------------------------------------------------------------------- #
# As peças que o TFT usa, e que valem por si
# --------------------------------------------------------------------------- #


class GatedResidualNetwork(nn.Module):
    """O bloco do TFT: duas camadas, um portão e uma conexão que pula.

    O portão é o que deixa o bloco escolher não usar a transformação. Numa série
    com 417 semanas de treino, um bloco que só sabe somar não-linearidade é um
    bloco que decora.
    """

    def __init__(self, d_in: int, d_hidden: int, d_out: int, dropout: float = DROPOUT):
        super().__init__()
        self.fc1 = nn.Linear(d_in, d_hidden)
        self.fc2 = nn.Linear(d_hidden, d_out)
        self.gate = nn.Linear(d_hidden, d_out)
        self.skip = nn.Linear(d_in, d_out) if d_in != d_out else nn.Identity()
        self.norm = nn.LayerNorm(d_out)
        self.dropout = nn.Dropout(dropout)

    def forward(self, x: Tensor) -> Tensor:
        hidden = self.dropout(F.elu(self.fc1(x)))
        gated = torch.sigmoid(self.gate(hidden)) * self.fc2(hidden)
        return self.norm(self.skip(x) + self.dropout(gated))


class MonotoneQuantiles(nn.Module):
    """As sete saídas cruas viram sete quantis ordenados, por construção.

    Uma cabeça linear sobre sete níveis não sabe que 0,025 tem de ficar abaixo de
    0,1. Treinada com a perda dos quantis ela costuma aprender a ordem sozinha, e
    quando não aprende o resultado é pior do que parece: a largura de uma faixa
    fica negativa, a cobertura daquele intervalo vira lixo e o WIS soma os dois.
    Nenhuma dessas três coisas levanta, e a nota de projeto do piloto é explícita
    sobre o que fazer com uma falha que não aparece na saída — transformá-la numa
    propriedade da construção em vez de disciplina de quem lê o resultado.

    A mediana sai livre e os três níveis de cada lado saem como soma acumulada de
    valores positivos, o que dá a ordem sem tirar do modelo o tamanho de cada
    salto. `softplus` e não `exp`, porque `exp` estoura em poucas épocas.
    """

    def __init__(self, d_in: int):
        super().__init__()
        self.proj = nn.Linear(d_in, N_LEVELS)

    def forward(self, x: Tensor) -> Tensor:
        raw = self.proj(x)
        median = raw[:, MEDIAN_INDEX : MEDIAN_INDEX + 1]
        below = F.softplus(raw[:, :MEDIAN_INDEX]).flip(1).cumsum(1).flip(1)
        above = F.softplus(raw[:, MEDIAN_INDEX + 1 :]).cumsum(1)
        return torch.cat([median - below, median, median + above], dim=1)


class StaticEmbedding(nn.Module):
    """Os dois identificadores e o calendário da semana-alvo, num vetor só.

    A unidade e a região entram como embeddings porque são categorias, não
    quantidades: a unidade 27 não está mais longe da 3 do que a 4 está. O
    calendário entra como número, porque seno e cosseno já são uma posição no
    ciclo.
    """

    def __init__(self, n_units: int = N_UNITS, n_regions: int = N_REGIONS):
        super().__init__()
        self.unit = nn.Embedding(n_units, EMBED_UNIT)
        self.region = nn.Embedding(n_regions, EMBED_REGION)

    def forward(self, cats: Tensor, nums: Tensor) -> Tensor:
        return torch.cat([self.unit(cats[:, 0]), self.region(cats[:, 1]), nums], dim=-1)


# --------------------------------------------------------------------------- #
# Os quatro candidatos
# --------------------------------------------------------------------------- #


class GRUForecast(nn.Module):
    """Rede recorrente com dois portões, lendo a janela em ordem.

    O LSTM teria três portões em vez de dois, e num treino de dez mil linhas
    repetido em setenta e oito origens a diferença de capacidade não paga a
    diferença de custo. Entra no lugar dele por isso, e não por ser melhor.
    """

    def __init__(self):
        super().__init__()
        self.static = StaticEmbedding()
        self.gru = nn.GRU(
            len(SEQUENCE_CHANNELS),
            GRU_HIDDEN,
            num_layers=2,
            batch_first=True,
            dropout=DROPOUT,
        )
        self.head = nn.Sequential(
            nn.Linear(GRU_HIDDEN + N_STATIC, GRU_HIDDEN),
            nn.ReLU(),
            nn.Dropout(DROPOUT),
            MonotoneQuantiles(GRU_HIDDEN),
        )

    def forward(self, seq: Tensor, cats: Tensor, nums: Tensor) -> Tensor:
        encoded, _ = self.gru(seq)
        last = encoded[:, -1]
        return self.head(torch.cat([last, self.static(cats, nums)], dim=-1))


class TiDEForecast(nn.Module):
    """Camadas densas de ponta a ponta, sem atenção e sem recorrência.

    Ele está no shortlist para responder à crítica de que atenção perde para uma
    camada linear: se o TiDE, que é só perceptron, acompanhar o TFT, a atenção
    não está comprando nada nesta série. A janela entra achatada, porque sem
    recorrência não há ordem a preservar além da posição na entrada.
    """

    def __init__(self):
        super().__init__()
        self.static = StaticEmbedding()
        flat = LOOKBACK * len(SEQUENCE_CHANNELS)
        self.encoder = nn.Sequential(
            nn.Linear(flat + N_STATIC, TIDE_HIDDEN),
            nn.ReLU(),
            nn.Linear(TIDE_HIDDEN, TIDE_RESIDUAL),
        )
        self.blocks = nn.Sequential(
            *[ResidualBlock(TIDE_RESIDUAL) for _ in range(TIDE_BLOCKS)]
        )
        self.decoder = nn.Sequential(
            nn.Linear(TIDE_RESIDUAL + N_STATIC, TIDE_HIDDEN),
            nn.ReLU(),
        )
        self.skip = nn.Linear(flat + N_STATIC, TIDE_HIDDEN)
        self.quantiles = MonotoneQuantiles(TIDE_HIDDEN)

    def forward(self, seq: Tensor, cats: Tensor, nums: Tensor) -> Tensor:
        static = self.static(cats, nums)
        flat = seq.reshape(seq.shape[0], -1)
        joined = torch.cat([flat, static], dim=-1)
        hidden = self.blocks(self.encoder(joined))
        combined = self.decoder(torch.cat([hidden, static], dim=-1)) + self.skip(joined)
        return self.quantiles(combined)


class ResidualBlock(nn.Module):
    """Um bloco denso com caminho que pula, a peça que o TiDE empilha."""

    def __init__(self, width: int):
        super().__init__()
        self.fc1 = nn.Linear(width, TIDE_HIDDEN)
        self.fc2 = nn.Linear(TIDE_HIDDEN, width)
        self.norm = nn.LayerNorm(width)
        self.dropout = nn.Dropout(DROPOUT)

    def forward(self, x: Tensor) -> Tensor:
        hidden = self.dropout(F.relu(self.fc1(x)))
        return self.norm(x + self.dropout(self.fc2(hidden)))


class TFTForecast(nn.Module):
    """A citação de fusão: recorrência, atenção e portões sobre a janela.

    A atenção é causal: cada semana da janela enxerga só o que está antes dela.
    O que a previsão lê é o estado da última semana, que enxerga a janela
    inteira. Sem a máscara, a primeira semana da janela leria a última, o que
    dentro de uma janela já observada não vaza nada — mas descreveria um modelo
    que não é este.
    """

    def __init__(self):
        super().__init__()
        self.static = StaticEmbedding()
        self.input_proj = nn.Linear(len(SEQUENCE_CHANNELS), TFT_HIDDEN)
        self.static_proj = nn.Linear(N_STATIC, TFT_HIDDEN)
        self.encoder = nn.LSTM(TFT_HIDDEN, TFT_HIDDEN, batch_first=True)
        self.attention = nn.MultiheadAttention(
            TFT_HIDDEN, num_heads=4, dropout=DROPOUT, batch_first=True
        )
        # A máscara é a metade de cima da matriz, sem a diagonal: a semana `t`
        # enxerga `t` e o que veio antes, e nada depois. Ela é um buffer e não um
        # parâmetro, e não entra na contagem que decide o desempate.
        self.register_buffer(
            "causal_mask",
            torch.triu(torch.ones(LOOKBACK, LOOKBACK, dtype=torch.bool), diagonal=1),
            persistent=False,
        )
        self.post_attention = GatedResidualNetwork(TFT_HIDDEN, TFT_HIDDEN, TFT_HIDDEN)
        self.head = nn.Sequential(
            GatedResidualNetwork(TFT_HIDDEN, TFT_HIDDEN, TFT_HIDDEN),
            MonotoneQuantiles(TFT_HIDDEN),
        )

    def forward(self, seq: Tensor, cats: Tensor, nums: Tensor) -> Tensor:
        static = self.static(cats, nums)
        context = self.static_proj(static).unsqueeze(1)
        encoded, _ = self.encoder(self.input_proj(seq) + context)
        attended, _ = self.attention(
            encoded, encoded, encoded, attn_mask=self.causal_mask
        )
        fused = self.post_attention(encoded + attended)
        return self.head(fused[:, -1] + context[:, 0])


class DLinearControl(nn.Module):
    """O controle: decomposição em tendência e sazonalidade, e uma camada linear.

    Ele não é uma arquitetura de rede. Ele é a linha de base contra a qual a
    pergunta "o braço sequencial precisa de profundidade?" é respondida: se uma
    média móvel mais uma camada linear chegam ao mesmo lugar que a recorrência e
    a atenção, então o que o braço sequencial demonstra é a janela de leitura, e
    não a arquitetura. A média móvel é de vinte e cinco semanas, a mesma janela
    do artigo que o propôs, e as semanas das pontas são repetidas em vez de
    zeradas para que a tendência não caia nas extremidades.
    """

    def __init__(self):
        super().__init__()
        self.static = StaticEmbedding()
        width = LOOKBACK + N_STATIC
        self.trend = nn.Linear(width, N_LEVELS)
        self.seasonal = nn.Linear(width, N_LEVELS)
        self.quantiles = MonotoneQuantiles(N_LEVELS)

    def forward(self, seq: Tensor, cats: Tensor, nums: Tensor) -> Tensor:
        static = self.static(cats, nums)
        cases = seq[:, :, 0].unsqueeze(1)
        pad = (DLINEAR_KERNEL - 1) // 2
        trend = F.avg_pool1d(
            F.pad(cases, (pad, pad), mode="replicate"), DLINEAR_KERNEL, stride=1
        ).squeeze(1)
        decomposed = self.trend(torch.cat([trend, static], dim=-1)) + self.seasonal(
            torch.cat([cases.squeeze(1) - trend, static], dim=-1)
        )
        return self.quantiles(decomposed)


CANDIDATES: tuple[CandidateSpec, ...] = (
    CandidateSpec(
        name="tft",
        build=TFTForecast,
        adoptable=True,
        what="recorrência com atenção causal e portões sobre a janela",
    ),
    CandidateSpec(
        name="gru",
        build=GRUForecast,
        adoptable=True,
        what="recorrência simples, lendo a janela em ordem",
    ),
    CandidateSpec(
        name="tide",
        build=TiDEForecast,
        adoptable=True,
        what="camadas densas sobre a janela achatada, sem atenção",
    ),
    CandidateSpec(
        name="dlinear",
        build=DLinearControl,
        adoptable=False,
        what="decomposição e uma camada linear — controle, não candidato",
    ),
)

CANDIDATE_NAMES: tuple[str, ...] = tuple(spec.name for spec in CANDIDATES)


def build(name: str) -> nn.Module:
    for spec in CANDIDATES:
        if spec.name == name:
            return spec.build()
    raise KeyError(f"unknown candidate {name!r}; known: {list(CANDIDATE_NAMES)}.")


def pinball_loss(prediction: Tensor, target: Tensor, levels: Tensor) -> Tensor:
    """A perda dos sete quantis, que é o que a métrica vai pontuar.

    Ajustar pelo erro do quantil 0,5 e ler o WIS depois mediria uma coisa e
    pontuaria outra: o WIS carrega a largura das faixas, e um modelo ajustado só
    no centro não tem por que acertá-las. A perda e a métrica falam do mesmo
    objeto.
    """
    error = target.unsqueeze(1) - prediction
    return torch.maximum(levels * error, (levels - 1.0) * error).mean()


def level_tensor(device: torch.device | None = None) -> Tensor:
    return torch.tensor(QUANTILE_LEVELS, dtype=torch.float32, device=device).view(
        1, N_LEVELS
    )


def describe() -> list[dict[str, object]]:
    """O que cada candidato é e quantos parâmetros ele tem, para o registro.

    A contagem é feita sobre um modelo construído e não sobre uma estimativa,
    porque ela é o critério de desempate: um número aproximado aqui decidiria a
    escolha do modelo das oito células.
    """
    rows = []
    for spec in CANDIDATES:
        rows.append(
            {
                "candidate": spec.name,
                "adoptable": spec.adoptable,
                "parameters": n_parameters(spec.build()),
                "what": spec.what,
            }
        )
    return rows
