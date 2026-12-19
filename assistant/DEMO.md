# 5 dəqiqəlik təqdimat

Əvvəlcə: https://hackprop-assistant.vercel.app açın, "Yeni" düyməsini basın, "Sınaq parametrləri" bölməsində "6 AZN mobil, 5 AZN pulqabı" seçin.

| Vaxt | Nə edirik | Nə deyirik |
|---|---|---|
| 0:00 | Ana səhifə, Simka | "AICan fakturasız abunəçinin sualını cavablandırır, paketi alır və pulun hara getdiyini göstərir. Siz təsdiqləməyincə pul tutulmur." |
| 0:30 | "28 günlük 3 GB internet al" | "9 manat iki mənbədən ödənir: 6 mobil balansdan, 3 pulqabından. Bölgünü model yox, kod hesablayır." |
| 1:10 | "Tarifim dəyişəcək?" | "Sual razılıq deyil. Cavab verir, mənbəni göstərir, təklif açıq qalır, pul tutulmur." |
| 1:40 | "9,00 ₼ ödə və aktiv et" | "Balans hesab xidmətindən yenidən oxunur, qəbz yalnız oradakı nəticəni göstərir." |
| 2:10 | "Son sorğunu eyni kodla təkrarla" | "Eyni sorğu təkrar gəlsə, eyni cavab qayıdır, ikinci ödəniş olmur." |
| 2:30 | Hesabı "Xəta: alış cavabı itir" edin, 3 GB alıb təsdiqləyin | "Cavab itdi. Kor-koranə təkrar etmirik, hesabı oxuyub bir dəfə alındığını deyirik." |
| 3:20 | Hesabı "Birtərəfli bağlı xətt" edin: "Həftəlik 2 GB al" | "Pul var, amma xətt bağlıdır. Alış cəhdi olmur, səbəb və həll yolu deyilir." |
| 3:50 | "Pulum hara gedir?" → 0,35 → Hər gün | "Əlavə imkanımız: naməlum çıxılmanın mümkün mənbələri və dayandırma kodları." |
| 4:30 | Yekun | "Öz sınağımızda 231 ssenaridən 230-u keçdi, cavabların 95%-i 2 saniyədən tezdir. OpenAI dayansa, Claude davam edir." |

# Canlı şərt dəyişikliyi

Münsif şərti dəyişəndə nümunələr:

- "Pulqabımdan istifadə etmə": köhnə təklif ləğv olunur, 3 AZN çatmadığı deyilir. Sonra "bəli" yazılsa belə alış olmur.
- "Büdcəm 5 manatdır": büdcə yadda qalır, həftəlik 2 GB təklif olunur.
- "Yox, 6 GB olsun": yeni paket üçün yeni təklif və yeni təsdiq lazımdır.
- "Yaxşı, pulqabından da istifadə et": yeni bölgü ilə təzə təklif verilir.

Deyiləcək əsas fikir: hər mesajda hesab yenidən oxunur, təklif o anın şərtlərinə bağlıdır, şərt dəyişəndə köhnə razılıq ləğv olunur.

# Ola biləcək suallar

- **Model səhv başa düşsə?** Model yalnız niyyəti təklif edir. Razılığı, məbləği və alışı kod yoxlayır. Sınaqda model bir dəfə sualı "bəli" saydı, buna görə kodda ayrıca qoruma qoyduq.
- **RAG necə qurulub?** Hibriddir: BM25 və vektor axtarışı bir SQL sorğusunda birləşir, model təxminən 20 uyğun bölmə və həmişə lazım olan qaydaları görür. Doğru bölmə 322 sualın 99,4%-də ilk üçdədir.
- **Bazanı bütöv versəydiniz?** Bu ölçüdə nəticə eynidir: 306 yeni sualda 296 və 299 düzgün cavab. Baza 1336 bölməyə çatanda hibrid yenə 97% düzgün cavab verir, bütöv baza isə təlimatı çox böyüdərdi.
- **Sənəd dəyişəndə?** `python -m hp.index` yalnız dəyişən bölməni yenidən işləyir, bir neçə saniyə çəkir.
- **Yeni paket əlavə etmək?** `hp/rules.py` cədvəlinə sətir və bilik bazasına bölmə əlavə olunur.
- **İnternet pis olsa?** Ekran yazısını əvvəlcədən çəkib saxlayın.
