"""All ORM models, imported here so Base.metadata is complete for Alembic.

Import every new model module below.
"""

from app.infrastructure.database.base import Base

__all__ = ["Base"]
