import "@fontsource-variable/anek-latin/wdth.css";
import "@fontsource-variable/anek-gujarati/wdth.css";
import "@fontsource-variable/anek-devanagari/wdth.css";
import "./style.css";
import { getFacts, isSaved } from "./download.ts";
import { dropIn, readOut, startMotion } from "./motion.ts";
import { startNav } from "./nav.ts";
import type { Item, Order } from "./order.ts";
import { parseOrder, UNITS } from "./order.ts";
import { drawName, drawPack, drawShelf } from "./packs.ts";
import { openReading } from "./reading.ts";
import type { Ask, Tell } from "./worker.ts";

type Example = { text: string; answer: string };

/** Things to add to the message with one tap, each in the way a customer might write it. */
const ADD = ["haldi 1 packet", "250 ગ્રામ ચા", "एक किलो नमक", "2 પેકેટ બિસ્કિટ", "jeera 100 gram"];

const $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;
const text = $<HTMLTextAreaElement>("text");
const go = $<HTMLButtonElement>("go");
const load = $<HTMLButtonElement>("load");
const note = $("note");
const megabytes = (bytes: number) => Math.round(bytes / 1e6);

let worker: Worker | undefined;
let isReady = false;
let turn = 0;
const examples = fetch("/examples.json").then((answer) => answer.json() as Promise<Example[]>);

/** What the list says now, with the changes that were typed into it. */
function listed(): Item[] {
	return [...document.querySelectorAll<HTMLElement>("#list .row")].map((row) => {
		const value = (name: string) =>
			row.querySelector<HTMLInputElement | HTMLSelectElement>(`[data-field=${name}]`)?.value ?? "";
		const qty = Number.parseFloat(value("qty"));
		return {
			name: value("name"),
			qty: qty > 0 ? qty : null,
			unit: UNITS.find((unit) => unit === value("unit")) ?? null,
			action: row.classList.contains("remove") ? "remove" : "add",
		};
	});
}
const restock = () => drawShelf($("packed"), listed());

function field(item: Item, name: "name" | "qty"): HTMLInputElement {
	const input = document.createElement("input");
	input.dataset.field = name;
	input.setAttribute("aria-label", name === "name" ? "Product" : "Amount");
	input.value = String(item[name] ?? "");
	if (name === "qty") input.inputMode = "decimal";
	return input;
}

function line(item: Item): HTMLElement {
	const row = document.createElement("div");
	row.className = `row ${item.action}`;
	const unit = document.createElement("select");
	unit.dataset.field = "unit";
	unit.setAttribute("aria-label", "Unit");
	unit.append(new Option("", ""), ...UNITS.map((one) => new Option(one, one)));
	unit.value = item.unit ?? "";
	const cross = Object.assign(document.createElement("button"), {
		type: "button",
		textContent: "×",
	});
	cross.setAttribute("aria-label", `Take ${item.name} off the list`);
	cross.addEventListener("click", () => {
		const next = row.nextElementSibling ?? row.previousElementSibling;
		row.remove();
		if (!next) $("list").textContent = "The list is empty.";
		restock();
		(next?.querySelector("button") ?? text).focus({ preventScroll: true });
	});
	row.append(field(item, "name"), field(item, "qty"), unit, cross);
	if (item.action === "remove")
		row.append(Object.assign(document.createElement("small"), { textContent: "Do not send this" }));
	return row;
}

function showOrder(order: Order) {
	const empty = Object.assign(document.createElement("p"), {
		className: "empty",
		textContent: "Nothing was ordered in this message.",
	});
	const rows = order.items.map(line);
	for (const [i, row] of rows.entries()) row.style.setProperty("--i", String(i));
	$("list").replaceChildren(...(rows.length ? rows : [empty]));
	restock();
	dropIn($("packed"));
	$("unclear").hidden = order.unclear.length === 0;
	$("unclear")
		.querySelector("ul")
		?.replaceChildren(
			...order.unclear.map((part) =>
				Object.assign(document.createElement("li"), { textContent: part }),
			),
		);
}

function showAnswer(answer: string) {
	$("json").textContent = answer;
	const order = parseOrder(answer);
	if (order) showOrder(order);
	else {
		$("packed").replaceChildren();
		$("unclear").hidden = true;
		$("list").replaceChildren(
			Object.assign(document.createElement("p"), {
				className: "empty",
				textContent:
					"The model's answer was not a proper list. Please write the order another way.",
			}),
		);
	}
}

function run() {
	const message = text.value.trim();
	if (!message || !worker) return;
	turn += 1;
	go.disabled = true;
	note.textContent = "Reading the message…";
	worker.postMessage({ type: "run", id: turn, text: message } satisfies Ask);
}

