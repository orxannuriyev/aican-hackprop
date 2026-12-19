# AICan: fakturasız abunəçilər üçün köməkçi

Sınaq: https://hackprop-assistant.vercel.app · API: `POST https://hackprop-assistant.vercel.app/chat`

AICan Azərbaycan dilində sualı cavablandırır, uyğun internet paketini təklif edir, ödənişin mobil balans və pulqabı arasında bölgüsünü göstərir və yalnız açıq razılıqdan sonra alış edir. Çat səhifəsi və `/chat` eyni mühərrikdən istifadə edir.

## Necə işləyir

1. Sorğu gəlir: kod `request_id`-ni bazada tutur və eyni vaxtda hesabı oxuyur.
2. Sadə "bəli" kimi aydın razılığı kod özü tanıyır. Qalan mesajları model oxuyur və niyyəti JSON ilə qaytarır.
3. Pulla bağlı hər şeyi kod edir: paketin mümkünlüyü, məbləğ, bölgü, təklif mətni, alış, nəticənin yoxlanması. Model alış edə bilmir, yalnız təklif edə bilər.
4. Cavab və mənbələr saxlanılır, eyni `request_id` eyni cavabı alır.

| Hissə | Fayl |
|---|---|
| HTTP, çat səhifəsi | `app.py`, `public/` |
| Dialoq və alış qaydaları | `hp/engine.py`, `hp/rules.py`, `hp/texts.py` |
| Razılıq, abunəçinin şərtləri, ümumi vaxt limiti | `hp/consent.py`, `hp/terms.py`, `hp/clock.py` |
| Modellər və ehtiyat keçid | `hp/llm.py`, `prompts/system.md` |
| Bilik bazası, hibrid axtarış, indeks | `hp/kb.py`, `hp/rag.py`, `hp/index.py`, `db/kb_index.sql`, `kb/` |
| Yükləmə cədvəli, xidmət haqları | `hp/topup.py`, `hp/charges.py` |
| Hesab xidməti (giriş kodunu görən yeganə modul) | `hp/account.py` |
| Səhifə dilləri (AZ, EN, RU) | `public/assets/i18n.js`, `hp/translate.py` |
| Rəy və "həll olundumu?" | `hp/feedback.py` |
| Baza | `hp/db.py`, `db/schema.sql`, `db/ops.sql` |

## Məlumatın seçilməsi: hibrid RAG

Model bütün bazanı yox, həmin mesaja uyğun təxminən 20 bölməni görür. Real operatorun bazası minlərlə bölmədir və təlimata sığmır, ona görə belə seçdik.

1. **İndeks** (`python -m hp.index`): model hər bölmə üçün abunəçinin yaza biləcəyi altı sual hazırlayır (`kb/questions.json`). "Almaniyada zəng" sözləri rominq bölməsini belə tapır. Bölmə və suallar `text-embedding-3-large` (1024 ölçü) ilə vektora çevrilir, sözləri ayrıca cədvələ yazılır. Dəyişməyən bölmə yenidən işlənmir.
2. **Axtarış** (`hp.search_kb`, `db/kb_index.sql`): BM25 və vektor sıralamaları bir SQL sorğusunda Reciprocal Rank Fusion ilə birləşir. Sorğunun vektoru hesab oxunan vaxt paralel alınır.
3. **Əlavə bölmələr** (`hp/rag.py`): qaydalar, üç alına bilən paket və dəstək kanalı həmişə görünür; bağlı xətt kimi hesab vəziyyəti və əvvəlki cavabın mənbələri də əlavə olunur.
4. **Nasazlıqda**: vektor gecikərsə yalnız sözlərlə, baza cavab verməzsə yaddaşdakı BM25 ilə axtarılır.

Doğru bölmənin ilk nəticələrə düşməsi (bölmələrdən başqa modelin yazdığı 322 sual). 1336 bölməlik baza öz 161 bölməmizə 1175 uydurma bölmə əlavə etməklə qurulub:

| Axtarış | 161 bölmə: ilk 3 / ilk 12 | 1336 bölmə: ilk 3 / ilk 12 |
|---|---|---|
| BM25 | 97,8% / 100% | 96,9% / 99,4% |
| Vektor | 97,5% / 99,7% | 93,8% / 99,4% |
| **Hibrid** | **99,4% / 100%** | **98,8% / 99,7%** |

Bütün bazanı keşlənən təlimatda saxlayan rejimlə (`KB_MODE=full`) müqayisə, yerli sınaq:

| Rejim | 306 yeni sual, düzgün cavab | 64 ssenari × 3 | p50 |
|---|---|---|---|
| Tam baza, 161 bölmə | 296 (96,7%) | 192/192 | 1,5 s |
| **Hibrid, 161 bölmə** | **299 (97,7%)** | 189/192 | 1,7 s |
| Hibrid, 1336 bölmə | 148/153 (96,7%) | ölçülməyib | 1,8 s |

