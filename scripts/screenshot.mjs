// Capture UI screenshots for the README using Playwright.
// Requires the frontend (:3000) and backend (:8000) to be running.
//   node screenshot.mjs
import { chromium } from "playwright";
import { fileURLToPath } from "url";
import { dirname, join } from "path";

const BASE = process.env.BASE_URL || "http://localhost:3000";
const OUT = join(dirname(fileURLToPath(import.meta.url)), "..", "docs", "screenshots");

const shots = [
  { path: "/", file: "dashboard.png", wait: "text=Active incidents" },
  { path: "/incidents", file: "incidents.png", wait: "table" },
  { path: "/incidents/5", file: "incident-detail.png", wait: "text=Timeline" },
  { path: "/incidents/1", file: "postmortem.png", wait: "text=Postmortem" },
  { path: "/new", file: "declare.png", wait: "text=Declare incident" },
];

const browser = await chromium.launch();
const ctx = await browser.newContext({
  viewport: { width: 1440, height: 900 },
  deviceScaleFactor: 2,
  colorScheme: "dark",
});
const page = await ctx.newPage();

for (const s of shots) {
  await page.goto(BASE + s.path, { waitUntil: "networkidle", timeout: 30000 });
  try {
    await page.waitForSelector(s.wait, { timeout: 8000 });
  } catch {
    console.warn(`  (selector "${s.wait}" not found for ${s.path}, capturing anyway)`);
  }
  await page.waitForTimeout(900);
  await page.screenshot({ path: join(OUT, s.file), fullPage: true });
  console.log("saved", s.file);
}

// Copilot — capture a real, live, locally-generated answer.
await page.goto(BASE + "/assistant", { waitUntil: "networkidle", timeout: 30000 });
await page.waitForSelector("text=OTA Copilot", { timeout: 8000 });
const input = page.locator('input[placeholder="Message the copilot…"]');
await input.fill("In 3 short bullet points, how should I triage a sudden spike in 5xx errors?");
await page.locator('button:has-text("Send")').click();
try {
  await page.waitForFunction(
    () => {
      const els = document.querySelectorAll(".bg-ink-600");
      const last = els[els.length - 1];
      return !!last && (last.textContent || "").trim().length > 80;
    },
    { timeout: 45000 },
  );
} catch {
  console.warn("  (copilot response did not fully stream in time, capturing anyway)");
}
await page.waitForTimeout(1500);
await page.screenshot({ path: join(OUT, "copilot.png"), fullPage: true });
console.log("saved copilot.png (live)");

await browser.close();
console.log("done");
