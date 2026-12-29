import { chromium } from "playwright";

const BASE_URL = process.env.E2E_BASE_URL || "http://localhost:5173";
const VIEWPORTS = [
  { width: 320, height: 700 },
  { width: 390, height: 844 },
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
            const txt = msg.text();
            if (txt.includes("401 (UNAUTHORIZED)")) return;
            errors.push(`console.error: ${txt}`);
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
        await page.waitForTimeout(250);

        const landingResult = await page.evaluate(() => {
          const overflow = document.documentElement.scrollWidth > window.innerWidth;
          const headerImg = document.querySelector("header img");
          const headerLogoOk =
            Boolean(headerImg) &&
            headerImg.complete &&
            headerImg.naturalWidth > 0 &&
            headerImg.getBoundingClientRect().width > 0;
          const footerImgs = document.querySelectorAll("footer img").length;
          const footerText = document.querySelector("footer")?.innerText || "";
          const h1 = document.querySelector("h1");
          const h1Rect = h1?.getBoundingClientRect();
          const h1Ok = Boolean(h1Rect && h1Rect.width > 0 && h1Rect.height > 0);
          const unlabelledButtons = [...document.querySelectorAll("button")].filter(
            (b) => !b.innerText.trim() && !b.getAttribute("aria-label")
          ).length;
          const missingAlts = [...document.querySelectorAll("img")].filter(
            (i) => !i.getAttribute("alt")?.trim()
          ).length;
          return {
            overflow,
            scrollWidth: document.documentElement.scrollWidth,
            innerWidth: window.innerWidth,
            headerLogoOk,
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
        if (landingResult.footerImgs !== 0) failures.push(`[${theme} ${vp.width}px] Footer contains ${landingResult.footerImgs} images (expected 0)`);
        if (!landingResult.hasCopyright) failures.push(`[${theme} ${vp.width}px] Footer missing copyright`);
        if (!landingResult.h1Ok) failures.push(`[${theme} ${vp.width}px] Landing h1 missing or zero-size`);
        if (landingResult.unlabelledButtons > 0) failures.push(`[${theme} ${vp.width}px] ${landingResult.unlabelledButtons} unlabelled buttons`);
        if (landingResult.missingAlts > 0) failures.push(`[${theme} ${vp.width}px] ${landingResult.missingAlts} imgs missing alt`);

        // Mobile hamburger check at <= 390px
        if (vp.width <= 390) {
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
