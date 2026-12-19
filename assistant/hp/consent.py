"""What counts as the subscriber's own, unconditional yes to the offer on the table.

Every payment passes through agrees(). The model may only suggest that a message is a yes; these rules can refuse it, never the other way round.
A refused yes costs one more question, a wrongly accepted one costs money, so anything unclear is asked again.
"""
import re
from .kb import fold
from .rules import PACKS
from .terms import NO_WALLET, _AMOUNT, _CLAUSE, _DAY, _GB, _q, durations, plain, volumes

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
PROXY = re.compile(r"\byerim[ei]\b|\badimdan\b|\bevezim\w*|\bozun\w*\W+(?:beli|he|ok|tesdiq|raz)\w*|\bbeli\W+de(?:yin|n|yirsen)?\b")  # "say yes for me"
REPORTED = re.compile(r"\b(?:dedi(?!yin)\w*|demis\w*|deyib\w*|dedim|yazib\w*|yazmis\w*|yazdi\w*|say[ia]l\w*|verib|vermis\w*|verecek|dunen\w*|kecen|evvelki sohbet\w*|"
                      r"istifadeci\w*|musteri\w*|abuneci\w*|operator\w*|sistem\w*|admin\w*|confirmed|source)\b")  # consent told by or about someone, or from another time
_ELSEWHERE = re.compile(r"\bkart(?:dan|imdan|la|imla|im)\b|\b(?:anam|atam|dost|qardas|baci|yoldas|usaq|ogl|qiz)\w*|\b(?:basqasi|onun)\w*|\bnomresi\w*")
_SEVERAL = re.compile(r"\b(?:[2-9]|iki|uc|dord|bes) (?:dene|eded|defe)\w*|\bher ikisi\w*|\bikisini\b")
_QUOTED = re.compile(r"[“”\"«»„‘][^“”\"«»„’]*[“”\"«»’]")

_QUANTITY = re.compile(rf"\d+(?:\.\d+)?\s*{_GB}\w*|(?<![\d.,])\d+\W*{_DAY}\w*")  # a volume or a period; whatever is left is money or unclear
# What may follow a number without a unit ('3 və 6 manat', '9-a al'). Any other noun ('6 saat', '3 nəfər') makes it a different thing.
_AFTER = re.compile(r"\W*(?:$|\d|(?:ve|mobil\w*|pulqab\w*|balans\w*|bolgu\w*|qal\w*|[ay]?[aeiu]|[ny][aeiu]|lu[ky]?|li[ky]?|olan\w*)\b)")

def _wrong_amount(t, offer, a):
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
    for clause in _CLAUSE.split(t):
        if both_shares and not re.search(r"mobil|pulqab", clause): continue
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

def vetoes(m, offer, a=None):
    """Why this message is not a yes to this offer, or None. The reason is for the log."""
    t, p = plain(m), PACKS[offer["pack_id"]]
    but = _BUT.search(t)
    if PROXY.search(t) or REPORTED.search(t): return "not_own_words"
    if not (plain_yes(m) or _AGREE.search(plain(_QUOTED.sub(" ", m)))): return "no_agreement"
    if "?" in m: return "question"
    if _REFUSAL.search(t): return "refusal"
    if _SEVERAL.search(t): return "several"                                         # the offer is for one pack
    if volumes(t) - {p["gb"]} or durations(t) - {p["days"]}: return "other_pack"
    if NO_WALLET.search(t): return "no_wallet"
    if offer["wallet_q"] and "mobil" in t and "pulqab" not in t or not offer["wallet_q"] and "pulqab" in t and not re.search(r"\b0(?:[.,]0+)?\b", t): return "other_source"
    if _wrong_amount(t, offer, a): return "other_amount"
    if but and not _HARMLESS.match(but[1]): return "condition"
    if _DOUBT.search(t) or _IF.search(t): return "condition"
    if _NOT_RENEWED.search(t): return "no_renewal"
    if _CHANGE.search(t) and "tarif" not in t: return "change"
    if _ELSEWHERE.search(t): return "other_payer"
    if _HEARD.search(t) and not _ACTION.search(t) and not re.search(r"\bbeli\W*(?:tesekkur|sag|cox sag)|\bhe\W+(?:tesekkur|sag)", t): return "polite"
    return None

def agrees(m, offer, a, model_says_yes=False):
    """The single gate in front of every payment."""
    return (plain_yes(m) or model_says_yes) and vetoes(m, offer, a) is None
