from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.routing import APIRoute

from app.database.base import init_db
from app.modules.health.router import router as health_router
from app.modules.strategies.router import router as strategy_router
from app.modules.views.router import router as views_router


def _operation_id(route: APIRoute) -> str:
    # Name OpenAPI operations after the endpoint function (e.g. "list_user_strategies")
    # instead of FastAPI's default "list_user_strategies_api_strategies__get"
    return route.name


# Use lifespan function to run code at app startup and shutdown
@asynccontextmanager
async def lifespan(app: FastAPI):
    print("ATLAS backend starting")
    await init_db()
    yield
    print("ATLAS backend stopping")


def create_app() -> FastAPI:
    app = FastAPI(
        title="ATLAS API",
        description="Backend API for the ATLAS trading platform.",
        version="0.1.0",
        lifespan=lifespan,
        generate_unique_id_function=_operation_id,
    )

    app.include_router(
        strategy_router,
        prefix="/api/strategies",
        tags=["Strategies"],
    )

    app.include_router(
        views_router,
        prefix="/api/views",
        tags=["Views"],
    )

    app.include_router(
        health_router,
        tags=["Health"],
    )

    return app


# ---

app = create_app()