306 sual təlimatı düzəldərkən istifadə olunmayıb; cavabları hansı rejimdən gəldiyini bilməyən `claude-sonnet-5-5` qiymətləndirib. Fərq kiçikdir və iki rejim praktik olaraq bərabərdir. Hibridi bazanın böyüməsinə dözdüyü üçün seçdik.

Modellər: `gpt-6-luna` (əsas, `reasoning.effort=none`), `claude-haiku-5-5` (ehtiyat, `thinking=disabled`, `effort=low`), hər ikisində JSON sxemi. Dəyərlər `hp/llm.py` faylındadır. Model ona göstərilməyən bölməyə istinad etsə, kod onu atır. Yükləmə müddəti və naməlum çıxılma kimi rəqəm axtarışlarını kod edir, çünki kiçik modellər aralıqlarda səhv edir.

## Yaddaş

Hər `session_id` üçün son mesajlar, şərtlər (büdcə, ən az həcm və müddət, pulqabı) və gözləyən təklif Postgres-də ayrıca saxlanılır. Şərtləri model unutsa da, kod saxlayır və hər təklifdən, təsdiqdən əvvəl yoxlayır. Eyni söhbətin paralel mesajları növbə ilə emal olunur. Balans heç vaxt yaddaşdan götürülmür, hər mesajda hesab xidmətindən oxunur. Yeni büdcə, başqa paket və ya imtina köhnə təklifi ləğv edir. Çat səhifəsinin tarixçəsi istifadəçinin öz brauzerindədir və silinə bilər.

## Təhlükəsizlik

- Giriş kodu yalnız hesab xidmətinə gedir: modelə, bazaya, jurnala və cavaba düşmür.
- Razılığı modelin qərarı ilə yanaşı kod da yoxlayır. Sual, tərəddüd və şərt alış saymır. Bu qaydanı sınaqda modelin sualı bir dəfə "bəli" kimi oxumasından sonra əlavə etdik; sonra 10 belə cümlə 5 dəfə təkrarlandı, istənilməyən alış olmadı.
- Bir təklif üçün yalnız bir alış cəhdi mümkündür (bazada unikal açar).

## Xətadan çıxma

| Hadisə | Davranış |
|---|---|
| Əsas model 2,5 s-dən gec cavab verir və ya xəta qaytarır | Claude paralel başlayır, ilk düzgün cavab istifadə olunur |
| Hər iki model işləmir | Təsdiq və imtina yenə işləyir, suallara bazadan birbaşa cavab və ya dəstək kanalı verilir |
| Alışın cavabı itir | Təkrar cəhd edilmir, hesab yenidən oxunur və nəticə deyilir |
| Alış rədd edilir və ya şərt dəyişir | Pul tutulmadığı yoxlanılır, yeni təklif verilir |

## Əlavə imkan: "Pulum hara gedir?"

Abunəçi naməlum çıxılmanın məbləğini yazır. AICan bazadakı eyni qiymətli xidmətləri, tərəfdaşı və hər birini dayandırmaq üçün SMS və ya kodu göstərir. Hesabda tutulma tarixçəsi olmadığı üçün konkret xidməti təsdiqləmir, ehtimal kimi göstərir.

## Çat səhifəsi

- **Müraciət**: ad istəyə bağlıdır, yalnız brauzerin həmin sessiyasında qalır, serverə getmir.
- **Sürətli əməliyyatlar**: hər düymə adi mesaj göndərir, yəni alış yenə təklif və razılıqdan keçir.
- **Rəy** (`POST /feedback`): 👍/👎, səbəb və istəyə bağlı şərh (255 simvol). Bazada söhbətin özü əvəzinə gizli açarla hesablanmış nişanı saxlanılır, şərhdəki uzun nömrələr və e-poçt örtülür, giriş kodu yazılmır. Yazı alınmasa, söhbətə təsir etmir.
- **"Sualınıza cavab verə bildimmi?"**: 75 saniyə fəaliyyət olmayanda, mövzu üzrə bir dəfə. Təklif təsdiq gözləyərkən və ya istifadəçi yazarkən çıxmır.
- **Dil**: AZ, EN, RU. Köməkçi həmişə Azərbaycan dilində qərar verir, hazır cavab sonra səhifə üçün tərcümə olunur. Kod tərcümədə rəqəmlərin, kodların və dırnaqdakı SMS mətnlərinin dəyişmədiyini yoxlayır, dəyişibsə orijinalı göstərir. `/chat` tərcümədən keçmir.

## Yoxlama nəticələri (19.12.2026, açıq ünvan)

| Yoxlama | Nəticə |
|---|---|
| Təşkilatçıların açıq yoxlaması | 18/18 texniki yoxlama, 11/11 gözlənilən mənbə qrupu |
| Öz ssenarilərimiz (iki dəfə) | 64/64 ssenari, 99/99 mesaj |
| Alış təhlükəsizliyi (6 paralel təsdiq, itən cavab, rədd, bağlı xətt) | hamısı keçir |
| Razılıq olmayan 50 mesaj | 0 alış |
| Sürət (`/chat`) | p50 1,00 s, p95 1,36 s, 198 cavabın ən yavaşı 2,66 s |
| Təşkilatçıların hesab xidməti ilə cavab vaxtı | 1,1–1,9 s (hesabın oxunması 0,5 s) |
| Vektor axtarışı söndürüləndə (yerli sınaq) | 64/64 ssenari |
| OpenAI söndürüləndə (yerli sınaq) | 61/64 ssenari, p95 3,14 s |
| Hər iki model söndürüləndə (yerli sınaq) | 21/64 ssenari, alış yoxlamaları keçir |

