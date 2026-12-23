"""Core domain models and builder for ed-rules."""

from __future__ import annotations

import inspect
import re
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from ed_rules.core.domain.exceptions import RuleValidationError

_NS_RE = re.compile(r"^[a-z][a-z0-9_]*$")


@dataclass(frozen=True, slots=True)
class Decision:
    """Immutable outcome of evaluating a single rule."""

    policy: str
    matched: bool
    reason: str

    def __post_init__(self) -> None:
        if not isinstance(self.policy, str) or not self.policy.strip():
            raise RuleValidationError("Decision policy must be a non-empty string")
        if not isinstance(self.matched, bool):
            raise RuleValidationError("Decision matched must be a bool")
        if not isinstance(self.reason, str) or not self.reason.strip():
            raise RuleValidationError("Decision reason must be a non-empty string")


@dataclass(frozen=True, slots=True)
class Rule:
    """Immutable declarative rule definition."""

    id: str
    reason: str
    when: Callable[[Any], bool]
    enabled: bool = True

    def __post_init__(self) -> None:
        if not isinstance(self.id, str) or not self.id.strip():
            raise RuleValidationError("INV-RUL-ID-01: rule id must be a non-empty string")
        if not isinstance(self.reason, str) or not self.reason.strip():
            raise RuleValidationError("INV-RUL-ID-01: rule reason must be a non-empty string")
        if not callable(self.when):
            raise RuleValidationError("INV-RUL-FN-01: rule 'when' must be callable")
        if inspect.iscoroutinefunction(self.when) or inspect.isasyncgenfunction(self.when):
            raise RuleValidationError(
                "INV-RUL-FN-01: rule 'when' must be synchronous (no async/await)"
            )


@dataclass(frozen=True, slots=True)
class RuleTable:
    """Immutable collection of rules scoped to a snake_case namespace."""

    namespace: str
    rules: tuple[Rule, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.namespace, str) or not _NS_RE.match(self.namespace):
            raise RuleValidationError(
                f"INV-RUL-NS-01: namespace {self.namespace!r} must match ^[a-z][a-z0-9_]*$"
            )
        seen: set[str] = set()
        for rule in self.rules:
            if rule.id in seen:
                raise RuleValidationError(
                    f"INV-RUL-ID-01: duplicate rule id {rule.id!r} in namespace {self.namespace!r}"
                )
            seen.add(rule.id)


@dataclass
class RuleTableBuilder:
    """Fluent builder for constructing validated, immutable RuleTables."""

    namespace: str

    def __post_init__(self) -> None:
        if not isinstance(self.namespace, str) or not _NS_RE.match(self.namespace):
            raise RuleValidationError(
                f"INV-RUL-NS-01: namespace {self.namespace!r} must match ^[a-z][a-z0-9_]*$"
            )
        self._namespace = self.namespace
        self._rules: list[Rule] = []
        self._seen_ids: set[str] = set()

    def rule(
        self,
        rule_id: str,
        reason: str,
        when: Callable[[Any], bool],
        *,
        enabled: bool = True,
    ) -> RuleTableBuilder:
        if rule_id in self._seen_ids:
            raise RuleValidationError(
                f"INV-RUL-ID-01: duplicate rule id {rule_id!r} in namespace {self._namespace!r}"
            )
        r = Rule(id=rule_id, reason=reason, when=when, enabled=enabled)
        self._seen_ids.add(rule_id)
        self._rules.append(r)
        return self

    def build(self) -> RuleTable:
        return RuleTable(namespace=self._namespace, rules=tuple(self._rules))
