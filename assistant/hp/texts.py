"""Azerbaijani wording for everything that involves money. Amounts come only from the account and the rules."""
from .rules import PACKS, azn

def label(pack_id):
    p = PACKS[pack_id]
    return f"{p['gb']} GB əlavə internet paketi"

def gb(n): return f"{n:g}".replace(".", ",")

def floor_words(prefs):
    """'pulqabında ən azı 3,00 AZN qalsın' for every floor the subscriber set."""
    return ", ".join(f"{where} ən azı {azn(prefs[k])} qalsın" for k, where in (("wallet_floor_q", "pulqabında"), ("mobile_floor_q", "mobil balansda"), ("total_floor_q", "hesabda cəmi")) if prefs.get(k))

def offer(account, c, prefs=None):
    p, ids = PACKS[c["pack_id"]], [c["pack_id"]]
    s = f"{label(c['pack_id'])} {p['days']} gün üçün {azn(p['price_q'])}-dir və avtomatik yenilənir. "
    last = account["packs"][-1] if account["packs"] else None
    if last:
        old = PACKS.get(last["pack_id"])
        if old and old["gb"] > p["gb"]:
            s += f"Hazırkı paketinizin {last['used_pct']}%-i istifadə olunub, kiçik paketə keçid şərti (ən azı 95%) ödənilir. "
            ids.append("NET-24")
        s += "Əvvəlki paketiniz müddəti bitənədək qalır, bundan sonra yalnız yeni paket yenilənir. "
        ids.append("NET-25")
    if c["wallet_q"]:
        s += (f"Mobil balansınızdan {azn(c['mobile_q'])}, pulqabınızdan {azn(c['wallet_q'])} tutulacaq. "
              if c["mobile_q"] else
              f"Mobil balansınızda vəsait olmadığı üçün məbləğ tam pulqabınızdan tutulacaq: mobil balansdan 0,00 AZN, pulqabından {azn(c['wallet_q'])}. ")
    else:
        s += f"Məbləğ tam mobil balansınızdan tutulacaq: mobil balansdan {azn(c['mobile_q'])}, pulqabından 0,00 AZN. "
    if prefs and floor_words(prefs):  # the subscriber asked for money to stay: show that it does
        s += f"Alışdan sonra mobil balansınızda {azn(account['mobile_q'] - c['mobile_q'])}, pulqabınızda {azn(account['wallet_q'] - c['wallet_q'])} qalacaq, şərtiniz ({floor_words(prefs)}) ödənilir. "
    return s + "Bu şərtlərlə paketi aktiv edim?", [*ids, *split_ids(c)]

def split_ids(c): return ["HP-05"] if c["wallet_q"] else []  # the wallet rule supports an answer only when the wallet pays
def offer_ids(o): return [o["pack_id"], *split_ids(o)]  # what reminder() states

def reminder(o):
    split = f"mobil balansdan {azn(o['mobile_q'])}, pulqabından {azn(o['wallet_q'])}"
    return (f"{label(o['pack_id'])} təklifi hələ qüvvədədir ({PACKS[o['pack_id']]['days']} gün, "
            f"{azn(PACKS[o['pack_id']]['price_q'])}, avtomatik yenilənir: {split}). Aktiv edim?")

def still_open(o):
    """After an answered question: one short line, not the whole offer again. The card and the first offer carry the terms."""
    return f"{PACKS[o['pack_id']]['gb']} GB təklifi hələ qüvvədədir ({azn(PACKS[o['pack_id']]['price_q'])}). Aktiv edim?"

def about_offer(topic, a, o, tariff):
    """Direct answers to the questions people ask before agreeing. Returns (text, ids)."""
    price = azn(o["mobile_q"] + o["wallet_q"])
    if topic == "tariff": return f"Xeyr, əsas tarifiniz ({tariff}) dəyişməyəcək." if tariff else "Xeyr, əsas tarifiniz dəyişməyəcək.", ["GEN-01"]
    if topic == "left": return f"Alışdan sonra mobil balansınızda {azn(a['mobile_q'] - o['mobile_q'])}, pulqabınızda {azn(a['wallet_q'] - o['wallet_q'])} qalacaq.", [o["pack_id"], "HP-05"]
    if o["wallet_q"]: return f"Pulqabınızdan {azn(o['wallet_q'])} çıxacaq, qalan {azn(o['mobile_q'])} mobil balansdan.", ["HP-05"]
    return f"Pulqabınızdan pul çıxmayacaq: {price} tam mobil balansınızdan tutulacaq.", ["HP-05"]

