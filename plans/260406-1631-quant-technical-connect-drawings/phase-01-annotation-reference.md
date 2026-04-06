# Phase 1: Create TradingView Annotations Reference

## Overview
- **Priority:** P2
- **Status:** Pending
- **Effort:** 1h

Create `~/.claude/skills/quant/references/tradingview-annotations.md` — the dev-browser script protocol for adding indicators and drawing annotations on TradingView before screenshot.

## Context Links
- [dev-browser-connect.md](~/.claude/skills/quant/references/dev-browser-connect.md) — current connect protocol
- [technical-deep-dive.md](~/.claude/skills/quant/references/technical-deep-dive.md) — C2 (Fib), C3 (S/R), C4 (trendlines)

## Key Insights

- dev-browser sandbox: `browser`, `page.goto()`, `page.evaluate()`, `page.keyboard`, `page.mouse`, `page.screenshot()`, `saveScreenshot()`
- No fetch/require/import/fs in sandbox
- TradingView keyboard shortcut `/` opens search/command palette — most reliable entry point
- Indicator dialog: search by name, click result to add
- Indicator settings: after adding, double-click indicator label to open settings dialog
- Auto Fib Retracement is an INDICATOR (not a drawing tool) — can be added via search dialog
- Horizontal Line: select from drawing toolbar or use Alt+H shortcut, then set price in properties

## Requirements

### Functional
1. Add indicators: SMA(9), SMA(21), RSI, MACD, Volume Profile
2. Add Auto Fib Retracement indicator
3. Draw horizontal lines at S/R levels computed by C3
4. Each step must be independently skippable on failure
5. Accept parameterized input: `{ fibHigh, fibLow, srLevels: [{price, label}] }`

### Non-Functional
- Total annotation time < 30 seconds
- No hard failures — every step wrapped in try/catch, log and continue
- No external dependencies beyond dev-browser

## Architecture

```
Input: analysisResults = {
  fib: { swingHigh, swingLow },
  srLevels: [ { price: 1850, touches: 4, type: "support" }, ... ],
  indicators: ["SMA:9", "SMA:21", "RSI", "MACD", "Volume Profile"]
}

Protocol Steps:
  1. Wait for chart load (5s)
  2. For each indicator:
     a. Press "/" to open search
     b. Type indicator name
     c. Wait 1s for results
     d. Press Enter to add first result
     e. Press Escape to close dialog
     f. If SMA: open settings, change period to 9 or 21
  3. Add "Auto Fib Retracement" via same search flow
  4. For each S/R level:
     a. Select Horizontal Line tool from drawing toolbar
     b. Click on chart at approximate price level
     c. OR: use page.evaluate to access TV widget API for precise placement
  5. Wait 2s for render
  6. Screenshot
```

## Related Code Files

| File | Action | Purpose |
|------|--------|---------|
| `~/.claude/skills/quant/references/tradingview-annotations.md` | CREATE | Main annotation protocol |

## Implementation Steps

1. **Write the indicator addition protocol**
   - Document the `/` keyboard shortcut flow for each indicator
   - Include exact search terms: "Moving Average" (not "SMA"), "RSI", "MACD", "Volume Profile"
   - For SMA: document how to open indicator settings and change period parameter
   - SMA must be added twice (period 9 and period 21)

2. **Write the Auto Fib Retracement section**
   - Search term: "Auto Fib Retracement"
   - This auto-detects swing points — no manual coordinate input needed
   - Document settings adjustment if needed (enable/disable specific levels)

3. **Write the S/R horizontal line protocol**
   - Primary approach: use TradingView drawing toolbar → Horizontal Line
   - Document the mouse interaction: click toolbar icon, then click at target price Y-coordinate
   - Price-to-pixel mapping: `page.evaluate()` can read chart bounds from TV internal state
   - Fallback: skip S/R drawing, note "S/R levels are algorithmic only" in output
   - Include labeling if possible (right-click line → add text)

4. **Write the parameterized script template**
   - Template that accepts analysis results object
   - Each section wrapped in try/catch with `console.log` on failure
   - Timing: `await new Promise(r => setTimeout(r, ms))` between steps

5. **Write error handling table**
   - Map each failure mode to graceful degradation behavior

## Dev-Browser Script Template (Core)

```javascript
// Annotation Protocol — called after chart loads
// Input: analysisResults passed as variables before this script

// Helper: wait
const wait = (ms) => new Promise(r => setTimeout(r, ms));

// Helper: press key
const pressKey = async (key) => {
  await page.keyboard.press(key);
  await wait(300);
};

// Helper: type text
const typeText = async (text) => {
  await page.keyboard.type(text, { delay: 50 });
  await wait(500);
};

// Phase 1: Add indicators via search
const indicators = [
  { search: "Moving Average", settingsChange: { period: 9 } },
  { search: "Moving Average", settingsChange: { period: 21 } },
  { search: "Relative Strength Index" },
  { search: "MACD" },
  { search: "Volume Profile" }
];

for (const ind of indicators) {
  try {
    await pressKey("/");           // open search
    await wait(500);
    await typeText(ind.search);    // type indicator name
    await wait(1000);              // wait for results
    await pressKey("Enter");       // select first result
    await wait(1000);              // wait for indicator to load
    await pressKey("Escape");      // close any dialog
    await wait(300);
    // TODO: if settingsChange, open indicator settings and modify period
  } catch (e) {
    console.log(`Failed to add indicator: ${ind.search}`, e);
  }
}

// Phase 2: Add Auto Fib Retracement
try {
  await pressKey("/");
  await wait(500);
  await typeText("Auto Fib Retracement");
  await wait(1000);
  await pressKey("Enter");
  await wait(1000);
  await pressKey("Escape");
} catch (e) {
  console.log("Failed to add Auto Fib Retracement", e);
}

// Phase 3: S/R Horizontal Lines (best-effort)
// srLevels = [{ price: 1850, type: "support" }, ...]
// This requires price-to-pixel mapping — complex, skip in v1 if unreliable
// Placeholder for future implementation

// Final: wait for render + screenshot
await wait(2000);
```

## Todo

- [ ] Write `tradingview-annotations.md` with full protocol
- [ ] Include indicator search flow with exact search terms
- [ ] Include SMA period configuration steps
- [ ] Include Auto Fib Retracement section
- [ ] Include S/R horizontal line protocol (with fallback)
- [ ] Include parameterized script template
- [ ] Include error handling table
- [ ] Include timing budget (< 30s total)

## Success Criteria

- File created at `~/.claude/skills/quant/references/tradingview-annotations.md`
- Protocol covers all 5 indicators + Auto Fib + S/R lines
- Every step has try/catch with graceful degradation
- Script template is copy-pasteable into dev-browser flow
- Total annotation protocol completes in < 30 seconds

## Risk Assessment

| Risk | Mitigation |
|------|-----------|
| "/" shortcut may not open indicator search in all TV layouts | Fallback: click "Indicators" button via DOM selector `[data-name="legend-source-item"]` |
| SMA period change requires navigating settings modal | Document exact DOM path; fallback: add "EMA" which defaults differently |
| Volume Profile may be premium-only on TradingView | Fallback: skip, note in output |
| Auto Fib may not detect correct swing in all timeframes | Acceptable — it uses TV's own detection; note discrepancy in visual analysis |
