from uuid import UUID, uuid4

from sqlalchemy.orm import Mapped, mapped_column

from app.database.models_base import Base


class Deployment(Base):
    __tablename__ = "deployments"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
