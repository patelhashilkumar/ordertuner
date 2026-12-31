"""Makes training, validation and test messages. python -m data.make

Everything here is made up by a program, from data/catalogue.txt and sentence patterns written by Claude. The
validation and test messages use other sentence patterns. The test also has other spellings, and twelve products that
never appear in training.

This is the second version. After the first one the model had learned the patterns and not the task: 98% right on
validation messages from the same patterns, and 37% on the test. See README.md.
"""

import json
import random
import re
from pathlib import Path

HERE = Path("data")
SIZES = {"train": 16000, "validation": 400, "test": 600}
SCRIPTS = ("latin", "hindi", "gujarati")

NUMBERS = {
    "latin": {0.5: ["aadha", "adha", "adho", "half", "1/2", "0.5"], 1.5: ["dedh", "dodh", "1.5"], 2.5: ["dhai", "adhi", "2.5"], 0.25: ["pav", "paav", "1/4"],
              1: ["1", "ek", "one"], 2: ["2", "do", "be", "two"], 3: ["3", "teen", "tran", "three"], 4: ["4", "char", "chaar"], 5: ["5", "paanch", "panch", "five"],
              6: ["6", "chhe", "six"], 7: ["7", "saat"], 8: ["8", "aath"], 10: ["10", "das"], 12: ["12", "barah"], 1.25: ["sava"], 3.5: ["sadhe teen", "sada tran", "3.5"]},
    "hindi": {0.5: ["आधा", "½"], 1.5: ["डेढ़"], 2.5: ["ढाई"], 0.25: ["पाव"], 1: ["1", "एक", "१"], 2: ["2", "दो", "२"], 3: ["3", "तीन", "३"], 4: ["4", "चार"],
              5: ["5", "पाँच", "पांच", "५"], 6: ["6", "छह"], 7: ["7", "सात"], 8: ["8", "आठ"], 10: ["10", "दस"], 12: ["12", "बारह"], 1.25: ["सवा"], 3.5: ["साढ़े तीन"]},
    "gujarati": {0.5: ["અડધો", "અડધું", "½"], 1.5: ["દોઢ"], 2.5: ["અઢી"], 0.25: ["પા"], 1: ["1", "એક", "૧"], 2: ["2", "બે", "૨"], 3: ["3", "ત્રણ", "૩"], 4: ["4", "ચાર"],
                 5: ["5", "પાંચ", "૫"], 6: ["6", "છ"], 7: ["7", "સાત"], 8: ["8", "આઠ"], 10: ["10", "દસ"], 12: ["12", "બાર"], 1.25: ["સવા"], 3.5: ["સાડા ત્રણ"]},
}
UNITS = {
    "latin": {"kg": ["kg", "kilo", "kilo", "kgs", "k.g."], "g": ["g", "gram", "gm", "grams"], "l": ["l", "litre", "liter", "ltr"], "ml": ["ml"],
              "packet": ["packet", "pkt", "pack", "paket"], "piece": ["piece", "pcs", "pc", "nang"], "dozen": ["dozen", "darjan", "dozan"]},
    "hindi": {"kg": ["किलो", "किलो", "किग्रा"], "g": ["ग्राम"], "l": ["लीटर"], "ml": ["मिली", "एमएल"], "packet": ["पैकेट"], "piece": ["पीस", "नग"], "dozen": ["दर्जन"]},
    "gujarati": {"kg": ["કિલો", "કિલો"], "g": ["ગ્રામ"], "l": ["લિટર", "લીટર"], "ml": ["મિલી"], "packet": ["પેકેટ"], "piece": ["નંગ", "પીસ"], "dozen": ["ડઝન"]},
}
SOLD = {"k": [("kg", (0.25, 0.5, 1, 1, 1.5, 2, 2, 2.5, 3, 5, 10, 1.25, 3.5)), ("g", (100, 200, 250, 500, 750, 50))],
        "l": [("l", (0.5, 1, 1, 1.5, 2, 2.5, 3, 5)), ("ml", (200, 250, 500, 750))], "p": [("packet", (1, 1, 2, 3, 4, 5, 6, 10, 12))],
        "c": [("piece", (1, 2, 3, 4, 5, 6, 10, 12))], "d": [("dozen", (0.5, 1, 1, 2, 3, 1.5))]}

