import { chromium } from "playwright";
import path from "node:path";

const BASE_URL = process.env.E2E_BASE_URL || "http://localhost:5173";
const SCREENSHOT_DIR =
  process.env.E2E_SCREENSHOT_DIR ||
  "C:\\Users\\sagar\\.gemini\\antigravity\\brain\\4f188b45-783f-4385-935e-c40d3dd41386";

const VIEWPORTS = [
  { width: 320, height: 700 },
  { width: 390, height: 844 },
  { width: 457, height: 844 },
  { width: 768, height: 1024 },
  { width: 1024, height: 768 },
  { width: 1366, height: 768 },
  { width: 1440, height: 900 },
  { width: 1920, height: 1080 },
];
const THEMES = ["light", "dark"];

async function run() {
  const browser = await chromium.launch({ headless: true });
  const failures = [];
  let checks = 0;

  try {
    for (const theme of THEMES) {
      for (const vp of VIEWPORTS) {
        const context = await browser.newContext({ viewport: vp });
        const page = await context.newPage();
        const errors = [];
        page.on("pageerror", (e) => errors.push(`pageerror: ${e.message}`));
        page.on("console", (msg) => {
          if (msg.type() === "error") {
            errors.push(`console.error: ${msg.text()}`);
          }
        });
        page.on("response", (res) => {
          if (res.status() >= 500 || (res.status() === 404 && !res.url().includes("favicon"))) {
            errors.push(`HTTP ${res.status()} on ${res.url()}`);
          }
        });

        await page.addInitScript((t) => {
          localStorage.setItem("sb-theme", t);
        }, theme);

        // 1. Landing Page
        await page.goto(`${BASE_URL}/`, { waitUntil: "networkidle" });

        // Scroll down incrementally so lazy-loaded WebP images load & can be verified
        await page.evaluate(async () => {
          for (let y = 0; y <= document.body.scrollHeight; y += 500) {
            window.scrollTo({ top: y, behavior: "instant" });
            await new Promise((r) => setTimeout(r, 80));
          }
          window.scrollTo({ top: 0, behavior: "instant" });
        });
        await page.waitForTimeout(300);

        // Capture requested desktop (1440) and mobile (390) screenshots in both themes
        if (vp.width === 1440 || vp.width === 390) {
          const tag = vp.width === 1440 ? "desktop" : "mobile";
          const filePath = path.join(SCREENSHOT_DIR, `landing_${tag}_${theme}_${vp.width}.png`);
          await page.screenshot({ path: filePath, fullPage: true });
          console.log(`SAVED_SCREENSHOT: ${filePath}`);
        }

        const landingResult = await page.evaluate(() => {
          const overflow = document.documentElement.scrollWidth > window.innerWidth;
          const headerImg = document.querySelector("header img");
          const headerLogoOk =
            Boolean(headerImg) &&
            headerImg.complete &&
            headerImg.naturalWidth > 0 &&
            headerImg.getBoundingClientRect().width > 0;
          const allImgs = [...document.querySelectorAll("img")];
          const brokenImgs = allImgs
            .filter((i) => !i.complete || i.naturalWidth === 0)
            .map((i) => i.getAttribute("src"));
          const footerImgs = document.querySelectorAll("footer img").length;
          const footerText = document.querySelector("footer")?.innerText || "";
          const h1 = document.querySelector("h1");
          const h1Rect = h1?.getBoundingClientRect();
          const h1Ok = Boolean(h1Rect && h1Rect.width > 0 && h1Rect.height > 0);
          const unlabelledButtons = [...document.querySelectorAll("button")].filter(
            (b) => !b.innerText.trim() && !b.getAttribute("aria-label")
          ).length;
          const missingAlts = allImgs.filter((i) => !i.getAttribute("alt")?.trim()).length;
          return {
            overflow,
            scrollWidth: document.documentElement.scrollWidth,
            innerWidth: window.innerWidth,
            headerLogoOk,
            totalImgs: allImgs.length,
            brokenImgs,
            footerImgs,
            hasCopyright: footerText.includes("All rights reserved"),
            h1Ok,
            unlabelledButtons,
            missingAlts,
          };
        });

        checks++;
        if (landingResult.overflow) {
          failures.push(`[${theme} ${vp.width}px] Landing horizontal overflow: ${landingResult.scrollWidth} > ${landingResult.innerWidth}`);
        }
        if (!landingResult.headerLogoOk) failures.push(`[${theme} ${vp.width}px] Header logo not visible`);
        if (landingResult.brokenImgs.length > 0) {
          failures.push(`[${theme} ${vp.width}px] Broken images: ${landingResult.brokenImgs.join(", ")}`);
        }
        if (landingResult.footerImgs !== 0) failures.push(`[${theme} ${vp.width}px] Footer contains ${landingResult.footerImgs} images (expected 0)`);
        if (!landingResult.hasCopyright) failures.push(`[${theme} ${vp.width}px] Footer missing copyright`);
        if (!landingResult.h1Ok) failures.push(`[${theme} ${vp.width}px] Landing h1 missing or zero-size`);
        if (landingResult.unlabelledButtons > 0) failures.push(`[${theme} ${vp.width}px] ${landingResult.unlabelledButtons} unlabelled buttons`);
        if (landingResult.missingAlts > 0) failures.push(`[${theme} ${vp.width}px] ${landingResult.missingAlts} imgs missing alt`);

        // Mobile hamburger check at <= 457px
        if (vp.width <= 457) {
          await page.getByRole("button", { name: "Open menu" }).click();
          const mobileNavVisible = await page.getByRole("navigation", { name: "Mobile navigation" }).isVisible();
          if (!mobileNavVisible) failures.push(`[${theme} ${vp.width}px] Mobile menu did not open`);
          await page.getByRole("button", { name: "Close menu" }).click();
        }

        // 2. Auth Page (Register + Role toggle)
        await page.goto(`${BASE_URL}/auth?mode=register`, { waitUntil: "networkidle" });
        await page.waitForTimeout(200);

        const authOverflow = await page.evaluate(
          () => document.documentElement.scrollWidth > window.innerWidth
        );
        if (authOverflow) failures.push(`[${theme} ${vp.width}px] Auth page horizontal overflow`);

        await page.getByRole("button", { name: "Recruiter" }).click();
        const companyVisible = await page.locator("#companyName").isVisible();
        if (!companyVisible) failures.push(`[${theme} ${vp.width}px] Recruiter company field not shown`);

        const googleDisabled = await page.getByRole("button", { name: /Google Sign-In/i }).isDisabled();
        if (!googleDisabled) failures.push(`[${theme} ${vp.width}px] Unconfigured Google button should be disabled`);

        if (errors.length > 0) {
          failures.push(`[${theme} ${vp.width}px] Runtime errors: ${errors.join("; ")}`);
        }

        await context.close();
      }
    }
  } finally {
    await browser.close();
  }

  console.log(`Playwright responsive suite checked ${checks} viewport/theme combinations.`);
  if (failures.length > 0) {
    console.error("FAILURES:\n" + failures.map((f) => ` - ${f}`).join("\n"));
    process.exit(1);
  }
  console.log("ALL PLAYWRIGHT CHECKS PASSED (0 failures).");
}

run();
