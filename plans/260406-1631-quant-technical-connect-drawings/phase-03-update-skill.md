# Phase 3: Update SKILL.md References

## Overview
- **Priority:** P2
- **Status:** Pending
- **Effort:** 15m
- **Depends on:** Phase 1

Update `~/.claude/skills/quant/SKILL.md` to document the new annotation capability and reference the new file.

## Related Code Files

| File | Action | Purpose |
|------|--------|---------|
| `~/.claude/skills/quant/SKILL.md` | UPDATE | Add reference + update description |

## Implementation Steps

1. **Update `--connect` description** (line 18 and line 120)
   - Current: `# Technical + TradingView visual confirmation`
   - New: `# Technical + TradingView visual confirmation with auto-annotations (SMA, RSI, MACD, Fib, S/R)`

2. **Add reference to References section** (after line 235)
   ```
   - `references/tradingview-annotations.md` — Automated TradingView chart annotation protocol (indicators, Fibonacci, S/R lines)
   ```

## Todo

- [ ] Update --connect usage comment (line 18)
- [ ] Update --connect table entry (line 120)
- [ ] Add tradingview-annotations.md to References list

## Success Criteria

- SKILL.md references the new file
- --connect description mentions automated annotations
