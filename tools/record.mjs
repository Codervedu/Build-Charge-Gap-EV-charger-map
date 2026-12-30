// Record docs/demo.gif: node tools/record.mjs  (needs Chrome and ffmpeg)
import { execFileSync } from "node:child_process";
import { mkdtempSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { tmpdir } from "node:os";
const { chromium } = createRequire(new URL("../web/package.json", import.meta.url))("playwright-core");
const folder = mkdtempSync(`${tmpdir()}/gap-`);
const browser = await chromium.launch({ executablePath: process.env.CHROME ?? "/usr/bin/google-chrome" });
const page = await browser.newPage({ viewport: { width: 1200, height: 1500 } });
await page.goto(new URL("../docs/index.html", import.meta.url).href);
await page.waitForSelector("#curve svg");
const box = await page.locator(".planner").boundingBox();
const frames = [];
async function shot(seconds) {
  await page.waitForTimeout(700); // the curve is drawn a moment later
  const path = `${folder}/${frames.length}.png`;
  await page.screenshot({ path, clip: { x: 10, y: Math.round(box.y) - 14, width: 1180, height: Math.round(box.height) + 28 } });
  frames.push(`file '${path}'\nduration ${seconds}`);
}
const slide = (value) => page.$eval("#fairness", (input, v) => { input.value = v; input.dispatchEvent(new Event("input", { bubbles: true })); }, value);
await slide(0);
await page.check("input[value=today]", { force: true });
await shot(2);
await page.check("input[value=then]", { force: true });
await shot(2.4);
for (const value of [25, 50, 75]) { await slide(value); await shot(1.2); }
await slide(100);
await shot(2.8);
writeFileSync(`${folder}/list.txt`, `${[...frames, frames.at(-1)].join("\n")}\n`);
const target = new URL("../docs/demo.gif", import.meta.url).pathname;
execFileSync("ffmpeg", ["-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", `${folder}/list.txt`, "-vf",
  "fps=5,split[a][b];[a]palettegen=max_colors=96:stats_mode=full[p];[b][p]paletteuse=dither=none:diff_mode=rectangle", target]);
await browser.close();
