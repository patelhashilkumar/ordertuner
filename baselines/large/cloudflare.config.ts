import { bindings, defineConfig } from "cf/config";
import * as entrypoint from "./src/index.ts" with { type: "cf-worker" };

// Put online for a few minutes under a random path to measure the large model, then replaced by the page.
export default defineConfig({
	worker: {
		name: "ordertuner",
		compatibilityDate: "2026-12-17",
		entrypoint,
		env: { AI: bindings.ai() },
	},
});
