"""SchemaGuard public package."""

__version__ = "0.1.0"

from .inspector import DatabaseInspector, InspectionResult, InspectionError

__all__ = ["DatabaseInspector", "InspectionError", "InspectionResult", "__version__"]

