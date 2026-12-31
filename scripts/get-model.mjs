// Fetches the exported model from the live site, if it is not here yet. 357 MB. node scripts/get-model.mjs
import { createHash } from "node:crypto";
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";

const SITE = process.env.MODEL_SITE ?? "https://ordertuner.your-people.workers.dev/model/";
const HERE = "public/model/";

if (existsSync(`${HERE}parts.json`)) {
	console.log("The model is already here.");
	process.exit();
}
const get = async (name) => {
	const answer = await fetch(SITE + name);
	if (!answer.ok) throw new Error(`${name}: HTTP ${answer.status}`);
	return Buffer.from(await answer.arrayBuffer());
};
mkdirSync(`${HERE}onnx`, { recursive: true });
const facts = await get("parts.json");
const { parts, sha256 } = JSON.parse(facts);
for (const name of [
	"config.json",
	"generation_config.json",
	"tokenizer.json",
	"tokenizer_config.json",
	"onnx/model_q4.onnx",
])
	writeFileSync(HERE + name, await get(name));
const hash = createHash("sha256");
for (let i = 0; i < parts; i += 1) {
	const name = `onnx/weights-${String(i).padStart(2, "0")}.bin`;
	writeFileSync(HERE + name, await get(name));
	hash.update(readFileSync(HERE + name));
	console.log(`${i + 1} of ${parts}`);
}
if (hash.digest("hex") !== sha256) throw new Error("The download is damaged. Please try again.");
writeFileSync(`${HERE}parts.json`, facts); // last, so that a broken download is not taken for a whole one
