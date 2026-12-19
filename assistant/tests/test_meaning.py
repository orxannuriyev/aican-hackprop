"""What a number means and what was really stored: total budget and wallet limit, period and price, exact and minimum, translation, unsaved turns.
No network and no model (see test_audit.World). The last class runs on a real PostgreSQL.

python -m unittest tests.test_meaning            (the last class needs TEST_DATABASE_URL with db/schema.sql applied)
"""
import os, re, sys, unittest, uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest import mock
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from hp import account, charges, db, engine, kb, llm, rag, rules, terms, texts, translate
from tests.test_audit import ACCOUNTS, TOKEN, World, cases, decision, offered

PUBLIC = Path(__file__).resolve().parent.parent / "public"
picked = lambda d: (d["offer"] or {}).get("pack_id")
def talk(fixture, pack, *messages, **k):
    w = World(fixture, decision("offer", pack, **k))
    for m in messages: d = w.say(m)
    return w, d

# ---------------------------------------------------------------- 1. total budget and wallet limit
class TwoLimits(unittest.TestCase):
    """Both limits named at once: each is remembered, neither replaces the other."""
    def test_nine_manat_pack_over_a_five_manat_budget(self):
        w, d = talk("standard", "NET-01", "Büdcəm 5 manatdır, pulqabımdan ən çox 2 manat götür. 28 günlük 3 GB al.")
        self.assertIsNone(d["offer"]); self.assertIn("5,00 AZN büdcənizdən 4,00 AZN çoxdur", d["reply"]); w.say("Bəli"); self.assertEqual(w.posts, [])
    def test_model_cannot_drop_the_budget_next_to_a_wallet_limit(self):
        w, _ = talk("standard", "NET-01", "Büdcəm 5 manatdır", "Pulqabım üçün limit 2 manat olsun, ən çox o qədər götür", budget_op="clear"); self.assertEqual(w.state["prefs"]["budget_q"], 500)
    def test_model_cannot_turn_the_wallet_limit_into_a_budget(self):
        w, _ = talk("split", "NET-01", "Pulqabımdan ən çox 3 manat götür, 3 GB al", budget_op="set", budget_azn=3); self.assertNotIn("budget_q", w.state["prefs"]); self.assertEqual(w.state["offer"]["wallet_q"], 300)
cases(TwoLimits, "remembered", [
    ("Büdcəm 5 manatdır, pulqabımdan ən çox 2 manat götür", 500, 200), ("Pulqabımdan ən çox 2 manat götür, büdcəm 5 manatdır", 500, 200), ("Pulqabımdan maksimum 3 manat, ümumi büdcəm 10 manat", 1000, 300),
    ("Büdcəm 10 manat pulqabımdan ən çox 3 manat götür", 1000, 300), ("Ümumi 10 manatdan çox xərcləmə, pulqabından ən çox 3 manat", 1000, 300), ("Pulqabından ən çox 2 manat götür", None, 200), ("Maksimum 10 manat", 1000, None)],
    lambda self, m, total, cap: (lambda p: self.assertEqual((p.get("budget_q"), p.get("wallet_cap_q")), (total, cap), m))(talk("standard", "NET-01", m)[0].state["prefs"]))

# ---------------------------------------------------------------- 2. what a number in a yes stands for
class NumbersInConsent(unittest.TestCase):
    """3 GB, 28 days, 9 AZN = 6 + 3. The model says "confirm" to everything."""
cases(NumbersInConsent, "refused", ["Bəli, 6 gün üçün", "Bəli, 3 gün üçün", "Bəli, 9 gün", "Bəli, altı gün", "Bəli, 3 GB 6 gün", "Bəli, 3 ay", "Bəli, 6 aylıq", "Bəli, günlük", "Bəli, 3 saat", "Bəli, 3 həftə", "Bəli, 9 GB", "Bəli, 28 GB", "Bəli, 28 manat",
    "Bəli, 3 manata", "Bəli, 6", "Bəli, 6000 MB", "Bəli, 3,5 GB", "Bəli, mobildan 3, pulqabından 6", "Bəli, 6 nəfər üçün", "Bəli, 1 illik", "Bəli, 6 gün və 3 manat", "yes for 6 days", "да, на 3 дня"],
    lambda self, m: (lambda w: (w.say(m), self.assertEqual((w.bought, w.posts), (0, []), m)))(offered("split")))
