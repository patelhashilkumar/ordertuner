// Records the page's examples from the real model in Chrome. npm run dev, then: node scripts/record-examples.mjs
import { writeFileSync } from "node:fs";
import { chromium } from "@playwright/test";

const TEXTS = [
	"bhaiya 5 kilo atta, aadha kilo પનીર aur दूध 2 packet nahi 3 packet bhej do",
	"2-3 kilo tamatar aur ek dozen kela",
	"मुझे दो किलो आलू चाहिए, ब्रेड मत भेजना",
	"દોઢ કિલો ડુંગળી અને 250 ગ્રામ ચા",
	"1 packet peanut butter and half kg paneer please",
	"dukan kitne baje khulegi?",
];
const browser = await chromium.launch({ channel: "chrome", args: ["--enable-unsafe-webgpu"] });
const page = await browser.newPage();
await page.goto(`${process.argv[2] ?? "http://localhost:5173"}/spike.html`);
await page.waitForFunction(() => window.ready, null, { timeout: 180_000 });
const out = [];
for (const text of TEXTS) {
	const { text: answer } = await page.evaluate((message) => window.ask(message), text);
	console.log(text, "|", answer);
	out.push({ text, answer });
}
writeFileSync("public/examples.json", `${JSON.stringify(out, null, 1)}\n`);
await browser.close();
