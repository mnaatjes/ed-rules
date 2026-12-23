---
title: "How-To: Build and Toggle Rule Tables"
tags: ["how-to", "ed-rules", "builder"]
created_at: "2026-12-23"
last_updated_at: "2026-12-23"
---

# How-To: Build and Toggle Rule Tables

## 1. Chain Rules with `RuleTableBuilder`

```python
from ed_rules import RuleTableBuilder

RULES = (
    RuleTableBuilder("ed_connector")
    .rule("low_hull", "hull_lt_20", lambda s: s.hull < 0.20)
    .rule("legacy_check", "deprecated", lambda s: True, enabled=False)
    .build()
)
```

* Disabled rules (`enabled=False`) are skipped by `evaluate_rules(...)` without emitting `Decision`s (`INV-RUL-TOG-01`).