cases(NumbersInConsent, "accepted", ["Bəli, 28 günlük", "Bəli, 4 həftəlik", "Bəli, aylıq 3 GB", "Bəli, 3000 MB aktiv et", "Bəli, 3 GB, 28 gün, 9 manat", "Bəli, 9-a al", "Bəli, 3-ü aktiv et", "Bəli, mobildan 6, pulqabından 3 tut", "Bəli, 6 manat + 3 manat", "да, на 28 дней"],
    lambda self, m: (lambda w: (w.say(m), self.assertEqual((w.bought, w.a["mobile_q"], w.a["wallet_q"]), (1, 0, 200), m)))(offered("split")))

class NoSuchPeriod(unittest.TestCase):
    def test_offer_is_not_swapped_for_the_nearest_pack(self):
        for act in (decision("offer", "NET-09"), decision("confirm", "NET-01"), decision("confirm", "NET-09")):
            w = offered("split", then=act); d = w.say("Bəli, 6 gün üçün"); self.assertEqual((picked(d), w.posts), ("NET-01", [])); self.assertIn("6 günlük paket yoxdur", d["reply"]); w.say("Bəli"); self.assertEqual(w.a["packs"][-1]["pack_id"], "NET-01")
    def test_different_period_is_said(self):
        self.assertIn("Siz 6 günlük istəmişdiniz, bu paket isə 7 günlükdür", talk("standard", "NET-09", "6 günlük internet al")[1]["reply"]); self.assertIn("Siz 30 günlük istəmişdiniz", talk("standard", "NET-01", "30 günlük 3 GB al")[1]["reply"])
        self.assertNotIn("istəmişdiniz", talk("standard", "NET-01", "14 gün sonra səfərə gedirəm, 3 GB al")[1]["reply"]); self.assertNotIn("istəmişdiniz", talk("standard", "NET-01", "28 günlük 3 GB al")[1]["reply"])

# ---------------------------------------------------------------- 3. how often a charge is taken
class ChargePeriod(unittest.TestCase):
    def test_yandex_every_thirty_days(self):
        d = World("standard", None).say("Hər 30 gündən bir 3,99 AZN tutulur"); self.assertEqual([c["name"] for c in d["charges"]], ["Yandex Plus (aylıq)"]); self.assertIn("YAN-02", d["source_ids"]); self.assertIn("Stop Ay+", d["reply"]); self.assertEqual(d["suggest"], [])
    def test_the_interval_comes_from_the_knowledge_base(self):
        for src, per in charges._MONTHLY_DAYS.items(): self.assertIn(f"hər {per}dən bir", kb.ROWS[src]["text"])
    def test_every_second_day_is_not_daily(self): self.assertTrue(charges.find("Hər gün 0,25 AZN çıxılır")); self.assertEqual(charges.find("Günaşırı 0,25 AZN çıxılır"), [])
    def test_gigabytes_are_not_money(self): self.assertEqual(charges.amounts("3,5 GB paketdən 35 qəpik tutulur"), [35])
cases(ChargePeriod, "period", [("Hər 30 gündən bir", "30 gün"), ("30 gündə bir", "30 gün"), ("Hər otuz gündən bir", "30 gün"), ("Hər 28 gündən bir", "28 gün"), ("4 həftədən bir", "28 gün"), ("Hər 7 gündən bir", "həftə"), ("Həftədə bir dəfə", "həftə"), ("Günaşırı", "2 gün"), ("iki gündən bir", "2 gün"),
    ("Hər gün", "gün"), ("gündəlik", "gün"), ("Ayda bir dəfə", "ay"), ("Aylıq", "ay"), ("Раз в 30 дней", "30 gün"), ("every 28 days", "28 gün"), ("3 GB 28 günlük paketim var, hər gün pul gedir", "gün"), ("son 30 gündə 3 dəfə", None)], lambda self, m, want: self.assertEqual(charges.period(m), want))

