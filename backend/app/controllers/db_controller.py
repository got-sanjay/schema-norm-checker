from fastapi import APIRouter, HTTPException, status

from app.models.schemas import (
    AnalysisRequest,
    AnalysisResponse,
    ConnectResponse,
    ConnectionRequest,
)
from app.services.oracle_service import OracleOperationError, analyze_table, list_tables

router = APIRouter()


@router.post("/connect", response_model=ConnectResponse)
def connect(request: ConnectionRequest) -> ConnectResponse:
    try:
        tables = list_tables(request)
    except OracleOperationError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc
    return ConnectResponse(username=request.username, tables=tables)


@router.post("/analyze/{table}", response_model=AnalysisResponse)
def analyze(table: str, request: AnalysisRequest) -> AnalysisResponse:
    try:
        return analyze_table(request.connection, table, request.dependencies)
    except OracleOperationError as exc:
        code = (
            status.HTTP_404_NOT_FOUND
            if "not found" in str(exc).lower()
            else status.HTTP_502_BAD_GATEWAY
        )
        raise HTTPException(status_code=code, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
