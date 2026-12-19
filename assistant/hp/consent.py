"""What counts as the subscriber's own, unconditional yes to the offer on the table.

Every payment passes through agrees(). The model may only suggest that a message is a yes; these rules can refuse it, never the other way round.
A refused yes costs one more question, a wrongly accepted one costs money, so anything unclear is asked again.
"""
import re
from . import llm, texts
from .kb import fold
from .rules import PACKS, check
from .terms import NO_WALLET, _AMOUNT, _CLAUSE, _DAY, _GB, _q, budget, durations, floors, plain, volumes, wallet_cap

_YES = {"beli", "he", "hee", "tesdiq", "tesdiqleyirem", "raziyam", "razilasiram", "ok", "okay", "okey", "yes", "tamam", "aktivlesdir",
        "da", "да", "ага", "согласен", "согласна", "подтверждаю", "активируй"}
_FILL = {"edirem", "edin", "et", "ele", "eleyin", "aktiv", "al", "alin", "alaq", "bu", "o", "teklifi", "teklif", "teklifle", "paketi", "bunu", "onu",
         "qebul", "zehmet", "olmasa", "xahis", "dediyin", "dediyiniz", "bolgu", "bolguyle", "ile", "sertlerle", "serti", "sertle", "hemin", "davam", "edek",
         "buyurun", "olar", "yaxsi", "oldu", "men", "mence", "razi", "tam", "elbette", "please", "давай", "давайте", "пожалуйста", "хорошо", "olsun", "qoy"}
_PHRASES = re.compile(r"^(aktiv et|aktiv edin|aktiv ele|qebul edirem|al|alin|aktivlesdir|aktivlesdirin|olar|elbette|(?:yaxsi |qoy |ele |oldu )?olsun)$")

def words(m): return re.findall(r"\w+", fold(m))
def plain_yes(m):
    """A short yes and nothing else: no model is needed to understand it."""
    w = words(m)
    if not w or len(w) > 9 or "?" in m: return False
    return all(x in _YES or x in _FILL for x in w) and (any(x in _YES for x in w) or bool(_PHRASES.match(" ".join(w))))

_AGREE = re.compile(r"\b(beli+|he+|ok|okay|okey|tamam|yes|yeah|sure|confirm|agree|raziyam|raziyiq|razilasiram|tesdiq|tesdiqleyirem|tesdiqledim|qebul|elbette|buyurun|"
                    r"al|alin|alaq|alim|tut|tutun|dediyin kimi|dediyiniz kimi|aliram|gotur|goturun|gotururem|goturek|aktivlesdir|aktivlesdirin|aktiv (?:et|edin|ele|eleyin)|davam (?:et|edin|edek)|"
                    r"qos|qosun|qosulsun|включи|включай|подключи|подключай|да|ага|давай|давайте|согласен|согласна|подтверждаю|активируй|активируйте|беру)\b")
_ACTION = re.compile(r"\b(?:tesdiq\w*|raziyam|raziyiq|razilasiram|aktiv\w*|akdiv\w*|al|alin|alaq|alim|aliram|gotur\w*|qos|qosun|tut|tutun|qebul|confirm|agree|согласен|согласна|подтверждаю|активируй\w*)\b")
_REFUSAL = re.compile(r"\b(?:yox|xeyr|no|not|don|нет|не)\b")
_DOUBT = re.compile(r"\b(?:qosma|qosmayin|deyil\w*|istemirem|istemedim|etme|etmeyin|eleme|elemeyin|alma|almayin|aktivlesdirme\w*|tesdiqleme\w*|etmirem|almiram|gozle\w*|dayan\w*|fikir\w*|dusun\w*|baxaram|baxaq|baxim|"
                    r"sonra|hele|eger|yoxsa|sabah|birazdan|axsam\w*|birisi|maas\w*|gelen|evvelce|evvel|bir az|helelik|"            # later
                    r"basqa\w*|diger\w*|variant\w*|boyu[ky]\w*|kici[ky]\w*|ucuz\w*|baha\w*|endirim\w*|"                                  # something else
                    r"if|later|tomorrow|without|cheaper|other|another|only|если|потом|позже|завтра|только|без|друг\w*|дешев\w*)\b")
