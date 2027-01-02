<div align="center">

<a href="https://ordertuner.your-people.workers.dev"><img src="docs/demo.gif" width="800" alt="A message in three languages, with each part marked in the colour of the goods it became on a shop shelf"></a>

# OrderTuner

**A small AI model that turns shop orders in mixed Hindi, Gujarati and English into a clean list, inside your browser.**

<a href="https://ordertuner.your-people.workers.dev"><img alt="Open the live site" src="https://img.shields.io/badge/live_site-open-d98200?style=for-the-badge"></a>

<a href="https://github.com/patelhashilkumar/ordertuner/actions/workflows/ci-deploy.yml"><img alt="Tests" src="https://github.com/patelhashilkumar/ordertuner/actions/workflows/ci-deploy.yml/badge.svg"></a>
<img alt="model: Qwen3 0.6B + LoRA" src="https://img.shields.io/badge/model-Qwen3%200.6B%20%2B%20LoRA-d98200">
<img alt="runs in: the browser, WebGPU" src="https://img.shields.io/badge/runs%20in-the%20browser%2C%20WebGPU-d98200">
<img alt="tests: 24 + 13" src="https://img.shields.io/badge/tests-24%20%2B%2013-d98200">
<img alt="Licence: MIT" src="https://img.shields.io/badge/licence-MIT-555">

<a href="#can-a-tiny-model-match-a-large-one-on-a-narrow-job">Results</a> &nbsp;•&nbsp; <a href="#how-it-works">How it works</a> &nbsp;•&nbsp; <a href="#what-fails">What fails</a> &nbsp;•&nbsp; <a href="#run-it">Run it</a>

</div>

| **13% to 90%** | **357 MB** | **87%** |
| :---: | :---: | :---: |
| exact orders on 60 hand-written messages, after tuning | download for the browser version, which gets 87% | for plain rules with no AI, a serious rival |

```text
bhaiya 5 kilo atta, aadha kilo પનીર aur दूध 2 packet nahi 3 packet bhej do
  > atta 5 kg, paneer 0.5 kg, milk 3 packets
```

## Can a tiny model match a large one on a narrow job?

