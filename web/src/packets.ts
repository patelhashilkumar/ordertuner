/** Strips of packets that hang from the top of the page, like in a small Indian shop. They swing when touched. */
type Packet = { name: string; order: string; colour: string };

const STRIPS: Packet[][] = [
	[
		{ name: "ચા", order: "250 ગ્રામ ચા", colour: "#0d7a5f" },
		{ name: "ચા", order: "250 ગ્રામ ચા", colour: "#0d7a5f" },
		{ name: "ચા", order: "250 ગ્રામ ચા", colour: "#0d7a5f" },
	],
	[
		{ name: "Haldi", order: "haldi 1 packet", colour: "#e4572e" },
		{ name: "Haldi", order: "haldi 1 packet", colour: "#e4572e" },
		{ name: "Haldi", order: "haldi 1 packet", colour: "#e4572e" },
		{ name: "Haldi", order: "haldi 1 packet", colour: "#e4572e" },
	],
	[
		{ name: "नमक", order: "एक किलो नमक", colour: "#1b4fb8" },
		{ name: "नमक", order: "एक किलो नमक", colour: "#1b4fb8" },
	],
	[
		{ name: "Jeera", order: "jeera 100 gram", colour: "#7b2d8b" },
		{ name: "Jeera", order: "jeera 100 gram", colour: "#7b2d8b" },
		{ name: "Jeera", order: "jeera 100 gram", colour: "#7b2d8b" },
		{ name: "Jeera", order: "jeera 100 gram", colour: "#7b2d8b" },
		{ name: "Jeera", order: "jeera 100 gram", colour: "#7b2d8b" },
	],
	[
		{ name: "બિસ્કિટ", order: "2 પેકેટ બિસ્કિટ", colour: "#d81e5b" },
		{ name: "બિસ્કિટ", order: "2 પેકેટ બિસ્કિટ", colour: "#d81e5b" },
		{ name: "બિસ્કિટ", order: "2 પેકેટ બિસ્કિટ", colour: "#d81e5b" },
	],
	[
		{ name: "साबुन", order: "साबुन 2 पीस", colour: "#0f8fa9" },
		{ name: "साबुन", order: "साबुन 2 पीस", colour: "#0f8fa9" },
		{ name: "साबुन", order: "साबुन 2 पीस", colour: "#0f8fa9" },
		{ name: "साबुन", order: "साबुन 2 पीस", colour: "#0f8fa9" },
	],
];
const STIFF = 26;
const DAMP = 1.5;
const MOST_DEGREES = 13;
const PUSH = 0.55;
const LONGEST_FRAME = 0.04;
const REST = 0.02;

export function hangPackets(box: HTMLElement, onPick: (order: string) => void) {
	const isStill = matchMedia("(prefers-reduced-motion: reduce)").matches;
	const strips = STRIPS.map((packets, n) => {
		const strip = Object.assign(document.createElement("div"), { className: "strip" });
		let hook: HTMLElement = strip;
		// Each packet hangs from the one above it, so a small angle bends the whole strip.
		for (const [i, { name, order, colour }] of packets.entries()) {
			const link = Object.assign(document.createElement("div"), { className: "link" });
			const packet = Object.assign(document.createElement("button"), {
				type: "button",
				textContent: name,
			});
			packet.style.setProperty("--colour", colour);
			packet.setAttribute("aria-label", `Add “${order}” to the message`);
			if (i > 0) packet.tabIndex = -1; // one stop for each strip is enough for the keyboard
			packet.addEventListener("click", () => {
				state.speed += 60 * (n % 2 ? 1 : -1);
				wake();
				onPick(order);
			});
			link.append(packet);
			hook.append(link);
			hook = link;
		}
		box.append(strip);
		const state = { strip, angle: 0, speed: isStill ? 0 : 22 * (n % 2 ? 1 : -1) };
		return state;
	});

	let last = 0;
	let isAwake = false;
	const step = (now: number) => {
		const time = Math.min(LONGEST_FRAME, (now - last) / 1000);
		last = now;
		let isMoving = false;
		for (const one of strips) {
			one.speed += (-STIFF * one.angle - DAMP * one.speed) * time;
			one.angle = Math.max(-MOST_DEGREES, Math.min(MOST_DEGREES, one.angle + one.speed * time));
			one.strip.style.setProperty("--a", `${one.angle.toFixed(2)}deg`);
			isMoving ||= Math.abs(one.angle) > REST || Math.abs(one.speed) > REST;
		}
		if (isMoving) requestAnimationFrame(step);
		else isAwake = false;
	};
	function wake() {
		if (isAwake || isStill) return;
		isAwake = true;
		last = performance.now();
		requestAnimationFrame(step);
	}
	box.addEventListener("pointermove", (event) => {
		const strip = (event.target as HTMLElement).closest(".strip");
		const one = strips.find((state) => state.strip === strip);
		if (!one) return;
		one.speed -= event.movementX * PUSH;
		wake();
	});
	wake();
}
