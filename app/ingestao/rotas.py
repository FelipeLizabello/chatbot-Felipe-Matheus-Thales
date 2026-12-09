"""Rotas da ingestão: recebem o pedido, chamam o serviço e devolvem o código HTTP.

A rota não fala com o banco nem com os extratores: só com o serviço.
"""

from pathlib import Path

from fastapi import APIRouter, HTTPException, Request, Response, UploadFile

from app.ingestao.modelo import Documento, TransicaoInvalidaError
from app.ingestao.repositorio import RepositorioDocumentosSQLite
from app.ingestao.servico import DocumentoNaoEncontradoError, ServicoIngestao, TipoNaoSuportadoError

rotas = APIRouter(prefix="/documentos", tags=["documentos"])


# PRONTO: monta o serviço com o banco e a pasta de dados da aplicação.
def servico(request: Request) -> ServicoIngestao:
    estado = request.app.state
    return ServicoIngestao(RepositorioDocumentosSQLite(estado.caminho_banco), Path(estado.pasta_dados))


# PRONTO: o JSON de um documento, como o contrato define.
def como_json(documento: Documento) -> dict:
    return {
        "id": documento.id,
        "titulo": documento.titulo,
        "tipo": documento.tipo,
        "situacao": documento.situacao.value,
        "tentativas": len(documento.tentativas),
        "motivo_falha": documento.motivo_falha,
        "trechos": len(documento.trechos),
    }


@rotas.post("", status_code=201)
async def enviar_documento(arquivo: UploadFile, request: Request) -> dict:
    try:
        documento = servico(request).enviar(arquivo.filename or "", await arquivo.read())
    except TipoNaoSuportadoError as erro:
        raise HTTPException(status_code=415, detail=str(erro)) from erro
    return como_json(documento)


@rotas.get("")
def acompanhar_situacao(request: Request) -> list[dict]:
    return [como_json(documento) for documento in servico(request).listar()]


# AULA 7 — não mexa hoje. As rotas de reprocessar e remover:
# POST /documentos/{id}/reprocessar: 200 + documento; 404 se não existe; 409 se não pode.
# DELETE /documentos/{id}: 204; 404 se não existe; 409 se não pode.


@rotas.post("/{id}/reprocessar")
def reprocessar_documento(id: int, request: Request) -> dict:
    try:
        documento = servico(request).reprocessar(id)
    except DocumentoNaoEncontradoError as erro:
        raise HTTPException(status_code=404, detail=str(erro)) from erro
    except TransicaoInvalidaError as erro:
        raise HTTPException(status_code=409, detail=str(erro)) from erro
    return como_json(documento)


@rotas.delete("/{id}", status_code=204)
def remover_documento(id: int, request: Request) -> Response:
    try:
        servico(request).remover(id)
    except DocumentoNaoEncontradoError as erro:
        raise HTTPException(status_code=404, detail=str(erro)) from erro
    except TransicaoInvalidaError as erro:
        raise HTTPException(status_code=409, detail=str(erro)) from erro
    return Response(status_code=204)
