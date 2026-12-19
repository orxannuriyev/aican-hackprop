"""Azerbaijani wording for everything that involves money. Amounts come only from the account and the rules."""
from .rules import PACKS, azn

def label(pack_id):
    p = PACKS[pack_id]
    return f"{p['gb']} GB əlavə internet paketi"

def offer(account, c):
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
        ids.append("HP-05")
    else:
        s += f"Məbləğ tam mobil balansınızdan tutulacaq: mobil balansdan {azn(c['mobile_q'])}, pulqabından 0,00 AZN. "
    return s + "Bu şərtlərlə paketi aktiv edim?", ids

def reminder(o):
    split = f"mobil balansdan {azn(o['mobile_q'])}, pulqabından {azn(o['wallet_q'])}"
    return (f"{label(o['pack_id'])} təklifi hələ qüvvədədir ({PACKS[o['pack_id']]['days']} gün, "
            f"{azn(PACKS[o['pack_id']]['price_q'])}, avtomatik yenilənir: {split}). Aktiv edim?")

def refusal(account, c, budget_q=None, had_offer=False):
    """Why this pack cannot be bought now. Nothing was charged in any of these cases."""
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
    if c["why"] == "budget":
        return (f"{price}. Bu, {azn(budget_q)} büdcənizdən {azn(c['short_q'])} çoxdur." + end
                + " Büdcəni və ya həcmi dəyişsəniz, yenidən hesablayaram.", [pid])
    if c["why"] == "no_wallet":
        return (f"Oldu, pulqabınıza toxunmuram. {price}. Mobil balansınızda isə {azn(account['mobile_q'])} var: "
                f"{azn(c['short_q'])} çatmır." + end + " Başqa paket və ya yeni şərt yazsanız, yenidən hesablayaram.", [pid, "HP-05"])
    if c["why"] == "wallet_cap":
        return (f"{price}. Mobil balansınızdan {azn(c['mobile_q'])} tutulsa, pulqabından {azn(c['wallet_q'])} lazımdır, siz isə ən çoxu "
                f"{azn(c['wallet_q'] - c['short_q'])} icazə vermisiniz. Bu şərtlə almaq mümkün deyil." + end + " Limiti dəyişmək və ya başqa paket seçmək istəyirsiniz?", [pid, "HP-05"])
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
CHANGED = "Təklifdən sonra hesabınızda dəyişiklik olub, ona görə köhnə şərtlərlə almadım. Yeni təklif belədir: "
EXPLICIT = "Səhv başa düşməmək üçün dəqiqləşdirim. "
NO_ACCOUNT = ("Hazırda hesabınızı oxuya bilmirəm, ona görə alışa keçmədim və pul tutulmadı. Bir azdan yenidən yazın. "
              "Problem qalsa, onlayn dəstəkdə “Operator” yazın.", ["SUP-01"])
