/**
 * The weights are kept in parts under 25 MB, the limit for one file on the free host. This gives them to
 * Transformers.js as one file, and saves the parts in the browser so that the next visit downloads nothing.
 */
const STORE = "ordertuner-model-";
const PART = 24 * 1024 * 1024;
export const MODEL_PATH = "/model/";

export type Parts = { parts: number; bytes: number; sha256: string };
type Progress = (loaded: number, total: number) => void;

const storeName = ({ sha256 }: Parts) => STORE + sha256.slice(0, 12);
const partNames = ({ parts, sha256 }: Parts) =>
	Array.from(
		{ length: parts },
		(_, i) =>
			`${MODEL_PATH}onnx/weights-${String(i).padStart(2, "0")}.bin?v=${sha256.slice(0, 12)}`,
	);

export const getFacts = async (): Promise<Parts> =>
	(await (await fetch(`${MODEL_PATH}parts.json`)).json()) as Parts;

/** True only when every part of this version is saved, so an interrupted download does not count. */
export async function isSaved(facts: Parts): Promise<boolean> {
	if (!("caches" in globalThis) || !(await caches.has(storeName(facts)))) return false;
	const store = await caches.open(storeName(facts));
	return (await store.keys()).length === facts.parts;
}

/** One part, from this browser's store or from the site. */
async function getPart(url: string, store: Cache | null): Promise<Uint8Array> {
	const saved = await store?.match(url);
	if (saved) return new Uint8Array(await saved.arrayBuffer());
	const answer = await fetch(url);
	if (!answer.ok) throw new Error(`download failed: ${answer.status}`);
	const bytes = new Uint8Array(await answer.arrayBuffer());
	try {
		await store?.put(url, new Response(bytes));
	} catch {
		// No room to save it. The model still works for this visit.
	}
	return bytes;
}

async function dropOldVersions(current: string): Promise<void> {
	for (const name of await caches.keys())
		if (name.startsWith(STORE) && name !== current) await caches.delete(name);
}

export async function getWeights(facts: Parts, onProgress: Progress): Promise<Uint8Array> {
	const name = storeName(facts);
	const store = "caches" in globalThis ? await caches.open(name).catch(() => null) : null;
	if (store) await dropOldVersions(name).catch(() => null);
	const whole = new Uint8Array(facts.bytes);
	const names = partNames(facts);
	let loaded = 0;
	let next = 0;
	const work = async () => {
		while (next < names.length) {
			const i = next;
			next += 1;
			const part = await getPart(names[i] ?? "", store);
			if (i * PART + part.byteLength > facts.bytes) throw new Error("a part is too long");
			whole.set(part, i * PART);
			loaded += part.byteLength;
			onProgress(loaded, facts.bytes);
		}
	};
	await Promise.all([work(), work(), work()]);
	const hash = Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256", whole)), (byte) =>
		byte.toString(16).padStart(2, "0"),
	).join("");
	if (loaded !== facts.bytes || hash !== facts.sha256) {
		await caches.delete(name).catch(() => null);
		throw new Error("the download is damaged");
	}
	return whole;
}
