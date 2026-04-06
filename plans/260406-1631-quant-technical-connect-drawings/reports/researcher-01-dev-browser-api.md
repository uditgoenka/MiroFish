---
name: dev-browser API Research
description: CLI capabilities for TradingView chart interaction, drawing via mouse events, sandbox limits
type: reference
---

# Dev-Browser CLI: API Capabilities & Canvas Drawing Patterns

**Tool:** `/Users/uditgoenka/.nvm/versions/node/v22.11.0/bin/dev-browser`
**Runtime:** QuickJS sandbox (NOT Node.js)
**Date:** 2026-04-06

## 1. Execution Model

Dev-browser runs scripts in a sandboxed QuickJS environment with a pre-connected `browser` global (Playwright Page API). **Top-level await supported.**

**Invocation:**
```bash
dev-browser <<'EOF'
  const page = await browser.getPage("main");
  // script here
EOF
```

**Connection Modes:**
- Daemon-managed Chromium (default, headless via `--headless`)
- `--connect` flag: Auto-discovers local Chrome with debugging enabled
- `--connect http://localhost:9222`: Connect to specific CDP endpoint

## 2. Available Globals (Sandbox)

| Global | Purpose |
|--------|---------|
| `browser` | Preconnected handle; `getPage()`, `newPage()`, `listPages()`, `closePage()` |
| `console` | log, warn, error, info (routed to CLI stdout/stderr) |
| `setTimeout/clearTimeout` | Basic timers |
| `saveScreenshot(buf, name)` | Save screenshot buffer to `~/.dev-browser/tmp/` (async) |
| `writeFile(name, data)` | Write file to temp dir (async) |
| `readFile(name)` | Read file from temp dir (async) |

**NOT available:** require(), import, process, fs, path, os, fetch, WebSocket, \_\_dirname, \_\_filename

## 3. Page API (Playwright Compatible)

Pages are full Playwright `Page` objects. All methods are async.

**Navigation & State:**
- `page.goto(url)` — Navigate to URL
- `page.url()` — Current URL
- `page.title()` — Current title
- `page.waitForURL(pattern)` — Wait for navigation

**Element Interaction:**
- `page.click(selector)` — Click element
- `page.fill(selector, value)` — Fill input
- `page.type(selector, text)` — Type character by character
- `page.press(selector, key)` — Press key (Enter, Tab, ArrowUp, etc.)
- `page.locator(selector)` — Create locator for chained actions

**Canvas/Mouse Events:**
- `page.mouse.move(x, y)` — Move cursor to (x, y)
- `page.mouse.down()` — Mouse button down
- `page.mouse.up()` — Mouse button up
- `page.keyboard.press(key)` — Press keyboard key
- `page.keyboard.type(text)` — Type text

**Discovery & State:**
- `page.snapshotForAI()` — AI-optimized DOM snapshot for element discovery
- `page.screenshot()` — Capture screenshot buffer (returns Buffer)
- `page.evaluate(fn)` — Execute plain JS in page context
- `page.waitForSelector(selector)` — Wait for element

**Polling/Waiting:**
- `page.waitForSelector(selector, {timeout: 5000})`
- `page.waitForFunction(fn, {timeout: 5000})`

## 4. Drawing on Canvas-Based Apps (TradingView)

TradingView uses WebGL canvas + SVG overlays. **No direct canvas drawing API available** (draw() not exposed).

**Approach: Simulate User Drawing via Mouse Events**