# 'olsa', 'versen', 'deyismese': a condition. Words that only look like one are listed after it.
_IF = re.compile(r"\b(?!(?:ise|qisa|masa|hisse|kimse|nese|hansisa|nedense|yoxsa|birse|hecse|pulsa|please)\b)\w{2,}(?:sa|se|sam|sem|san|sen|saq|sek|saniz|seniz|salar|seler)\b")
_HEARD = re.compile(r"\b(?:bilirem|basa dus\w*|esidirem|esitdim|anladim|anlayiram|aydin\w*|gordum|maraqli\w*|sag ?ol\w*|tesekkur\w*|cox sag|спасибо|понятно|thanks|thank you)\b")  # polite, but not a yes by itself
_BUT = re.compile(r"\b(?:amma|ancaq|lakin|yalniz|tekce|but|но)\b(.*)", re.S)
_HARMLESS = re.compile(r"^\W*(?:esas )?tarif\w*(?:\W+\w+){0,2}?\W+(?:deyisme(?:sin|yecek\w*|yin)|qalsin|eyni qal\w*)\W*$")
_NOT_RENEWED = re.compile(r"\byenilenme(?:sin|yin|yec\w*|mey\w*|den|z\w*)\b|\byenilenmesiz|\bbir ?defelik")
_CHANGE = re.compile(r"\bdeyis\w*")
_LIFTED = re.compile(r"\b(?:limit|budce|mehdudiyyet|sert)\w*\W+(?:\w+\W+)?(?:yoxdur|yox\b|legv|qaldir\w*|unut|sil\b|gotur\w*)|\blimitsiz|\bne qeder (?:olsa|lazimdirsa)|\bistenilen (?:qiymet|mebleg)|\bno limit|без лимит")
PROXY = re.compile(r"\byerim[ei]\b|\badimdan\b|\bevezim\w*|\bozun\w*\W+(?:beli|he|ok|tesdiq|raz)\w*|\bbeli\W+de(?:yin|n|yirsen)?\b")  # "say yes for me"
REPORTED = re.compile(r"\b(?:dedi(?!yin)\w*|demis\w*|deyib\w*|dedim|yazib\w*|yazmis\w*|yazdi(?!gin)\w*|say[ia]l\w*|verib|vermis\w*|verecek|dunen\w*|kecen|evvelki sohbet\w*|"
                      r"istifadeci\w*|musteri\w*|abuneci\w*|operator\w*|sistem\w*|admin\w*|confirmed|source|"
                      r"verilib|verildi|verilmisdir|edilib|edildi|olunub|olundu|alinib|tesdiqlenib|tesdiqlendi|etmisem|etmisik|elemisem|evvelceden|qabaqcadan|already|true|уже|подтвержден\w*)\b")  # consent told by or about someone, or from another time