<!-- table -->
| | Exact orders, first 100 of the test | Exact orders, 60 hand-written | Item F1, hand-written | Size | Time for one message |
| --- | --- | --- | --- | --- | --- |
| Plain rules | 42% | 87% | 0.92 | 0 | under 0.01 s |
| Small model, not tuned (Qwen3 0.6B) | 6% | 13% | 0.15 | 1.5 GB | 0.7 s (laptop GPU) |
| Large model (gpt-oss-120b) | 51% | 73% | 0.81 |  | 0.3 s (Workers AI) |
| **Small model, tuned** | 50% | 90% | 0.94 | 1.5 GB | 0.1 s (laptop GPU) |
| Small model, tuned + GRPO | 50% | 88% | 0.93 | 1.5 GB | 0.1 s (laptop GPU) |
| **Tuned, 4-bit, in the browser** | 47% | 87% | 0.93 | 357 MB | 1.8 s (laptop's built-in graphics) |
| Real customers' messages | not collected yet | | | | |
<!-- /table -->

"Exact" means every product, amount and unit in the message is right. The large model and the browser version are slow or limited, so all are compared on the same first 100 test messages; the full scores are in [`results/`](results). Times are per message; the laptop GPU and the large model worked on several at once. **Every message here was made up** ([data/README.md](data/README.md)). No customer has tried it yet.

**On this job, yes, as far as made-up messages can show.** Tuning took the small model from 7% to 51% of the test (all 600 messages) and from 13% to 90% of the hand-written messages. It is level with a model about 200 times its size on the test, and ahead of it on the hand-written ones. Making it four times smaller for the browser cost about 3 points.

**But plain rules are a serious rival.** A word list and a few patterns got 87% of the hand-written messages in under a millisecond, the same as the browser version. The model wins where people use new wording and new products: rules got none of the messages with an unknown product, and the model got 45%. For a shop with a fixed list of goods, I would start with the rules.

## The first version learned my patterns, not the job

It scored 98% on validation messages and then 37% on the test ([`supervised-first-try.json`](results/supervised-first-try.json)). Both numbers were right. The validation messages came from the same sentence patterns as the training ones, and the test did not.

The errors showed what was missing: it had learned the 110 products as a closed list, so "soya chunks" became "sooji", and one new way of saying "not that, this" was enough to confuse it. So I changed the training data once:

- spelling noise, made by a program, in place of a fixed list of spellings
- about 170 other products whose names simply have to be copied
- many more ways to ask, correct and cancel
- a validation set with sentence patterns of its own, so that it can warn me next time

The test went from 37% to 51%, and messages with unknown products from 21% to 45%. The test messages stayed the same. I had seen some of their errors before the change, so the second score is a little too kind.

## How it works

<img src="docs/how.svg" alt="Made-up messages tune a small model, which is made smaller and split into files. The browser loads it and turns a message into a list.">

- The scorer was written before any training. 1 kg equals 1000 g, order does not matter, and broken JSON scores 0.
- **Reinforcement learning (GRPO) did not help, so it is not used.** After 60 steps, validation went from 76.5% to 75.5% ([`grpo-experiment.json`](results/grpo-experiment.json)). The reason is in the log: the tuned model already earned about 99% of the possible reward on training messages, so there was almost nothing to learn from. The reward was tested against cheating first (empty lists, repeats, guessing every amount).
- The page checks the shape of every answer. A wrong shape is never shown as a list.

## What fails

1. **Unknown products still turn into known ones.** "oats 1 packet" became 1 packet of atta, and "vinegar" became cucumber.
2. **It can invent an order.** Asked in Gujarati what time the shop closes, it answered "do not send onions".
3. **Units outside its list.** "Cold drink 2 litre wali 1 bottle" came back with the unit "bottle". The page refuses such an answer and says so.
4. **Half of the test is still wrong.** The test messages are harder than most real ones: up to six items, two scripts and a correction in one message. Whether real customers write more like the test or like the hand-written set is the open question.

## Run it

You need Node 24, and Chrome or Edge.

```bash
npm run setup                          # fetches the model once (357 MB) and starts the page
pip install -r requirements.txt        # for training
python -m data.make && python -m train.sft && python -m eval.local supervised
```

The tuned LoRA weights are in [`model/adapter`](model/adapter).

The other commands are in [AGENTS.md](AGENTS.md).

## Where things are

| Folder | What is in it |
| --- | --- |
| [`train/`](train) | Tuning, with LoRA and GRPO |
| [`data/`](data) | How the messages were made |
| [`eval/`](eval) | The scorer, written before any training |
| [`baselines/`](baselines) | Plain rules and the large model |
| [`web/`](web) | The page, and the model in the browser |
| [`results/`](results) | Every number in this file |

<details>
<summary><b>Changes from the plan</b></summary>

- Qwen3 0.6B in place of Qwen3.5 0.8B: it exports with standard tools. Smaller Gemma models need someone to accept their licence terms.
- LoRA with plain PyTorch and PEFT in place of Unsloth. TRL is used for GRPO.
- The model is served by Cloudflare with the page and not by Hugging Face, because that needs an account token.
- 300 messages from real people are still to be collected.

</details>

## Credits

Model: [Qwen3 0.6B](https://huggingface.co/Qwen/Qwen3-0.6B) by the Qwen team, Apache 2.0. The tuned weights are shared under the same licence. Browser engine: [Transformers.js](https://github.com/huggingface/transformers.js) and ONNX Runtime. Code and data: MIT. Fonts: Chubbo and Switzer by Indian Type Foundry, from [Fontshare](https://www.fontshare.com) (free, but not to be passed on, so `npm run fonts` fetches them), and Anek by Ek Type (OFL) for messages in three scripts. Movement: [Motion](https://motion.dev) and smooth scrolling by [Lenis](https://github.com/darkroomengineering/lenis) (both MIT).

---

**More projects:** [FundFacts](https://github.com/patelhashilkumar/fundfacts) · [ModelGate](https://github.com/patelhashilkumar/modelgate) · [BolSeva](https://github.com/patelhashilkumar/bolseva) · [DemandOps](https://github.com/patelhashilkumar/demandops) · [InjectLab](https://github.com/patelhashilkumar/injectlab) · [SignBridge](https://github.com/patelhashilkumar/signbridge)
