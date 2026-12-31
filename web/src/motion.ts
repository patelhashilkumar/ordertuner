/** Everything on the page that moves besides the groceries, made with Motion. Smooth scrolling is done by Lenis. */
import Lenis from "lenis";
import { animate, inView, scroll, stagger } from "motion";

const isStill = matchMedia("(prefers-reduced-motion: reduce)").matches;

/** Smooth scrolling. It uses the browser's own scroll, so links, keys and sticky parts keep working. */
export const lenis = isStill
	? undefined
	: new Lenis({ autoRaf: true, anchors: true, allowNestedScroll: true, lerp: 0.1 });

const all = (query: string) => [...document.querySelectorAll<HTMLElement>(query)];

/** Puts each word in its own box, so that it can move. The text itself stays the same. */
function split(element: Element) {
	const parts: HTMLElement[] = [];
	const pieces = (element.textContent ?? "").split(/(\s+)/);
	element.replaceChildren(
		...pieces.map((piece) => {
			if (!piece.trim()) return piece;
			const box = document.createElement("span");
			box.className = "piece";
			box.textContent = piece;
			parts.push(box);
			return box;
		}),
	);
	return parts;
}

const BOUNCE = { type: "spring", bounce: 0.55, duration: 1 } as const;
const NEAR = 260;
const REACH = 110;
const LONGEST_FRAME = 0.05;

/** The big letters duck away from the pointer like jelly. */
function jelly(letters: HTMLElement[]) {
	const states = letters.map((letter) => ({ letter, y: 0, speed: 0, turn: 0 }));
	const pointer = { x: -999, y: -999 };
	addEventListener("pointermove", (event) => {
		if (event.pointerType !== "touch")
			Object.assign(pointer, { x: event.clientX, y: event.clientY });
	});
	let last = 0;
	const frame = (now: number) => {
		requestAnimationFrame(frame);
		const time = Math.min(LONGEST_FRAME, (now - last) / 1000);
		last = now;
		if (scrollY > innerHeight * 2) return;
		// All places are read before anything is moved, so that the browser lays out only once.
		const boxes = states.map(({ letter }) => letter.getBoundingClientRect());
		for (const [i, state] of states.entries()) {
			const box = boxes[i];
			if (!box) continue;
			const [dx, dy] = [box.left + box.width / 2 - pointer.x, box.top + box.height / 2 - pointer.y];
			const push = Math.max(0, 1 - Math.hypot(dx, dy) / NEAR);
			const goal = push * -46 * Math.sign(-dy || 1);
			state.speed += ((goal - state.y) * 190 - state.speed * 9) * time;
			state.y += state.speed * time;
			state.turn += (push * Math.sign(dx) * 9 - state.turn) * Math.min(1, time * 9);
			if (Math.abs(state.y) + Math.abs(state.turn) < 0.05) state.letter.style.transform = "";
			else
				state.letter.style.transform = `translateY(${state.y.toFixed(2)}px) rotate(${state.turn.toFixed(2)}deg)`;
		}
	};
	requestAnimationFrame(frame);
}

/** Two ribbons of orders that cross. They run in opposite ways with the scroll, and rest when it does. */
function ribbons() {
	const box = document.querySelector<HTMLElement>(".ribbon");
	if (!box) return;
	for (const [i, strip] of all(".ribbon i").entries())
		scroll(animate(strip, { x: i ? ["-40%", "0%"] : ["0%", "-40%"] }, { ease: "linear" }), {
			target: box,
			offset: ["start end", "end start"],
		});
}

/** The notes can be picked up and put down anywhere on the red wall. */
function notes() {
	for (const note of all(".wrong li")) {
		let from: { x: number; y: number; left: number; top: number } | undefined;
		const place = { x: 0, y: 0 };
		note.addEventListener("pointerdown", (event) => {
			if (event.pointerType === "touch" || event.button !== 0) return;
			from = { x: event.clientX, y: event.clientY, left: place.x, top: place.y };
			note.setPointerCapture(event.pointerId);
			note.classList.add("held");
			animate(note, { scale: 1.06 }, BOUNCE);
		});
		note.addEventListener("pointermove", (event) => {
			if (!from) return;
			// A note cannot leave the wall.
			const wall = note.parentElement;
			const most = {
				right:
					(wall?.offsetWidth ?? 0) + (wall?.offsetLeft ?? 0) - note.offsetLeft - note.offsetWidth,
				left: (wall?.offsetLeft ?? 0) - note.offsetLeft,
			};
			place.x = Math.max(most.left, Math.min(most.right, from.left + event.clientX - from.x));
			place.y = Math.max(-REACH, Math.min(REACH, from.top + event.clientY - from.y));
			animate(note, { x: place.x, y: place.y }, { duration: 0 });
		});
		const drop = () => {
			if (!from) return;
			from = undefined;
			note.classList.remove("held");
			animate(note, { scale: 1 }, BOUNCE);
		};
		note.addEventListener("pointerup", drop);
		note.addEventListener("pointercancel", drop);
		addEventListener("resize", () => {
			Object.assign(place, { x: 0, y: 0 });
			animate(note, { x: 0, y: 0 }, { duration: 0 });
		});
	}
}

export function startMotion() {
	notes();
	if (isStill) return;
	const letters = all(".word b");
	animate(letters, { scale: [0, 1] }, { ...BOUNCE, delay: stagger(0.06, { startDelay: 0.1 }) });
	jelly(all(".word i"));
	ribbons();

	for (const title of all(".scores h2, .wrong h2")) {
		const words = split(title);
		animate(words, { scale: 0 }, { duration: 0 });
		inView(
			title,
			() =>
				void animate(words, { scale: 1, rotate: [-14, 0] }, { ...BOUNCE, delay: stagger(0.07) }),
			{ amount: 0.35 },
		);
	}
	for (const row of all(".scores dl div")) {
		const number = row.querySelector("dd");
		const value = Number.parseInt(number?.textContent ?? "0", 10);
		row.style.setProperty("--grown", "0");
		inView(
			row,
			() => {
				animate(0, 1, {
					type: "spring",
					bounce: 0.3,
					duration: 1.5,
					onUpdate: (now) => {
						row.style.setProperty("--grown", String(now));
						if (number) number.textContent = `${Math.round(value * Math.min(1, now))}%`;
					},
					onComplete: () => {
						if (number) number.textContent = `${value}%`;
					},
				});
			},
			{ amount: 0.7 },
		);
	}
	for (const [i, note] of all(".wrong li").entries())
		scroll(
			animate(note, { rotate: [i % 2 ? 24 : -24, [-3, 2.5, -1.5][i] ?? 0] }, { ease: "easeOut" }),
			{
				target: note,
				offset: ["start end", "center 0.6"],
			},
		);
	// The receipt comes out of the printer as far as the page is scrolled.
	const receipt = document.querySelector<HTMLElement>(".receipt");
	const counter = document.querySelector<HTMLElement>(".counter");
	if (receipt && counter)
		scroll((part: number) => receipt.style.setProperty("--out", String(Math.min(1, part * 1.05))), {
			target: counter,
			offset: ["start 0.8", "start 0.1"],
		});
}
