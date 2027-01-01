import { readFileSync } from "node:fs";
import { expect, test } from "vitest";
import { messageOf, READINGS } from "../src/reading.ts";

type Example = { text: string; answer: string };
const examples = JSON.parse(readFileSync("public/examples.json", "utf8")) as Example[];

test("the big examples are real recorded answers of the model", () => {
	for (const reading of READINGS) {
		const recorded = examples.find(({ text }) => text === messageOf(reading));
		expect(recorded, messageOf(reading)).toBeDefined();
		const { items } = JSON.parse(recorded?.answer ?? "{}") as {
			items: Array<{ name: string; qty: number | null; unit: string | null; action: string }>;
		};
		expect(reading.items.length).toBe(items.length);
		for (const [i, { name, qty, unit, action }] of items.entries()) {
			expect(reading.items[i]?.name).toBe(name);
			if (action === "remove") expect(reading.items[i]?.amount).toBe("do not send");
			else expect(reading.items[i]?.amount.replace(/s$/, "")).toBe(`${qty} ${unit}`);
		}
	}
});

test("every item points at a part of the message", () => {
	for (const { parts, items } of READINGS)
		expect(parts.flatMap(({ item }) => item ?? [])).toEqual(items.map((_, i) => i));
});
