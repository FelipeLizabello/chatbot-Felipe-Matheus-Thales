"""Modelo da ingestão: o Documento e a máquina de estados dele.

Cada seta do diagrama de estados (docs/modelo/estados-documento.md) vira um
método aqui. Uma seta que não existe no diagrama vira TransicaoInvalidaError.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum

LIMITE_DE_TENTATIVAS = 3


class Situacao(str, Enum):
    """As 6 situações do contrato. O valor é o texto que a API devolve."""

    ENVIADO = "enviado"
    EXTRAINDO_TEXTO = "extraindo_texto"
    FRAGMENTANDO = "fragmentando"
    GERANDO_EMBEDDINGS = "gerando_embeddings"
    DISPONIVEL = "disponivel"
    FALHA = "falha"


# Caminho feliz, na ordem do diagrama: cada situação e a seguinte.
PROXIMA = {
    Situacao.EXTRAINDO_TEXTO: Situacao.FRAGMENTANDO,
    Situacao.FRAGMENTANDO: Situacao.GERANDO_EMBEDDINGS,
    Situacao.GERANDO_EMBEDDINGS: Situacao.DISPONIVEL,
}

# Etapas de processamento: de qualquer uma delas o documento pode falhar.
EM_PROCESSAMENTO = set(PROXIMA)


class TransicaoInvalidaError(Exception):
    """Pediram uma mudança de situação que o diagrama de estados não tem."""


@dataclass
class Trecho:
    ordem: int
    texto: str


@dataclass
class Tentativa:
    data_hora: datetime
    resultado: str = "em andamento"  # "em andamento", "sucesso" ou "falha"
    motivo_falha: str | None = None


@dataclass
class Documento:
    titulo: str
    tipo: str  # "pdf" ou "html"
    caminho: str = ""
    id: int | None = None
    situacao: Situacao = Situacao.ENVIADO
    trechos: list[Trecho] = field(default_factory=list)
    tentativas: list[Tentativa] = field(default_factory=list)

    @property
    def motivo_falha(self) -> str | None:
        """Motivo da última tentativa, se ela falhou."""
        return self.tentativas[-1].motivo_falha if self.tentativas else None

    def iniciar(self) -> None:
        if self.situacao is not Situacao.ENVIADO:
            raise TransicaoInvalidaError

        self.tentativas.append(Tentativa(data_hora=datetime.now()))
        self.situacao = Situacao.EXTRAINDO_TEXTO

    def avancar(self, nova: Situacao) -> None:
        if PROXIMA.get(self.situacao) is not nova:
            raise TransicaoInvalidaError

        self.situacao = nova
        if nova is Situacao.DISPONIVEL:
            self.tentativas[-1].resultado = "sucesso"

    def falhar(self, motivo: str) -> None:
        if self.situacao not in EM_PROCESSAMENTO:
            raise TransicaoInvalidaError

        self.situacao = Situacao.FALHA
        self.tentativas[-1].resultado = "falha"
        self.tentativas[-1].motivo_falha = motivo

    # AULA 7 — não mexa hoje. A guarda [tentativas < 3] e a seta reprocessar.
    def pode_reprocessar(self) -> bool:
        return self.situacao is Situacao.FALHA and len(self.tentativas) < LIMITE_DE_TENTATIVAS

    def reenviar(self) -> None:
        if not self.pode_reprocessar():
            raise TransicaoInvalidaError

        self.situacao = Situacao.ENVIADO
        self.trechos.clear()
