/**
 * End-to-end UI smoke test using Puppeteer + an installed Chrome/Chromium.
 *
 * Prerequisites:
 *   - Backend running at http://127.0.0.1:8000 with demo data (`python manage.py seed_demo`)
 *   - Frontend dev server running at http://127.0.0.1:5173
 *
 * Run from the frontend directory:
 *   npm run test:e2e
 *
 * Optional environment variables:
 *   CHROME_PATH   Absolute path to a Chrome/Chromium executable
 *   E2E_BASE_URL  Frontend origin (default: http://127.0.0.1:5173)
 */
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import puppeteer from "puppeteer-core";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const OUT = path.resolve(__dirname, "../../screenshots");
const BASE = process.env.E2E_BASE_URL || "http://127.0.0.1:5173";

const chromeCandidates = [
  process.env.CHROME_PATH,
  "C:/Program Files/Google/Chrome/Application/chrome.exe",
  "C:/Program Files (x86)/Google/Chrome/Application/chrome.exe",
  "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
  "C:/Program Files/Microsoft/Edge/Application/msedge.exe",
  "/usr/bin/google-chrome",
  "/usr/bin/chromium",
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
].filter(Boolean);

const executablePath = chromeCandidates.find((candidate) => fs.existsSync(candidate));
if (!executablePath) {
  console.error("No Chrome/Chromium executable found. Set CHROME_PATH and retry.");
  process.exit(1);
}

fs.mkdirSync(OUT, { recursive: true });

const failures = [];
const consoleErrors = [];
const failedRequests = [];

function expect(label, condition, detail = "") {
  if (condition) {
    console.log(`PASS ${label}`);
  } else {
    failures.push(`${label}${detail ? ` :: ${detail}` : ""}`);
    console.log(`FAIL ${label}${detail ? ` :: ${detail}` : ""}`);
  }
}

const browser = await puppeteer.launch({
  executablePath,
  headless: "new",
  args: ["--no-sandbox", "--disable-gpu", "--window-size=1440,1000"],
  defaultViewport: { width: 1440, height: 1000 },
});

const page = await browser.newPage();
page.on("console", (msg) => {
  if (msg.type() === "error") consoleErrors.push(msg.text());
});
page.on("pageerror", (err) => consoleErrors.push(`PAGEERROR: ${err.message}`));
page.on("requestfailed", (req) => {
  if (!req.url().includes("favicon")) failedRequests.push(`${req.url()} :: ${req.failure()?.errorText}`);
});

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

async function screenshot(name) {
  await page.screenshot({ path: `${OUT}/${name}.png`, fullPage: true });
  console.log(`screenshot: ${name}`);
}

async function login(email) {
  await page.goto(`${BASE}/login`, { waitUntil: "networkidle2" });
  await page.waitForSelector('input[type="email"]');
  await page.click('input[type="email"]', { clickCount: 3 });
  await page.type('input[type="email"]', email);
  await page.click('input[type="password"]', { clickCount: 3 });
  await page.type('input[type="password"]', "DemoPass123!");
  await Promise.all([
    page.click('button[type="submit"]'),
    page.waitForNavigation({ waitUntil: "networkidle2", timeout: 15000 }).catch(() => {}),
  ]);
  await sleep(1800);
}

async function goto(route) {
  await page.goto(`${BASE}${route}`, { waitUntil: "networkidle2" });
  await sleep(1500);
}

async function bodyText() {
  return page.evaluate(() => document.body.innerText);
}

async function logout() {
  await page.evaluate(() => localStorage.clear());
}

// ---------- Guest ----------
await page.goto(`${BASE}/login`, { waitUntil: "networkidle2" });
await screenshot("01-login");
expect("login page renders", /Sign in/i.test(await bodyText()));

// ---------- Employee ----------
await login("employee@helpdesk.local");
await screenshot("02-employee-dashboard");
let text = await bodyText();
expect("employee dashboard renders", /Employee portal/i.test(text) && /Total tickets/i.test(text));

