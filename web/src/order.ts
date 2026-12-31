/** Checks the model's answer. It must have exactly the agreed shape, the same rule as eval/score.py. */
export const UNITS = ["kg", "g", "l", "ml", "piece", "packet", "dozen"] as const;
export type Unit = (typeof UNITS)[number];
export type Item = {
	name: string;
	qty: number | null;
	unit: Unit | null;
	action: "add" | "remove";
};
export type Order = { items: Item[]; unclear: string[] };

const isUnit = (value: unknown): value is Unit | null =>
	value === null || UNITS.some((unit) => unit === value);

function isItem(value: unknown): value is Item {
	if (typeof value !== "object" || value === null) return false;
	const { name, qty, unit, action } = value as Record<string, unknown>;
	const isAmount = qty === null || (typeof qty === "number" && qty > 0 && qty < 1e5);
	return (
		Object.keys(value).length === 4 &&
		typeof name === "string" &&
		isAmount &&
		isUnit(unit) &&
		(action === "add" || action === "remove")
	);
}

export function parseOrder(text: string): Order | null {
	try {
		const value = JSON.parse(text) as Partial<Order> | null;
		const isRight =
			value !== null &&
			Object.keys(value).length === 2 &&
			Array.isArray(value.items) &&
			value.items.every(isItem) &&
			Array.isArray(value.unclear) &&
			value.unclear.every((part) => typeof part === "string");
		return isRight ? (value as Order) : null;
	} catch {
		return null;
	}
}
