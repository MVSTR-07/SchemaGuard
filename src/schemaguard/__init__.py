"""SchemaGuard public package."""

__version__ = "0.1.0"

from .inspector import DatabaseInspector, InspectionError
from .model import (
    Column,
    Finding,
    ForeignKey,
    ForeignKeyViolation,
    Index,
    InspectionResult,
    IntegrityResult,
    Table,
    View,
)

__all__ = [
    "Column",
    "DatabaseInspector",
    "Finding",
    "ForeignKey",
    "ForeignKeyViolation",
    "Index",
    "InspectionError",
    "InspectionResult",
    "IntegrityResult",
    "Table",
    "View",
    "__version__",
]