# Sentence pieces. {o} is the list of things ordered. The test set has its own.
FRAMES = {
    "validation": {
        "latin": ["{o} ready rakho", "bhai {o} parcel kar do", "{o} joiye chhe jaldi", "today i want {o}", "{o} add karo", "madam ne bola {o}", "{o} le aana"],
        "hindi": ["{o} तैयार रखो", "भाई {o} पार्सल कर दो", "{o} ले आना", "मम्मी ने कहा {o}"],
        "gujarati": ["{o} તૈયાર રાખો", "ભાઈ {o} પાર્સલ કરો", "{o} લેતા આવજો", "મમ્મીએ કહ્યું {o}"],
    },
    "train": {
        "latin": ["sir {o} dedo", "didi {o} pohcha do", "{o} fatafat", "{o} thank you", "good morning {o} bhejo", "mummy ko {o} chahiye tha", "{o} please bhai",
                  "ek order hai: {o}", "aur haan {o}", "{o} bas itna hi", "{o} ok?", "{o} kitna hua", "we want {o} today", "add {o} to my order", "{o} for tomorrow", "send {o} asap",
                  "{o} nu parcel karjo", "mane {o} aapo", "{o} ghare mokli aapo", "amare {o} joiye", "{o} lai aavjo", "hi {o}", "hello bhai {o}", "party hai to {o}",
                  "{o} jaldi se bhejna bhaiya", "{o} dena zara", "{o} mil sakta hai?", "ek kaam karo {o} bhej do", "{o} flat 402", "{o} cash dunga", "{o}", "{o}", "{o} bhejna", "{o} bhej do", "bhaiya {o} dena", "{o} chahiye", "{o} joie che", "{o} mokli do", "please send {o}", "{o} moklavjo", "i need {o}",
                  "namaste, {o} bhej dijiye", "kal tak {o} pahucha dena", "{o} aapjo", "order: {o}", "hello, {o} send karo", "{o} jaldi", "ghar pe {o} bhijwa do"],
        "hindi": ["सर {o} दे दो", "दीदी {o} पहुँचा दो", "{o} जल्दी भेजना", "{o} धन्यवाद", "और हाँ {o}", "{o} बस इतना ही", "ऑर्डर: {o}", "{o} कल सुबह", "मेहमान आए हैं {o}",
                  "{o} मिल सकता है?", "{o} कितना हुआ", "घर पर {o} भिजवा दो", "{o}", "{o} भेज दो", "भैया {o} देना", "{o} चाहिए", "नमस्ते, {o} भेज दीजिए", "मुझे {o} चाहिए", "कल तक {o} पहुँचा देना", "{o} लिख लो", "{o} घर भेजना"],
        "gujarati": ["સાહેબ {o} આપો", "બેન {o} પહોંચાડી દો", "{o} જલ્દી મોકલજો", "{o} આભાર", "અને હા {o}", "{o} બસ આટલું જ", "ઓર્ડર: {o}", "{o} કાલે સવારે", "મહેમાન આવ્યા છે {o}",
                     "{o} મળશે?", "{o} કેટલા થયા", "ઘરે {o} મોકલાવી દો", "{o}", "{o} મોકલી દો", "ભાઈ {o} આપજો", "{o} જોઈએ છે", "નમસ્તે, {o} મોકલજો", "મારે {o} જોઈએ", "કાલ સુધીમાં {o} પહોંચાડજો", "{o} લખી લો", "{o} ઘરે મોકલો"],
    },
    "test": {
        "latin": ["{o} pack karke rakhna", "suno, {o} lagega", "aaj {o} mil jayega kya", "{o} home delivery", "can you get me {o}", "{o} kadhi rakhjo", "list likho {o}",
                  "{o} plz", "uncle {o} de dena shaam ko", "ben ne kidhu {o} levana chhe"],
        "hindi": ["{o} पैक कर दीजिए", "सुनो, {o} लगेगा", "आज {o} मिल जाएगा क्या", "अंकल {o} दे देना शाम को", "{o} निकाल कर रखना"],
        "gujarati": ["{o} પેક કરી રાખજો", "સાંભળો, {o} લાગશે", "આજે {o} મળી જશે", "કાકા {o} આપી દેજો સાંજે", "{o} કાઢી રાખજો"],
    },
}
JOIN = {"latin": [", ", " aur ", " and ", " ane ", " ", "\n", " + "], "hindi": [", ", " और ", " ", "\n"], "gujarati": [", ", " અને ", " ", "\n"]}
FIX = {  # the last amount counts
    "validation": {"latin": ["{a} hatao {b} likho", "{a} wrong, {b}"], "hindi": ["{a} हटाओ {b} लिखो"], "gujarati": ["{a} નહીં પણ {b}"]},
    "train": {"latin": ["{a} change to {b}", "{a} make it {b}", "{a} instead {b}", "{a} actually {b}", "{a} arey nahi {b}", "{a} galti se, {b} kar dena", "{a} chhodo {b}", "{a} mat karo {b} karo",
                        "{a} no {b}", "{a} oops {b}", "{a} cancel {b} chahiye", "{a} na badha {b}", "{a} nai {b} kari do", "{a} nahi {b}", "{a}, nahi nahi {b}", "{a} sorry {b}", "{a} ki jagah {b}", "{a} na {b}"], "hindi": ["{a} नहीं {b}", "{a} की जगह {b}", "{a} अरे नहीं {b}", "{a} मत करो {b} करो", "{a} बदल कर {b}", "{a} छोड़ो {b}", "{a} गलती से, {b} चाहिए"],
              "gujarati": ["{a} ના {b}", "{a} ની જગ્યાએ {b}", "{a} અરે ના {b}", "{a} નહીં {b} કરો", "{a} બદલીને {b}", "{a} છોડો {b}", "{a} ભૂલથી, {b} જોઈએ"]},
    "test": {"latin": ["{a} rehne do {b} kar do", "{a} no wait {b}", "{a} badle {b}"], "hindi": ["{a} रहने दो {b} कर दो"], "gujarati": ["{a} રહેવા દો {b} કરો"]},
}
STOP = {
    "validation": {"latin": ["{n} skip", "{n} ni jarur nathi"], "hindi": ["{n} रहने देना"], "gujarati": ["{n} ની જરૂર નથી"]},
    "train": {"latin": ["{n} mat dena", "{n} mat lana", "{n} hatao", "{n} nikal do", "{n} rakhna mat", "{n} ki zarurat nahi", "dont send {n}", "{n} not needed", "without {n}", "take out {n}",
                        "{n} delete karo", "{n} nathi joitu", "{n} rehva dejo", "{n} band karo", "{n} mat bhejna", "{n} cancel", "{n} nahi chahiye", "{n} na moklo", "no {n}", "{n} cancel kar do"], "hindi": ["{n} मत भेजना", "{n} नहीं चाहिए", "{n} कैंसल", "{n} मत देना", "{n} निकाल दो", "{n} की ज़रूरत नहीं", "{n} मत लाना"],
              "gujarati": ["{n} ના મોકલતા", "{n} નથી જોઈતું", "{n} કેન્સલ", "{n} ના આપતા", "{n} કાઢી દો", "{n} ના લાવતા", "{n} બંધ કરો"]},
    "test": {"latin": ["{n} hata do", "{n} remove please", "{n} kadhi nakho"], "hindi": ["{n} हटा दो"], "gujarati": ["{n} કાઢી નાખો"]},
}
NOTHING = {
    "validation": {"latin": ["kal milte hai", "phone charge kar raha hu", "bhai kaha ho", "rasta batao"], "hindi": ["कल मिलते हैं", "रास्ता बताओ"], "gujarati": ["કાલે મળીએ", "રસ્તો બતાવો"]},
    "train": {"latin": ["hello", "dukan khuli hai?", "kitne baje band hoga", "thank you bhaiya", "paise kal dunga", "good morning", "delivery kab aayegi", "ok", "bill bhej do", "kem cho",
                        "aaj dukan band che?", "address badal gaya hai", "call karna", "ha barabar", "upi number bhejo", "aaj mausam accha hai", "photo bhejo", "kaun bol raha hai", "wrong number", "delivery boy kaha hai", "offer hai kya?",
                        "paisa bhej diya", "parking kaha hai", "bye", "haan theek hai", "discount milega?", "ghar pe koi nahi hai", "2 baje aana", "5 minute me aata hu"],
              "hindi": ["नमस्ते", "दुकान खुली है?", "धन्यवाद", "बिल भेज दो", "कल पैसे दूँगा", "डिलीवरी कब आएगी"], "gujarati": ["નમસ્તે", "દુકાન ખુલ્લી છે?", "આભાર", "બિલ મોકલો", "કાલે પૈસા આપીશ", "કેમ છો"]},
    "test": {"latin": ["kitna hua total", "aap kaha ho", "sunday ko khula rahega?", "parcel mil gaya", "happy diwali"], "hindi": ["कितना हुआ", "रविवार को खुला है?"], "gujarati": ["કેટલા થયા", "રવિવારે ખુલ્લું છે?"]},
}
RANGE = {"latin": ["{a}-{b}", "{a} ya {b}", "{a} to {b}", "{a} ke {b}"], "hindi": ["{a}-{b}", "{a} या {b}"], "gujarati": ["{a}-{b}", "{a} કે {b}"]}


