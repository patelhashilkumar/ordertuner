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
					// A word that stands below its clipped box cannot be read either.
					const [inner, outer] = [
						part.getBoundingClientRect(),
						part.parentElement?.getBoundingClientRect(),
					];
					if (part.closest(".word") && outer && inner.top > outer.bottom - 4) least = 0;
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