Ssenariləri özümüz yazmışıq və təlimatı onların üzərində düzəltmişik, ona görə bu göstərici gizli testin proqnozu deyil.

**Son versiya.** Yuxarıdakı cədvəl 64 ssenarilik əvvəlki versiyaya aiddir. Ssenarilərin sayı indi 100-dür: yerli sınaqda, ehtiyat model söndürülmüş halda, üç dövrədə 300 ssenaridən 299-u keçdi (p50 1,4 s, p95 1,8–2,2 s). Alış yoxlamaları tam keçdi, razılıq olmayan 50 mesajdan heç biri alışa çevrilmədi.

**Razılıq və şərtlər yenidən yazıldıqdan sonra** (yerli sınaq, ehtiyat model söndürülmüş, bir dövrə): 111/111 ssenari, 189/189 mesaj, p50 1,06 s, p95 1,47 s; 244 vahid test, alış yoxlamaları və razılıq olmayan 50 mesaj keçdi.

**Yekun audit (19.12.2026, yerli sınaq, bir dövrə).** Alışdan sonra qalmalı olan məbləğ şərtləri, bir neçə paketli planlar, gələcək tarixə aktivləşdirmənin mümkünsüzlüyü, şərtli razılıq və hesabdan xərc xülasəsi əlavə edildi. 603 vahid test keçir; rəsmi `check_public.py`: 18/18 texniki yoxlama, 11/11 mənbə qrupu; 111 ssenaridən 110-u, 189 mesajdan 188-i keçdi (p50 1,06 s, p95 1,68 s, ən yavaşı 2,92 s), düşən ssenari düzəldilib ayrıca təkrar yoxlandı; alış yoxlamaları keçdi.

**Sınaq imtahanı** (`bench/mock_exam.py`). Başqa model (`claude-sonnet-5-5`) hər dəfə 40 yeni söhbət yazır və cavabları sərt qiymətləndirir. İlk baxışda səhv sayılan cavablar: 102-dən 12, 90-dan 5, 93-dən 12, ən son 86-dan 6 (bunlardan ən azı birində səhv edən imtahan verən model idi).

**Kənardan yazılmış 100 çətin sual.** Dəyişməz versiyada ilk nəticə: 100 ssenaridən 96-da alışların sayı düz idi, iki halda isə başqasının sözü ilə və ya dünənki "bəli" ilə paket alındı. Düzəlişdən sonra 99/100, razılıqsız alış yoxdur; qalan halda köməkçi almaq əvəzinə yenidən soruşur. Sualların mətni koda və təlimata yazılmayıb, yalnız ümumi qaydalar dəyişib.

## Məhdudiyyətlər

- `/chat` Azərbaycan dilində cavab verir; rus və ingilis dilində sual başa düşülür. Səhifədə tərcümə cavaba təxminən 1 saniyə əlavə edir, mənbə mətnləri Azərbaycan dilində qalır.
- Üç paketdən başqası burada alınmır, yalnız qoşulma kodu verilir.
- Hər iki model eyni vaxtda işləməsə, sərbəst sualların çoxuna tam cavab verilmir.
- Tutulma tarixçəsi, rominq ölkə qiymətləri və 20–24,99 AZN yükləmə müddəti mənbədə yoxdur, bunu açıq deyirik.

## İşə salma

```sh
python3.13 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
cp .env.example .env            # açarları doldurun
set -a; . ./.env; set +a
psql "$DATABASE_URL" -f db/schema.sql -f db/kb_index.sql   # pgvector lazımdır
.venv/bin/python -m hp.index
.venv/bin/uvicorn app:app --port 8080
```

Testlər: `tests/test_core.py`, `tests/test_audit.py`, `tests/test_meaning.py`, `tests/test_answers.py` (modelsiz və şəbəkəsiz; baza testləri üçün `TEST_DATABASE_URL` lazımdır), `tests/test_purchase.py`, `tests/regression.py`, `tests/consent_stress.py`; axtarış və rejim müqayisəsi: `bench/retrieval.py`, `bench/judge.py`; sınaq imtahanı: `bench/mock_exam.py`.

## Hazır komponentlər

FastAPI, httpx, psycopg, Uvicorn; Onest şrifti (OFL); Vercel və Supabase; OpenAI və Anthropic API; təşkilatçıların bilik bazası və sınaq xidməti. Kodun yazılmasında Claude Code istifadə olunub. Loqo və Simka bu layihə üçün çəkilib, Azercell loqosu istifadə olunmayıb. Model SDK-ları əvəzinə birbaşa HTTP seçdik: Anthropic SDK-nın yüklənməsi təkbaşına 2,5 saniyə çəkirdi.