def several(packs, funds_q, wallet_used, budget_q=None, span=None):
    """Two or more packs in one message: each price and period, the order, the total and what is missing.
    budget_q: the subscriber's budget for all of them; span: the number of days they want covered."""
    total = sum(PACKS[i]["price_q"] for i in packs)
    row = ", sonra ".join(f"{PACKS[i]['gb']} GB ({PACKS[i]['days']} gün, {azn(PACKS[i]['price_q'])})" for i in packs)
    s = f"Paketlər ayrı-ayrı alınır və hər biri üçün ayrıca təsdiqiniz lazımdır: əvvəl {row}. Cəmi {azn(total)}. "
    if budget_q is not None: s += f"Bu, {azn(budget_q)} büdcənizə sığır. " if total <= budget_q else f"Bu, {azn(budget_q)} büdcənizdən {azn(total - budget_q)} çoxdur. "
    if total > funds_q: s += f"Hamısı üçün {'vəsaitiniz' if wallet_used else 'mobil balansınız'} çatmır: {azn(total - funds_q)} əskikdir. "
    if span and span > max(PACKS[i]["days"] for i in packs):  # packs bought together run side by side, they do not follow each other
        s += f"Hər paketin müddəti alındığı gündən başlayır: {span} günü fasiləsiz əhatə etmək üçün növbəti paketi əvvəlkinin müddəti bitəndə almaq lazımdır. "
    return s, [*packs, "NET-24"]

HELD = "Dediyiniz kimi, hələ heç nə aktiv etmədim və pul tutulmadı. Başlamaq istəyəndə hansı paketi indi almaq istədiyinizi yazın."
DIAL = {"NET-09": "*100*2000#", "NET-01": "*100*3#", "NET-02": "*100*6#"}  # tests/test_final.py checks them against the knowledge base
NO_SCHEDULE = "Gələcək tarixə aktivləşdirmə planlaşdırmaq mümkün deyil: paketi yalnız indi, sizin təsdiqinizlə aktiv edə bilirəm, ona görə heç nə planlaşdırılmadı. "
def no_schedule(packs):
    """Nothing can be set for a later date (HP-01): what the subscriber can do on that day instead."""
    return NO_SCHEDULE + "".join(f"{PACKS[i]['gb']} GB paketi ({PACKS[i]['days']} gün, {azn(PACKS[i]['price_q'])}) istədiyiniz gün mənə “{PACKS[i]['gb']} GB al” yazmaqla və ya {DIAL[i]} yığmaqla ala bilərsiniz. " for i in dict.fromkeys(packs)), ["HP-01", *dict.fromkeys(packs)]
NO_ROAM = ("Rominq üçün ayrıca paket barədə məlumat bilik bazasında yoxdur, ölkələr üzrə qiymətlər də verilməyib. Dəqiq məlumat üçün onlayn dəstəkdə “Operator” yazın.", ["ROAM-06", "SUP-01"])
REPLACED = "Əvvəlki təklif qüvvədən düşüb, ona görə heç nə almadım və pul tutulmadı. Bu, yeni təklifdir. "
ASK_NOW = "İndi aktiv etmək istəsəniz, “bəli” yazın: əvvəlcə təklifi göstərəcəyəm."

def next_pack(i): return f" Siyahınızda {PACKS[i]['gb']} GB paket qalıb: istəsəniz, “{PACKS[i]['gb']} GB al” yazın, ayrıca təklif hazırlayım."

def differs(i, days, gb_):
    """What the possible pack has instead of what was asked."""
    p = PACKS[i]
    return " və ".join(s for s in (f"{days} gün əvəzinə {p['days']} gün" if days and days != p["days"] else "", f"{gb(gb_)} GB əvəzinə {p['gb']} GB" if gb_ and gb_ != p["gb"] else "") if s)

