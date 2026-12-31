# OrderTuner

Spec: `PLAN.md`. Data: `data/README.md`.

| Task | Command |
| --- | --- |
| Install and run the page | `npm run setup` (fetches the 357 MB model from the live site once) |
| Test | `python -m pytest -q` and `npm test` |
| Lint and types | `npm run check` and `uvx ruff check train export eval data baselines tests` |
| Install the training tools | `pip install -r requirements.txt` (an NVIDIA card with 6 GB is enough) |
| Make the data again | `python -m data.make` and `python -m data.hard` |
| Tune, then score | `python -m train.sft`, `python -m eval.local supervised`, `python -m eval.local untrained`, `python -m eval.run rules` |
| The reinforcement-learning experiment | `python -m train.grpo`, then `python -m eval.local grpo` |
| Export for the browser | `python -m export.merge train/runs/sft export/out/merged`, then `bash export/build.sh` |
| Score the browser version | `npm run dev`, then `node eval/browser.mjs` |
| Deploy | `npm run deploy`, or push to `main` once the GitHub secrets are set |

## Rules

- The scorer comes first. Do not change `eval/score.py` to make a model look better.
- No test message, or near copy of one, may be in training. `tests/test_data.py` checks it.
- Use the test and hard sets once, after all choices are made on validation.
- `train/prompt.py` and `web/src/prompt.ts` must build the same text.
- Files for the page stay under 25 MB each, the free host's limit.
- Never call made-up messages real. The row for real customers stays empty until there are some.
- Spend nothing: no card, trial or paid plan. Touch only the Worker named `ordertuner`.
- Test first. Small commits. No keys in code, logs or git.
- Every number in the README comes from `results/`.