await goto("/tickets");
await screenshot("03-employee-tickets");
expect("employee ticket list renders", /My tickets/i.test(await bodyText()));

const ticketLink = await page.$('a[href^="/tickets/TKT-"]');
expect("employee can open a ticket", Boolean(ticketLink));
if (ticketLink) {
  await Promise.all([ticketLink.click(), page.waitForNavigation({ waitUntil: "networkidle2" }).catch(() => {})]);
  await sleep(1800);
  await screenshot("04-employee-ticket-detail");
  text = await bodyText();
  expect("ticket detail renders", /Conversation/i.test(text) && /Ticket information/i.test(text));
  const commentBox = await page.$("textarea");
  if (commentBox) {
    await commentBox.type("UI smoke test comment.");
    const send = await page.$('form button[type="submit"]');
    if (send) await send.click();
    await sleep(1200);
    expect("employee can comment", /UI smoke test comment/.test(await bodyText()));
  } else {
    expect("comment box is available", false);
  }
}

await goto("/tickets/create");
await screenshot("05-create-ticket");
expect("create ticket form renders", /Create a support ticket/i.test(await bodyText()));

await goto("/profile");
await screenshot("06-employee-profile");
await logout();

// ---------- Agent ----------
await login("agent@helpdesk.local");
await screenshot("07-agent-dashboard");
expect("agent dashboard renders", /Agent workspace/i.test(await bodyText()));
await goto("/tickets");
await screenshot("08-agent-tickets");
expect("agent ticket list renders", /Assigned tickets|All tickets/i.test(await bodyText()));
await logout();

// ---------- Admin ----------
await login("admin@helpdesk.local");
await screenshot("09-admin-dashboard");
expect("admin dashboard renders", /Administrator overview/i.test(await bodyText()));

await goto("/admin/tickets");
await screenshot("10-admin-tickets");
expect("admin ticket list renders", /All tickets/i.test(await bodyText()));

await goto("/admin/users");
await screenshot("11-admin-users");
expect("admin user management renders", /User management/i.test(await bodyText()) && /Jordan Employee/i.test(await bodyText()));

await goto("/admin/agents");
await screenshot("12-admin-agents");
expect("admin agent management renders", /Agent management/i.test(await bodyText()));

await goto("/admin/analytics");
await screenshot("13-admin-analytics");
expect("admin analytics renders", /Analytics/i.test(await bodyText()) && /Resolution rate/i.test(await bodyText()));

await goto("/admin/audit");
await screenshot("14-admin-audit");
expect("admin audit history renders", /Audit history/i.test(await bodyText()));

await goto("/admin/tickets");
const adminTicketLink = await page.$('a[href^="/tickets/TKT-"]');
expect("admin can open a ticket", Boolean(adminTicketLink));
if (adminTicketLink) {
  await Promise.all([
    adminTicketLink.click(),
    page.waitForNavigation({ waitUntil: "networkidle2" }).catch(() => {}),
  ]);
  await sleep(1800);
  await screenshot("15-admin-ticket-detail");
  expect("admin ticket detail renders", /Ticket information/i.test(await bodyText()));
}

// ---------- Responsive ----------
await page.setViewport({ width: 390, height: 844 });
await goto("/dashboard");
await screenshot("16-admin-mobile-dashboard");
expect("mobile dashboard renders", /Administrator overview|dashboard/i.test(await bodyText()));

await browser.close();

expect("no console errors", consoleErrors.length === 0, consoleErrors.join(" | "));
expect("no failed requests", failedRequests.length === 0, failedRequests.join(" | "));

console.log(`\n${failures.length === 0 ? "UI smoke test passed" : `UI smoke test failed (${failures.length})`}`);
if (failures.length > 0) {
  failures.forEach((failure) => console.log(`  - ${failure}`));
  process.exit(1);
}
