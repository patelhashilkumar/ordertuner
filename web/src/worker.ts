/** Runs the model away from the page, so that typing stays smooth. */
import { AutoModelForCausalLM, AutoTokenizer, env, TextStreamer } from "@huggingface/transformers";
import type { PreTrainedModel, PreTrainedTokenizer } from "@huggingface/transformers";
import { getFacts, getWeights } from "./download.ts";
import { prompt } from "./prompt.ts";

export type Ask =
	| { type: "load" }
	| { type: "run"; id: number; text: string; raw?: boolean; longest?: number };
export type Tell =
	| { type: "progress"; loaded: number; total: number }
	| { type: "ready"; seconds: number }
	| { type: "text"; id: number; text: string }
	| { type: "done"; id: number; text: string; ms: number; tokens: number }
	| { type: "failed"; message: string };

const send = (message: Tell) => postMessage(message);
let model: PreTrainedModel | undefined;
let tokenizer: PreTrainedTokenizer | undefined;

async function load() {
	const started = performance.now();
	const facts = await getFacts();
	let weights: Uint8Array | null = await getWeights(facts, (loaded, total) =>
		send({ type: "progress", loaded, total }),
	);
	env.allowRemoteModels = false;
	env.allowLocalModels = true;
	env.localModelPath = "/";
	env.useBrowserCache = false;
	env.useCustomCache = true;
	env.customCache = {
		// eslint-disable-next-line @typescript-eslint/require-await
		match: async (request: string | Request) =>
			String(typeof request === "string" ? request : request.url).endsWith("model_q4.onnx_data") &&
			weights
				? new Response(weights as BodyInit, {
						headers: { "content-length": String(weights.byteLength) },
					})
				: undefined,
		put: async () => {},
	} as unknown as typeof env.customCache;
	tokenizer = await AutoTokenizer.from_pretrained("model");
	model = await AutoModelForCausalLM.from_pretrained("model", {
		device: "webgpu",
		dtype: "q4",
		use_external_data_format: true,
	});
	weights = null;
	send({ type: "ready", seconds: (performance.now() - started) / 1000 });
}

async function run({ id, text, raw, longest = 320 }: Extract<Ask, { type: "run" }>) {
	if (!model || !tokenizer) throw new Error("the model is not loaded");
	const started = performance.now();
	const inputs = tokenizer(raw ? text : prompt(text), { add_special_tokens: false });
	let tokens = 0;
	let said = "";
	const streamer = new TextStreamer(tokenizer, {
		skip_prompt: true,
		skip_special_tokens: true,
		callback_function: (piece: string) => {
			said += piece;
			send({ type: "text", id, text: said });
		},
		token_callback_function: () => {
			tokens += 1;
		},
	});
	await model.generate({
		...inputs,
		max_new_tokens: longest,
		do_sample: false,
		streamer,
		eos_token_id: 151_645,
	});
	send({ type: "done", id, text: said.trim(), ms: performance.now() - started, tokens });
}

let queue: Promise<void> = Promise.resolve();
addEventListener("message", ({ data }: MessageEvent<Ask>) => {
	queue = queue
		.then(() => (data.type === "load" ? load() : run(data)))
		.catch((error: unknown) =>
			send({ type: "failed", message: error instanceof Error ? error.message : "unknown" }),
		);
});
