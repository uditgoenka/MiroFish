# Phase 2: Update dev-browser-connect.md

## Overview
- **Priority:** P2
- **Status:** Pending
- **Effort:** 30m
- **Depends on:** Phase 1

Update `~/.claude/skills/quant/references/dev-browser-connect.md` to integrate the annotation protocol from Phase 1.

## Related Code Files

| File | Action | Purpose |
|------|--------|---------|
| `~/.claude/skills/quant/references/dev-browser-connect.md` | UPDATE | Integrate annotation protocol |

## Implementation Steps

1. **Update Protocol Steps section** (lines 28-41)
   - Current steps: launch → navigate → wait → screenshot → analyze → cross-ref → adjust
   - New steps: launch → navigate → wait → **run annotation protocol** → wait for render → screenshot → analyze → cross-ref → adjust
   - Insert between step 3 (wait) and step 4 (screenshot):
     ```
     3b. Run annotation protocol from `references/tradingview-annotations.md`
         - Pass C2 fib levels, C3 S/R levels from 5-signal engine
         - Add indicators: SMA 9/21, RSI, MACD, Volume Profile
         - Add Auto Fib Retracement
         - Draw S/R horizontal lines (best-effort)
         - Each step independently skippable on failure
     3c. Wait 2s for all overlays to render
     ```

2. **Update Visual Analysis Checklist** (lines 44-51)
   - Add new items:
     ```
     - [ ] Are SMA 9/21 crossovers visible and matching Component 4 trend?
     - [ ] Does Auto Fib Retracement align with algorithmic C2 levels?
     - [ ] Are drawn S/R lines at expected price levels from C3?
     - [ ] RSI/MACD indicators confirming or diverging from C6 divergence analysis?
     ```

3. **Update Output Section** (lines 53-70)
   - Add annotation status to output template:
     ```
     **Annotations applied:** [list of successfully added indicators/drawings]
     **Annotations failed:** [list of failed items, if any]
     ```

4. **Update Error Handling table** (lines 84-92)
   - Add:
     ```
     | Indicator dialog won't open | Skip annotations, screenshot bare chart |
     | Some indicators fail to add | Continue with remaining, note partial |
     | S/R lines can't be drawn | Skip drawing, note "S/R algorithmic only" |
     ```

5. **Add reference link to tradingview-annotations.md**

## Todo

- [ ] Insert annotation protocol step between wait and screenshot
- [ ] Update visual analysis checklist with indicator-specific items
- [ ] Update output template with annotation status
- [ ] Update error handling table
- [ ] Add reference to tradingview-annotations.md

## Success Criteria

- Protocol steps include annotation phase before screenshot
- Checklist references specific indicators/drawings
- Error table covers annotation failures
- Backward compatible: if annotations fail entirely, behavior matches current (bare screenshot)
