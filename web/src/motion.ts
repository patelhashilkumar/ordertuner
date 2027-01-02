/** The movement of the page, made with Motion. Smooth scrolling is done by Lenis. */
import Lenis from "lenis";
import { animate, inView, stagger } from "motion";

const isStill = matchMedia("(prefers-reduced-motion: reduce)").matches;
const OUT = [0.22, 1, 0.36, 1] as const;
const DROP = { type: "spring", bounce: 0.28, duration: 0.75 } as const;
const PER_ROW = 6;

/** Takes the steps out of a mouse wheel. */
export const lenis = isStill
	? undefined
	: new Lenis({ autoRaf: true, anchors: true, allowNestedScroll: true, lerp: 0.17 });

/** Goods land on the shelf one after another. */
export function dropIn(shelf: HTMLElement, startDelay = 0, apart = 0.08) {
	if (isStill) return;
	animate(
		[...shelf.querySelectorAll(".goods")],
		{ opacity: [0, 1], y: [-90, 0] },
		{ ...DROP, delay: stagger(apart, { startDelay }) },
	);
}

/** The marks are drawn under the message, and each item follows its mark. */
export function readOut(box: HTMLElement) {
	if (isStill) return;
	animate(
		[...box.querySelectorAll("mark")],
		{ backgroundSize: ["0% 100%", "100% 100%"] },
		{ duration: 0.55, ease: OUT, delay: stagger(0.35, { startDelay: 0.3 }) },
	);
	dropIn(box, 0.55, 0.35);
}

/** Sixty boxes for each score, stacked from the floor. The filled ones are the messages that came out right. */
function stack(column: HTMLElement) {
	const right = Number(column.dataset.right);
	const boxes = Array.from({ length: 60 }, (_, i) => {
		const box = document.createElement("i");
		box.classList.toggle("on", i < right);
		box.style.setProperty("--row", String(Math.floor(i / PER_ROW)));
		return box;
	});
	column.append(...boxes);
	if (isStill) return;
	column.classList.add("waiting");
	inView(column, () => column.classList.remove("waiting"), { amount: 0.4 });
}

export function startMotion() {
	for (const column of document.querySelectorAll<HTMLElement>(".stack")) stack(column);
	if (isStill) return;
	const name = document.querySelector<HTMLElement>("#name");
	if (name) inView(name, () => dropIn(name, 0, 0.05), { amount: 0.3 });
}
