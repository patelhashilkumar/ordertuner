/** The movement of the page, made with Motion. Smooth scrolling is done by Lenis. */
import Lenis from "lenis";
import { animate, inView, stagger } from "motion";

const isStill = matchMedia("(prefers-reduced-motion: reduce)").matches;
const OUT = [0.22, 1, 0.36, 1] as const;
const POP = { type: "spring", bounce: 0.3, duration: 0.6 } as const;

/** Takes the steps out of a mouse wheel. */
export const lenis = isStill
	? undefined
	: new Lenis({ autoRaf: true, anchors: true, allowNestedScroll: true, lerp: 0.17 });

/** The marks are drawn under the message, and each item follows its mark. */
export function readOut(box: HTMLElement) {
	if (isStill) return;
	animate(
		[...box.querySelectorAll("mark")],
		{ backgroundSize: ["0% 100%", "100% 100%"] },
		{ duration: 0.55, ease: OUT, delay: stagger(0.35, { startDelay: 0.3 }) },
	);
	animate(
		[...box.querySelectorAll("li")],
		{ opacity: [0, 1], y: [26, 0] },
		{ ...POP, delay: stagger(0.35, { startDelay: 0.55 }) },
	);
}

export function startMotion() {
	if (isStill) return;
	for (const block of document.querySelectorAll<HTMLElement>("[data-rise]")) {
		if (block.getBoundingClientRect().top < innerHeight) continue;
		animate(block, { opacity: 0 }, { duration: 0 });
		inView(
			block,
			() => void animate(block, { opacity: [0, 1], y: [24, 0] }, { duration: 0.7, ease: OUT }),
			{ margin: "0px 0px -12% 0px" },
		);
	}
	// The squares of a score fill up one after another.
	for (const row of document.querySelectorAll<HTMLElement>(".row-of-60")) {
		row.classList.add("waiting");
		inView(row, () => row.classList.remove("waiting"), { amount: 0.8 });
	}
}
