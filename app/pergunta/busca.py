"""Busca por palavra-chave nos trechos (RF06, parcial: a busca vetorial vem na aula 11).

É um Strategy, como os extratores da aula 6: o serviço de pergunta recebe um
buscador e chama buscar() sem saber como ele busca. Na aula 11 entra outro
buscador (vetorial) com a mesma interface, sem mexer no serviço.
"""

import re
from typing import Protocol

from app.pergunta.modelo import TrechoEncontrado

# Palavras que aparecem em quase toda pergunta e não ajudam a achar o trecho.
# DECISÃO DO GRUPO: quais palavras ficam aqui? Justifique com um teste em tests/grupo/.
PALAVRAS_IGNORADAS = {
    # português
    "a", "o", "as", "os", "um", "uma", "de", "da", "do", "das", "dos",
    "e", "é", "em", "no", "na", "nos", "nas", "que", "para", "por", "com",
    # inglês (os documentos do projeto estão em inglês)
    "an", "the", "of", "and", "or", "to", "in", "on", "at", "by", "for",
    "with", "from", "as", "is", "are", "was", "were", "be", "been", "it", "its",
    "he", "his", "him", "she", "her", "they", "them", "their", "that", "this",
    "which", "who", "what", "when", "where", "how", "do", "does", "did",
}


def palavras(texto: str) -> set[str]:
    """As palavras de um texto, em minúsculas, sem pontuação e sem as ignoradas. PRONTO."""
    return {p for p in re.findall(r"\w+", texto.lower()) if p not in PALAVRAS_IGNORADAS}


class FonteDeTrechos(Protocol):
    def trechos_disponiveis(self) -> list[TrechoEncontrado]: ...


class Buscador(Protocol):
    def buscar(self, pergunta: str, k: int = 3) -> list[TrechoEncontrado]: ...


class BuscaPalavraChave:
    def __init__(self, fonte: FonteDeTrechos):
        self.fonte = fonte

    # AULA 8 — TODO 15 (Fazer pergunta): a regra 4.
    # Devolve no máximo k trechos que têm pelo menos uma palavra da pergunta
    # (use palavras() nos dois lados). Primeiro, os que têm MAIS palavras em comum;
    # empate: na ordem em que vieram da fonte. Nenhum em comum: lista vazia.
    def buscar(self, pergunta: str, k: int = 3) -> list[TrechoEncontrado]:
        da_pergunta = palavras(pergunta)
        if not da_pergunta:
            return []

        pontuados = []
        for trecho in self.fonte.trechos_disponiveis():
            em_comum = len(da_pergunta & palavras(trecho.texto))
            if em_comum > 0:
                pontuados.append((em_comum, trecho))

        # sorted é estável: no empate, mantém a ordem em que vieram da fonte.
        pontuados = sorted(pontuados, key=lambda par: par[0], reverse=True)
        return [trecho for _, trecho in pontuados[:k]]
