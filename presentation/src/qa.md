# Münsiflərin ola biləcək sualları

**Azercell-də AiCell və AI Chat Bot var. Siz nəyə lazımsınız?** (Q, sonra 2)

Onları əvəz etmirik. Bölünmüş ödəniş, konkret təklifə razılıq və xəta halında yoxlama ayrıca qatdır, mövcud botun içinə də qoyula bilər. AiCell xidmət aktivləşdirməyi bacarır, botların daxili quruluşunu bilmirik.

**Model səhv başa düşsə, pul gedər?** (Q, sonra 6)

Yox. Model yalnız niyyəti təklif edir, məbləği, razılığı və alışı kod yoxlayır. Sınaqda model bir dəfə sualı “bəli” saymışdı, ona görə ayrıca qoruma yazdıq və 50 mesajla yoxladıq: 0 ödəniş.

**Büdcəni və ya istəyi dəyişsək?** (Q, sonra 1)

Köhnə təklif ləğv olunur, hesab yenidən oxunur, yeni şərtlə yeni təklif və yeni razılıq lazımdır. Gəlin canlı yoxlayaq.

**Niyə bütün bazanı modelə vermədiniz?** (Q, sonra 4)

Bu ölçüdə nəticə təxminən eynidir: 306 sualda 296 və 299 düzgün cavab. Baza böyüyəndə bütöv mətn təlimata sığmır. 1336 bölmədə axtarış 98,8% saxlayır.

**64 000 rəqəmi haradandır?** (Q, sonra 3)

Azercell-in açıq məlumatı: 800 min müraciət, 68%-ni bot cavablandırıb. Qalan 32% təxminən 256 min edir. Dörddə biri bizim fərziyyəmizdir, pilotda yoxlanmalıdır.

**Bir cavab neçəyə başa gəlir?** (Q, sonra 3)

Yalnız model xərci 1000 cavaba təxminən 0,3–0,6 dollardır: 24 sualda ölçdük, OpenAI-nin açıq qiymətləri ilə. Server və inteqrasiya daxil deyil.

**OpenAI dayansa?** (Q, sonra 5)

İkinci model, Claude, qoşulur: sınaqda 64 ssenaridən 61-i keçdi. İkisi də dayansa, təsdiq və imtina işləyir, amma sərbəst sualların çoxu yox: 21/64.

**Müştəri məlumatı xaricə gedir?** (Q, sonra 6)

Mesaj mətni modelə gedir, giriş kodu getmir, jurnala mesaj yazılmır. Real istifadədə məlumatın harada emal olunacağı Azercell-in qərarıdır. Model dəyişdirilə bilir.

**“Pulum hara gedir?” dəqiq cavab verir?**

Yox, ehtimal göstərir, çünki hesabda tutulma tarixçəsi yoxdur. Məbləği bazadakı 32 xidmət və tarifin qiyməti ilə tutuşdurur. Azercell-in tarixçəsi qoşulsa, dəqiq cavab mümkündür.

**64/64 o deməkdir ki, səhv etmir?** (Q, sonra 4)

Yox. Ssenariləri özümüz yazmışıq və təlimatı onların üzərində düzəltmişik. Ayrıca 306 yeni sualda düzgün cavab 97,7% oldu.

**Real sistemə qoşmaq üçün nə lazımdır?** (Q, sonra 8)

Hesab və aktivləşdirmə API-si, aktual bilik bazası, real ikinci ödəniş mənbəyi və məlumat emalı barədə qərar.

**Rus dilində işləyir?**

Rus və ingilis dilində sualı başa düşür, cavabı Azərbaycan dilində verir.

**Süni intellektdən kod yazarkən istifadə etmisiniz?**

Bəli, Claude Code istifadə olunub, README-də yazılıb. Qaydalar buna icazə verir.

**Məhsulun çatışmayan cəhəti nədir?** (Q, sonra 5)

Ödəniş hələ sınaq hesabındadır, özü yalnız üç paket alır, tutulma tarixçəsini görmür. Hər iki model dayansa, alış işləyir, amma sərbəst sualların çoxuna cavab verilmir.