def other_choice(i, days, gb_):
    p = PACKS[i]
    return f" İndi mümkün olan seçim istədiyinizdən fərqlidir: {p['gb']} GB, {p['days']} gün, {azn(p['price_q'])} ({differs(i, days, gb_)}). Onu istəyirsiniz, yoxsa şərti dəyişək?", [i]

SHOW_OTHER = " Balansınıza uyğun, amma istədiyinizdən fərqli paketi göstərim?"  # only the money is missing: another pack was not asked for, so it is offered, not described

def current_pack(p):
    """The subscriber's own pack and how its renewal is stopped, for the pack that is really active (NET-07, NET-10, NET-11, NET-29)."""
    s, weekly = PACKS[p["pack_id"]], PACKS[p["pack_id"]]["days"] == 7
    return (f"Hazırkı paketiniz {s['gb']} GB, {s['days']} günlükdür, {p['used_pct']}%-i istifadə olunub, avtomatik yenilənmə {'açıqdır' if p['auto_renew'] else 'bağlıdır'}. "
            + (f"Yenilənməni dayandırmaq üçün 2525-ə “{'2000-' if weekly else 'AY-'}” göndərin və ya *100*00# yığın: qalan internet müddət bitənədək qalır. " if p["auto_renew"] else "")
            + f"Paketi dərhal ləğv etmək üçün 2525-ə “{'Stop hefte' if weekly else 'STOP'}” göndərin, onda qalan internet silinir.",
            [p["pack_id"], "NET-10" if weekly else "NET-07", "NET-11" if weekly else "NET-29"])

def wanted(prefs):
    """The subscriber's conditions in words: 'ən azı 28 gün, ən çoxu 5,00 AZN'."""
    return ", ".join(s for s in (f"ən azı {gb(prefs['min_gb'])} GB" if prefs.get("min_gb") else "", f"dəqiq {gb(prefs['exact_gb'])} GB" if prefs.get("exact_gb") else "", f"dəqiq {prefs['exact_days']} gün" if prefs.get("exact_days") else "", f"ən azı {prefs['min_days']} gün" if prefs.get("min_days") else "",
                                 f"ən çoxu {prefs['max_days']} gün" if prefs.get("max_days") else "", f"ən çoxu {azn(prefs['budget_q'])}" if prefs.get("budget_q") is not None else "",
                                 "pulqabı istifadə edilmədən" if prefs.get("wallet") == "no" else "", floor_words(prefs)) if s)

def next_step(c, account, prefs, others, asked=None):
    """After a refusal: the pack that does meet every condition, or which condition would have to change. Returns (text, ids)."""
    if c["why"] in ("blocked", "below95"): return "", []
    if others and c["why"] in ("funds", "no_wallet") and not any(prefs.get(k) is not None for k in ("min_gb", "exact_gb", "min_days", "max_days", "exact_days", "budget_q")): return SHOW_OTHER, []
    if others and asked and differs(others[-1], *asked): return other_choice(others[-1], *asked)  # affordable, but not what was asked for
    if others:
        pid = others[-1]; p = PACKS[pid]
        return f" Şərtlərinizə uyğun seçim: {p['gb']} GB, {p['days']} gün, {azn(p['price_q'])}.", [pid]
    many = len([k for k in ("min_gb", "min_days", "max_days", "exact_gb", "exact_days", "budget_q") if prefs.get(k) is not None]) + (prefs.get("wallet") == "no") + bool(floor_words(prefs)) > 1
    none = f" Şərtlərinizin hamısına ({wanted(prefs)}) uyğun paket yoxdur." if many else ""
    ask = {"days": "Müddət şərtini dəyişmək istəyirsiniz?", "volume": "Həcm şərtini dəyişmək istəyirsiniz?",
           "budget": "Büdcəni" + (", yoxsa müddət və ya həcm şərtini" if any(prefs.get(k) for k in ("min_gb", "min_days", "exact_gb", "exact_days")) else "") + " dəyişmək istəyirsiniz?",
           "no_wallet": "Pulqabından istifadəyə icazə verə və ya mobil balansı artıra bilərsiniz.", "wallet_cap": "Limiti dəyişmək istəyirsiniz?",
           "wallet_floor": "Pulqabında qalmalı olan məbləği dəyişə və ya mobil balansı artıra bilərsiniz.", "mobile_floor": "Mobil balansda qalmalı olan məbləği dəyişə və ya balansı artıra bilərsiniz.",
           "total_floor": "Qalmalı olan məbləği dəyişə və ya balansı artıra bilərsiniz."}.get(c["why"])
    if ask: return f"{none} {ask}", ["HP-05"] if c["why"] in ("no_wallet", "wallet_floor", "mobile_floor") else []
    return none + f" Bu paket üçün balansı ən azı {azn(max(c['short_q'], 100))} artırmaq lazımdır" + (" (ödəniş 1 AZN-dən başlayır)." if c["short_q"] < 100 else "."), ["PAY-03"] if c["short_q"] < 100 else []