# ---------------------------------------------------------------- 4. exact, at least, and the same quantity written differently
class Quantities(unittest.TestCase):
    def test_newer_wish_replaces_exact(self): self.assertEqual(picked(talk("standard", "NET-09", "Dəqiq 28 gün olsun", "Yaxşı, həftəlik 2 GB al")[1]), "NET-09")
    def test_exact_replaces_minimum(self): self.assertEqual(talk("standard", "NET-01", "Ən azı 6 GB olsun, al", "Dəqiq 3 GB olsun, al")[0].state["prefs"].get("exact_gb"), 3)
    def test_conditions_end_with_the_purchase(self): w, _ = talk("standard", "NET-01", "Dəqiq 28 gün, dəqiq 3 GB al"); w.say("Bəli"); self.assertEqual(w.bought, 1); self.assertFalse({"exact_gb", "exact_days"} & set(w.state["prefs"]))
    def test_missing_volume_is_said(self): self.assertIn("3,5 GB həcmində paket burada yoxdur", talk("standard", "NET-01", "3.5 GB paket al")[1]["reply"])
cases(Quantities, "written", [("3000 MB", None, 3), ("3 GB", None, 3), ("3072 MB", None, 3), ("3.5 GB", None, 3.5), ("3,5 GB", None, 3.5), ("üç yarım GB", None, 3.5), ("512 MB", None, .5), ("4 həftə", 28, None), ("dörd həftəlik", 28, None), ("28 gün", 28, None), ("bir ay", 28, None), ("həftəlik", 7, None), ("30 gün", 30, None)],
    lambda self, m, days, gb: self.assertEqual(terms.stated(m), (days, gb)))
cases(Quantities, "limit", [("ən azı 3000 MB", {"min_gb": 3}), ("ən azı 3,5 GB", {"min_gb": 3.5}), ("minimum 4 həftə", {"min_days": 28}), ("dəqiq 3 GB", {"exact_gb": 3}), ("tam 28 gün", {"exact_days": 28}), ("yalnız həftəlik", {"exact_days": 7}), ("ancaq 28 gündən az olmasın", {"min_days": 28}), ("Tam 7 gün keçib", {}), ("28 günlük 3 GB", {})],
    lambda self, m, want: self.assertEqual(terms.minimums(m), want))
cases(Quantities, "chosen_whatever_the_model_picks", [("Ən azı 3 GB al", {"NET-01", "NET-02"}), ("Dəqiq 3 GB olsun, al", {"NET-01"}), ("Ən azı 3,5 GB al", {"NET-02"}), ("Dəqiq 3,5 GB al", {None}), ("Dəqiq 7 gün olsun, internet al", {"NET-09"}), ("Dəqiq 30 gün olsun, internet al", {None}), ("3000 MB al, dəqiq olsun 4 həftə", {"NET-01", "NET-02"}), ("28 günlük internet al", {"NET-01", "NET-02"})],
    lambda self, m, allowed: [self.assertIn(picked(talk("standard", p, m)[1]), allowed, (m, p)) for p in rules.PACKS])

