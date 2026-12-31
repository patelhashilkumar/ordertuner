/** Passes one chat to a large model on Workers AI. For baselines/large.py only. Fill in PATH_KEY with a random value for a run, then empty it again. */
const PATH_KEY: string = "";

export default {
	async fetch(
		request: Request,
		env: { AI: { run(model: string, input: object): Promise<unknown> } },
	) {
		if (!PATH_KEY || new URL(request.url).pathname !== `/${PATH_KEY}` || request.method !== "POST")
			return new Response("Not here", { status: 404 });
		const { model, ...input } = (await request.json()) as { model: string };
		return Response.json(await env.AI.run(model, input));
	},
};