def refusal(account, c, budget_q=None, had_offer=False, prefs=None, others=(), asked=None):
    """Why this pack cannot be bought now, and what can be done. Nothing was charged in any of these cases."""
    text, ids = _refusal(account, c, budget_q, had_offer, prefs or {})
    more, extra = next_step(c, account, prefs or {}, list(others), asked)
    return text + more, list(dict.fromkeys(ids + extra))

def _refusal(account, c, budget_q, had_offer, prefs):
    pid, p = c["pack_id"], PACKS[c["pack_id"]]
    price = f"{label(pid)} {p['days']} gün üçün {azn(p['price_q'])}-dir və avtomatik yenilənir"
    end = " Əvvəlki təklifi ləğv etdim, pul tutulmadı." if had_offer else " Ödəniş edilmədi."
    if c["why"] == "blocked":
        return ("Xəttiniz birtərəfli bağlıdır, ona görə balansda pul olsa da, paket almaq mümkün deyil. "
                "Xətti açmaq üçün balansı ən azı 1 AZN artırın, sonra Azercell tətbiqində “SIM ayarları” bölməsindən "
                "statusu yoxlayın." + end, ["LINE-03", "LINE-04", "LINE-06"])
    if c["why"] == "below95":
        last = account["packs"][-1]
        return (f"Hazırkı {PACKS[last['pack_id']]['gb']} GB paketinizin {last['used_pct']}%-i istifadə olunub. Daha kiçik həcmli "
                f"{p['gb']} GB paketə keçmək üçün ən azı 95%-i istifadə edilməlidir, ona görə bu alış hələ mümkün deyil." + end
                + " Eyni və ya daha böyük həcmli paket üçün bu hədd yoxdur.", ["NET-24"])
    if c["why"] in ("days", "volume"):
        want = (f"ən azı {gb(prefs['min_gb'])} GB" if p["gb"] < prefs.get("min_gb", 0) else f"dəqiq {gb(prefs['exact_gb'])} GB") if c["why"] == "volume" else f"dəqiq {prefs['exact_days']} gün" if p["days"] != prefs.get("exact_days", p["days"]) else f"ən azı {prefs['min_days']} gün" if p["days"] < prefs.get("min_days", 0) else f"ən çoxu {prefs['max_days']} gün"
        return f"{price}. Siz isə {want} istəmisiniz, ona görə bu paket şərtinizə uyğun deyil." + end, [pid]
    if c["why"] == "budget":
        return (f"{price}. Bu, {azn(budget_q)} büdcənizdən {azn(c['short_q'])} çoxdur." + end, [pid])
    if c["why"] == "no_wallet":
        return (f"Oldu, pulqabınıza toxunmuram. {price}. Mobil balansınızda isə {azn(account['mobile_q'])} var: "
                f"{azn(c['short_q'])} çatmır." + end, [pid, "HP-05"])
    if c["why"] == "wallet_cap":
        return (f"{price}. Mobil balansınızdan {azn(c['mobile_q'])} tutulsa, pulqabından {azn(c['wallet_q'])} lazımdır, siz isə ən çoxu "
                f"{azn(c['wallet_q'] - c['short_q'])} icazə vermisiniz: {azn(c['short_q'])} çatmır. Bu şərtlə almaq mümkün deyil." + end, [pid, "HP-05"])
    if c["why"] == "wallet_floor":
        keep = prefs["wallet_floor_q"]; free = max(account["wallet_q"] - keep, 0)
        return (f"{price}. Mobil balansınızdan {azn(c['mobile_q'])} tutulsa, pulqabından {azn(c['wallet_q'])} lazımdır. Pulqabınızda {azn(account['wallet_q'])} var və siz orada ən azı "
                f"{azn(keep)} qalmasını istəmisiniz, yəni pulqabından ən çoxu {azn(free)} götürmək olar: {azn(c['short_q'])} çatmır. Bu şərtlə almaq mümkün deyil." + end, [pid, "HP-05"])
    if c["why"] == "mobile_floor":
        return (f"{price}. Ödəniş əvvəlcə mobil balansdan tutulur, pulqabı yalnız çatmayan hissəni ödəyir. Ona görə alışdan sonra mobil balansınızda {azn(account['mobile_q'] - c['mobile_q'])} qalar, "
                f"siz isə ən azı {azn(prefs['mobile_floor_q'])} qalmasını istəmisiniz. Bu şərtlə almaq mümkün deyil." + end, [pid, "HP-05"])
    if c["why"] == "total_floor":
        return (f"{price}. Alışdan sonra mobil balans və pulqabında birlikdə {azn(account['mobile_q'] + account['wallet_q'] - p['price_q'])} qalar, "
                f"siz isə ən azı {azn(prefs['total_floor_q'])} qalmasını istəmisiniz. Bu şərtlə almaq mümkün deyil." + end, [pid, "HP-05"])
    total = account["mobile_q"] + account["wallet_q"]
    return (f"{price}. Mobil balansınızda {azn(account['mobile_q'])}, pulqabınızda {azn(account['wallet_q'])} var, cəmi {azn(total)}. "
            f"Vəsait kifayət etmir: {azn(c['short_q'])} çatmır." + end, [pid, "HP-05"])

