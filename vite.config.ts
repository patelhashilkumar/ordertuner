import { defineConfig } from "vite-plus";

export default defineConfig({
	appType: "mpa", // a missing file is an error, and never the home page
	build: { target: "es2023", chunkSizeWarningLimit: 1500, assetsInlineLimit: 0 },
	worker: { format: "es" },
	// The engine comes from jsDelivr: one of its files is over the free host's 25 MB limit.
	resolve: {
		conditions: ["onnxruntime-web-use-extern-wasm", "module", "browser", "import", "default"],
	},
	optimizeDeps: { exclude: ["@huggingface/transformers"] },
	fmt: {
		useTabs: true,
		ignorePatterns: [
			"**/*.md",
			"**/*.html",
			"**/*.json",
			"**/*.py",
			"public/**",
			"data/**",
			"results/**",
		],
	},
	lint: {
		ignorePatterns: ["public/**", "dist/**", "baselines/**", "scripts/**"],
		options: { typeAware: true, typeCheck: true },
	},
	test: { include: ["web/test/**/*.test.ts"] },
});