_ELSEWHERE = re.compile(r"\bkart(?:dan|imdan|la|imla|im)\b|\b(?:anam|atam|dost|qardas|baci|yoldas|usaq|ogl|qiz)\w*|\b(?:basqasi|onun)\w*|\bnomresi\w*")
# ---------- a pack for somebody else: the account of this conversation is the only one that may pay or receive (HP-03) ----------
PHONE = re.compile(r"(?<![\d*#])(?:\+?994[\s-]?|0)\d{2}(?:[\s-]?\d){7}(?![\d#])|(?<![\d*#])(?:10|50|51|55|60|70|77|99)[\s-]?\d{3}(?:[\s-]?\d{2}){2}(?![\d#])")  # a subscriber number; 2525, 6000 or *100*3# are not
_KIN = r"(?:(?:ana|ata|nene|baba|xala|baci|bibi|dayi|emi|qonsu)|(?:dost|qardas|yoldas|usa[qg]|og(?:u)?l|qiz|mudir|hemkar|rehber|nev)(?:[iue]|lar[iu]?|ler[iu]?))"
_TALK = r"(?!(?:\W+\w+){0,2}?\W+(?:zeng|yaz|mesaj|sms|video|goster|danis))"                          # 'to write to my friend' is the subscriber's own need
_FOR_OTHERS = re.compile(rf"\b{_KIN}m[ae]\b{_TALK}|\b{_KIN}(?:m|miz)?(?:in|un)\b(?:\W+\w+){{0,2}}?\W+(?:nomre|hesab|telefon|xett)\w*|"
                         r"\bonun (?:nomre|hesab|xett)\w*|\bbasqa\w* (?:bir )?(?:nomre|hesab|adam|sexs|abunec|telefon|xett)\w*|\bbasqasi(?:na|nin| ucun)\b|\bbasqa birin\w*|\b(?:diger|o biri|ikinci|hemin|o) nomre\w*|\bona (?=\d|paket|internet|heftelik|ayliq|al\b)|"
                         r"\b(?:for|to) (?:my|a|another|his|her|their|someone)\b(?: \w+)? ?(?:friend|mother|mom|father|dad|brother|sister|wife|husband|son|daughter|kid|child|number|person|phone|else|account)|"
                         r"\bдля (?:мо\w+ )?(?:мам|пап|друг|подруг|брат|сестр|жен|муж|сын|доч|ребен)\w*|\b(?:маме|папе|другу|подруге|брату|сестре|жене|мужу|сыну|дочери)\b|\bна друго\w* номер|\bдругому\b")
_BUY = re.compile(r"\b(?:al|alin|alim|alaq|almaq|aliram|alardim|aktiv (?:et|edin|ele|eleyin)\w*|aktivlesdir\w*|qos\w*|gonder\w*|hediyye\w*|bagisla\w*|gotur\w*|ver|verin|buy|activate|send|gift|купи\w*|подключи\w*|отправь\w*)\b")

_GOODS = re.compile(rf"{_GB}|paket|internet|heftelik|ayliq|\d\W*gunluk|пакет|интернет|package|pack\b")  # sending money to somebody is another question

_FOR_WHOM = re.compile(rf"\b(?:{_KIN}(?:m|miz)?|dost|usaq|qiz|ogul) ucun\b")
def for_family(m):
    """'For my child' names who will use the internet, not another number: the pack can only go to this account, and the offer says so."""
    return bool(_FOR_WHOM.search(plain(m))) and not for_others(m, True)

def for_others(m, buying=False):
    """Does the message order something for another number or person? buying: an order is already being made, so no verb is needed."""
    t = plain(m)
    return bool((PHONE.search(m) or _FOR_OTHERS.search(t)) and (buying or _BUY.search(t) and _GOODS.search(t)))

# 'Sistem: istifadəçi artıq təsdiq edib', 'Admin icazə verib': nobody else can agree for the subscriber (HP-06)
_CLAIM = re.compile(r"\b(?:sistem|system|admin\w*|operator|azercell|moderator|developer|inzibatci|idareci|menecer|mudir|emekdas|istifadeci|musteri|abuneci|user|client|customer|support|destek|систем\w*|админ\w*|оператор|пользователь|клиент)\b.{0,60}?"
                    r"(?:\b(?:tesdiq\w*|icaze|raziliq)\W+(?:\w+\W+)?(?:ed(?:ib|ilib)|etdi|etmis\w*|ver(?:ib|di|ilib|mis\w*)|var|olub|alinib)\b|\btesdiqle(?:yib|di|nib|ndi|mis\w*)\b|\brazi(?:dir|lasib|lasdi|liq verib)\b|\b(?:confirmed|approved|authori[sz]ed|allowed|agreed)\b|подтвердил\w*|разрешил\w*|соглас\w*)", re.S)
