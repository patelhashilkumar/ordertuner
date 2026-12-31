"""Sixty messages written one by one by Claude, without the patterns. python -m data.hard

A stand-in until real people have sent some. a = add, r = remove.
"""

import json
from pathlib import Path


def a(name, qty=None, unit=None):
    return {"name": name, "qty": qty, "unit": unit, "action": "add"}


def r(name):
    return {"name": name, "qty": None, "unit": None, "action": "remove"}


ROWS = [
    ("bhai 5 kilo atta aur 1 kilo chini bhej dena shaam tak", [a("atta", 5, "kg"), a("sugar", 1, "kg")], []),
    ("aadha kilo paneer, dahi 500 gram", [a("paneer", 0.5, "kg"), a("curd", 500, "g")], []),
    ("dedh kilo aloo or dhai kilo pyaz", [a("potato", 1.5, "kg"), a("onion", 2.5, "kg")], []),
    ("2-3 kilo tamatar", [], ["2-3 kilo tamatar"]),
    ("doodh 2 packet nahi 3 packet kar do", [a("milk", 3, "packet")], []),
    ("chawal 5kg, oh and also 1 dozen eggs", [a("rice", 5, "kg"), a("egg", 1, "dozen")], []),
    ("adho kilo bhinda ane 250 gram marcha lila", [a("okra", 0.5, "kg"), a("green chilli", 250, "g")], []),
    ("maggi 4 packet, parle g 2, chips 3 packet", [a("noodles", 4, "packet"), a("parle g", 2, None), a("chips", 3, "packet")], []),
    ("bread mat bhejna aaj", [r("bread")], []),
    ("haldi 100gm mirchi powder 200gm jeera 100gm", [a("turmeric", 100, "g"), a("chilli powder", 200, "g"), a("cumin", 100, "g")], []),
    ("1 kilo aata. aur 2 kilo aata padosi ke liye", [a("atta", 1, "kg"), a("atta", 2, "kg")], []),
    ("kya aap ghar pe deliver karte ho?", [], []),
    ("tel ka dabba 5 litre wala ek", [a("oil", 5, "l")], []),
    ("sabun 4 piece colgate 1", [a("soap", 4, "piece"), a("toothpaste", 1, None)], []),
    ("kela ek dozen seb ek kilo", [a("banana", 1, "dozen"), a("apple", 1, "kg")], []),
    ("ghee half kg and butter 1 pack", [a("ghee", 0.5, "kg"), a("butter", 1, "packet")], []),
    ("sev 2 packet, farsan 500g", [a("vermicelli", 2, "packet"), a("namkeen", 500, "g")], []),
    ("pehle wale order me se doodh hata dena", [r("milk")], []),
    ("bas chai patti 250 gram", [a("tea", 250, "g")], []),
    ("aaj kuch nahi chahiye", [], []),
    ("moong dal 1kg toor dal 2kg chana dal aadha kilo", [a("moong dal", 1, "kg"), a("toor dal", 2, "kg"), a("chana dal", 0.5, "kg")], []),
    ("oats 1 packet and quinoa 500 g", [a("oats", 1, "packet"), a("quinoa", 500, "g")], []),
    ("mushroom 2 packets, broccoli 1 piece", [a("mushroom", 2, "packet"), a("broccoli", 1, "piece")], []),
    ("ande 1 darjan nahi rehne do, 2 darjan", [a("egg", 2, "dozen")], []),
    ("3 ya 4 kilo pyaaz dekh lena", [], ["3 ya 4 kilo pyaaz"]),
    ("limbu 10 nang kothmir 100 gram", [a("lemon", 10, "piece"), a("coriander leaves", 100, "g")], []),
    ("cold drink 2 litre wali 1 bottle", [a("cold drink", 2, "l")], []),
    ("atta 10 kg, chini 5 kg, namak 1 packet, tel 2 litre, chai 500 g", [a("atta", 10, "kg"), a("sugar", 5, "kg"), a("salt", 1, "packet"), a("oil", 2, "l"), a("tea", 500, "g")], []),
    ("agarbatti 2 packet machis 1 dozen", [a("incense sticks", 2, "packet"), a("matchbox", 1, "dozen")], []),
    ("sorry galti se bheja", [], []),
    ("मुझे दो किलो आलू और एक किलो टमाटर चाहिए", [a("potato", 2, "kg"), a("tomato", 1, "kg")], []),
    ("आधा किलो पनीर, दही 2 पैकेट", [a("paneer", 0.5, "kg"), a("curd", 2, "packet")], []),
    ("डेढ़ लीटर दूध", [a("milk", 1.5, "l")], []),
    ("चीनी 2 किलो नहीं 3 किलो कर दो", [a("sugar", 3, "kg")], []),
    ("ब्रेड मत भेजना, अंडे एक दर्जन", [r("bread"), a("egg", 1, "dozen")], []),
    ("2-3 किलो प्याज", [], ["2-3 किलो प्याज"]),
    ("कल दुकान खुली रहेगी?", [], []),
    ("हल्दी 200 ग्राम, जीरा 100 ग्राम, नमक एक पैकेट", [a("turmeric", 200, "g"), a("cumin", 100, "g"), a("salt", 1, "packet")], []),
    ("पाँच किलो आटा और ढाई किलो चावल", [a("atta", 5, "kg"), a("rice", 2.5, "kg")], []),
    ("साबुन चार पीस और शैम्पू एक", [a("soap", 4, "piece"), a("shampoo", 1, None)], []),
    ("घी आधा किलो, बेसन 1 kg", [a("ghee", 0.5, "kg"), a("besan", 1, "kg")], []),
    ("केले 2 दर्जन और अंगूर 500 ग्राम", [a("banana", 2, "dozen"), a("grapes", 500, "g")], []),
    ("बस इतना ही, धन्यवाद", [], []),
    ("दूध दो पैकेट, मैगी के पाँच पैकेट", [a("milk", 2, "packet"), a("noodles", 5, "packet")], []),
    ("भिंडी पाव किलो", [a("okra", 0.25, "kg")], []),
    ("બે કિલો બટાકા અને એક કિલો ડુંગળી", [a("potato", 2, "kg"), a("onion", 1, "kg")], []),
    ("અડધો કિલો પનીર, દહીં 500 ગ્રામ", [a("paneer", 0.5, "kg"), a("curd", 500, "g")], []),
    ("દોઢ કિલો ટામેટા", [a("tomato", 1.5, "kg")], []),
    ("ખાંડ 2 કિલો ના 3 કિલો કરી દો", [a("sugar", 3, "kg")], []),
    ("દૂધ ના મોકલતા, છાશ 2 પેકેટ", [r("milk"), a("buttermilk", 2, "packet")], []),
    ("2-3 કિલો ચોખા", [], ["2-3 કિલો ચોખા"]),
    ("તેલ પાંચ લિટર અને ઘી એક કિલો", [a("oil", 5, "l"), a("ghee", 1, "kg")], []),
    ("હળદર 100 ગ્રામ મરચું 200 ગ્રામ", [a("turmeric", 100, "g"), a("chilli powder", 200, "g")], []),
    ("ઇંડા એક ડઝન, બ્રેડ એક પેકેટ", [a("egg", 1, "dozen"), a("bread", 1, "packet")], []),
    ("આજે દુકાન કેટલા વાગે બંધ થશે?", [], []),
    ("અઢી કિલો લોટ", [a("atta", 2.5, "kg")], []),
    ("લીંબુ 6 નંગ, કોથમીર 100 ગ્રામ, આદુ 200 ગ્રામ", [a("lemon", 6, "piece"), a("coriander leaves", 100, "g"), a("ginger", 200, "g")], []),
    ("ચા 250 ગ્રામ, biscuit 3 packet", [a("tea", 250, "g"), a("biscuit", 3, "packet")], []),
    ("મારે atta 5 kilo જોઈએ અને चीनी 1 किलो", [a("atta", 5, "kg"), a("sugar", 1, "kg")], []),
    ("સાબુ ત્રણ નંગ, માચીસ એક", [a("soap", 3, "piece"), a("matchbox", 1, None)], []),
]

if __name__ == "__main__":
    assert len(ROWS) == 60
    Path("data/hard.jsonl").write_text("".join(json.dumps({"text": t, "order": {"items": i, "unclear": u}}, ensure_ascii=False) + "\n" for t, i, u in ROWS),
                                       encoding="utf-8", newline="\n")
