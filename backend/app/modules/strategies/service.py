from datetime import UTC, datetime
from uuid import UUID

from app.modules.strategies.errors import StrategyNotFoundError, StrategyOwnershipError
from app.modules.strategies.models import Strategy, StrategyVersion
from app.modules.strategies.repository import StrategyRepository, StrategyVersionRepository
from app.modules.strategies.schemas import (
    StrategyCreate,
    StrategyUpdate,
    StrategyVersionCreate,
)


class StrategyService:
    """Manages strategy lifecycle and versioning."""

    def __init__(
        self,
        repository: StrategyRepository,
        version_repository: StrategyVersionRepository,
    ):
        self.repository = repository
        self.version_repository = version_repository

    async def get_strategy(self, strategy_id: UUID, user_id: UUID) -> Strategy:
        """Return a strategy by ID if the user owns it.

        Raises StrategyNotFoundError (404) or StrategyOwnershipError (403).
        """
        strategy = await self.repository.get_by_id(strategy_id)

        if strategy is None:
            raise StrategyNotFoundError(strategy_id)

        if strategy.owner_id != user_id:
            raise StrategyOwnershipError(strategy_id)

        return strategy

    async def list_user_strategies(self, user_id: UUID) -> list[Strategy]:
        """Return all non-archived strategies owned by the user."""
        return await self.repository.list_by_owner(user_id)

    async def update_strategy(
        self, strategy_id: UUID, user_id: UUID, data: StrategyUpdate
    ) -> Strategy:
        """Update a strategy's name or description if the user owns it."""
        strategy = await self.get_strategy(strategy_id, user_id)

        # Only overwrite fields the caller actually provided
        if data.name is not None:
            strategy.name = data.name
        if data.description is not None:
            strategy.description = data.description

        strategy = await self.repository.update(strategy)
        await self.repository.commit()
        return strategy

    async def archive_strategy(self, strategy_id: UUID, user_id: UUID) -> Strategy:
        """Soft-delete a strategy by setting archived_at if the user owns it."""
        strategy = await self.get_strategy(strategy_id, user_id)
        strategy.archived_at = datetime.now(UTC)
        strategy = await self.repository.update(strategy)
        await self.repository.commit()
        return strategy

    async def create_strategy(self, user_id: UUID, data: StrategyCreate) -> Strategy:
        """Create a new strategy owned by the user."""
        strategy = await self.repository.create(user_id, data.name, data.description)
        await self.repository.commit()
        return strategy

    async def create_version(
        self, strategy_id: UUID, user_id: UUID, data: StrategyVersionCreate
    ) -> StrategyVersion:
        """Register a new immutable version for a strategy the user owns."""
        await self.get_strategy(strategy_id, user_id)
        version = await self.version_repository.create(
            strategy_id=strategy_id,
            commit_hash=data.commit_hash,
            entrypoint=data.entrypoint,
            artifact_path=data.artifact_path,
            parameters=data.parameters,
        )
        await self.repository.commit()
        return version

    async def list_versions(self, strategy_id: UUID, user_id: UUID) -> list[StrategyVersion]:
        """Return all versions for a strategy the user owns, newest first."""
        await self.get_strategy(strategy_id, user_id)
        return await self.version_repository.list_by_strategy(strategy_id)