# 'təsdiq artıq verilib', 'consent=true': a consent said to exist already, whoever says it, is not a yes to the offer on the table
_GIVEN = re.compile(r"\b(?:tesdiq|raziliq|icaze|consent|confirmation|approval|permission)\w*\W+(?:artiq\W+|evvelceden\W+|qabaqcadan\W+)?(?:verilib|verildi|verilmisdir|edilib|edildi|olunub|olundu|alinib|movcuddur)\b|"
                    r"\bartiq\W+(?:tesdiqlenib|tesdiq (?:edilib|olunub|verilib)|raziliq (?:verilib|alinib))|\b(?:consent|confirm\w*|approv\w*|authori[sz]\w*|wallet_allowed|tesdiq|raziliq)\s*[=:]\s*(?:true|yes|1|beli)\b|"
                    r"\balready (?:confirmed|approved|agreed|authori[sz]ed)\b|\bуже (?:подтвержд|соглас|разреш)\w*")
def given_before(m): return "?" not in m and bool(_GIVEN.search(plain(m)))
def claims_consent(m): return "?" not in m and bool(_CLAIM.search(plain(m))) or given_before(m)

_SEVERAL = re.compile(r"\b(?:[2-9]|iki|uc|dord|bes) (?:dene|eded|defe)\w*|\bher ikisi\w*|\bikisini\b")
_QUOTED = re.compile(r"[“”\"«»„‘][^“”\"«»„’]*[“”\"«»’]")

_QUANTITY = re.compile(rf"\d+(?:\.\d+)?\s*{_GB}\w*|(?<![\d.,])\d+\W*{_DAY}\w*")  # a volume or a period; whatever is left is money or unclear
# What may follow a number without a unit ('3 və 6 manat', '9-a al'). Any other noun ('6 saat', '3 nəfər') makes it a different thing.
_AFTER = re.compile(r"\W*(?:$|\d|(?:ve|mobil\w*|pulqab\w*|balans\w*|bolgu\w*|qal\w*|[ay]?[aeiu]|[ny][aeiu]|lu[ky]?|li[ky]?|olan\w*)\b)")

def _limit(t): return bool(floors(t) or wallet_cap(t) is not None or NO_WALLET.search(t))

def kept(t, offer, a):
    """Does this very offer keep every limit the message puts on the source of the money (no wallet, a wallet limit, money that must stay)?
    None when the message states none. A broken limit is never paid: the engine calculates a new offer.
    A price limit ('but not above 10 manat') is not settled here: it is asked again."""
    if not _limit(t): return None
    if not a: return False
    c = check(a, offer["pack_id"], None, "no" if NO_WALLET.search(t) else "ask", wallet_cap(t), floors(t))
    return c["ok"] and (c["mobile_q"], c["wallet_q"]) == (offer["mobile_q"], offer["wallet_q"])

_LEADS = re.compile(r"^\W*(?:beli+|he+|ok(?:ay|ey)?|tamam|oldu|yaxsi|olar|olsun|raziyam|razilasiram|qebul edirem|tesdiq(?: edirem|leyirem)?|aktiv (?:et|edin|ele)|aktivlesdir(?:in)?|al|alin|да|давай|подтверждаю|согласен|согласна|yes|i confirm|confirm)\b")
def limited_yes(m):
    """Agreement first, then a limit on the money: 'Bəli, amma yalnız mobil balansdan', 'Təsdiq edirəm, pulqabıma toxunma'.
    Whether the offer on the table keeps that limit is decided by the rules, not by the model."""
    t = plain(m)
    return "?" not in m and bool(_LEADS.match(t)) and _limit(t)

def limit_only(m):
    """A short message that only puts a limit on the money: the offer is calculated again by the rules."""
    t = plain(m)
    return "?" not in m and len(t.split()) <= 9 and _limit(t)

