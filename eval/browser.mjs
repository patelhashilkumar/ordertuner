// Scores the compressed model in Chrome on this computer. npm run dev, then: node eval/browser.mjs
import { readFileSync, writeFileSync } from "node:fs";
import { chromium } from "@playwright/test";

const site = process.argv[2] ?? "http://localhost:5173";
const read = (name) =>
	readFileSync(`data/${name}.jsonl`, "utf8")
		.trim()
		.split("\n")
		.map((line) => JSON.parse(line));
const sets = { hard: read("hard"), test: read("test").slice(0, 100) };
const browser = await chromium.launch({ channel: "chrome", args: ["--enable-unsafe-webgpu"] });
const page = await browser.newPage();
await page.goto(`${site}/spike.html`);
await page.waitForFunction(
	() => /ready|failed|error/.test(document.getElementById("out").textContent),
	null,
	{ timeout: 180_000 },
);
const load = await page.evaluate(() => window.ready);
if (!load) throw new Error(await page.locator("#out").innerText());
const device = await page.evaluate(async () => {
	const { info } = await navigator.gpu.requestAdapter();
	return `${info.vendor} ${info.architecture}`;
});
const out = { device, load_seconds: load };
for (const [name, rows] of Object.entries(sets)) {
	const answers = [];
	for (const [i, row] of rows.entries()) {
		answers.push(await page.evaluate((text) => window.ask(text), row.text));
		if (i % 20 === 19) console.log(name, i + 1);
	}
	const tokens = answers.reduce((sum, a) => sum + a.tokens, 0);
	const ms = answers.reduce((sum, a) => sum + a.ms, 0);
	out[name] = {
		answers: answers.map((a) => a.text),
		tokens_per_second: Number(((tokens / ms) * 1000).toFixed(1)),
		seconds_per_message: Number((ms / rows.length / 1000).toFixed(2)),
	};
}
writeFileSync("results/browser-answers.json", `${JSON.stringify(out, null, 1)}\n`);
await browser.close();
