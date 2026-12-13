const { test, expect } = require("@playwright/test");
const fs = require("node:fs/promises");

test.beforeEach(async ({ page }) => {
  page.on("pageerror", (error) => {
    throw error;
  });
  await page.goto("/");
  await expect(page.getByText("API elérhető", { exact: true })).toBeVisible();
});

test("multi-item cart, quantities, fulfillment and actual receipt download", async ({
  page,
}) => {
  await page.getByRole("link", { name: "Készülékek 03", exact: true }).click();
  await page
    .getByRole("button", { name: "Aurora 128 GB kosárba", exact: true })
    .click();
  await page
    .getByRole("button", { name: "Nova 256 GB kosárba", exact: true })
    .click();
  await page
    .getByRole("button", {
      name: "Aurora 128 GB mennyiség növelése",
      exact: true,
    })
    .click();
  await page
    .getByRole("button", {
      name: "Aurora 128 GB mennyiség csökkentése",
      exact: true,
    })
    .click();
  await expect(page.locator("#cart-count")).toHaveText("2");
  await expect(page.locator("#cart-total")).toContainText("319");
  await page.getByLabel("Vásárlói jelölés").fill("CI kosárteszt");
  const accepted = page.waitForResponse(
    (r) => r.url().endsWith("/api/orders") && r.request().method() === "POST",
  );
  await page
    .getByRole("button", { name: "Rendelés elküldése", exact: true })
    .click();
  const response = await accepted;
  expect(response.status()).toBe(201);
  const order = await response.json();
  expect(order.total).toBe(319800);
  await expect(
    page.getByText("Feladási bizonylat elkészült", { exact: true }),
  ).toBeVisible();
  const downloadEvent = page.waitForEvent("download");
  await page
    .getByRole("button", { name: "Demó bizonylat letöltése", exact: true })
    .click();
  const download = await downloadEvent;
  expect(download.suggestedFilename()).toBe(
    `maison-bizonylat-${order.id}.json`,
  );
  const receipt = JSON.parse(await fs.readFile(await download.path(), "utf8"));
  expect(receipt.order_id).toBe(order.id);
  expect(receipt.total).toBe(319800);
  expect(receipt.items).toHaveLength(2);
  expect(receipt.shipment).toMatch(/^SHIP-/);
  expect(receipt.kind).toBe("demo_shipping_confirmation");
});

test("lost response AFTER server commit, page reload and idempotent retry", async ({
  page,
  request,
}) => {
  const before = await (await request.get("/api/products")).json();
  let first = true,
    originalHeaders,
    originalBody,
    acceptedId,
    attempts = 0;
  await page.route("**/api/orders", async (route) => {
    if (route.request().method() !== "POST") return route.continue();
    attempts++;
    if (first) {
      first = false;
      originalHeaders = route.request().headers();
      originalBody = route.request().postData();
      const response = await route.fetch();
      expect(response.status()).toBe(201);
      acceptedId = (await response.json()).id;
      await route.abort("failed");
    } else {
      // Only booleans are asserted: failures must not print access tokens.
      expect(
        route.request().headers()["idempotency-key"] ===
          originalHeaders["idempotency-key"],
      ).toBe(true);
      expect(
        route.request().headers()["order-token"] ===
          originalHeaders["order-token"],
      ).toBe(true);
      expect(route.request().postData() === originalBody).toBe(true);
      await route.continue();
    }
  });
  await page.getByRole("link", { name: "Készülékek 03", exact: true }).click();
  await page
    .getByRole("button", { name: "Aurora 128 GB kosárba", exact: true })
    .click();
  await page
    .getByRole("button", { name: "Rendelés elküldése", exact: true })
    .click();
  await expect(
    page.getByRole("button", { name: "Beküldés újrapróbálása", exact: true }),
  ).toBeVisible();
  await page.reload();
  await expect(
    page.getByRole("button", { name: "Rendelés elküldése", exact: true }),
  ).toBeDisabled();
  await expect(page.getByLabel("Vásárlói jelölés")).toBeDisabled();
  const repeated = page.waitForResponse(
    (r) => r.url().endsWith("/api/orders") && r.request().method() === "POST",
  );
  await page
    .getByRole("button", { name: "Beküldés újrapróbálása", exact: true })
    .click();
  const response = await repeated;
  expect(response.status()).toBe(200);
  expect((await response.json()).id).toBe(acceptedId);
  expect(attempts).toBe(2);
  await expect(
    page.getByText("Feladási bizonylat elkészült", { exact: true }),
  ).toBeVisible();
  await expect(page.locator("#orders .order-row")).toHaveCount(1);
  const after = await (await request.get("/api/products")).json();
  expect(after.find((p) => p.sku === "phone-a").stock).toBe(
    before.find((p) => p.sku === "phone-a").stock - 1,
  );
  const replay = page.waitForResponse(
    (r) => r.url().endsWith("/api/orders") && r.request().method() === "POST",
  );
  await page
    .getByRole("button", { name: "Azonos kérés újraküldése", exact: true })
    .click();
  expect((await replay).status()).toBe(200);
  const afterReplay = await (await request.get("/api/products")).json();
  expect(afterReplay).toEqual(after);
});

test("invalid multi-item request rolls back, corrected request fulfills", async ({
  page,
  request,
}) => {
  const before = await (await request.get("/api/products")).json();
  await page.getByRole("link", { name: "Bemutatóműhely", exact: true }).click();
  await page
    .getByRole("button", { name: "Hibaút kipróbálása", exact: true })
    .click();
  await expect(
    page.getByText("Várt hiba ellenőrizve", { exact: true }),
  ).toBeVisible();
  await expect(page.locator("#lab-result")).toContainText("POST 404");
  expect(await (await request.get("/api/products")).json()).toEqual(before);
  await page
    .getByRole("button", { name: "Javított kérés elküldése", exact: true })
    .click();
  await expect(
    page.getByText("Sikeresen teljesült", { exact: true }),
  ).toBeVisible();
  await expect(page.locator("#lab-result")).toContainText("POST 201");
  await expect(page.locator("#lab-result")).toContainText("SHIP-");
  await page
    .getByRole("link", { name: "Rendelés megnyitása", exact: true })
    .click();
  await expect(
    page.getByText("Feladási bizonylat elkészült", { exact: true }),
  ).toBeVisible();
});

test("mobile menu, catalog and cart remain usable without horizontal overflow", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page
    .getByRole("button", { name: "Menü megnyitása", exact: true })
    .click();
  await page.getByRole("link", { name: "Készülékek 03", exact: true }).click();
  await page
    .getByRole("button", { name: "Aurora 128 GB kosárba", exact: true })
    .click();
  await expect(page.locator("#cart-count")).toHaveText("1");
  await page
    .getByRole("button", { name: "Aurora 128 GB eltávolítása", exact: true })
    .click();
  await expect(page.locator("#cart-count")).toHaveText("0");
  expect(
    await page.evaluate(
      () =>
        document.documentElement.scrollWidth <=
        document.documentElement.clientWidth,
    ),
  ).toBe(true);
});