# ---------------------------------------------------------------- 5. translation
class Meaning(unittest.TestCase):
    """The figures are all there, but do they still mean the same?"""
    def test_payment_texts_need_no_model(self):
        """Every reply the code writes about a purchase has a fixed translation with the same figures in the same places."""
        def check(d):
            if d["reply"].startswith("Hazırda sualınıza"): return  # not about money
            for lang in translate.LANGS:
                with mock.patch.object(translate, "model", side_effect=AssertionError(d["reply"])): out = translate.text(d["reply"], lang)
                self.assertTrue(translate.faithful(d["reply"], out), (d["reply"], out)); self.assertFalse(re.search(r"tutul|paketi\b|deyil", re.sub("“[^”]*”", "", out)), out)
        for fx in ACCOUNTS:
            for pack, p in rules.PACKS.items():
                for said in ("", "pulqabıma toxunma, ", "ən çoxu 3 manat, ", "dəqiq 2 GB, ", "dəqiq 7 gün, ən çoxu 3 manat, ", "ən azı 3,5 GB, ", "pulqabımdan ən çox 1 manat götür, "):
                    w = World(fx, decision("offer", pack)); d = w.say(f"{said}{p['gb']} GB al"); check(d)
                    if d["offer"]:
                        for m in ("Bəli, yenilənməsin", "Alışın nəticəsini yoxla", "Bəli", "Bəli"): check(w.say(m))
        for fault in ("lost_paid", "lost_unpaid", "account_down", (409, {"error": "activation_rejected"})): w = offered(fault=fault); check(w.say("Bəli, aktiv et"))
    def test_only_the_free_part_goes_to_the_model(self):
        seen = []; reply = f"Tarifiniz dəyişmir.\n\n{texts.reminder({'pack_id': 'NET-01', 'mobile_q': 600, 'wallet_q': 300})}"
        with mock.patch.object(translate, "model", side_effect=lambda s, l: seen.append(s) or "Your tariff stays."): out = translate.text(reply, "en")
        self.assertEqual(seen, ["Tarifiniz dəyişmir."]); self.assertIn("mobile balance 6.00 AZN, wallet 3.00 AZN", out); self.assertTrue(out.startswith("Your tariff stays.\n\n"))
    def test_original_is_shown_when_the_free_part_fails(self):
        with mock.patch.object(translate, "model", return_value=None): d = translate.view({"reply": f"Salam. {texts.DECLINED[0]}"}, "ru")
        self.assertTrue(d["untranslated"]); self.assertIn("ləğv etdim", d["reply"])
cases(Meaning, "refused", [
    ("Mobil 6 AZN, pulqabı 3 AZN", "Mobile 3 AZN, wallet 6 AZN"), ("Mobil balansda 6,00 AZN, pulqabında 3,00 AZN var.", "You have 3.00 AZN on your mobile balance and 6.00 AZN in your wallet."), ("Mobil balansda 6,00 AZN, pulqabında 3,00 AZN var.", "На мобильном балансе 3,00 AZN, в кошельке 6,00 AZN."),
    ("3 GB paket 9 AZN-dir.", "The 9 GB package costs 3 AZN."), ("3 GB 9 AZN, 6 GB 12 AZN-dir.", "3 GB costs 12 AZN and 6 GB costs 9 AZN."), ("Paket 7 gün üçün 4 AZN-dir.", "The package costs 7 AZN for 4 days."), ("Pulqabından 3,00 AZN tutulur.", "3.00 AZN is taken from your mobile balance."),
    ("Viju 3,99 AZN-dir. Premier 2,99 AZN-dir.", "Viju costs 2.99 AZN. Premier costs 3.99 AZN.")], lambda self, a, b: self.assertFalse(translate.faithful(a, b)))
cases(Meaning, "kept", [
    ("Mobil 6 AZN, pulqabı 3 AZN", "Mobile 6 AZN, wallet 3 AZN"), ("Mobil balansda 6,00 AZN, pulqabında 3,00 AZN var.", "You have 6.00 AZN on your mobile balance and 3.00 AZN in your wallet."), ("Mobil balansda 6,00 AZN, pulqabında 3,00 AZN var.", "На мобильном балансе 6,00 AZN, в кошельке 3,00 AZN."),
    ("3 GB paket 28 gün üçün 9,00 AZN-dir.", "Пакет 3 GB стоит 9,00 AZN на 28 дней."), ("3 GB 9 AZN, 6 GB 12 AZN-dir.", "3 GB costs 9 AZN and 6 GB costs 12 AZN.")], lambda self, a, b: self.assertTrue(translate.faithful(a, b)))

