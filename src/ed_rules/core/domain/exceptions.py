"""Domain exceptions for ed-rules."""


class DomainError(Exception):
    """Base exception for all domain-level errors."""


class RuleValidationError(DomainError, ValueError):
    """Raised when a Rule, RuleTable, or RuleTableBuilder violates invariants."""


DomainValidationError = RuleValidationError
