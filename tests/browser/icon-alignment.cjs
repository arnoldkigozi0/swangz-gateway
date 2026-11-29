/* Geometric regression for the shared icon rail, tool identity, and actions. All data is synthetic. */
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { spawn } = require("node:child_process");
const { chromium } = require("playwright");
const root = process.env.GATEWAY_UI_ROOT || path.resolve(__dirname, "../..");
const output = process.env.UI_OUTPUT;
const close = (a, b) => Math.abs(a - b) <= 1;
let browser, demo, checked = 0;
const ok = (name, value) => { assert.ok(value, name); checked += 1; };

function fixture() {
  demo = spawn("python3", [path.join(root, "tests/browser/demo.py")], {
    cwd: root, env: { ...process.env, HUB_UI_FIXTURE: "1" }, stdio: ["ignore", "pipe", "pipe"]
  });
  return new Promise((resolve, reject) => {
    let out = "", err = "";
    const timer = setTimeout(() => reject(Error("Fixture timed out: " + err)), 30000);
    demo.stderr.on("data", b => { err += b; });
    demo.stdout.on("data", b => {
      out += b;
      if (out.includes("\n")) { clearTimeout(timer); resolve(JSON.parse(out.split("\n")[0])); }
    });
    demo.on("exit", code => { clearTimeout(timer); reject(Error("Fixture exited: " + code)); });
  });
}

async function bounds(locator) {
  return locator.evaluate(node => {
    const r = node.getBoundingClientRect();
    return { x: r.x, y: r.y, w: r.width, h: r.height, r: r.right, b: r.bottom,
      cx: r.x + r.width / 2, cy: r.y + r.height / 2 };
  });
}

async function centerY(label, parent) {
  const glyph = parent.locator(":scope > svg");
  await glyph.waitFor({ state: "visible" });
  // Notification updates can replace the entire rail. Read both boxes in one DOM snapshot.
  const read = () => parent.evaluate(node => {
    const vector = node.querySelector(":scope > svg");
    const frame = node.getBoundingClientRect(), ink = vector?.getBoundingClientRect();
    return { width: ink?.width, height: ink?.height,
      dy: ink ? (ink.y + ink.height / 2) - (frame.y + frame.height / 2) : null };
  });
  let r = await read();
  if (!r.width) { await glyph.waitFor({ state: "visible" }); r = await read(); }
  ok(label + " is centered (" + JSON.stringify(r) + ")", r.width > 0 && close(r.width, r.height) && close(r.dy, 0));
}

async function phoneNav(page, width, name) {
  const nav = page.getByRole("navigation", { name: "Quick navigation" });
  await nav.waitFor({ state: "visible" });
  const read = () => nav.evaluate(root => {
    const box = node => {
      const r = node.getBoundingClientRect();
      return { x: r.x, w: r.width, h: r.height, r: r.right, cy: r.y + r.height / 2 };
    };
    const bar = root.querySelector(".stb-bar"), round = root.querySelector(".stb-round");
    const item = node => ({ frame: box(node), glyph: box(node.querySelector(":scope > svg")) });
    return { rail: box(bar), round: item(round), cells: [...bar.querySelectorAll("a")].map(item) };
  });
  let layout = await read();
  if (!layout.round.glyph.w) layout = await read();
  const { rail, round: { frame: action, glyph }, cells } = layout;
  ok(name + " rail and round action stay within the safe edge", rail.x >= 8 - 0.01 && action.r <= width - 8 + 0.01);
  ok(name + " action stays square and separate", close(action.w, action.h) && close(action.x - rail.r, 10));
  ok(name + " round action icon is centered", glyph.w > 0 && close(glyph.w, glyph.h) && close(action.cy, glyph.cy));
  assert.equal(cells.length, 4);
  let end = rail.x;
  for (const { frame, glyph } of cells) {
    ok(name + " links have non-overlapping 44px targets (" + JSON.stringify({ frame, rail }) + ")",
      frame.x >= end - 0.01 && frame.r <= rail.r + 0.01 && frame.w >= 44 && frame.h >= 44);
    end = frame.r;
    ok(name + " link icon is centered", glyph.w > 0 && close(glyph.w, glyph.h) && close(frame.cy, glyph.cy));
  }
}

async function shot(page, name) {
  if (output) await page.screenshot({ path: path.join(output, name + ".png") });
}

