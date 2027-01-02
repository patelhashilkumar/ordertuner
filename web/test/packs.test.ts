import { expect, test } from "vitest";
import { packOf } from "../src/packs.ts";

const item = (qty: number | null, unit: Parameters<typeof packOf>[0]["unit"]) => ({
	name: "x",
	qty,
	unit,
	action: "add" as const,
});

test("the unit decides what the goods are packed in", () => {
	expect(packOf(item(5, "kg")).kind).toBe("sack");
	expect(packOf(item(250, "g")).kind).toBe("pouch");
	expect(packOf(item(1, "l")).kind).toBe("bottle");
	expect(packOf(item(1, "dozen")).kind).toBe("crate");
	expect(packOf(item(null, null)).kind).toBe("box");
});

test("packets are counted, up to what fits on the shelf", () => {
	expect(packOf(item(3, "packet")).count).toBe(3);
	expect(packOf(item(40, "packet")).count).toBe(4);
	expect(packOf(item(0.5, "packet")).count).toBe(1);
	expect(packOf(item(5, "kg")).count).toBe(1);
});

test("more weighs more, but never outgrows the shelf", () => {
	expect(packOf(item(5, "kg")).size).toBeGreaterThan(packOf(item(0.5, "kg")).size);
	expect(packOf(item(90_000, "kg")).size).toBeLessThanOrEqual(1);
});

test("the amount reads as people say it", () => {
	expect(packOf(item(3, "packet")).amount).toBe("3 packets");
	expect(packOf(item(1, "packet")).amount).toBe("1 packet");
	expect(packOf(item(0.5, "kg")).amount).toBe("0.5 kg");
	expect(packOf(item(null, null)).amount).toBe("");
	expect(packOf({ ...item(null, null), action: "remove" }).amount).toBe("do not send");
});
