/** The same text as `tuned` in train/prompt.py. */
export const prompt = (text: string) =>
	`<|im_start|>user\n${text.trim()}<|im_end|>\n<|im_start|>assistant\n`;
export const LONGEST_MESSAGE = 400;