function failed(message: string) {
	console.error(message);
	worker?.terminate();
	worker = undefined;
	isReady = false;
	go.hidden = true;
	go.disabled = false;
	$("loading").hidden = true;
	$("get").hidden = false;
	note.textContent =
		"The model could not start here. You can still open the recorded examples below.";
}

function listen({ data }: MessageEvent<Tell>) {
	if (data.type === "progress") {
		$<HTMLProgressElement>("bar").value = data.loaded / data.total;
		$("loaded").textContent =
			data.loaded < data.total
				? `${megabytes(data.loaded)} of ${megabytes(data.total)} MB`
				: "Starting the model…";
	} else if (data.type === "ready") {
		isReady = true;
		$("loading").hidden = true;
		go.hidden = false;
		run();
	} else if (data.type === "failed") {
		failed(data.message);
	} else if (data.id === turn) {
		$("json").textContent = data.text;
		if (data.type === "done") {
			showAnswer(data.text);
			go.disabled = false;
			note.textContent = "";
			$("speed").textContent = `${(data.ms / 1000).toFixed(1)} seconds on this device`;
		}
	}
}

async function start() {
	$("get").hidden = true;
	$("loading").hidden = false;
	$("loaded").textContent = "Starting the download…";
	note.textContent = "";
	worker = new Worker(new URL("./worker.ts", import.meta.url), { type: "module" });
	worker.addEventListener("message", listen);
	worker.addEventListener("error", (event) => failed(event.message));
	worker.postMessage({ type: "load" } satisfies Ask);
}

async function hasGraphics(): Promise<boolean> {
	const gpu = (
		navigator as { gpu?: { requestAdapter(): Promise<{ features: Set<string> } | null> } }
	).gpu;
	return Boolean((await gpu?.requestAdapter().catch(() => null))?.features.has("shader-f16"));
}

function add(order: string) {
	const message = `${text.value.trim()}, ${order}`.replace(/^, /, "");
	if (message.length > text.maxLength) {
		note.textContent = `There is no room for “${order}”. A message can have ${text.maxLength} letters.`;
		return;
	}
	text.value = message;
	note.textContent = isReady
		? `Added “${order}”. Press “Make the list”.`
		: `Added “${order}” to the message. Download the model to read it.`;
}
$("add").replaceChildren(
	...ADD.map((order) => {
		const button = Object.assign(document.createElement("button"), {
			type: "button",
			textContent: order,
		});
		button.setAttribute("aria-label", `Add “${order}” to the message`);
		button.addEventListener("click", () => add(order));
		return button;
	}),
);
$("list").addEventListener("input", restock);
drawName($("name"), "OrderTuner");
for (const box of document.querySelectorAll<HTMLElement>("[data-pack]"))
	box.append(
		drawPack(
			{
				name: box.dataset.pack ?? "",
				qty: Number(box.dataset.qty ?? 1),
				unit: UNITS.find((unit) => unit === box.dataset.unit) ?? null,
				action: box.dataset.unit === "no" ? "remove" : "add",
			},
			Number(box.dataset.tone),
		),
	);
startNav();
openReading($("said"), $("meant"), $("which"), readOut);
startMotion();
load.addEventListener("click", () => void start());
go.addEventListener("click", run);
text.addEventListener("keydown", (event) => {
	if (event.key === "Enter" && !event.shiftKey && isReady && !go.disabled) {
		event.preventDefault();
		run();
	}
});

void examples.then(showExamples, () => {
	$("tries").textContent = "The recorded examples could not be loaded. Please reload the page.";
});
function showExamples(list: Example[]) {
	$("tries").replaceChildren(
		...list.map((example) => {
			const button = Object.assign(document.createElement("button"), {
				type: "button",
				textContent: example.text.replaceAll("\n", " "),
			});
			button.addEventListener("click", () => {
				text.value = example.text;
				if (isReady) run();
				else {
					showAnswer(example.answer);
					$("speed").textContent = "A recorded answer from the same model.";
				}
			});
			return button;
		}),
	);
	const [first] = list;
	if (first && !isReady) {
		text.value = first.text;
		showAnswer(first.answer);
		$("speed").textContent = "A recorded answer from the same model.";
	}
}
void hasGraphics().then(async (can) => {
	if (!can) {
		load.disabled = true;
		$("warning").textContent =
			"This browser cannot run the model, because it needs WebGPU with 16-bit numbers. Try Chrome or Edge on a computer. The recorded examples below work everywhere.";
	} else if (await isSaved(await getFacts())) {
		load.textContent = "Start the model";
		$("warning").textContent = "It is already saved in this browser.";
	}
});