(async () => {
  if (output) fs.mkdirSync(output, { recursive: true });
  const { url } = await fixture();
  browser = await chromium.launch({ headless: true, executablePath: process.env.CHROME || undefined, args: ["--no-sandbox"] });
  const cells = [
    ["dark", 320], ["light", 320], ["dark", 390], ["light", 390],
    ["dark", 768], ["light", 1440], ["dark", 1440]
  ];
  for (const [theme, width] of cells) {
    const label = theme + "/" + width + " ";
    const context = await browser.newContext({ viewport: { width, height: 852 }, reducedMotion: "reduce" });
    await context.addInitScript(t => localStorage.setItem("swangz-theme", t), theme);
    const admin = { "x-gateway-admin": "1" };
    assert.equal((await context.request.post(url + "/admin/api/login", { headers: admin,
      data: { username: "owner@swangzavenue.com", password: "owner-password" } })).status(), 200);
    assert.equal((await context.request.post(url + "/api/login", { headers: { "x-swangz-app": "1" },
      data: { email: "grace@swangzavenue.com", password: "demo-password" } })).status(), 200);
    const logo = "data:image/svg+xml;base64," + Buffer.from('<svg xmlns="http://www.w3.org/2000/svg" width="32" height="16"><rect width="32" height="16" fill="#168064"/></svg>').toString("base64");
    assert.equal((await context.request.put(url + "/admin/api/tools/canva/logo", { headers: admin, data: { data: logo } })).status(), 200);
    const page = await context.newPage(), errors = [];
    page.on("pageerror", e => errors.push(e.message));
    await page.goto(url + "/#/tools");
    const canva = page.getByRole("button", { name: "Canva — details" });
    await canva.waitFor();
    await page.evaluate(() => document.fonts.ready);
    const uploaded = canva.locator(".logo img");
    await uploaded.evaluate(img => img.decode());
    const [square, art] = await Promise.all([bounds(canva.locator(".logo")), bounds(uploaded)]);
    ok(label + " wide artwork fits and is centered in a square logo", close(square.w, 30) && close(square.h, 30) &&
      close(art.cx, square.cx) && close(art.cy, square.cy));
    const chat = page.getByRole("button", { name: "ChatGPT — details" });
    const codex = page.getByRole("button", { name: "Codex — details" });
    assert.equal(await chat.locator(".logo").textContent(), "GPT");
    assert.equal(await codex.locator(".logo").textContent(), ">_");
    checked += 2;
    await centerY(label + " staff search icon", page.locator(".staff-search"));
    await centerY(label + " staff bell", page.locator(".staff-bell"));
    const report = canva.locator("..").getByRole("link", { name: "Complete report", exact: true });
    await centerY(label + " report action icon", report);
    if (width <= 430) {
      const [title, action, row, glyph] = await Promise.all([bounds(canva.locator("strong")), bounds(report),
        bounds(canva.locator("..")), bounds(report.locator("svg"))]);
      ok(label + " report action clears the full tool identity and preserves its title", action.y >= title.b &&
        action.r <= row.r + 0.01 && title.w >= 42 && close(glyph.x, title.x) && action.h >= 44);
    }
    if (width <= 700) await phoneNav(page, width, label + "staff");
    else if (width > 900) await centerY(label + " staff rail icon", page.locator(".staff-rail-pages a").first());
    else await centerY(label + " tablet staff navigation toggle", page.locator(".staff-workspace"));
    await shot(page, `staff-tools-${width}-${theme}`);
    await canva.click();
    const tile = page.locator(".drawer .d-id .logo");
    const box = await bounds(tile);
    ok(label + " details logo remains square", close(box.w, 56) && close(box.h, 56));
    await centerY(label + " details close icon", page.locator(".drawer header .icon-only"));
    await page.keyboard.press("Escape");
    await page.goto(url + "/#/");
    const reminder = page.locator(".hub-reminder").first();
    await reminder.waitFor();
    if (width <= 430) {
      const text = await bounds(reminder.locator("strong"));
      const action = await bounds(reminder.getByRole("link", { name: "Complete reports" }));
      ok(label + " Home reminder aligns full-width text over its action", close(text.x, action.x) && action.y >= text.b);
    }
    await shot(page, `staff-home-${width}-${theme}`);

    await page.goto(url + "/admin#/tools");
    const list = page.locator(".u-table tbody tr").first();
    await list.waitFor();
    await centerY(label + " Control Room row action", list.locator(".u-more"));
    await centerY(label + " Control Room bell", page.locator(".console-bar .bell"));
    await shot(page, `console-tools-${width}-${theme}`);
    if (width <= 700) {
      await page.goto(url + "/admin#/workstations");
      await page.locator('.console-tabbar a[href="#/workstations"][aria-current="page"]').waitFor();
      await page.locator(".console-tabbar .stb-round").waitFor();
      await phoneNav(page, width, label + "Control Room");
      await shot(page, `console-workstations-${width}-${theme}`);
    } else if (width > 900) {
      await centerY(label + " Control Room rail icon", page.locator(".side .rail-pages").first());
    } else {
      await centerY(label + " tablet Control Room navigation toggle", page.locator(".console-workspace"));
    }
    assert.deepEqual(errors, [], label + "no runtime page errors"); checked += 1;
    console.log("PASS", label.trim());
    await context.close();
  }
  console.log(`PASS ${checked} icon geometry, target-size and rendering assertions`);
})().catch(err => { console.error(err); process.exitCode = 1; })
  .finally(async () => { if (browser) await browser.close(); if (demo) demo.kill("SIGTERM"); });
