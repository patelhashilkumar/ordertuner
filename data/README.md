# The data

**All of it is made up.** No real customer has written any of these messages.

| File | Messages | Made by |
| --- | --- | --- |
| `train.jsonl` | 16,000 | `make.py`, from `catalogue.txt`, `other_products.txt`, sentence patterns and made-up spelling mistakes |
| `validation.jsonl` | 400 | sentence patterns of its own |
| `test.jsonl` | 600 | other sentence patterns, other spellings, and 12 products that are never in training |
| `hard.jsonl` | 60 | written one by one by Claude, without patterns |

Half of the messages use English letters, a quarter Hindi and a quarter Gujarati. About one word group in eight is in another script. Around 1 message in 20 orders nothing.

The answer for each message is

```json
{"items": [{"name": "atta", "qty": 1.5, "unit": "kg", "action": "add"}], "unclear": ["2-3 kilo aloo"]}
```

- `name` is the shop's usual name, whatever the spelling or script.
- After a correction ("2 kilo nahi 3 kilo"), only the last amount counts.
- A range ("2-3 kilo") goes to `unclear`, because someone has to ask.
- The same product twice is two lines. The scorer adds them up.

## Still missing

- 300 messages from at least 10 real people, with their permission.
- A check of the Hindi and Gujarati spellings by a native speaker.

Licence of these files: MIT.
