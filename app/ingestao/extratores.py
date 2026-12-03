"""Extratores de texto: um para cada tipo de arquivo, com a mesma interface.

É o Strategy da aula 3: o serviço escolhe o extrator pelo tipo do documento e
chama extrair() sem saber qual é.
"""

from pathlib import Path
from typing import Protocol

from bs4 import BeautifulSoup
from pypdf import PdfReader


class ExtracaoError(Exception):
    """O arquivo não tem texto aproveitável. A mensagem vira o motivo da falha."""


class Extrator(Protocol):
    def extrair(self, caminho: Path) -> str: ...


class ExtratorPDF:
    def extrair(self, caminho: Path) -> str:
        try:
            leitor = PdfReader(caminho)
            texto = "\n".join(pagina.extract_text() or "" for pagina in leitor.pages)
        except Exception as erro:
            raise ExtracaoError(f"Não foi possível abrir o PDF: {caminho}") from erro

        if not texto.strip():
            raise ExtracaoError("PDF sem texto aproveitável.")

        return texto


class ExtratorHTML:
    # Partes da página que não são conteúdo.
    FORA_DO_CONTEUDO = ["script", "style", "nav", "footer"]

    def extrair(self, caminho: Path) -> str:
        try:
            with caminho.open(encoding="utf-8") as arquivo:
                sopa = BeautifulSoup(arquivo, "html.parser")
        except Exception as erro:
            raise ExtracaoError(f"Não foi possível abrir o HTML: {caminho}") from erro

        for elemento in sopa(self.FORA_DO_CONTEUDO):
            elemento.decompose()

        texto = sopa.get_text(" ", strip=True)
        if not texto:
            raise ExtracaoError("HTML sem texto aproveitável.")

        return texto
