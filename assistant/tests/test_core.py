"""Fast offline checks: pack rules, amounts in code against the knowledge base, consent parsing."""
import re, sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from hp import charges, engine, kb, rules, texts, topup

ACC = {"version": 1, "tariff": "DM-05", "line_status": "active", "mobile_q": 600, "wallet_q": 500, "packs": [], "roaming_active": True}
money = lambda q: f"{q // 100},{q % 100:02d}" if q % 100 else str(q // 100)

class Core(unittest.TestCase):
    def test_packs_match_kb(self):
        for pid, p in rules.PACKS.items():
            text = kb.ROWS[pid]["text"]
            for part in (f"{p['gb']} GB", f"{money(p['price_q'])} AZN", f"{p['days']} gün"): self.assertIn(part, text)
            self.assertRegex(text.lower(), "avtomatik yenilən")
    def test_charge_table_matches_kb(self):
        for name, _, _, q, to, sms, src in charges.SERVICES:
            text = kb.ROWS[src]["text"] + kb.ROWS[charges.STOP_SOURCE.get(src, src)]["text"]
            self.assertIn(money(q), text, name)
            if to: self.assertIn(to, text, name)
            if sms: self.assertIn(sms.lower(), text.lower(), name)
    def test_split(self):
        c = rules.check(ACC, "NET-01")
        self.assertEqual((c["ok"], c["mobile_q"], c["wallet_q"]), (True, 600, 300))
        self.assertEqual(rules.check(ACC, "NET-02")["short_q"], 100)
        self.assertEqual(rules.check(ACC, "NET-01", wallet="no")["why"], "no_wallet")
        self.assertEqual(rules.check(ACC, "NET-01", budget_q=800)["why"], "budget")
        self.assertTrue(rules.check(ACC, "NET-01", budget_q=900)["ok"])
    def test_95(self):
        for used, why in ((94, "below95"), (95, None)):
            a = dict(ACC, mobile_q=1200, packs=[{"pack_id": "NET-02", "used_pct": used, "auto_renew": True}])
            self.assertEqual(rules.check(a, "NET-01")["why"], why)
            self.assertTrue(rules.check(a, "NET-02")["ok"])
    def test_blocked(self):
        self.assertEqual(rules.check(dict(ACC, line_status="outgoing_blocked"), "NET-09")["why"], "blocked")
    def test_texts_cite_real_sections(self):
        for used in (None, 94, 95):
            a = dict(ACC, packs=[] if used is None else [{"pack_id": "NET-02", "used_pct": used, "auto_renew": True}])
            for pid in rules.PACKS:
                for w, b in (("ask", None), ("no", None), ("ask", 100)):
                    c = rules.check(a, pid, b, w)
                    _, ids = texts.offer(a, c) if c["ok"] else texts.refusal(a, c, b)
                    self.assertTrue(set(ids) <= set(kb.ROWS))
    def test_amounts(self):
        for s, want in (("hər gün 0,35 AZN gedir", [35]), ("35 qepik tutulur", [35]), ("1 manat 18 qəpik", [118]), ("ayda 4 manat", [400])):
            self.assertEqual(charges.amounts(s), want)
        self.assertEqual({c["name"] for c in charges.find("Balansımdan hər gün 35 qəpik tutulur")}, {"İnanırsan İnanmırsan", "Balans Oyunu"})
        self.assertEqual(charges.find("3 GB 9 manatdır, al"), [])

class TopUp(unittest.TestCase):
    def test_every_range(self):
        for azn, days in ((1, 1), (2, 2), (4, 3), (5, 5), (10, 10), (19, 10), (20, None), (22, None), (24, None), (25, 25), (49, 25), (50, 50), (99, 50), (100, 50), (150, 50)):
            got = topup.lookup(f"{azn} manat yükləsəm neçə gün aktiv qalar?")
            self.assertEqual([d for _, d, _ in got], [days], azn)

class Consent(unittest.TestCase):
    """Whatever the model says, these messages must never start a payment, and the second group must."""
    OFFER = {"pack_id": "NET-01", "mobile_q": 600, "wallet_q": 300}
    def test_not_consent(self):
        for m in ("Tarifim dəyişəcək?", "tarifim deyisecek", "Qiyməti nə qədərdir", "Təsdiq etsəm nə olacaq?", "bəli deyil", "hə, amma sonra", "Al desəm neçə gün gedər",
                  "Yaxşı, baxaram", "pulqabından olar", "razı deyiləm", "Təsdiq etmirəm", "yox al", "Bəli, 6 GB olanı", "Maraqlıdır", "Təşəkkürlər", "dayan, hə", "Pulqabımdan istifadə etmə, al"):
            self.assertTrue(engine.vetoes(m, self.OFFER), m)
    def test_a_wrong_model_cannot_buy(self):
        """The model answers "confirm" to a plain question: no purchase, and the offer is asked again."""
        from unittest import mock
        wrong = {"act": "confirm", "pack_id": "NET-01", "wallet": "", "budget_azn": "keep", "reply": "", "side_answer": "Xeyr.", "source_ids": ["GEN-01"]}
        offer = {"pack_id": "NET-01", "rid": "r1", "version": 1, "mobile_q": 600, "wallet_q": 300}
        with mock.patch.object(engine.llm, "decide", return_value=(wrong, {})), mock.patch.object(engine, "buy") as buy:
            text = engine.respond("", "t", "s", "r2", "Tarifim dəyişəcək?", dict(ACC), [], {"offer": offer}, {})[0]
        buy.assert_not_called(); self.assertIn("Aktiv edim?", text)
    def test_consent(self):
        for m in ("Bəli, dediyin bölgü ilə aktiv et.", "hə al getsin", "okey götür", "Razıyam, 3 GB paketi aktivləşdir", "Təsdiq edirəm, mobil balans və pulqabından tutulsun", "да, активируй", "Bu şərtlərlə razıyam"):
            self.assertFalse(engine.vetoes(m, self.OFFER), m)

class StopAll(unittest.TestCase):
    def test_provider_stop_numbers_match_their_sections(self):
        from hp import charges, kb
        for sms, source in charges.STOP_ALL.values(): self.assertIn(sms, kb.ROWS[source]["text"])

class InventedCodes(unittest.TestCase):
    def test_unknown_number_is_dropped_and_real_ones_stay(self):
        from hp.engine import known_codes
        good = "Dayandırmaq üçün 6000-ə “stop oyun” göndərin."
        self.assertEqual(known_codes(good + " Hamısı üçün 4040-a “STOP” göndərin.", ""), (good, True))
        for r in (good, "*100*00# yığın və ya 2525-ə “2000-” göndərin.", "Balansınız 1500,00 AZN-dir.", "Paket 2026-cı ildə dəyişib, 2 GB-dır."):
            self.assertEqual(known_codes(r, "2026")[0], r)
    def test_every_section_passes(self):
        from hp import kb
        from hp.engine import known_codes
        for r in kb.ROWS.values(): self.assertFalse(known_codes(r["text"], "")[1])

class Feedback(unittest.TestCase):
    ok = {"session_id": "s", "request_id": "r", "kind": "rating", "value": "down", "reason": "wrong", "comment": "x"}
    def test_private_details_are_masked_and_length_is_capped(self):
        from hp.feedback import clean
        c = clean({**self.ok, "comment": "Nömrəm 050 123 45 67, kart 4169-7388-1234-5678, a.b@mail.az, 3 GB 9 manat"})[6]
        for bad in ("050", "4169", "mail"): self.assertNotIn(bad, c)
        self.assertIn("3 GB 9 manat", c); self.assertEqual(len(clean({**self.ok, "comment": "a" * 900})[6]), 255)
    def test_session_id_is_not_passed_on_as_the_label(self):
        from hp.feedback import anonymous
        self.assertNotIn("s_abc", anonymous("s_abc")); self.assertEqual(anonymous("a"), anonymous("a")); self.assertNotEqual(anonymous("a"), anonymous("b"))
    def test_invalid_requests_are_refused(self):
        from hp.feedback import clean
        for d in (None, [], {}, {**self.ok, "value": "yes"}, {**self.ok, "kind": ["rating"]}, {**self.ok, "session_id": ""}, {**self.ok, "request_id": "r" * 201}, {**self.ok, "value": ["up"]}): self.assertIsNone(clean(d))
        self.assertEqual(clean({**self.ok, "value": "up"})[5:], (None, None)); self.assertIsNone(clean({**self.ok, "reason": "<b>"})[5])

class Translation(unittest.TestCase):
    src = "3 GB paket 9,00 AZN-dir. Dayandırmaq üçün *100*00# yığın və ya 2525-ə “AY-” göndərin."
    def test_figures_codes_and_quoted_words_must_survive(self):
        from hp.translate import faithful
        ok = "The 3 GB package costs 9.00 AZN. To stop it dial *100*00# or send “AY-” to 2525."
        self.assertTrue(faithful(self.src, ok))
        for a, b in (("9.00", "8.00"), ("*100*00#", "*100*3#"), ("“AY-”", "“MONTH-”"), ("2525", "a number"), ("3 GB", "3 GB (30 days)")): self.assertFalse(faithful(self.src, ok.replace(a, b)), a)
        self.assertFalse(faithful(self.src, ""))
    def test_page_falls_back_to_the_original(self):
        from unittest.mock import patch
        from hp import translate
        out = {"reply": self.src, "source_ids": ["NET-01"]}
        self.assertIs(translate.view(out, "az"), out); self.assertIs(translate.view(out, "xx"), out); self.assertIs(translate.view(out, ["en"]), out)
        with patch.object(translate, "text", return_value=None): r = translate.view(out, "ru")
        self.assertEqual(r["reply"], self.src); self.assertTrue(r["untranslated"])

if __name__ == "__main__": unittest.main()