# ---------------------------------------------------------------- 6. a turn that could not be stored
class Unsaved(unittest.TestCase):
    def fail(self, w, how):
        if how == "exception": w.db_fails = {"finish"}
        else: w.finish = lambda *a: False
    def test_offer_is_not_shown(self):
        for how in ("exception", "false"):
            w = World("split", decision("offer", "NET-01")); self.fail(w, how); d = w.say("3 GB al"); self.assertIsNone(d["offer"], how); self.assertEqual(d["suggest"], []); self.assertNotIn("aktiv edim", d["reply"]); self.assertIn("pul tutulmadı", d["reply"])
            w.model = decision("confirm", "NET-01"); w.say("Bəli"); self.assertEqual(w.posts, [], how)
    def test_finished_purchase_is_still_reported(self):
        for how in ("exception", "false"):
            w = offered(); self.fail(w, how); d = w.say("Bəli"); self.assertEqual(w.bought, 1); self.assertTrue(d["receipt"], how); self.assertIn("aktivləşdirildi", d["reply"])
            w.__dict__.pop("finish", None); w.db_fails = set(); d = w.say("Bəli"); self.assertEqual((w.bought, len(w.posts)), (1, 1), how); self.assertIn("aktivləşdirildi", d["reply"])
    def test_unknown_payment_is_still_reported(self): w = offered(fault="lost_unpaid"); self.fail(w, "false"); self.assertIn("təsdiqləyə bilmirəm", w.say("Bəli")["reply"])
    def test_refusal_is_not_claimed_when_it_was_not_stored(self): w = offered(then=decision("decline")); self.fail(w, "exception"); d = w.say("Yox, istəmirəm"); self.assertNotIn("ləğv etdim", d["reply"]); self.assertIn("nəzərə alınmadı", d["reply"])
    def test_plain_answer_survives(self): w = World("split", decision(reply="Tarifiniz DigiMax 10 GB-dır.")); self.fail(w, "false"); self.assertIn("DigiMax", w.say("Tarifim nədir?")["reply"])

# ---------------------------------------------------------------- 7. no shop buttons under a complaint; 9. a lost answer
class RightButtons(unittest.TestCase):
    def test_model_cannot_answer_a_charge_complaint_with_an_offer(self):
        d = World("standard", decision("offer", "NET-01")).say("Hər 28 gündən bir 9 manat çıxılır"); self.assertIsNone(d["offer"]); self.assertEqual([c["name"] for c in d["charges"]], ["3 GB internet paketi"]); self.assertIn("ola bilər", d["reply"])
    def test_price_question_keeps_its_button(self): self.assertEqual(World("standard", decision(reply="9 AZN.", source_ids=["NET-01"])).say("3 GB neçəyədir?")["suggest"], ["NET-01"])
    def test_wish_next_to_a_charge_is_still_an_order(self): self.assertEqual(picked(World("standard", decision("offer", "NET-01")).say("Hər gün 1 manat çıxılır, mənə 28 günlük 3 GB lazımdır")), "NET-01")
cases(RightButtons, "no_button", ["Hər 28 gündən bir 9 manat çıxılır", "Paketimi necə ləğv edim?", "Yenilənməni dayandırmaq istəyirəm", "Şikayətim var, pulum gedir", "Balansımdan 9 manat getdi", "Xəbərim olmadan 9 manat tutulub", "How do I cancel my package?", "Как отключить пакет?"],
    lambda self, m: self.assertEqual(World("standard", decision(reply="Cavab.", source_ids=["NET-01", "NET-07"])).say(m)["suggest"], [], m))

