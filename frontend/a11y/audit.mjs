import assert from "node:assert/strict";
import { chromium } from "playwright";
import AxeBuilder from "@axe-core/playwright";

const BASE_URL = process.env.NIDAAN_A11Y_URL ?? "http://127.0.0.1:4173";

async function loginAs(page, roleKey) {
  const capPromise = page
    .waitForResponse((res) => res.url().includes("/api/auth/captcha"), { timeout: 15000 })
    .catch(() => null);
  await page.goto(`${BASE_URL}/login`, { waitUntil: "networkidle" });
  await capPromise;
  const roleBtn = page.getByRole("button", { name: new RegExp(roleKey, "i") }).first();
  await roleBtn.waitFor({ state: "visible", timeout: 15000 });
  await roleBtn.click();
  const toggleBtn = page.getByRole("button", {
    name: /use accessible text question|सुलभ पाठ प्रश्न/i,
  });
  await toggleBtn.waitFor({ state: "visible", timeout: 15000 });
  await toggleBtn.click();

  const promptText = await page.locator("#login-captcha-prompt").innerText();
  const match = promptText.match(/(\d+)\s*\+\s*(\d+)/);
  assert.ok(match, `Expected arithmetic question, got: ${promptText}`);
  const answer = String(Number(match[1]) + Number(match[2]));

  await page.locator("#login-captcha").fill(answer);
  await page.getByRole("button", { name: /authenticate & access portal/i }).click();
  await page.waitForURL((url) => !url.pathname.endsWith("/login"), { timeout: 15000 });
  await page.waitForLoadState("networkidle");
}

async function auditCurrentPage(page, label, consoleErrors) {
  await page.waitForTimeout(350);
  const results = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag22aa"])
    .analyze();

  if (results.violations.length > 0) {
    console.error(`AXE VIOLATIONS [${label}]:`, JSON.stringify(results.violations, null, 2));
  }
  assert.equal(
    results.violations.length,
    0,
    `Expected 0 WCAG 2.2 AA violations on ${label}, got ${results.violations.length}`
  );
  assert.equal(
    consoleErrors.length,
    0,
    `Unexpected console/CSP errors on ${label}: ${consoleErrors.join(" | ")}`
  );
}

async function run() {
  const browser = await chromium.launch({ headless: true });
  const context = await browser.newContext({ viewport: { width: 1280, height: 800 } });
  const page = await context.newPage();
  const consoleErrors = [];

  page.on("pageerror", (err) => consoleErrors.push(String(err)));
  page.on("console", (msg) => {
    if (msg.type() === "error") {
      const txt = msg.text();
      if (!txt.includes("tile.openstreetmap.org")) {
        consoleErrors.push(txt);
      }
    }
  });

  // 1. Public routes across en/hi and light/dark
  for (const route of ["/", "/login"]) {
    for (const lang of ["en", "hi"]) {
      for (const theme of ["light", "dark"]) {
        await page.addInitScript(
          ({ l, t }) => {
            localStorage.setItem("nidaan_lang", l);
            localStorage.setItem("nidaan_theme", t);
          },
          { l: lang, t: theme }
        );
        await page.goto(`${BASE_URL}${route}`, { waitUntil: "networkidle" });
        const docLang = await page.evaluate(() => document.documentElement.lang);
        assert.equal(docLang, lang, `Expected <html lang="${lang}"> on ${route}`);
        await auditCurrentPage(page, `${route} [${lang}/${theme}]`, consoleErrors);
      }
    }
  }

  // 2. Administrator portal login & pages across en/hi + light/dark
  const freshCtx = await browser.newContext({ viewport: { width: 1280, height: 800 } });
  const portalPage = await freshCtx.newPage();
  const portalErrors = [];
  portalPage.on("pageerror", (err) => portalErrors.push(String(err)));

  await loginAs(portalPage, "Administrator");
  for (const adminRoute of ["/admin", "/admin/analytics", "/admin/users", "/admin/settings"]) {
    for (const [lang, theme] of [
      ["en", "light"],
      ["hi", "dark"],
    ]) {
      await portalPage.evaluate(
        ({ l, t }) => {
          localStorage.setItem("nidaan_lang", l);
          localStorage.setItem("nidaan_theme", t);
          document.documentElement.lang = l;
          document.documentElement.classList.toggle("dark", t === "dark");
        },
        { l: lang, t: theme }
      );
      await portalPage.goto(`${BASE_URL}${adminRoute}`, { waitUntil: "networkidle" });
      await auditCurrentPage(portalPage, `${adminRoute} [${lang}/${theme}]`, portalErrors);
    }
  }
  await freshCtx.close();

  // 3. Department Official portal (includes Geographic map + table)
  const offCtx = await browser.newContext({ viewport: { width: 1280, height: 800 } });
  const offPage = await offCtx.newPage();
  const offErrors = [];
  offPage.on("pageerror", (err) => offErrors.push(String(err)));
  await loginAs(offPage, "Department Official");
  for (const offRoute of ["/official", "/official/geographic"]) {
    await offPage.goto(`${BASE_URL}${offRoute}`, { waitUntil: "networkidle" });
    await auditCurrentPage(offPage, `${offRoute} [en/light]`, offErrors);
  }
  await offCtx.close();

  // 4. Analyst portal
  const anaCtx = await browser.newContext({ viewport: { width: 1280, height: 800 } });
  const anaPage = await anaCtx.newPage();
  const anaErrors = [];
  anaPage.on("pageerror", (err) => anaErrors.push(String(err)));
  await loginAs(anaPage, "Analyst");
  await anaPage.goto(`${BASE_URL}/analyst`, { waitUntil: "networkidle" });
  await auditCurrentPage(anaPage, "/analyst [en/light]", anaErrors);
  await anaCtx.close();

  await browser.close();
  console.log("Playwright WCAG 2.2 AA audit passed with 0 violations across all tested routes/themes/languages.");
}

run().catch((err) => {
  console.error(err);
  process.exit(1);
});