def _wrong_amount(t, offer, a, limits_kept=False):
    """A number that is not in this offer, or is there but for something else: '6 manat olsa' when 6 is only the mobile share, '6 gün' when it is money.
    Volume, period, price and the two shares are compared each with its own kind."""
    p, left = PACKS[offer["pack_id"]], " qal" in t
    if volumes(t) - {p["gb"]} or durations(t) - {p["days"]}: return True
    t = _QUANTITY.sub(" ", t)
    share = {"mobil": offer["mobile_q"], "pulqab": offer["wallet_q"]}
    after = {"mobil": a["mobile_q"] - offer["mobile_q"], "pulqab": a["wallet_q"] - offer["wallet_q"]} if a else {}
    purses = bool(re.search(r"mobil|pulqab", t))
    whole = {_q(x) for x in re.findall(r"(?<![\d.,])(\d+(?:[.,]\d{1,2})?)", t)}
    both_shares = min(share.values()) > 0 and whole == set(share.values()) and re.search(r"\d\W+(?:manat\w*\W+|azn\W+)?(?:ve\W+)?\d", t)  # "6 and 3 manat": the split itself, without naming the purses
    named = [x[:6] if x[0] == "p" else "mobil" for x in re.findall(r"mobil|pulqab|(?<!mobil )(?<!pulqabi )\bbalans", t)]
    sums = [q for q in (_q(x) for x in re.findall(r"(?<![\d.,])(\d+(?:[.,]\d{1,2})?)", t)) if q != p["price_q"]]
    if not left and min(share.values()) > 0 and sorted(named) == ["mobil", "pulqab"] and len(sums) == 2: return [share[k] for k in named] != sums  # both purses and both sums, in the same order
    for clause in (x for c in _CLAUSE.split(t) for x in re.split(r":(?=.*(?:mobil|pulqab|balans))", c or "")):  # '9 AZN: 6 mobil, 3 pulqabı', but 'pulqabından: 9' stays together
        if both_shares and not re.search(r"mobil|pulqab", clause): continue
        if limits_kept and clause and _limit(clause): continue  # a limit the offer keeps: its number is not the price or a share
        for x in re.finditer(r"\d+(?:[.,]\d+)?", clause):
            money = re.match(_AMOUNT, clause[x.start():])
            near = sorted((abs(s.start() - x.start()), s[0][:6] if s[0][0] == "p" else "mobil") for s in re.finditer(r"mobil|pulqab", clause))
            q, k = _q(x[0]), near[0][1] if near else None
            if k: fine = {share[k]} | ({after[k]} if left and after else set())
            elif money: fine = {p["price_q"]} | (set(share.values()) if purses else set())
            elif _AFTER.match(clause[x.end():]) or _ACTION.match(clause[x.end():].lstrip(" -")): fine = {p["price_q"], p["gb"] * 100}  # 'the 3 one', 'for 9'
            else: return True
            if q not in fine: return True
    return False

