import { expect, test } from "vitest";
import { loadOrder, nearest } from "../src/fall.ts";

test("every picture is loaded once, and every fourth one first", () => {
	for (const count of [28, 38]) {
		const order = loadOrder(count);
		expect([...order].toSorted((a, b) => a - b)).toEqual(
			Array.from({ length: count }, (_, i) => i),
		);
		expect(order.slice(0, 4)).toEqual([0, 4, 8, 12]);
	}
});

test("until a picture arrives, the closest one is shown", () => {
	const list = ["a", undefined, undefined, undefined, "e"];
	expect(nearest(list, 1)).toBe("a");
	expect(nearest(list, 3)).toBe("e");
	expect(nearest([undefined, undefined], 1)).toBeUndefined();
});
