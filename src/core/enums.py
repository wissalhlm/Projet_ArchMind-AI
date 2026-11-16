"""Énumérations partagées. Propriétaire : Membre 2."""
from enum import Enum


class Priority(str, Enum):
    MUST = "must"
    SHOULD = "should"
    COULD = "could"


class NonFunctionalCategory(str, Enum):
    SECURITY = "security"
    PERFORMANCE = "performance"
    AVAILABILITY = "availability"
    MAINTAINABILITY = "maintainability"
    SCALABILITY = "scalability"
    USABILITY = "usability"
    COST = "cost"
    OTHER = "other"


class ConstraintType(str, Enum):
    BUDGET = "budget"
    TEAM = "team"
    VOLUME = "volume"
    DEADLINE = "deadline"
    TECHNICAL = "technical"
    BUSINESS = "business"


class ArchitectureStyleName(str, Enum):
    MONOLITH = "monolith"
    MODULAR_MONOLITH = "modular_monolith"
    MICROSERVICES = "microservices"


class ComponentType(str, Enum):
    FRONTEND = "frontend"
    BACKEND = "backend"
    SERVICE = "service"
    DATABASE = "database"
    STORAGE = "storage"
    AUTH = "auth"
    MESSAGING = "messaging"
    EXTERNAL = "external"


class RelationType(str, Enum):
    CALLS = "calls"
    READS = "reads"
    WRITES = "writes"
    PUBLISHES = "publishes"
    SUBSCRIBES = "subscribes"


class Severity(str, Enum):
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"
