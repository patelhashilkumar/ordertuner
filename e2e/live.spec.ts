import { expect, test } from "@playwright/test";

test("shows recorded examples as an editable list, on a small phone and without a download", async ({
	page,
}) => {
	const big: string[] = [];
	page.on("request", (request) => /weights|onnx/.test(request.url()) && big.push(request.url()));
	await page.goto("/");
	const list = page.locator("#list .row");
	await expect(list.first()).toBeVisible();
	await expect(page.locator("#warning")).toContainText(/MB|WebGPU|saved/);
	const buttons = page.locator("#tries button");
	expect(await buttons.count()).toBeGreaterThan(4);
	await buttons.nth(1).click();
	await expect(page.locator("#json")).toHaveText(/^\{"items":/);
	const name = list.first().getByLabel("Product");
	await name.fill("something else");
	await expect(name).toHaveValue("something else");
	expect(big).toEqual([]);
	const overflow = await page.evaluate(
		() => document.documentElement.scrollWidth - document.documentElement.clientWidth,
	);
	expect(overflow).toBe(0);
});

test("shows the recorded examples when there is no WebGPU", async ({ page }) => {
	await page.addInitScript(() => Object.defineProperty(navigator, "gpu", { value: undefined }));
	await page.goto("/");
	await expect(page.locator("#warning")).toContainText("cannot run the model");
	await expect(page.getByRole("button", { name: "Download the model" })).toBeDisabled();
	await expect(page.locator("#list .row").first()).toBeVisible();
});

test("the page may load its own fonts", async ({ page }) => {
	await page.goto("/");
	const isLoaded = () =>
		page.evaluate(() => [...document.fonts].some((font) => font.status === "loaded"));
	await expect.poll(isLoaded, { timeout: 15_000 }).toBe(true);
});

test("the model file answers", async ({ request, baseURL }) => {
	const facts = await (await request.get(`${baseURL}/model/parts.json`)).json();
	const last = `${baseURL}/model/onnx/weights-${String(facts.parts - 1).padStart(2, "0")}.bin`;
	expect((await request.head(last)).status()).toBe(200);
});

test("the security rules block nothing that the page needs", async ({ page }) => {
	const blocked: string[] = [];
	page.on("console", (message) => {
		if (/Content.Security.Policy/i.test(message.text())) blocked.push(message.text());
	});
	await page.goto("/");
	await page.waitForTimeout(2000);
	expect(blocked).toEqual([]);
});

test("every heading can be read after scrolling to it, and nothing breaks on the way", async ({
	page,
}) => {
	const errors: string[] = [];
	page.on("pageerror", (error) => errors.push(error.message));
	await page.goto("/");
	const headings = page.locator("main h2:visible");
	for (let i = 0; i < (await headings.count()); i += 1) {
		const heading = headings.nth(i);
		await heading.evaluate((box) => box.scrollIntoView({ block: "center", behavior: "instant" }));
		const faintest = () =>
			heading.evaluate((box) => {
				let least = 1;
				for (const part of [box, ...box.querySelectorAll("*")]) {
					const { opacity, scale, transform } = getComputedStyle(part);
					least = Math.min(least, Number(opacity));
					if (scale === "0" || transform.startsWith("matrix(0, 0, 0, 0")) least = 0;
				}
				return least;
			});
		await expect.poll(faintest, { timeout: 6000 }).toBeGreaterThan(0.95);
	}
	expect(errors).toEqual([]);
});

test("the big example shows what each part of a message became", async ({ page }) => {
	await page.goto("/");
	await expect(page.locator("#said mark")).toHaveCount(3);
	await expect(page.locator("#meant li")).toHaveCount(3);
	await page.getByRole("button", { name: "हिन्दी" }).click();
	await expect(page.locator("#said")).toContainText("मुझे दो किलो आलू चाहिए");
	await expect(page.locator("#meant")).toContainText("do not send");
});

test("an order is packed on the shelf, and follows what is typed into the list", async ({
	page,
}) => {
	await page.goto("/");
	const shelf = page.getByRole("list", { name: "The order, packed" });
	await expect(shelf.getByRole("listitem")).toHaveCount(3);
	await expect(shelf).toContainText("3 packets");
	const first = page.locator("#list .row").first();
	await first.getByLabel("Product").fill("jaggery");
	await first.getByLabel("Unit").selectOption("dozen");
	await first.getByLabel("Amount").fill("2");
	await expect(shelf.getByRole("listitem").first()).toContainText("jaggery");
	await expect(shelf.getByRole("listitem").first()).toContainText("2 dozen");
	await first.getByRole("button").click();
	await expect(shelf.getByRole("listitem")).toHaveCount(2);
	await expect(shelf).not.toContainText("jaggery");
});

test("a product name is shown as text, never as markup", async ({ page }) => {
	await page.goto("/");
	const shelf = page.getByRole("list", { name: "The order, packed" });
	await page
		.locator("#list .row")
		.first()
		.getByLabel("Product")
		.fill("<img src=x onerror=alert(1)>");
	await expect(shelf).toContainText("<img src=x");
	expect(await shelf.locator("img").count()).toBe(0);
});

test("a question that is not an order leaves the shelf empty", async ({ page }) => {
	await page.goto("/");
	await page.getByRole("button", { name: "dukan kitne baje khulegi?" }).click();
	await expect(page.locator("#list")).toContainText("Nothing was ordered");
	await expect(page.locator("#packed li")).toHaveCount(0);
});

test("on a short laptop screen the shelf covers nothing", async ({ page }) => {
	await page.setViewportSize({ width: 1366, height: 672 });
	await page.goto("/");
	await expect(page.locator("#meant li")).toHaveCount(3);
	const room = await page.evaluate(() => {
		const button = document.querySelector(".pitch .main")?.getBoundingClientRect();
		const shelf = document.querySelector("#meant small")?.getBoundingClientRect();
		return button && shelf ? shelf.top - button.bottom : -1;
	});
	expect(room).toBeGreaterThan(8);
});
