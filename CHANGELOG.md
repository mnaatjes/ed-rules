# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- Initial hexagonal repository scaffold via `python-hexagonal-template`.
- Unified Process (`architecture/`) and Diataxis (`docs/`) skeletons.
- `Decision`, `Rule`, `RuleTable`, and `RuleTableBuilder` with `INV-RUL-NS-01`, `INV-RUL-ID-01`, `INV-RUL-FN-01`, and `INV-RUL-IMM-01` invariants.
- `DecisionObserverPort` (`DecisionObserver` alias) and `evaluate_rules` use case (`INV-RUL-TOG-01`, `INV-RUL-TOG-02`).
- AST stdlib-only enforcement (`INV-RUL-HEX-01`) and 4-quadrant Diataxis documentation (`docs/`).
