/** Draws an order as goods on a shelf: sacks, pouches, bottles, packets, boxes and crates. */
import type { Item } from "./order.ts";

export type Kind = "sack" | "pouch" | "bottle" | "packet" | "box" | "crate";
export type Pack = { kind: Kind; count: number; size: number; amount: string };

const MOST = 4;
const KINDS = {
	kg: "sack",
	g: "pouch",
	l: "bottle",
	ml: "bottle",
	packet: "packet",
	piece: "box",
	dozen: "crate",
} as const;
const COUNTED = ["packet", "piece"];
/** The smallest size, and how much it grows each time the amount doubles. */
const GROWTH = {
	kg: [0.76, 0.07],
	g: [0.42, 0.03],
	l: [0.8, 0.07],
	ml: [0.5, 0.025],
	packet: [0.74, 0],
	piece: [0.68, 0],
	dozen: [0.8, 0.05],
} as const;
const TONES = 5;

export function packOf({ qty, unit, action }: Item): Pack {
	const amountOf = () => {
		if (action === "remove") return "do not send";
		if (qty === null) return unit ?? "";
		const many = unit !== null && COUNTED.includes(unit) && qty !== 1 ? "s" : "";
		return `${qty} ${unit ?? ""}${many}`.trim();
	};
	const [least, growth] = unit ? GROWTH[unit] : [0.68, 0];
	return {
		kind: unit ? KINDS[unit] : "box",
		count: unit && COUNTED.includes(unit) ? Math.min(MOST, Math.max(1, Math.round(qty ?? 1))) : 1,
		size: Math.min(1, least + growth * Math.log2(1 + (qty ?? 1))),
		amount: amountOf(),
	};
}

const teeth = (from: number, to: number, y: number, deep: number) => {
	const step = (to - from) / 10;
	return Array.from(
		{ length: 10 },
		(_, i) => `L${from + step * (i + 0.5)} ${y + deep} L${from + step * (i + 1)} ${y}`,
	).join(" ");
};
const PACKET = `M10 8 ${teeth(10, 110, 8, -6)} L110 144 ${teeth(110, 10, 144, 6)} Z`;
const SHAPES: Record<Kind, { body: string; over: string }> = {
	sack: {
		body: "M30 26 C16 12 22 4 34 8 C50 14 70 14 86 8 C98 4 104 12 90 26 C108 44 114 74 112 112 C111 138 106 148 94 148 H26 C14 148 9 138 8 112 C6 74 12 44 30 26 Z",
		over: '<path class="edge" d="M28 27 C48 34 72 34 92 27"/>',
	},
	pouch: { body: PACKET, over: '<path class="edge" d="M10 20 H110 M10 132 H110"/>' },
	packet: { body: PACKET, over: '<path class="edge" d="M10 20 H110 M10 132 H110"/>' },
	bottle: {
		body: "M44 22 V34 C44 44 18 50 18 74 V136 C18 144 23 148 30 148 H90 C97 148 102 144 102 136 V74 C102 50 76 44 76 34 V22 Z",
		over: '<rect class="solid" x="40" y="4" width="40" height="19" rx="4"/>',
	},
	box: {
		body: "M10 34 L24 14 H96 L110 34 V148 H10 Z",
		over: '<path class="edge" d="M10 34 H110 M52 14 L48 34 M68 14 L72 34"/>',
	},
	crate: {
		body: "M4 78 H116 V148 H4 Z",
		over: '<path class="edge" d="M4 101 H116 M4 125 H116"/>',
	},
};
const FRUIT = [18, 46, 74, 102]
	.map((x, i) => `<circle class="fruit" cx="${x}" cy="${i % 2 ? 62 : 67}" r="17"/>`)
	.join("");
const PATTERNS = [
	'<path d="M60 84 L-40 40 V0 H10 Z M60 84 L40 -40 H80 Z M60 84 L110 -10 H170 V30 Z M60 84 L170 70 V120 Z M60 84 L130 170 H80 Z M60 84 L50 190 H0 Z M60 84 L-40 150 V90 Z"/>',
	'<path d="M0 40 H120 V54 H0 Z M0 68 H120 V82 H0 Z M0 96 H120 V110 H0 Z"/>',
	'<path d="M-20 60 L60 -20 L84 -20 L-20 84 Z M-20 132 L132 -20 L156 -20 L-20 156 Z M30 156 L150 36 V60 L54 156 Z"/>',
	[34, 60, 86]
		.flatMap((x) => [46, 72, 98, 124].map((y) => `<circle cx="${x}" cy="${y}" r="7"/>`))
		.join(""),
	'<path d="M0 104 Q15 88 30 104 T60 104 T90 104 T120 104 V150 H0 Z"/>',
];

let drawn = 0;
/** One piece of goods. Only fixed shapes are written as markup; names never are. */
function picture(kind: Kind, tone: number): SVGSVGElement {
	const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
	svg.setAttribute("viewBox", "0 0 120 152");
	svg.setAttribute("aria-hidden", "true");
	drawn += 1;
	const { body, over } = SHAPES[kind];
	svg.innerHTML = `<clipPath id="pack-${drawn}"><path d="${body}"/></clipPath>${kind === "crate" ? FRUIT : ""}<path class="body" d="${body}"/><g class="pattern" clip-path="url(#pack-${drawn})">${PATTERNS[tone % PATTERNS.length]}</g>${over}<path class="line" d="${body}"/>`;
	return svg;
}

export function drawPack(item: Item, tone: number): HTMLElement {
	const { kind, count, size, amount } = packOf(item);
	const goods = document.createElement("div");
	goods.className = `goods ${kind} tone-${tone % TONES}`;
	goods.classList.toggle("no", item.action === "remove");
	goods.style.setProperty("--size", String(size));
	goods.style.setProperty("--count", String(count));
	for (let i = 0; i < count; i += 1) goods.append(picture(kind, tone));
	const label = document.createElement("p");
	const name = Object.assign(document.createElement("b"), { textContent: item.name });
	// A long name is set smaller, by its longest word.
	const longest = Math.max(4, ...item.name.split(" ").map((word) => word.length));
	name.style.setProperty("--fit", String(Math.min(1, 5.2 / longest)));
	label.append(name);
	if (amount)
		label.append(Object.assign(document.createElement("strong"), { textContent: amount }));
	goods.append(label);
	return goods;
}

export function drawShelf(shelf: HTMLElement, items: Item[]) {
	shelf.replaceChildren(
		...items.map((item, i) => {
			const row = document.createElement("li");
			row.append(drawPack(item, i));
			return row;
		}),
	);
}

/** A word in which every letter is a packet. */
export function drawName(box: HTMLElement, word: string) {
	const kinds: Kind[] = ["packet", "box", "sack", "packet", "box"];
	box.replaceChildren(
		...word.split("").map((letter, i) => {
			const goods = document.createElement("span");
			goods.className = `goods tone-${i % TONES}`;
			goods.append(
				picture(kinds[i % kinds.length] ?? "packet", i),
				Object.assign(document.createElement("b"), { textContent: letter }),
			);
			return goods;
		}),
	);
}