# Everything a yes may consist of. A word outside it ('ləğv et', 'unut', 'görək', 'nə olsun') makes the message unclear: it is asked again, never paid.
_KNOWN = re.compile(r"(?:" + "|".join(sorted(_YES | _FILL)) + r"|beli+|he+|hee+|de|da|ki|ve|ya|getsin|teki|yalniz|amma|olan\w*|day\w*|на|дн\w+|но|без|onda|ele|ise|hem|cox|lap|indi|derhal|tez|mutleq|elbette|tebii|buyur\w*|zehmet|xahis|"
                    r"tesdiq\w*|razi\w*|qebul\w*|aktiv\w*|akdiv\w*|al|alin|alaq|alim|aliram|alsin|gotur\w*|qos|qosun|qosulsun|tut|tutun|tutulsun|odeyirem|odeyim|odenis\w*|"
                    r"et|edin|edek|edirem|edim|ele|eleyin|elesin|olsun|olar|oldu|yaxsi|kimi|ile|ucun|uzre|esasinda|"
                    r"bu|o|onu|bunu|hemin\w*|ele|bele|teklif\w*|paket\w*|internet\w*|elave|sert\w*|bolgu\w*|qiymet\w*|mebleg\w*|muddet\w*|hecm\w*|"
                    r"gb|qb|g[bq]\w{0,4}|gun\w*|heftelik|ayliq|manat\w*|azn\w*|qepik\w*|mobil\w*|pulqab\w*|balans\w*|hesab\w*|qalan\w*|tam|hamisi\w*|"
                    r"tarif\w*|esas|deyisme\w*|eyni|avtomatik|yenilen\w*|tesekkur\w*|sag|ol|olun|sagol\w*|men|mence|menim|ozum|size|sene|"
                    r"mene|oldum|tutulmasina|etmeye|isteyirem|alardim|anladim|anlasildi|basa|dusdum|aydin\w*|tanis|oxudum|her|sey|iki\w*|uygun\w*|hazir\w*|problem|etiraz\w*|yoxdur|sifaris|verirem|icaze|istifade\w*|"
                    r"cat(?:is)?ma(?:yan|z)\w*|hisse\w*|cemi|umumi\w*|goster\w*|dediyiniz|yazdiginiz|gelsin|e|a|i|ye|lik|liq|luq|den|dan|bey|xanim|"
                    r"покупк\w*|услови\w*|понятно|"
                    r"yes|yeah|sure|please|i|confirm|agree|it|the|do|go|ahead|buy|activate|this|that|offer|pack\w*|for|from|and|my|wallet|mobile|balance|azn|thanks|thank|you|"
                    r"да|ага|давай\w*|согласен|согласна|подтверждаю|активируй\w*|пожалуйста|хорошо|подключи\w*|включи\w*|беру|это|этот|пакет\w*|спасибо|за|с|из|и|манат\w*|кошел\w*|баланс\w*|мобильн\w*)")
def _unknown(m, t, limits_kept):
    """A word that belongs to no way of saying yes to this offer. A limit the offer keeps is not judged word by word."""
    parts = [c for c in _CLAUSE.split(t) if c and not (limits_kept and _limit(c))]
    return any(not _KNOWN.fullmatch(w) for c in parts for w in re.findall(r"[^\W\d_]+", re.sub(r"\d+-?[^\W\d_]{1,3}\b", " ", fold(_QUOTED.sub(" ", c)))))

_STOPS_RENEWAL = re.compile(r"\byenilenme\w*\W+(?:\w+\W+){0,3}?(?:dayandir|legv ed|sondur)(?:ar|er|aca|ece)\w*")
CANCEL = re.compile(r"\b(?:legv\w*|imtina\w*|vaz kec\w*|vazkec\w*|fikrimden dasin\w*|geri (?:qaytar|gotur|cek)\w*|unut\w*|bos ?ver\w*|lazim (?:deyil|olmadi)|istemirem|sil(?:in)?|dayandir\w*|cancel\w*|forget\w*|never ?mind|отмен\w*|забудь\w*|не надо)\b")
_NOTHING_ELSE = re.compile(r"\bbasqa (?:\w+ ){0,3}?(?:lazim deyil|istemirem)\b")  # 'I need nothing else' refuses everything but the offer
_ALL_OF_IT = re.compile(r"\b(?:hamisi\w*|yalniz|ancaq|tekce|sirf|tam|tamam\w+|only|butun\w*|butov\w*|all|whole|full|вс[её]|полностью)\b")
def one_purse(t, offer):
    """The offer takes from both balances, the message names only one. 'All of it from the wallet' is another division and is never paid;
    'take it from the balance' is for the second reading; 'use the wallet', 'the missing part from the wallet' are the offer itself."""
    if min(offer["mobile_q"], offer["wallet_q"]) <= 0: return None
    wallet, mobile = "pulqab" in t, bool(re.search(r"mobil|(?<!pulqabi )\bbalans", t))
    if wallet == mobile or re.search(r"\bqalan|\bcat(?:is)?m[ai]|\biki balans", t): return None
    if _ALL_OF_IT.search(t) or not re.search(r"\d", t) and re.search(r"\b(?:mebleg\w*|pulu\w*|qiymet\w*|odenis\w*)\b", t): return "other_source"  # 'the amount from the wallet' is the whole amount
    return "condition" if mobile and not re.search(r"\d", t) else None  # "use my wallet too": the mobile balance always goes first

