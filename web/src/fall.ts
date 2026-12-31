/** Groceries that hang in the air and fall into a crate as the page scrolls. The pictures are made with Blender. */
type Set = { name: string; frames: number; width: number; height: number };
const WIDE: Set = { name: "wide", frames: 38, width: 1600, height: 900 };
const TALL: Set = { name: "tall", frames: 28, width: 720, height: 1200 };
const LANES = 4;
const FOLLOW = 9;
const LONGEST_FRAME = 0.05;

async function picture(url: string): Promise<HTMLImageElement> {
	const image = new Image();
	image.src = url;
	await image.decode();
	return image;
}

/** The order to load in: every fourth picture first, so that the whole fall works early. */
export function loadOrder(count: number): number[] {
	return [0, 2, 1, 3].flatMap((from) =>
		Array.from({ length: Math.ceil((count - from) / LANES) }, (_, i) => from + i * LANES),
	);
}

/** The picture closest to the wanted one among those that have arrived. */
export function nearest<T>(list: Array<T | undefined>, wanted: number): T | undefined {
	for (let away = 0; away < list.length; away += 1) {
		const found = list[wanted - away] ?? list[wanted + away];
		if (found) return found;
	}
	return undefined;
}

export async function openFall(section: HTMLElement, canvas: HTMLCanvasElement) {
	const pen = canvas.getContext("2d");
	if (!pen) return;
	const isStill = matchMedia("(prefers-reduced-motion: reduce)").matches;
	const shape = matchMedia("(max-aspect-ratio: 4/5)");
	let set = shape.matches ? TALL : WIDE;
	let frames: Array<HTMLImageElement | undefined> = [];
	const file = (i: number) => `/scene/${set.name}-${String(i).padStart(2, "0")}.webp`;
	let [at, last, drawn] = [0, 0, -1];

	const paint = () => {
		const index = Math.round(at);
		const image = nearest(frames, index);
		if (!image) return;
		const { width, height } = canvas;
		// Fill the width or the height, and keep the crate at the bottom.
		const scale = Math.max(width / set.width, height / set.height);
		pen.clearRect(0, 0, width, height);
		pen.drawImage(
			image,
			(width - set.width * scale) / 2,
			height - set.height * scale,
			set.width * scale,
			set.height * scale,
		);
		drawn = index;
	};
	new ResizeObserver(() => {
		const dots = Math.min(2, devicePixelRatio);
		canvas.width = canvas.clientWidth * dots;
		canvas.height = canvas.clientHeight * dots;
		paint();
	}).observe(canvas);

	/** The first picture is shown before the rest arrive. */
	const load = async () => {
		const mine = set;
		const list = Array.from<HTMLImageElement | undefined>({ length: mine.frames });
		list[0] = await picture(file(0));
		if (mine !== set) return;
		frames = list;
		paint();
		if (isStill) return;
		const queue = loadOrder(mine.frames).filter((i) => i > 0);
		const lane = async () => {
			for (let i = queue.shift(); i !== undefined && mine === set; i = queue.shift()) {
				list[i] = await picture(file(i)).catch(() => undefined);
				drawn = -1;
			}
		};
		for (let n = 0; n < LANES; n += 1) void lane();
	};
	// A turned phone gets the pictures of the other shape.
	shape.addEventListener("change", () => {
		set = shape.matches ? TALL : WIDE;
		void load().catch((error: unknown) => console.warn("No pictures for this shape", error));
	});
	await load();
	section.classList.add("ready");
	if (isStill) return;

	const frame = (now: number) => {
		requestAnimationFrame(frame);
		const time = Math.min(LONGEST_FRAME, (now - last) / 1000);
		last = now;
		const part = Math.min(
			1,
			Math.max(0, scrollY / Math.max(1, section.offsetHeight - innerHeight)),
		);
		at += (part * (set.frames - 1) - at) * (1 - Math.exp(-time * FOLLOW));
		section.style.setProperty("--part", part.toFixed(3));
		if (Math.round(at) !== drawn) paint();
	};
	requestAnimationFrame(frame);
}
