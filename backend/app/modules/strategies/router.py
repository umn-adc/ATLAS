"""Strategies router for trading strategy management."""

from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, status

from app.modules.strategies.dependencies import get_current_user_id, get_strategies_service
from app.modules.strategies.schemas import (
    Strategy,
    StrategyCreate,
    StrategyUpdate,
    StrategyVersion,
    StrategyVersionCreate,
)
from app.modules.strategies.service import StrategyService
from app.schemas import ErrorResponse

router = APIRouter()

# Documents the errors in the OpenAPI spec so the frontend's generated types include them
_STRATEGY_ERRORS: dict[int | str, dict[str, Any]] = {
    status.HTTP_403_FORBIDDEN: {
        "model": ErrorResponse,
        "description": "User doesn't own this strategy",
    },
    status.HTTP_404_NOT_FOUND: {"model": ErrorResponse, "description": "Strategy not found"},
}


@router.post(
    "/",
    response_model=Strategy,
    status_code=status.HTTP_201_CREATED,
)
async def create_strategy(
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    data: StrategyCreate,
    service: Annotated[StrategyService, Depends(get_strategies_service)],
):
    return await service.create_strategy(user_id, data)


@router.get(
    "/",
    response_model=list[Strategy],
    status_code=status.HTTP_200_OK,
)
async def list_user_strategies(
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    service: Annotated[StrategyService, Depends(get_strategies_service)],
):
    return await service.list_user_strategies(user_id)


@router.get(
    "/{strategy_id}",
    response_model=Strategy,
    status_code=status.HTTP_200_OK,
    responses=_STRATEGY_ERRORS,
)
async def get_strategy(
    strategy_id: UUID,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    service: Annotated[StrategyService, Depends(get_strategies_service)],
):
    return await service.get_strategy(strategy_id, user_id)


@router.patch(
    "/{strategy_id}",
    response_model=Strategy,
    status_code=status.HTTP_200_OK,
    responses=_STRATEGY_ERRORS,
)
async def update_strategy(
    strategy_id: UUID,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    data: StrategyUpdate,
    service: Annotated[StrategyService, Depends(get_strategies_service)],
):
    return await service.update_strategy(strategy_id, user_id, data)


@router.delete(
    "/{strategy_id}",
    response_model=Strategy,
    status_code=status.HTTP_200_OK,
    responses=_STRATEGY_ERRORS,
)
async def archive_strategy(
    strategy_id: UUID,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    service: Annotated[StrategyService, Depends(get_strategies_service)],
):
    return await service.archive_strategy(strategy_id, user_id)


@router.post(
    "/{strategy_id}/versions",
    response_model=StrategyVersion,
    status_code=status.HTTP_201_CREATED,
    responses=_STRATEGY_ERRORS,
)
async def create_version(
    strategy_id: UUID,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    data: StrategyVersionCreate,
    service: Annotated[StrategyService, Depends(get_strategies_service)],
):
    return await service.create_version(strategy_id, user_id, data)


@router.get(
    "/{strategy_id}/versions",
    response_model=list[StrategyVersion],
    status_code=status.HTTP_200_OK,
    responses=_STRATEGY_ERRORS,
)
async def list_versions(
    strategy_id: UUID,
    user_id: Annotated[UUID, Depends(get_current_user_id)],
    service: Annotated[StrategyService, Depends(get_strategies_service)],
):
    return await service.list_versions(strategy_id, user_id)