def catalogue() -> list[dict]:
    rows = []
    for line in (HERE / "catalogue.txt").read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#"):
            name, latin, hindi, gujarati, sold = line.split("|")
            words = latin.split(",")
            rows.append({"name": name.lstrip("!"), "new": name.startswith("!"), "sold": sold,
                         "train": {"latin": [w for w in words if w[0] != "*"], "hindi": [w for w in hindi.split(",") if w], "gujarati": [w for w in gujarati.split(",") if w]},
                         "test": {"latin": [w.lstrip("*") for w in words if w[0] == "*"] or words}})
    return rows


SWAPS = [("aa", "a"), ("a", "aa"), ("ee", "i"), ("i", "ee"), ("oo", "u"), ("u", "oo"), ("v", "w"), ("w", "v"), ("ph", "f"), ("f", "ph"), ("kh", "k"), ("th", "t"),
         ("dh", "d"), ("ch", "chh"), ("j", "z"), ("z", "j"), ("y", "i"), ("e", "a"), ("o", "u"), ("s", "sh"), ("sh", "s"), ("k", "c"), ("c", "k"), ("l", "ll"), ("t", "tt")]


def misspell(word: str, rng: random.Random, kept_out: set[str]) -> str:
    """People spell by ear. Changes one or two sounds, but never makes a spelling that is kept for the test."""
    out = word
    for _ in range(rng.choice([1, 1, 2])):
        old, new = rng.choice([s for s in SWAPS if s[0] in out] or [("", "")])
        places = [m.start() for m in re.finditer(re.escape(old), out)] if old else []
        if places:
            at = rng.choice(places)
            out = out[:at] + new + out[at + len(old) :]
    return word if out in kept_out or len(out) < 3 else out