```javascript
const page = await browser.getPage("tradingview");
await page.goto("https://in.tradingview.com/chart/?symbol=NSE%3ARELIANCE");

// Wait for chart to render
await page.waitForTimeout(3000);

// Draw trendline from (x1, y1) to (x2, y2) on chart canvas
async function drawTrendline(page, x1, y1, x2, y2) {
  // Locate chart canvas container (TradingView-specific)
  const canvas = await page.locator("canvas").first();
  const box = await canvas.boundingBox();
  
  if (!box) {
    console.error("Canvas not found");
    return;
  }
  
  // Calculate absolute coordinates
  const startX = box.x + x1;
  const startY = box.y + y1;
  const endX = box.x + x2;
  const endY = box.y + y2;
  
  // Simulate drawing: mousedown → mousemove → mouseup
  await page.mouse.move(startX, startY);
  await page.mouse.down();
  
  // Animate movement (TradingView may require drag duration)
  for (let i = 0; i <= 10; i++) {
    const t = i / 10;
    const x = startX + (endX - startX) * t;
    const y = startY + (endY - startY) * t;
    await page.mouse.move(x, y);
    await page.waitForTimeout(20); // 20ms step for smooth animation
  }
  
  await page.mouse.up();
}

// Draw a trendline
await drawTrendline(page, 100, 200, 300, 150);

// Take screenshot to verify
const buf = await page.screenshot();
const path = await saveScreenshot(buf, "trendline.png");
console.log("Screenshot saved: " + path);
```

**Key Limitations:**
- TradingView may require specific tool activation (e.g., click Trendline button first)
- Canvas coordinates are relative to canvas position; must use `boundingBox()` to calculate absolute screen coords
- Drawing may not persist if TradingView doesn't recognize it as a valid pattern
- WebGL rendering may not respond to direct canvas manipulation; UI interaction (menus, tools) is the reliable path

## 5. TradingView Integration Pattern (From dev-browser-connect.md)

Existing pattern in `/Users/uditgoenka/.claude/skills/quant/references/dev-browser-connect.md`:

1. **Launch dev-browser with `--connect`** (attach to user's Chrome)
2. **Navigate** to TradingView chart URL (NSE/BSE/NYSE patterns documented)
3. **Wait 3-5 seconds** for WebGL + data load
4. **Take screenshot** via `page.screenshot()` → `saveScreenshot()`
5. **Analyze via multimodal AI** (visual pattern detection)
6. **No drawing attempted** — current pattern is screenshot-only

## 6. Sandbox Limitations & Workarounds

| Limitation | Workaround |
|------------|-----------|
| No `fetch` / network | Communicate via stdout; controller app handles API calls |
| No `fs` / `require` | All state persists in named pages or temp files via writeFile() |
| No process spawning | Single browser instance per script; use scripts chained via CLI |
| Drawing on canvas | Simulate via mouse events + locate canvas with `boundingBox()` |
| Infinite loops | Strict timeout (default 30s, set via `--timeout`) |

## 7. File I/O Pattern

All async, must be awaited. Paths restricted to `~/.dev-browser/tmp/`:

```javascript
// Write results
const resultPath = await writeFile("trade-analysis.json", JSON.stringify({
  symbol: "RELIANCE",
  pattern: "trendline_break",
  timestamp: new Date().toISOString()
}));
console.log("Results saved: " + resultPath);

// Read back later
const data = JSON.parse(await readFile("trade-analysis.json"));
```

## 8. Keyboard Shortcuts for TradingView Tools

If tool activation needed (e.g., click Trendline button), use keyboard shortcuts:

```javascript
// Shortcut examples (TradingView key bindings)
await page.keyboard.press("T"); // Trendline tool
await page.keyboard.press("L"); // Horizontal line
await page.keyboard.press("Escape"); // Cancel drawing
await page.keyboard.press("Delete"); // Delete selected drawing
```

## Recommendations for Connect-Drawings Feature

**For TradingView chart annotation:**
1. **Use `--connect` mode** to attach to user's Chrome (preserves state, interactive)
2. **Locate chart canvas** via `page.locator("canvas")` + `boundingBox()`
3. **Activate tool first** via menu click or keyboard shortcut (more reliable than direct canvas draw)
4. **Simulate drawing** with `mouse.move()` → `mouse.down()` → `mouse.move()` (drag) → `mouse.up()`
5. **Verify via screenshot** after each drawing; if TradingView rejects it, retry with tool menu activation
6. **Report coordinates** and drawing type back to controller for reconstruction

**Max Execution Time:** 30s default; use `--timeout 60` for complex multi-step drawings

---

## Unresolved Questions

- Does TradingView require explicit tool menu activation, or do mouse events alone trigger draw mode?
- Does TradingView persist drawings programmatically, or are they session-only UI overlays?
- Can we detect drawing success via `page.evaluate()` to query TradingView's internal state?
