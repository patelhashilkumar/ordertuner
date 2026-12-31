import { createHash } from "node:crypto";
import { beforeEach, expect, it, vi } from "vite-plus/test";
import { getWeights, isSaved } from "../src/download.ts";

const PART = 24 * 1024 * 1024;
const model = new Uint8Array(PART + 1000).map((_, i) => i % 251);
const facts = {
	parts: 2,
	bytes: model.byteLength,
	sha256: createHash("sha256").update(model).digest("hex"),
};
const partOf = (url: string) =>
	url.includes("weights-00") ? model.subarray(0, PART) : model.subarray(PART);

function fakeCaches() {
	const stores = new Map<string, Map<string, Response>>();
	return {
		stores,
		has: async (name: string) => stores.has(name),
		keys: async () => [...stores.keys()],
		delete: async (name: string) => stores.delete(name),
		open: async (name: string) => {
			const store = stores.get(name) ?? new Map<string, Response>();
			stores.set(name, store);
			return {
				match: async (url: string) => store.get(url)?.clone(),
				put: async (url: string, response: Response) => void store.set(url, response),
				keys: async () => [...store.keys()],
			};
		},
	};
}

let saved: ReturnType<typeof fakeCaches>;
beforeEach(() => {
	saved = fakeCaches();
	vi.stubGlobal("caches", saved);
});

it("joins the parts, saves them, and downloads nothing the second time", async () => {
	const get = vi.fn(async (url: string) => new Response(partOf(url)));
	vi.stubGlobal("fetch", get);
	await saved.open("ordertuner-model-oldversion");
	expect(await isSaved(facts)).toBe(false);
	expect(Buffer.compare(await getWeights(facts, () => {}), model)).toBe(0);
	expect(await isSaved(facts)).toBe(true);
	await getWeights(facts, () => {});
	expect(get).toHaveBeenCalledTimes(2);
	expect([...saved.stores.keys()]).toHaveLength(1); // the old version is gone
});

it("does not call half a download saved", async () => {
	vi.stubGlobal("fetch", async (url: string) =>
		url.includes("weights-01") ? new Response(null, { status: 503 }) : new Response(partOf(url)),
	);
	await expect(getWeights(facts, () => {})).rejects.toThrow("503");
	expect(await isSaved(facts)).toBe(false);
});

it("refuses and forgets a damaged download", async () => {
	vi.stubGlobal(
		"fetch",
		async (url: string) => new Response(partOf(url).map((byte, i) => (i === 5 ? byte + 1 : byte))),
	);
	await expect(getWeights(facts, () => {})).rejects.toThrow("damaged");
	expect(await isSaved(facts)).toBe(false);
});