def others() -> list[str]:
    text = "".join(x for x in (HERE / "other_products.txt").read_text(encoding="utf-8").splitlines() if not x.startswith("#"))
    return [x.strip() for x in text.split(",") if x.strip()]


class Maker:
    def __init__(self, part: str, seed: int):
        self.random, self.part = random.Random(seed), part
        everything = catalogue()
        self.stock = [p for p in everything if part == "test" or not p["new"]]
        self.kept_out = {w for p in everything for w in (p["test"]["latin"] if not p["new"] and p["test"]["latin"] != p["train"]["latin"] else [])} | {p["name"] for p in everything if p["new"]}
        # No misspelling may turn one product into another.
        self.real = {w: p["name"] for p in everything for w in [*p["train"]["latin"], p["name"]]}
        names = others()
        self.others = [] if part == "test" else names[::6] if part == "validation" else [n for i, n in enumerate(names) if i % 6]

    def word(self, product: dict, script: str) -> str:
        spellings = product["train"].get(script) or product["train"]["latin"]
        if self.part == "test" and script == "latin" and self.random.random() < 0.5:
            spellings = product["test"]["latin"]
        word = self.random.choice(spellings)
        if self.part != "test" and script == "latin" and not product.get("other") and self.random.random() < 0.35:
            other = misspell(word, self.random, self.kept_out)
            word = other if self.real.get(other, product["name"]) == product["name"] else word
        return word

    def amount(self, product: dict, script: str) -> tuple[float, str, str]:
        unit, sizes = self.random.choice(SOLD[self.random.choice(product["sold"])])
        qty = self.random.choice(sizes)
        spoken = NUMBERS[script].get(qty)
        number = self.random.choice(spoken) if spoken and unit not in ("g", "ml") else f"{qty:g}"
        gap = "" if number[-1].isdigit() and self.random.random() < 0.35 else " "
        return qty, unit, f"{number}{gap}{self.random.choice(UNITS[script][unit])}"

    def line(self, product: dict, script: str) -> tuple[str, dict | None, str | None, str | None]:
        """The words, the item, the unclear part, and what comes first: the amount or the word (None without an amount)."""
        pick, word = self.random.random(), self.word(product, script)
        item = {"name": product["name"], "qty": None, "unit": None, "action": "add"}
        if pick < 0.06:
            return self.random.choice(STOP[self.part][script]).format(n=word), {**item, "action": "remove"}, None, None
        if pick < 0.12:
            low = self.random.choice([1, 2, 3, 4])
            unit = self.random.choice(SOLD[product["sold"][0]])[0]
            unit = {"g": "kg", "ml": "l"}.get(unit, unit)
            words = self.random.choice(RANGE[script]).format(a=low, b=low + self.random.choice([1, 1, 2]))
            text = f"{words} {self.random.choice(UNITS[script][unit])} {word}"
            return text, None, text, "amount"
        if pick < 0.18:
            return word, item, None, None
        if pick < 0.23:  # "soap 4": a number and no unit
            qty = self.random.choice([1, 2, 3, 4, 5, 6])
            number = self.random.choice(NUMBERS[script][qty])
            first = "word" if self.random.random() < 0.6 else "amount"
            return (f"{word} {number}" if first == "word" else f"{number} {word}"), {**item, "qty": qty}, None, first
        qty, unit, text = self.amount(product, script)
        if pick < 0.33:
            other = next(a for a in iter(lambda: self.amount(product, script), None) if a[1] == unit and a[0] != qty)
            qty, text = other[0], self.random.choice(FIX[self.part][script]).format(a=text, b=other[2])
        item |= {"qty": qty, "unit": unit}
        first = "word" if self.random.random() < 0.45 else "amount"
        return (f"{word} {text}" if first == "word" else f"{text} {word}"), item, None, first

    def message(self) -> dict:
        script = self.random.choices(SCRIPTS, (0.5, 0.25, 0.25))[0]
        if self.random.random() < 0.05:
            return {"text": self.random.choice(NOTHING[self.part][script]), "order": {"items": [], "unclear": []}, "script": script, "new_products": False}
        count = self.random.choices((1, 2, 3, 4, 5, 6), (22, 28, 22, 14, 9, 5))[0]
        products = self.random.sample(self.stock, count)
        for i in range(count):
            if self.others and self.random.random() < 0.12:
                name = self.random.choice(self.others)
                products[i] = {"name": name, "new": False, "other": True, "sold": self.random.choice(["k", "p", "c", "kp", "pc"]), "train": {"latin": [name], "hindi": [], "gujarati": []}}
        if count > 1 and self.random.random() < 0.05:
            products[-1] = products[0]  # the same thing asked for twice
        rows = []
        for product in products:
            inner = script
            if self.random.random() < 0.12:  # two scripts in one message
                inner = self.random.choice(SCRIPTS)
            if not product["train"][inner]:
                inner = "latin"
            rows.append(self.line(product, inner))
        # With only spaces between them, "chocolate 3.5 kilo haldi" could mean two things. So spaces are used only when
        # every item has an amount, always on the same side.
        joiners = JOIN[script] if {r[3] for r in rows} in ({"amount"}, {"word"}) else [j for j in JOIN[script] if j != " "]
        joiner = self.random.choice(joiners)
        words = [r[0] for r in rows]
        text = joiner.join(words) if self.random.random() < 0.6 or count < 3 else ", ".join(words[:-1]) + self.random.choice(joiners) + words[-1]
        text = self.random.choice(FRAMES[self.part][script]).format(o=text)
        if script == "latin" and self.random.random() < 0.15:
            text = text.capitalize() if self.random.random() < 0.7 else text.upper()
        unclear = [r[2] for r in rows if r[2]]
        if text.isupper():
            unclear = [u.upper() for u in unclear]
        elif text[:1].isupper():
            unclear = [u.capitalize() if text.startswith(u.capitalize()) else u for u in unclear]
        return {"text": text, "order": {"items": [r[1] for r in rows if r[1]], "unclear": unclear}, "script": script,
                "new_products": any(p["new"] for p in products)}


def near(text: str) -> str:
    """Two messages are near copies when only capitals, spaces and marks differ."""
    return re.sub(r"[\W_]+", "", text.lower())


def make(part: str, seed: int, avoid: set[str]) -> list[dict]:
    maker, rows, seen = Maker(part, seed), [], set(avoid)
    while len(rows) < SIZES[part]:
        row = maker.message()
        if not row["order"]["items"] and not row["order"]["unclear"] and sum(1 for r in rows if r["text"] == row["text"]) < 8 and near(row["text"]) not in avoid:
            rows.append(row)  # there are few ways to say nothing, so these may repeat
            continue
        if near(row["text"]) not in seen:
            seen.add(near(row["text"]))
            rows.append(row)
    return rows


def main() -> None:
    seen: set[str] = set()
    for part, seed in (("test", 3), ("validation", 2), ("train", 1)):
        rows = make(part, seed, seen)
        seen |= {near(r["text"]) for r in rows}
        (HERE / f"{part}.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8", newline="\n")
        print(part, len(rows))


if __name__ == "__main__":
    main()
