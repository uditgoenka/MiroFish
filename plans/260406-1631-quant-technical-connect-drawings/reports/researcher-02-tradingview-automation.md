# TradingView Drawing Tools & Automation Research

## Executive Summary
TradingView supports programmatic drawing and indicator automation via **Charting Library API** (official), **keyboard shortcuts**, and **browser automation** (Playwright/Puppeteer). No direct canvas drawing API exists; automation relies on simulating clicks + keyboard input.

---

## 1. Keyboard Shortcuts (Core Layer)

### Drawing Tools
| Tool | Windows | Mac |
|------|---------|-----|
| Trendline | Alt+T | ⌥+T |
| Fibonacci | Alt+F | ⌥+F |
| Horizontal Line | Alt+H | ⌥+H |
| Vertical Line | Alt+V | ⌥+V |
| Crossline | Alt+C | ⌥+C |
| Ray | Alt+R | ⌥+R |
| Text | Alt+X | ⌥+X |

**Searchable via forward slash (/) key** — opens indicator/script search dialog.

**Customizable:** Settings → Hotkeys (Ctrl+, on Windows / Cmd+, on Mac).

---

## 2. Programmatic Indicator Addition (API)

**Method:** `widget.activeChart().createStudy(name, overwrite, force, inputs)`

### Example Code
```javascript
// Add MACD with custom params
widget.activeChart().createStudy('MACD', false, false, { 
  in_0: 14,      // fast length
  in_1: 30,      // slow length
  in_2: 9,       // signal length
  in_3: 'close'  // source
});

// Add SMA
widget.activeChart().createStudy('Moving Average Simple', false, false, { length: 50 });

// Add RSI
widget.activeChart().createStudy('RSI', false, false, { length: 14, source: 'close' });
```

**Retrieve options:** `widget.activeChart().getStudyInputs(studyName)` → returns available parameters.

**Limitation:** Only works with published indicators in TradingView library. Pine Script indicators require UI search + manual click.

---

## 3. Browser Automation Approach

### Tools
- **Playwright:** Cross-browser (Chrome, Firefox, WebKit), auto-waiting, preferred for complex interactions.
- **Puppeteer:** Chrome/Chromium-focused, simpler for scraping.

### For TradingView
**Playwright recommended** — drawing tools require precise click timing + coordinate math.

**Approach:**
1. Navigate to chart
2. `page.keyboard.press('Alt+T')` → activates trendline
3. `page.mouse.move(x1, y1)` → move to start point
4. `page.mouse.down()` → first click
5. `page.mouse.move(x2, y2)` → drag to endpoint
6. `page.mouse.up()` → release

**Challenge:** Canvas-based chart requires pixel-coordinate mapping. No direct canvas API.

---

## 4. DOM & Canvas Structure

**Not directly exposed.** TradingView uses:
- **SVG/Canvas hybrid** for rendering
- **Left sidebar:** Drawing tools (accessible via `drawingToolbarAction`)
- **Top toolbar:** Chart controls
- **Dynamically rendered** DOM (hard to selector-target)

**Control drawing toolbar programmatically:**
```javascript
widget.activeChart().executeActionById("drawingToolbarAction");
```

**Canvas navigation:** Settings → Canvas (background, scale, margins, button visibility).

---

## 5. Pine Script vs Built-In Indicators

**Both accessed via "/" shortcut** — seamless integration.

**Difference:**
- **Built-in:** Available via API (`createStudy`)
- **Pine Script:** Must search & add via UI (no direct API)

**Custom scripts:** Create in Pine Script Editor (Ctrl+S to save), then search "/" to add to chart.

---

## 6. Adoption Risk & Constraints

| Factor | Status |
|--------|--------|
| Keyboard shortcuts | Stable, customizable |
| Charting Library API | Official, maintained |
| Canvas automation | Fragile (coordinate-dependent) |
| Pine Script access | UI-only (no API) |
| DOM selectors | Unstable (dynamic rendering) |

**Risk:** Drawing tool automation via browser coords will break if TradingView updates chart dimensions or zoom levels.

---

## Key Findings

1. **Keyboard shortcuts work reliably** — Alt+T, Alt+F, etc. survive TradingView updates.
2. **API works for built-in indicators only** — Pine Script requires UI interaction.
3. **Canvas coordinates are fragile** — require real-time viewport mapping.
4. **Playwright > Puppeteer** for complex drawing interactions.
5. **No official drawing API** — must simulate mouse/keyboard events.

---

## Unresolved Questions

1. How to handle chart zoom changes during automated drawing?
2. Does TradingView detect and block Playwright/bot activity?
3. Can Pine Script indicators be triggered via keyboard shortcuts (besides "/")?
4. What's the coordinate offset for SVG/canvas translation in nested iframes?