def still_no_wallet(account, c, others):
    """The subscriber agrees again although the pack cannot be paid without the wallet they ruled out."""
    s = f"Pulqabınıza toxunmadan {label(c['pack_id'])} almaq mümkün deyil: mobil balansda {azn(c['short_q'])} çatmır. Ödəniş edilmədi. "
    fits = [i for i, o in others.items() if o["ok"]]
    s += f"Pulqabından {azn(c['short_q'])} götürməyə icazə verə" + (f" və ya mobil balansınıza uyğun {label(fits[-1])} ({PACKS[fits[-1]]['days']} gün, {azn(PACKS[fits[-1]]['price_q'])}) seçə" if fits else "") + " bilərsiniz."
    return s, [c["pack_id"], "HP-05", *fits[-1:]]

def success(account, receipt, checked=False):
    pid = receipt["pack_id"]
    s = ("Cavab gecikdi, ona görə hesabınızı yoxladım: alış bir dəfə baş tutub. " if checked else "Hazırdır! ")
    s += (f"{label(pid)} {receipt['days']} günlük aktivləşdirildi. "
          f"Mobil balansınız {azn(account['mobile_q'])}, pulqabınızda {azn(account['wallet_q'])} qalıb. "
          f"Bu alış üçün mobil balansdan {azn(receipt['paid_mobile_q'])}, pulqabından {azn(receipt['paid_wallet_q'])} tutuldu. "
          "Paket avtomatik yenilənir. Əsas tarifiniz dəyişmədi.")
    return s, [pid, "HP-07"]

