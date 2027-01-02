/** The big example at the top: a message, and which part of it became which goods on the shelf. */
import type { Item, Unit } from "./order.ts";
import { UNITS } from "./order.ts";
import { drawPack } from "./packs.ts";

export type Part = { text: string; item?: number };
export type Reading = {
	parts: Part[];
	items: Array<{ name: string; amount: string; why: string }>;
};

export const READINGS: Reading[] = [
	{
		parts: [
			{ text: "bhaiya " },
			{ text: "5 kilo atta", item: 0 },
			{ text: ", " },
			{ text: "aadha kilo પનીર", item: 1 },
			{ text: " aur " },
			{ text: "दूध 2 packet nahi 3 packet", item: 2 },
			{ text: " bhej do" },
		],
		items: [
			{ name: "atta", amount: "5 kg", why: "Hindi in English letters" },
			{ name: "paneer", amount: "0.5 kg", why: "“aadha” is half, and the product is in Gujarati" },
			{ name: "milk", amount: "3 packets", why: "“not 2, 3”: it takes the correction" },
		],
	},
	{
		parts: [
			{ text: "मुझे " },
			{ text: "दो किलो आलू", item: 0 },
			{ text: " चाहिए, " },
			{ text: "ब्रेड मत भेजना", item: 1 },
		],
		items: [
			{ name: "potato", amount: "2 kg", why: "“दो” is two" },
			{ name: "bread", amount: "do not send", why: "“मत भेजना” takes it off the order" },
		],
	},
	{
		parts: [{ text: "દોઢ કિલો ડુંગળી", item: 0 }, { text: " અને " }, { text: "250 ગ્રામ ચા", item: 1 }],
		items: [
			{ name: "onion", amount: "1.5 kg", why: "“દોઢ” is one and a half" },
			{ name: "tea", amount: "250 g", why: "All in Gujarati" },
		],
	},
];

/** The text of the parts put together is the message that the model was given. */
export const messageOf = ({ parts }: Reading) => parts.map(({ text }) => text).join("");

/** "3 packets" is 3 and "packet". */
function toItem({ name, amount }: { name: string; amount: string }): Item {
	const [qty, word = ""] = amount.split(" ");
	const unit = UNITS.find((one): one is Unit => one === word || `${one}s` === word) ?? null;
	return unit
		? { name, qty: Number(qty), unit, action: "add" }
		: { name, qty: null, unit: null, action: "remove" };
}

export function openReading(
	message: HTMLElement,
	list: HTMLElement,
	tabs: HTMLElement,
	onShow: (box: HTMLElement) => void,
) {
	const point = (item?: number) => {
		for (const one of [...message.children, ...list.children] as HTMLElement[])
			one.classList.toggle("dim", item !== undefined && one.dataset.item !== String(item));
	};
	const show = (index: number) => {
		const reading = READINGS[index];
		if (!reading) return;
		message.replaceChildren(
			...reading.parts.map(({ text, item }) => {
				const box = document.createElement(item === undefined ? "span" : "mark");
				box.textContent = text;
				if (item !== undefined) box.dataset.item = String(item);
				return box;
			}),
		);
		list.replaceChildren(
			...reading.items.map((item, i) => {
				const row = document.createElement("li");
				row.dataset.item = String(i);
				row.append(
					drawPack(toItem(item), i),
					Object.assign(document.createElement("small"), { textContent: item.why }),
				);
				return row;
			}),
		);
		for (const [i, tab] of [...tabs.children].entries())
			tab.setAttribute("aria-pressed", String(i === index));
		for (const part of [...message.children, ...list.children] as HTMLElement[]) {
			const { item } = part.dataset;
			if (item === undefined) continue;
			part.addEventListener("pointerenter", () => point(Number(item)));
			part.addEventListener("pointerleave", () => point());
		}
		onShow(message.parentElement ?? message);
	};
	for (const [i, tab] of [...tabs.children].entries()) tab.addEventListener("click", () => show(i));
	show(0);
}
