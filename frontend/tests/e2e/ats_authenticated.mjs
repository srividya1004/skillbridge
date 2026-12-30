import { chromium } from "playwright";

const BASE_URL = process.env.E2E_BASE_URL || "http://localhost:5173";
const VIEWPORTS = [
  { width: 390, height: 844 },
  { width: 768, height: 1024 },
  { width: 1440, height: 900 },
];
const THEMES = ["light", "dark"];

async function run() {
  const browser = await chromium.launch({ headless: true });
  const failures = [];
  let checks = 0;

  // Register a synthetic seeker once via API in a browser context to test authenticated ATS UI
  const email = `e2e_ats_${Date.now()}@example.com`;
  try {
    for (const theme of THEMES) {
      for (const vp of VIEWPORTS) {
        const context = await browser.newContext({ viewport: vp });
        const page = await context.newPage();
        const errors = [];
        page.on("pageerror", (e) => errors.push(`pageerror: ${e.message}`));
        page.on("console", (msg) => {
          if (msg.type() === "error") errors.push(`console.error: ${msg.text()}`);
        });

        await page.addInitScript((t) => {
          localStorage.setItem("sb-theme", t);
        }, theme);

        // Register or login via Auth UI on first run, login on subsequent runs
        await page.goto(`${BASE_URL}/auth?mode=${theme === "light" && vp.width === 390 ? "register" : "login"}`, {
          waitUntil: "networkidle",
        });

        if (theme === "light" && vp.width === 390) {
          await page.fill("#name", "Playwright ATS");
          await page.fill("#email", email);
          await page.fill("#password", "Password123");
          await page.click('button[type="submit"]');
          await page.waitForURL(/\/seeker/);
        } else {
          await page.fill("#email", email);
          await page.fill("#password", "Password123");
          await page.click('button[type="submit"]');
          await page.waitForURL(/\/seeker/);
        }

        // Navigate to Resume Analyzer & ATS Checker
        await page.goto(`${BASE_URL}/seeker/resume`, { waitUntil: "networkidle" });
        const resOverflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth);
        if (resOverflow) failures.push(`[${theme} ${vp.width}px] Resume Analyzer horizontal overflow`);

        await page.goto(`${BASE_URL}/seeker/ats`, { waitUntil: "networkidle" });
        await page.waitForTimeout(200);
        const atsCheck = await page.evaluate(() => ({
          overflow: document.documentElement.scrollWidth > window.innerWidth,
          hasResumeSelect: Boolean(document.querySelector("#resumeSelect")),
          hasH1: Boolean(document.querySelector("h1")?.innerText.includes("ATS")),
        }));

        checks++;
        if (atsCheck.overflow) failures.push(`[${theme} ${vp.width}px] ATS Checker horizontal overflow`);
        if (!atsCheck.hasResumeSelect || !atsCheck.hasH1) {
          failures.push(`[${theme} ${vp.width}px] Missing ATS Checker controls`);
        }

        // Navigate to Job Explorer
        await page.goto(`${BASE_URL}/seeker/jobs`, { waitUntil: "networkidle" });
        await page.waitForTimeout(200);
        const jobsCheck = await page.evaluate(() => ({
          overflow: document.documentElement.scrollWidth > window.innerWidth,
          hasH1: Boolean(document.querySelector("h1")?.innerText.includes("Job Explorer")),
        }));
        if (jobsCheck.overflow) failures.push(`[${theme} ${vp.width}px] Job Explorer horizontal overflow`);
        if (!jobsCheck.hasH1) failures.push(`[${theme} ${vp.width}px] Missing Job Explorer heading`);
        if (errors.length > 0) failures.push(`[${theme} ${vp.width}px] Errors: ${errors.join("; ")}`);

        await context.close();
      }
    }
  } finally {
    await browser.close();
  }

  console.log(`Authenticated ATS Playwright suite checked ${checks} viewport/theme combinations (${email}).`);
  if (failures.length > 0) {
    console.error("FAILURES:\n" + failures.map((f) => ` - ${f}`).join("\n"));
    process.exit(1);
  }
  console.log("ALL AUTHENTICATED ATS PLAYWRIGHT CHECKS PASSED (0 failures).");
}

run();
