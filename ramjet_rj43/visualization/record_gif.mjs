// Record an Anatomy figure's idle tour as an animated GIF.
//
//   node record_gif.mjs <page.html> <out.gif> [seconds=22] [width=720] [fps=12]
//
// Needs Playwright with Chromium (npm i playwright && npx playwright install chromium,
// or point PLAYWRIGHT_DIR at a folder that has it) and ffmpeg on the PATH. The page plays its own
// idle tour; this script films the card in real time and converts it with a
// two-pass palette so the line art stays crisp.
import { createRequire } from "node:module";
import { execFileSync } from "node:child_process";
import { mkdtempSync, readdirSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { pathToFileURL } from "node:url";

const [page, out, secs = "22", width = "720", fps = "12"] = process.argv.slice(2);
if (!page || !out) {
  console.error("usage: node record_gif.mjs <page.html> <out.gif> [seconds] [width] [fps]");
  process.exit(1);
}
let chromium;
try {
  ({ chromium } = await import("playwright"));
} catch {
  // fall back to a global install, e.g. PLAYWRIGHT_DIR=/opt/node-tools
  ({ chromium } = createRequire(join(process.env.PLAYWRIGHT_DIR || process.cwd(), "noop.js"))("playwright"));
}
const dir = mkdtempSync(join(tmpdir(), "gif-"));
const browser = await chromium.launch();
const ctx = await browser.newContext({ viewport: { width: 900, height: 760 }, deviceScaleFactor: 1, recordVideo: { dir, size: { width: 900, height: 760 } } });
const tab = await ctx.newPage();
await tab.goto(pathToFileURL(resolve(page)).href);
const box = await tab.locator(".iso-plate").first().boundingBox();
await tab.mouse.move(2, 2);                       // keep the pointer off the figure so the tour runs
await tab.waitForTimeout(800 + 1000 * Number(secs));
await ctx.close();
await browser.close();
const video = join(dir, readdirSync(dir).find((f) => f.endsWith(".webm")));
const crop = `crop=${Math.round(box.width)}:${Math.round(box.height)}:${Math.round(box.x)}:${Math.round(box.y)}`;
const vf = `trim=start=0.8,setpts=PTS-STARTPTS,${crop},fps=${fps},scale=${width}:-1:flags=lanczos`;
execFileSync("ffmpeg", ["-y", "-loglevel", "error", "-i", video, "-vf", `${vf},split[a][b];[a]palettegen=max_colors=96:stats_mode=diff[p];[b][p]paletteuse=dither=none:diff_mode=rectangle`, "-loop", "0", out]);
rmSync(dir, { recursive: true, force: true });
console.log("wrote", out);