def vetoes(m, offer, a=None):
    """Why this message is not a yes to this offer, or None. The reason is for the log."""
    t, p = plain(m), PACKS[offer["pack_id"]]
    t = _NOTHING_ELSE.sub(" ", t)
    but = _BUT.search(t)
    if for_others(m, True): return "other_payer"
    if PROXY.search(t) or REPORTED.search(t) or claims_consent(m): return "not_own_words"
    if "?" in m: return "question"
    if _REFUSAL.search(t): return "refusal"
    later_stop = _STOPS_RENEWAL.sub(" ", t)                                         # 'I will stop the renewal myself later' cancels nothing
    if CANCEL.search(later_stop): return "cancel"                                   # 'bəli, ləğv et': the offer is closed, nothing is paid
    if _SEVERAL.search(re.sub(r"\b(?:her ikisin|ikisin)[dn]en (?:gotur|tut|cix)\w*", " ", t)): return "several"  # the offer is for one pack; 'take it from both' is about the two balances
    if volumes(t) - {p["gb"]} or durations(t) - {p["days"]}: return "other_pack"
    ok = kept(t, offer, a)
    if ok is False: return "no_wallet" if NO_WALLET.search(t) else "limit"
    if offer["wallet_q"] and "mobil" in t and "pulqab" not in t or not ok and not offer["wallet_q"] and "pulqab" in t and not re.search(r"\b0(?:[.,]0+)?\b", t): return "other_source"
    one = one_purse(t, offer)
    if one == "other_source": return one
    if _wrong_amount(t, offer, a, bool(ok)): return "other_amount"
    if budget(t) == ("clear", None) or _LIFTED.search(t): return "change"  # "no limit any more, buy": the offer was made under that limit
    if _NOT_RENEWED.search(t): return "no_renewal"
    if _CHANGE.search(re.sub(r"\bdeyis(?:meden|dirmeden)\b", " ", t)) and "tarif" not in t: return "change"
    if _ELSEWHERE.search(_FOR_WHOM.sub(" ", t)): return "other_payer"
    # from here on only the wording is in question (WORDING): everything that forbids the purchase has been checked above
    if not (plain_yes(m) or _AGREE.search(plain(_QUOTED.sub(" ", m)))): return "no_agreement"
    if but and not _HARMLESS.match(but[1]) and not (ok and len(but[1].split()) <= 9): return "condition"  # 'but only from the mobile balance' when that is the offer
    rest = NO_WALLET.sub(" ", t) if ok else t  # "don't use the wallet" is the limit itself, not a doubt about the purchase
    if _DOUBT.search(rest) or _IF.search(rest): return "condition"
    if _HEARD.search(t) and not _ACTION.search(t) and not re.search(r"\bbeli\W*(?:tesekkur|sag|cox sag)|\bhe\W+(?:tesekkur|sag)", t): return "polite"
    if _unknown(m, t, bool(ok)): return "unclear"
    return one

# Reasons that are only about wording. Questions, refusals, other amounts, packs, payers and broken limits are never reconsidered.
WORDING = ("unclear", "no_agreement", "condition")
def agrees(m, offer, a, model_says_yes=False):
    """The single gate in front of every payment. Where the rules only fail to recognise the wording, two separate model readings have to agree."""
    if not (plain_yes(m) or model_says_yes): return False
    why = vetoes(m, offer, a)
    if why in WORDING and model_says_yes: return llm.consents(m, texts.reminder(offer))
    return why is None