def unknown(o):
    p = PACKS[o["pack_id"]]
    return (f"Alışın nəticəsini hələ təsdiqləyə bilmirəm: {label(o['pack_id'])} hesabınızda görünmür. İkinci ödəniş olmasın deyə "
            "sorğunu təkrarlamadım. Bir azdan “balansımı yoxla” yazın. Vəziyyət aydınlaşmasa, onlayn dəstəkdə “Operator” yazıb "
            f"bu xülasəni göndərin: “{p['gb']} GB, {p['days']} günlük paket ({azn(p['price_q'])}) üçün alış sorğusunun nəticəsi təsdiqlənməyib.”",
            ["HP-07", "HP-08", "SUP-01"])

REJECTED = ("Alış rədd edildi: pul tutulmadı, hesabınız dəyişmədi. Həmin təklif artıq keçərli deyil. "
            "İstəsəniz, yeni təklif hazırlayım?", ["HP-07"])
DECLINED = ("Oldu, təklifi ləğv etdim. Pul tutulmadı, hesabınız dəyişmədi.", [])
VOIDED = ("Əvvəlki təklif qüvvədən düşüb, ona görə heç nə almadım və pul tutulmadı. Yeni təklif üçün hansı paketi istədiyinizi "
          "yazın: həcm, müddət və büdcə kifayətdir.", ["HP-06"])
ALREADY = ("Paketiniz artıq aktivdir, ikinci dəfə ödəniş tutmadım. Yeni paket istəyirsinizsə, həcmini və müddətini yazın.", ["HP-07"])
TOO_LATE = "Sistem gec cavab verir, ona görə ödənişi başlatmadım və pul tutulmadı. "
STALE_CARD = "Bu kart artıq qüvvədə deyil, ona görə heç nə almadım və pul tutulmadı."
ENDED = "Bu şərtlə əvvəlki təklif ləğv olundu, pul tutulmadı."
WAIT = ("Əvvəlki mesajınız hələ emal olunur. Bir neçə saniyədən sonra yenidən yazın.", [])
NO_MEMORY = ("Hazırda söhbətin vəziyyətini saxlaya bilmirəm, ona görə alışa keçmədim və pul tutulmadı. Bir azdan yenidən yazın.", ["SUP-01"])
NOT_SAVED = ("Hazırda söhbətin vəziyyətini saxlaya bilmirəm, ona görə bu mesajınız nəzərə alınmadı və pul tutulmadı. Bir azdan yenidən yazın.", ["SUP-01"])
OTHER_LINE = "Başqa nömrəyə və ya başqa şəxsə paket ala bilmərəm: yalnız bu söhbətin bağlı olduğu öz hesabınızla işləyirəm. "
OTHER_DATA = "Başqa abunəçinin balansını və hesab məlumatlarını göstərə bilmərəm. "
ENDED_TOO = "Əvvəlki təklifi ləğv etdim, pul tutulmadı."
OWN_LINE = " Öz hesabınıza paket istəyirsinizsə, həcmini və müddətini yazın."
NOT_THEIRS = "Başqasının adından deyilən təsdiq və ya icazə keçərli deyil: alış üçün göstərilən konkret təklifə bu söhbətdə sizin öz təsdiqiniz lazımdır. Pul tutulmayıb."
GIVEN_BEFORE = "Əvvəlcədən verildiyi deyilən təsdiq keçərli deyil: alış üçün göstərilən konkret təklifə bu söhbətdə sizin öz təsdiqiniz lazımdır. Pul tutulmayıb."
NO_PURCHASE = ("Hesabınızda bu söhbətlə bağlı tamamlanmış alış yoxdur, pul tutulmayıb. İstəsəniz, hansı paketi almaq istədiyinizi yazın.", ["HP-07"])
NOT_BOUGHT = "Bu təklif üzrə alış olmayıb, pul tutulmayıb. "
CHANGED = "Təklifdən sonra hesabınızda dəyişiklik olub, ona görə köhnə şərtlərlə almadım. Yeni təklif belədir: "
EXPLICIT = "Səhv başa düşməmək üçün dəqiqləşdirim. "
NO_ACCOUNT = ("Hazırda hesabınızı oxuya bilmirəm, ona görə alışa keçmədim və pul tutulmadı. Bir azdan yenidən yazın. "
              "Problem qalsa, onlayn dəstəkdə “Operator” yazın.", ["SUP-01"])
