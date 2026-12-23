---
title: "Quickstart: Declarative Rules with ed-rules"
tags: ["tutorial", "ed-rules", "quickstart"]
created_at: "2026-12-23"
last_updated_at: "2026-12-23"
---

# Quickstart: Declarative Rules with `ed-rules`

## 1. Define a `RuleTable`

```python
from ed_rules import RuleTableBuilder, evaluate_rules

RULES = (
    RuleTableBuilder("ed_connector")
    .rule("vip_discount", "order_gt_100", lambda o: o.total > 100 and o.is_vip)
    .build()
)
```

## 2. Evaluate at a Decision Point

```python
decisions = evaluate_rules(order, RULES)
```

## 3. Optional: Observe Outcomes with `ed-monitor`

```python
from ed_monitor import DecisionObserverAdapter, MonitorBus, ConsoleSink

bus = MonitorBus()
bus.subscribe(ConsoleSink())
observer = DecisionObserverAdapter(bus, source="ed_rules.ed_connector")

decisions = evaluate_rules(order, RULES, observer=observer)
```
