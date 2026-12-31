// Runs the exported model in Chrome and measures it. node e2e/spike.mjs results/name.json "<raw prompt>"
import { writeFileSync } from "node:fs";
import { chromium } from "@playwright/test";

const [out, prompt, site = "http://localhost:5173"] = process.argv.slice(2);
const browser = await chromium.launch({
	channel: "chrome",
	args: ["--enable-unsafe-webgpu", "--enable-features=Vulkan"],
});
const page = await browser.newPage();
page.on("console", (m) => m.type() === "error" && console.log("console:", m.text().slice(0, 300)));
await page.goto(`${site}/spike.html`);
await page.waitForFunction(
	() => /ready|failed|error/.test(document.getElementById("out").textContent),
	null,
	{ timeout: 100_000 },
);
console.log(await page.locator("#out").innerText());
const adapter = await page.evaluate(async () => {
	const a = await navigator.gpu?.requestAdapter();
	return a ? `${a.info.vendor} ${a.info.architecture}` : "none";
});
const answer = await page.evaluate((text) => window.ask(text, true, 60), prompt);
const again = await page.evaluate((text) => window.ask(text, true, 60), prompt);
const result = {
	adapter,
	load_seconds: await page.evaluate(() => window.ready),
	first: answer,
	second: again,
	tokens_per_second: Math.round((again.tokens / again.ms) * 1000),
};
console.log(JSON.stringify(result, null, 1));
writeFileSync(out, `${JSON.stringify(result, null, 1)}\n`);
await browser.close();