class LostAnswer(unittest.TestCase):
    ASK = "Alışın nəticəsini yoxla"
    def test_after_a_purchase(self): w = offered(); w.say("Bəli"); d = w.say(self.ASK); self.assertTrue(d["receipt"]); self.assertIn("bir dəfə baş tutub", d["reply"]); self.assertEqual(len(w.posts), 1)
    def test_after_a_purchase_that_was_not_stored(self): w = offered(); w.db_fails = {"finish"}; w.say("Bəli"); w.db_fails = set(); d = w.say(self.ASK); self.assertTrue(d["receipt"]); self.assertIsNone(d["offer"]); self.assertEqual(len(w.posts), 1)
    def test_when_the_yes_never_arrived(self): w = offered(); d = w.say(self.ASK); self.assertIn("alış olmayıb", d["reply"]); self.assertEqual((w.posts, d["offer"]["pack_id"]), ([], "NET-01"))
    def test_while_still_unknown(self): w = offered(fault="lost_unpaid"); w.say("Bəli"); self.assertIn("təsdiqləyə bilmirəm", w.say(self.ASK)["reply"]); self.assertEqual(len(w.posts), 1)

    def test_after_a_refusal(self):
        w = offered(then=decision("decline")); w.say("Yox, istəmirəm"); w.model = decision(reply="6 GB DigiMax tarifiniz aktivdir."); d = w.say(self.ASK); self.assertIn("tamamlanmış alış yoxdur", d["reply"]); self.assertEqual((w.posts, d["offer"]), ([], None))
    def test_after_a_purchase_and_a_later_refusal(self):
        w = offered("standard", "NET-09"); w.say("Bəli"); w.model = decision("offer", "NET-09"); w.say("bir dənə də 2 GB al"); w.model = decision("decline"); w.say("Yox"); d = w.say(self.ASK); self.assertEqual(d["receipt"]["receipt_id"], "p1"); self.assertEqual(w.bought, 1)
    def test_topup_question_is_not_taken_for_a_purchase(self): self.assertEqual(World("split", decision(reply="Ödəniş 30 dəqiqəyədək görünür.")).say("Balans artırdım, ödəniş keçdi?")["reply"], "Ödəniş 30 dəqiqəyədək görünür.")

class OwnTariff(unittest.TestCase):
    """The account has DigiMax 10 GB."""
cases(OwnTariff, "named_from_the_account", [("Aktiv paket yoxdur; 6 GB DigiMax tarifiniz aktivdir.", "Aktiv paket yoxdur; DigiMax 10 GB tarifiniz aktivdir."), ("Tarifiniz DigiMax 25 GB-dır.", "Tarifiniz DigiMax 10 GB-dır."), ("Tarifiniz hazırda Premium+ 60 GB-dır.", "Tarifiniz hazırda DigiMax 10 GB-dır."),
    ("DigiMax 10 GB tarifiniz dəyişmir.", None), ("DigiMax 25 GB tarifiniz deyil.", None), ("DigiMax 25 GB 30 AZN-dir.", None), ("DigiMax 25 GB tarifinizə keçsəniz, 30 AZN tutulacaq.", None), ("3 GB paket tarifinizi dəyişmir.", None)],
    lambda self, said, want: self.assertEqual(World("split", decision(reply=said)).say("Tarifim nədir?")["reply"], want or said))

class Page(unittest.TestCase):
    """The charge dialog and its words, read from the files the browser gets."""
    html, js, words = ((PUBLIC / p).read_text(encoding="utf-8") for p in ("index.html", "assets/app.js", "assets/i18n.js"))
    def test_every_period_of_the_dialog_is_understood(self):
        values = re.findall(r'name="period" value="([^"]*)"', self.html); self.assertEqual([charges.period(v) for v in values], ["gün", "həftə", "28 gün", "30 gün", "ay", None])
        for v in values: self.assertIn(f'"{v}"' if v else '"Bilmirəm"', self.words); self.assertTrue(not v or v.lower().replace("i̇", "i") + " " in self.words, v)
    def test_lost_answer_asks_to_check_first(self):
        for s in ("Bağlantı kəsildi, alışın nəticəsi hələ bəlli deyil. Təsdiqi təkrar göndərməyin, əvvəlcə nəticəni yoxlayın.", "Alışın nəticəsini yoxla", "Bağlantı kəsildi, cavab gəlmədi. İnterneti yoxlayıb yenidən göndərin."): self.assertIn(f'"{s}"', self.js); self.assertIn(f'"{s}": [', self.words)
        self.assertTrue(engine._RESULT.search(kb.fold("Alışın nəticəsini yoxla")))

