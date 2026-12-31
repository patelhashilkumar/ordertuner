import { readFileSync } from "node:fs";
import { expect, it } from "vite-plus/test";
import { parseOrder } from "../src/order.ts";
import { prompt } from "../src/prompt.ts";

const good =
	'{"items":[{"name":"atta","qty":1.5,"unit":"kg","action":"add"},{"name":"milk","qty":null,"unit":null,"action":"remove"}],"unclear":["2-3 kilo aloo"]}';

it("accepts the agreed shape", () => {
	expect(parseOrder(good)?.items).toHaveLength(2);
	expect(parseOrder('{"items":[],"unclear":[]}')).toEqual({ items: [], unclear: [] });
});

it("refuses anything else", () => {
	for (const bad of [
		"",
		"null",
		"[]",
		`Sure! ${good}`,
		good.replace('"add"', '"buy"'),
		good.replace("1.5", "-1"),
		good.replace("1.5", '"1"'),
		good.replace('"kg"', '"box"'),
		good.slice(0, -1),
		'{"items":[]}',
	]) {
		expect(parseOrder(bad)).toBeNull();
	}
});

it("asks the model with the same words as in training", () => {
	const source = readFileSync("train/prompt.py", "utf8");
	const theirs = /return f"(<\|im_start\|>user.*)"/
		.exec(source)?.[1]
		?.replaceAll("\\n", "\n")
		.replace("{text}", "2 kilo aloo");
	expect(prompt(" 2 kilo aloo ")).toBe(theirs);
});

it("has recorded examples that are all valid", () => {
	const examples = JSON.parse(readFileSync("public/examples.json", "utf8")) as Array<{
		text: string;
		answer: string;
	}>;
	expect(examples.length).toBeGreaterThan(4);
	for (const { answer } of examples) expect(parseOrder(answer)).not.toBeNull();
});
