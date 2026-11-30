"""Domain exceptions exposed by Fleet Force Calculator."""


class FleetForceError(Exception):
    """Base class for expected application errors."""


class ValidationError(FleetForceError):
    """Input or persisted data violates a business rule."""


class AnalysisNotFoundError(FleetForceError):
    """Requested analysis does not exist."""


class DuplicateAnalysisError(FleetForceError):
    """A fleet already has an analysis for the requested period."""


class StorageError(FleetForceError):
    """Storage could not be read or safely modified."""


class CorruptedStorageError(StorageError):
    """Storage exists but is corrupted, invalid, or incompatible."""


class OperationCancelled(FleetForceError):
    """User explicitly cancelled an interactive workflow."""