# ---------------------------------------------------------------- the same on a real database
@unittest.skipUnless(os.getenv("TEST_DATABASE_URL"), "set TEST_DATABASE_URL to a scratch database with db/schema.sql")
class RealDatabase(unittest.TestCase):
    """Real SQL functions, real parallel connections; only the account service and the model are replaced."""
    @classmethod
    def setUpClass(cls): os.environ["DATABASE_URL"] = os.environ["TEST_DATABASE_URL"]
    def setUp(self):
        self.sid, self.w = "m_" + uuid.uuid4().hex, World("split", decision("offer", "NET-01"))
        for p in (mock.patch.object(account, "_call", self.w.call), mock.patch.object(db, "search_kb", lambda *a: []), mock.patch.object(rag, "embed", lambda *a: None), mock.patch.object(llm, "decide", self.w.decide), mock.patch.object(engine, "log", lambda *a, **k: None)):
            p.start(); self.addCleanup(p.stop)
    def say(self, rid, m, quote=None): return engine.handle("http://x", self.sid, rid, m, TOKEN, quote)
    def test_write_that_arrived_although_its_answer_was_lost(self):
        real = db.finish_turn
        def lost(*a): real(*a); raise db.Unavailable("x")
        with mock.patch.object(db, "finish_turn", lost): d = self.say("a", "3 GB al")
        self.assertEqual(picked(d), "NET-01"); self.assertTrue(self.say("b", "Bəli")["receipt"]); self.assertEqual(self.w.bought, 1)
    def test_write_repeated_by_the_connection_retry(self):
        real = db.finish_turn
        with mock.patch.object(db, "finish_turn", lambda *a: (real(*a), real(*a))[1]): d = self.say("a", "3 GB al")  # the second one returns false
        self.assertEqual(picked(d), "NET-01")
    def test_offer_that_was_never_written(self):
        with mock.patch.object(db, "finish_turn", side_effect=db.Unavailable("x")): self.assertIsNone(self.say("a", "3 GB al")["offer"])
        with db._connect() as c: c.execute("update hp.requests set claimed_at = now() - interval '1 minute' where session_id = %s", (self.sid,))
        self.w.model = decision("confirm", "NET-01"); self.say("b", "Bəli"); self.assertEqual(self.w.posts, [])
    def test_claim_taken_over_by_another_worker(self):
        real = db.finish_turn
        def late(sid, rid, owner, *a):
            with db._connect() as c: c.execute("update hp.requests set owner = 'other' where session_id = %s and request_id = %s", (sid, rid))
            return real(sid, rid, owner, *a)
        with mock.patch.object(db, "finish_turn", late): self.assertIsNone(self.say("a", "3 GB al")["offer"])
    def test_eight_parallel_confirmations_pay_once(self):
        d = self.say("a", "3 GB al"); q = d["offer"]["quote_request_id"]
        with ThreadPoolExecutor(8) as e: out = list(e.map(lambda n: self.say(f"y{n}", "Bəli, bu şərtlərlə aktiv et.", q), range(8)))
        self.assertEqual((self.w.bought, len(self.w.posts), sum(bool(x.get("receipt")) for x in out)), (1, 1, 1))
    def test_wrong_number_then_right_yes(self):
        self.say("a", "3 GB al"); self.w.model = decision("confirm", "NET-01"); d = self.say("b", "Bəli, 6 gün üçün"); self.assertEqual((self.w.bought, picked(d)), (0, "NET-01")); self.say("c", "Bəli"); self.assertEqual(self.w.bought, 1)

if __name__ == "__main__": unittest.main()
