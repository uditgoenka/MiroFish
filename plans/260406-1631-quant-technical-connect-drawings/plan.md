---
title: "Automate TradingView Chart Annotations via dev-browser"
description: "Add indicators, draw S/R + Fib annotations on TradingView charts during --technical --connect flow"
status: completed
priority: P2
effort: 2h
branch: main
tags: [quant, technical, tradingview, dev-browser]
created: 2026-04-06
---

# TradingView Chart Annotation Automation

## Problem

`/quant STOCK --technical --connect` opens TradingView and screenshots a **bare chart**. The 5-signal engine already computes Fib levels, S/R clusters, trendline slopes, and indicator values — but none of these are drawn on the chart before the screenshot. Visual confirmation is weak without overlays.

## Solution

Automate chart annotation via dev-browser before screenshot:
1. Add indicators (SMA 9/21, RSI, MACD, Volume Profile) via indicator search dialog
2. Draw S/R horizontal lines + Auto Fib Retracement via indicator/drawing tools
3. Screenshot the fully annotated chart
4. AI cross-references visual overlays vs algorithmic findings

## Data Flow

```
5-Signal Engine (Step 4) computes:
  C2: Fib levels (swing_high, swing_low → 23.6%, 38.2%, 50%, 61.8%, 78.6%)
  C3: S/R cluster levels (price, touch count)
  C4: Trendline slope, R²
       ↓
  Values passed to dev-browser annotation script
       ↓
  Script adds indicators + draws annotations on TradingView
       ↓
  Screenshot captured → AI visual analysis
```

## Phases

| # | Phase | Status | File | Effort |
|---|-------|--------|------|--------|
| 1 | Create annotation reference | ✅ Done | `phase-01-annotation-reference.md` | 1h |
| 2 | Update dev-browser-connect.md | ✅ Done | `phase-02-update-connect-protocol.md` | 30m |
| 3 | Update SKILL.md references | ✅ Done | `phase-03-update-skill.md` | 15m |

## Files Modified

| File | Phase | Action |
|------|-------|--------|
| `~/.claude/skills/quant/references/tradingview-annotations.md` | 1 | CREATE |
| `~/.claude/skills/quant/references/dev-browser-connect.md` | 2 | UPDATE |
| `~/.claude/skills/quant/SKILL.md` | 3 | UPDATE |

## Approach Decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Indicators | TradingView indicator dialog (search + add) | Reliable, no coordinate math |
| Fibonacci | Auto Fib Retracement indicator | Added via indicator dialog, no drawing tool mouse math |
| S/R lines | Horizontal Line drawing tool via keyboard shortcut + price input | TradingView supports price-input for horizontal lines |
| Trendlines | Skip for v1 | Requires 2-point mouse coordinate mapping on canvas — fragile |

## Risks

| Risk | Likelihood | Impact | Mitigation |
|------|-----------|--------|------------|
| TradingView UI changes break selectors | Medium | High | Use keyboard shortcuts (/) over DOM selectors where possible; document fallback selectors |
| Indicator dialog search results vary by locale | Low | Medium | Use exact indicator names; retry with alternative name |
| Horizontal line price input not available | Medium | Medium | Fallback: skip S/R drawing, note in output as "algorithmic only" |
| dev-browser sandbox limitations block approach | Low | High | All operations use existing page.evaluate + page.keyboard — already proven in current flow |

## Rollback

Each phase touches a separate file. Revert = delete new file (phase 1) or git checkout the modified files (phases 2-3).

## Success Criteria

- [ ] Running `/quant STOCK --technical --connect` produces a screenshot with SMA 9/21, RSI, MACD visible
- [ ] S/R horizontal lines drawn at computed levels (when drawing tool works)
- [ ] Auto Fib Retracement visible on chart
- [ ] Visual analysis section references the annotations in its checklist
- [ ] Graceful fallback: if any annotation step fails, screenshot still taken with whatever succeeded
