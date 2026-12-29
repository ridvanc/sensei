# sensei — Claude Code plugin planı

> **Durum (0.14, Aralık 2026).** Bu plan 0.5–0.12'nin kapı tabanlı tasarımını anlatıyor. 0.13.0'da yön değişti: hook'lar kaldırıldı, `do` ve `ship` yalnızca talimat. 0.14 kodu ve dokümanları buna hizaladı. Aşağıdaki "Talimat değil kapı" ilkesi ve hook'lara dayanan bölümler (Mimari, Token bütçesi, Plugin yapısı, Veri) artık geçerli değil; tarihçe olarak duruyor. Ayrıntı: "0.13 kararı: kapıdan talimata" bölümü.

## Hedef

sensei'yi kuran geliştirici onu her işinde kullanır ve her seferinde kaliteli, bug'sız iş çıkarır.

Dört kısıt:

1. **Her işte.** Komut hatırlanmasa da devrededir: kapılar hook'ta çalışır, doğal dildeki isteklerde gizli skill'ler devreye girer.
2. **En fazla 3 komut.** Günlük iş iki komutla biter: `do` ve `ship`. `setup` repo başına bir kez çalışır.
3. **Kaliteli ekran.** Yeni ekranlar ilk seferde "çalışıyor" değil, "kullanılıyor" seviyesinde çıkar.
4. **Token bilinci.** Kalite fazla token harcayarak değil, işi doğru yere koyarak gelir: kontrol script'te, muhakeme modelde.

Hedef kitle: mid ve senior developer. Yazılımı zaten biliyor; DI, SOLID, test ve mimari anlatılmaz.

İkincil hedefler: repo, AI'ın verimli çalışabildiği hale gelir (`setup`); geliştirici zamanla AI'ı daha iyi yönetir (coach, büyüme track'leri).

## Neden bu yön (v0.4 sonrası teşhis, Aralık 2026)

- 12 komut var ve geliştiricinin hangisinin ne zaman gerektiğini hatırlaması gerekiyor. `do`, `fix` ve `review` yalnızca elle çağrılabiliyor.
- Kalite tamamen talimata dayanıyor. Model talimatı unutabilir, adım atlayabilir, testi koşmadan "geçti" diyebilir.
- Tek hook (SessionStart) bilgi veriyor, hiçbir şeyi zorlamıyor.
- Coach, gerçek projelerdeki 7 oturumda hiç not yazmadı ve `journal.md` hiç oluşmadı. Talimat tabanlı mekanizmanın çalışıp çalışmadığı ölçülemiyor.
- Her oturumun sabit yükü ~1.300 token: 7 skill açıklaması, 2 ajan, hook çıktısı.

## İlkeler

- ~~**Talimat değil kapı.**~~ (0.13'te bırakıldı, aşağıya bak.) Bug'sızlık talimatla gelmez. Doğrulama hook script'lerinde çalışır; kapı modelin "test koştum" demesine güvenmez, kontrolü kendisi koşar.
- **Yeşilken sessiz.** Kapı yalnızca kırmızıda konuşur: tek satır ve çıktının son kısmı. Coach varsayılan olarak sessiz kalır.
- **Tören işin boyutuyla orantılı.** Boyut diff'ten ölçülür, modelin tahmininden değil. Küçük işe ek model çağrısı yapılmaz.
- **Yeni komut eklenmez.** Her yeni akış `setup`, `do` ya da `ship`'in iç adımı, gizli bir skill ya da bir hook olur.
- **Atlamak serbest ama kayıtlı.** "just do it" ya da `SENSEI_SKIP=1` kapıyı geçer; commit trailer'ına `skipped` yazılır, ölçüm bozulmaz.
- **Peer tonu.** Hoca değil, deneyimli bir meslektaş. Temel anlatım yok, trade-off konuşulur.
- **Stack-agnostic çekirdek.** Build, test ve lint komutları `setup`'ta repodan bulunur. Stack paketleri sonra gelir.
- **Dürüst sınır.** Bug'sızlık garanti edilemez. Ulaşılabilir hedef: doğrulanmamış iş imkânsız, kaçan bug ölçülüyor ve azalıyor, aynı bug sınıfı ikinci kez kaçmıyor.

## Komut yüzeyi

```
/sensei:setup   bir kez, repo başına (~5 dk)
/sensei:do      her iş: bug, özellik, yeni ekran, değişiklik, refactor
/sensei:ship    bitir: review, tam test, commit, PR açıklaması, retro
```

- `do` argümansız çalışınca durumu ve sıradaki adımı gösterir; `help`'in yerini alır.
- `do`, kurulmamış bir repoda ilk kez çalışırsa önce `setup`'ı önerir.
- `ship`, push etmeden ve PR açmadan önce onay ister.
- `ship`'in son adımı retro'dur; ayrı komut değildir (bkz. Öğrenme ve ölçüm).
- Komutsuz yol: kapılar her işte çalışır. "Şu ekranı yap" ya da "şu patlıyor" gibi doğal dildeki isteklerde gizli `craft` ve `fix` skill'leri devreye girer.

Frontmatter (code.claude.com dokümanından doğrulandı):

| Skill | Ayar | Etki |
|---|---|---|
| `setup`, `do`, `ship` | `disable-model-invocation: true` | Açıklama context'e girmez; sabit yük 0 |
| `craft`, `fix` | `user-invocable: false` | Menüde görünmez; model doğal dildeki istekte çağırır |
| `craft` | `paths` (UI dosyaları) | Yalnızca UI işinde devreye girmesi için aday; davranışı denenecek |

v0.4'teki 12 komutun yeni yeri:

| v0.4 | Yeni yeri |
|---|---|
| `onboard`, `audit` özeti, `checkup` hızlı onarımı | `setup` |
| `brief`, `polish`, `redesign`, `compare` | gizli `craft` (ekran hattı) |
| `fix` | gizli `fix` |
| `audit` ve `checkup` (tam), `help`, `coach`, yeni `refactor` | `do` içinde adım; `references/` altında durur, gerektiğinde yüklenir |
| `review`, PR açıklaması | `ship` |
| `retro` (v0.4 planı) | `ship`'in son adımı |

## Mimari: dört katman

1. **Zemin:** hook'lar, otomatik. Doğrulanmamış değişiklik bitmiş sayılmaz, commit'lenmez.
2. **Bağımsız doğrulama:** kodu yazan ajan değil, temiz context'li ikinci bir ajan değişikliği kırmaya çalışır.
3. **Tavan:** ekran hattı. İşin "kullanılıyor" seviyesine çıkması.
4. **Öğrenme ve ölçüm:** kaçan her bug yeni bir korumaya dönüşür; bug ve token sayıyla izlenir.

### 1. Zemin: kapılar

Plugin user-scope kurulduğu için kapılar repo başına açılır: `.sensei/config.json` yoksa script hemen `exit 0` döner.

| Kapı | Olay | Ne yapar |
|---|---|---|
| Anlık kontrol | PostToolUse (`Edit`, `Write`) | Değişen dosyaya hızlı kontrol (tip, lint, format); hata kısa olarak Claude'a döner |
| Verify gate | Stop | Son edit'ten beri yeşil sonuç yoksa hızlı testi kendisi koşar; kırmızıysa `decision: "block"` döner. `stop_hook_active` ile döngüye girmez, en fazla 2 kez bloklar. Ortam bozuksa (DB yok, servis kapalı) "doğrulanamadı" diye işaretler, sessizce geçmez |
| Commit gate | PreToolUse (`Bash`, komut `git commit` ise) | Yeşil test, büyük diff'te review işareti (diff hash'iyle) ve aşağıdaki tarama |
| Ajan kapısı | SubagentStop | Worktree ajanı testleri yeşil olmadan dönemez (`decision: "block"` destekleniyor) |
| Git hook'ları | `pre-commit`, `prepare-commit-msg` | Claude dışında yapılan commit'ler için aynı script; trailer `Sensei-Verified: build,test,review` |

Commit gate taraması (diff üzerinde, deterministik):

- **Test zayıflatma (blok):** silinen `Assert`/`expect`; eklenen `Skip`, `[Ignore]`, `.skip(`, `.only(`; toplu snapshot güncellemesi; silinen test dosyası.
- **Susturucu (gerekçe yorumu yoksa blok):** `@ts-ignore`, `as any`, `eslint-disable`, `#pragma warning disable`, `null!`, boş `catch`.
- **Diğer:** debug artığı (`console.log`, `Debug.WriteLine`), secret pattern'leri.

Tören, diff'in boyutuna göre:

| Boyut | Çalışan |
|---|---|
| Küçük (tek dosya, birkaç satır) | Anlık kontrol, verify gate. Sessiz |
| Orta | Üstüne görev kartı ve commit gate |
| Büyük, UI, paylaşılan kod, migration | Üstüne verifier, test geçerliliği ve review; UI ise ekran hattı |

### 2. Bağımsız doğrulama

- **Görev kartı:** `.sensei/now/<branch>.md`. Üç satır: niyet, kabul kriteri, bozulmaması gerekenler. Model yazar, kullanıcı gerekirse düzeltir. Verifier ve review bu karta göre değerlendirir. SessionStart hook'u `compact` ve `clear` sonrası aktif branch'in kartını geri yükler; bu, uzun işteki karar kaybını da önler.
- **`verifier` ajanı:** temiz context; yalnızca kartı ve diff'i görür. Değişikliği kırmaya çalışan edge-case testleri yazar ve koşar: boş, null, sıfır, büyük veri, eşzamanlılık, saat dilimi, kültür. Kırmızı çıkan testler düzeltmeden sonra regresyon testi olarak kalır.
- **Test geçerliliği:** yeni testler base commit'te kırmızı, HEAD'de yeşil olmalı (geçici worktree'de denenir). Base'de de geçen test, değişikliği test etmiyordur.

### 3. Ekran hattı (`craft`)

Ek komut yok; `do` ya da doğal dildeki istek tetikler.

1. **Anla:** en fazla 4 soru, tek seferde, tahminler hazır: ekranı kim kullanıyor, hangi soruyla açıyor, başarı anı ne, kısıtlar neler. Çıktı: brief, kabul listesi, state listesi.
2. **Referans:** `setup`'ın bir kez çıkardığı `.sensei/ui.md` (layout, tablo, form ve empty-state component'leri, token'lar, metin tonu) ve "altın ekran" (ürünün en iyi ekranı). Yeni ekran bunlarla kurulur; yeni stil icat edilmez.
3. **Kur:** önce yapı, sonra tüm state'ler (boş, yükleniyor, hata, kısmi, 1000 satır, yetkisiz), en son metinler.
4. **Bak:** bir script dev server'ı açar; Playwright `page.route` ile her state'i üretip ekran görüntüsünü alır; console hatalarını, yatay taşmayı ve axe'in kritik bulgularını kontrol eder. Model token'ı harcanmaz.
5. **Eleştir:** `critic` ajanı kodu görmez. Yalnızca en fazla 6 küçültülmüş ekran görüntüsünü, brief'i ve `taste.md`'yi görür; ekranı kullanıcı gözüyle craft checklist'ine göre puanlar.
6. **Cila:** skor çıtanın altındaysa (çıta `taste.md`'de, örneğin 16/20) en etkili 3 eksik düzeltilir ve yalnızca değişen state'ler yeniden çekilir. En fazla 2 tur.
7. **Kanıt:** state'leri kapsayan Playwright spec'i repoda kalır. `ship`, öncesi/sonrası görsellerini PR'a ekler.

Bitti sayılması için: craft skoru çıtanın üstünde, tüm state'ler görülmüş, console temiz, axe'te kritik bulgu yok, e2e yeşil.

Tutarlılık kontrolü (anlık kontrol ve commit gate içinde, deterministik): ham hex renk, inline style, keyfi değer (`w-[37px]`), var olan bir component'in kopyası.

Var olan ekranda değişiklik: brief değişiklik modunda çalışır (bugünkü akış, sonraki akış, bozulmaması gerekenler) ve puanlama yalnızca değişen kısma yapılır. Beğenilmeyen ekran: redesign (2-3 wireframe yönü, adım adım yeniden kurma). İkisi de aynı bak, eleştir, cila döngüsünden geçer.

### 4. Öğrenme ve ölçüm

- **Kaçan bug döngüsü:** `fix` sonunda bug'ı getiren commit bulunur (`git blame`, `git log -S`), trailer'ına bakılır (gated, skipped, ungated) ve hangi katmanın kaçırdığı yazılır. Her zaman regresyon testi eklenir; hata desen düzeyindeyse ek koruma da eklenir: lint kuralı, architecture test, review maddesi ya da yeni bir tarama kalıbı. Kayıt: `.sensei/defects.md`.
- **Metrikler:** `do` argümansız çalışınca son 30 günü gösterir: iş sayısı, doğrulanmış oran, kaçan bug (gated ve ungated ayrı), iş başına token.
- **Retro (`ship`'in son adımı):** commit ve PR'dan sonra otomatik çalışır.
  - Girdi: görev kartı, kapı sonuçları ve trailer, diff boyutu, bu işte açılan defects kayıtları, `ship` özetindeki token kullanımı. Yeniden keşif yok, yeni okuma yok.
  - Çıktı: kullanıcıya en fazla 3 satır. Ne iyi gitti, nerede zaman ya da token kaybedildi, bir dahakine tek değişiklik.
  - Tek değişiklik bir korumaya dönüşebiliyorsa (hook, lint kuralı, `taste.md` ilkesi, CLAUDE.md satırı) somut öneri olarak sunulur; uygulama onayla yapılır.
  - Kayıt: `~/.claude/sensei/journal.md`'ye tek satır (tarih, repo, iş tipi, boyut, doğrulandı mı, token, ders). Profildeki track kanıtı bu kayıtlardan güncellenir.
  - Maliyet: küçük işte script üretir, model çağrısı yok; orta ve büyük işte ana model kısa yazar, ajan yok. Dikkat çeken bir şey yoksa tek satır: "Retro: temiz."
  - `.sensei/config.json`'da `retro: off` ile kapatılabilir.
- **Coach:** notlar `do`'nun kapanışına ve retro'ya taşınır, ayrı skill olmaz. "Doğrulanmamış değişiklik" sinyali artık kapının işi.

## Token bütçesi

| Kalem | v0.4 | Hedef |
|---|---|---|
| Her oturumun sabit yükü | ~1.300 (7 skill açıklaması, 2 ajan, hook çıktısı) | ~600 (2 gizli skill, 2 kısa ajan, kısaltılmış hook çıktısı) |
| Küçük iş | — | Ek model çağrısı yok, yalnızca script |
| Kapı yeşilken | — | 0 token |
| Kapı kırmızıyken | — | En fazla 20 satır çıktı |
| Ekran eleştirisi | — | Turda en fazla 6 görüntü × ~350 token (0.5 ölçek), sonnet |
| Cila | Sınırsız | 2 tur, her turda 3 eksik |

Kurallar:

- Metinle yapılabilen kontrol görselle yapılmaz: metinler `get_page_text`, yapı `read_page`, console ve axe script ile kontrol edilir. Tam çözünürlükte tek bir görüntü ~1.400 token tutar.
- Ajanlara küçük girdi verilir: kod için görev kartı ve diff, ekran için görüntüler ve brief. Ajanlar yalnızca orta ve büyük işte çalışır.
- Audit ajanları kalıcı tanım olmaktan çıkar: prompt'ları `setup/references/` altında durur, gerektiğinde genel ajanla koşar. Kalıcı ajan yalnızca `verifier` ve `critic`.
- `setup` repo bilgisini bir kez çıkarır (komutlar, dev server, tasarım sistemi); her oturumda yeniden keşif yapılmaz.
- `ship` özeti transcript'teki usage değerlerini toplar; iş başına token ve cache oranı görünür olur.
- CI'da `claude plugin details` sabit yükü ölçer; 700 token'ı geçerse build kırmızı olur.
- `claude plugin eval`'in sensei'li ve sensei'siz kolları kalite ve maliyet farkını birlikte gösterir. `critic` için haiku'nun yeterli olup olmadığına eval karar verir.
- Hedef: sensei'nin ek yükü işin toplam maliyetinin %15'ini geçmez.

## Plugin yapısı (taslak)

```
sensei/
├── .claude-plugin/          # plugin.json, marketplace.json
├── skills/
│   ├── setup/               # /sensei:setup (disable-model-invocation)
│   │   └── references/      # onboard, audit, checkup, levels, rubric, ui haritası
│   ├── do/                  # /sensei:do (disable-model-invocation)
│   │   └── references/      # refactor, integrate, coach, durum
│   ├── ship/                # /sensei:ship (disable-model-invocation)
│   │   └── references/      # review, PR açıklaması
│   ├── craft/               # gizli (user-invocable: false): ekran hattı
│   │   └── references/      # brief, redesign, polish, compare, craft-checklist
│   └── fix/                 # gizli (user-invocable: false): bug disiplini
├── agents/
│   ├── verifier.md          # kart ve diff ile değişikliği kırmaya çalışır
│   └── critic.md            # ekran görüntüsü ve brief ile puanlar; kodu görmez
├── hooks/
│   ├── hooks.json
│   ├── session-start.sh     # profil özeti, çıta, aktif görev kartı
│   ├── check-edit.sh        # PostToolUse: anlık kontrol, tutarlılık
│   ├── verify-gate.sh       # Stop ve SubagentStop
│   └── commit-gate.sh       # PreToolUse Bash ve git hook'ları
├── templates/               # Playwright state spec şablonu
├── evals/                   # claude plugin eval case'leri
└── README.md, README.tr.md
```

## Veri: nerede ne tutulur

| Veri | Yer | Commit |
|---|---|---|
| Dev profili, coach modu, journal | `~/.claude/sensei/` | Hayır: kişisel |
| Repo ayarları: komutlar, dev server, açık kapılar | `.sensei/config.json` | Evet: ekip aynı kapılarla çalışır |
| Kalite çıtası | `.sensei/taste.md` | Evet |
| Tasarım sistemi haritası, altın ekran | `.sensei/ui.md`, `.sensei/ref/` | Evet |
| Kaçan bug kaydı | `.sensei/defects.md` | Evet |
| Görev kartları | `.sensei/now/` | Hayır |
| Kapı durumu (son yeşil, review işaretleri) | `.sensei/state/` | Hayır |
| Audit, brief'ler | `.sensei/audit.md`, `.sensei/briefs/` | İsteğe bağlı |

SessionStart hook'u yalnızca kısa özetleri yükler: profil özeti, çıta ilkeleri, aktif görev kartı. `ui.md` yalnızca UI işinde okunur.

## Büyüme (ikincil)

Kapılar zemini taşır; coach geliştiricinin kendi seviyesini yükseltir. Yedi track, her birinde dört seviye:

| Track | Konu |
|---|---|
| **A. Context engineering** | CLAUDE.md, repo navigability, memory |
| **B. Verification** | Test-as-oracle, AI çıktısı review, guardrail hook'ları |
| **C. Delegation** | Plan, task boyutlama, subagent, paralel worktree |
| **D. Extending** | Skill, hook, MCP server, ekip plugin'i |
| **E. AI product building** | Claude API, tool use, agent tasarımı, eval |
| **F. Craft** | Brief, kalite çıtası, cila turları |
| **G. Judgment** | İsteğin söylemediğini görmek: iş mantığı, etkilenen yerler, müdürün soruları |

Seviyeler: **L1 Kullanır**, **L2 Yapılandırır**, **L3 İnşa eder**, **L4 Standartlaştırır**. Seviye atlamak için repoda somut kanıt gerekir.

## Fazlar

### Tamamlanan

- **0.1 MVP:** `onboard`, `audit` ve AI-readiness rubric'i, `coach` (light), SessionStart hook.
- **0.2:** `checkup`: CLAUDE.md, `.claude/` ayarları, hook, skill, agent ve `.mcp.json` dosyalarını inceler ve düzeltir.
- **0.3:** Craft track'i: `brief`, `polish`, `compare`, `help` ve `.sensei/taste.md`.
- **0.4:** Var olan kod üzerinde çalışma: `fix`, `review`, `redesign`; `brief` değişiklik modu, `polish` diff modu; tek giriş noktası `do`.

### v0.5: 3 komut ve zemin (kod tamam, dogfood sürüyor)

Durum (16 Aralık 2026): kod main'de (`b0dec3b`). Sabit yük ~274 token, routing eval'i 14/15, `hooks/gate.py` için 30 test. Bitti kriteri dogfood'un sonucunu bekliyor.


- `setup`, `do`, `ship`; 12 skill'in içeriği `references/` altına ve gizli `craft`/`fix` skill'lerine taşınır.
- Görev kartı ve compact sonrası geri yükleme.
- `ship` sonunda retro ve `journal.md` kaydı; coach'un çalıştığı ilk kez ölçülebilir olur.
- Kapılar: anlık kontrol, verify gate, commit gate, git hook'ları, trailer.
- CI: `claude plugin validate .` ve sabit yük bütçesi (`claude plugin details`, en fazla 700 token); release'te `claude plugin tag`.
- Eval: 15 case'lik `do` routing (`claude plugin eval`).
- Düzeltmeler:
  - `checkup/references/checks.md` 9 hook olayı tanıyor, doküman 35 listeliyor; geçerli olaylar "unverified" diye işaretleniyor.
  - `taste.md` 8 ilkeyi geçince en yeni ilke düşüyor: skill'ler ilkeyi sona ekliyor, hook baştan 8 satır alıyor.
  - Hook çıktısı `head -c` ile byte'tan kesiliyor; Türkçe bir karakter ortadan bölünebilir.
  - Audit önceliklerinde tarih ve "çözüldü" işareti yok; hook bayat önceliği her oturuma ekliyor.
- Bitti kriteri: dogfood reposunda (.NET + React) bir haftalık kullanımda doğrulanmamış commit yok; kapı yanlış pozitifi haftada en fazla 1; sabit yük en fazla 700 token; routing eval'i en az 14/15.

#### Dogfood (16–23 Aralık 2026)

- Repo: RateFlow (`ridvanc/rateflow`): .NET 10 API ve React UI. Kurulum:
  - hızlı test `dotnet test PricingEngine.Tests` (2.347 test, ~45 sn);
  - UI dosyalarında edit başına `tsc --noEmit` (~7 sn);
  - paylaşılan kod: migration'lar, DbContext, ServiceDefaults, UI component ve stilleri;
  - git hook'ları kurulu.
- Ölçüm script'te tutulur, hafızada değil:
  - Her blok, atlama ve doğrulanamayan tur ana worktree'deki `.sensei/state/events.jsonl` dosyasına yazılır. Worktree'deki ajanlar da aynı dosyaya yazar.
  - Yanlış blok: `gate.py fp "<neden>"`.
  - Hafta sonu: `gate.py report --days 7`. Çıktı: trailer'a göre commit'ler, blok türleri, atlamalar, yanlış pozitif oranı ve iki kriterin geçip geçmediği.
- Hafta sonunda bakılacaklar:
  - Yanlış pozitif veren kural varsa kural düzeltilir, tarama kalıbı daraltılır.
  - `ungated` commit varsa nereden geldiği bulunur: git hook'u eksik bir worktree mi, yoksa başka bir makine mi?
  - Review eşiği (150 satır) gerçek PR'lara göre ayarlanır.

### v0.6: kaliteli ekran (kod tamam, kriter dogfood'da)

Durum (16 Aralık 2026): `scripts/look.mjs` (state başına yarım ölçek görüntü, console, taşma, axe), `critic` ajanı, `templates/state-spec.ts`, `setup/references/ui.md`, tutarlılık kontrolü ve checklist'in 11. ilkesi (erişilebilirlik) hazır. Look script'i sahte bir sayfada denendi. RateFlow'da gerçek bir ekranla henüz denenmedi.


- `setup`: `.sensei/ui.md`, altın ekran, dev server ve state üretimi.
- Ekran hattı: bak, eleştir (`critic`), cila döngüsü, Playwright state spec'i, tutarlılık kontrolü.
- Craft checklist'e erişilebilirlik: klavye, focus, label, kontrast.
- Bitti kriteri: dogfood reposunda iki yeni ekran hattan geçti; ikisi de çıtanın üstünde ve state spec'leri yeşil; sensei'nin ek yükü işin %15'inin altında.

### v0.7: derinlik ve ölçüm (kod tamam, kriter dogfood'da)

Durum (16 Aralık 2026): `verifier` ajanı, `gate.py test-validity`, SubagentStop kapısı, `.sensei/defects.md` ve `.sensei/review.md` döngüsü, `gate.py metrics`, `do` içinde `refactor` ve `integrate` hazır. Eval'e `fix-order` ve `coach-silent` eklendi. sensei'li ve sensei'siz farkı henüz ölçülmedi: `/sensei:do` ile başlayan case'lerin sensei'siz kolu anlamsız; bu ölçüm düz cümleli case'lerle ayrıca yapılacak.


- `verifier`, test geçerliliği, SubagentStop kapısı.
- Kaçan bug döngüsü ve `.sensei/defects.md`.
- Bug ve token metrikleri (`do` argümansız).
- `do` içinde `refactor` (önce davranışı sabitle) ve `integrate` (paralel worktree branch'lerini birlikte incele).
- Eval genişler: `fix`'in adım sırası, coach'un sessizliği, kapıların yanlış pozitifleri. sensei'li ve sensei'siz kolların farkı README'ye sayıyla girer.
- Bitti kriteri: kaçan her bug kayıtlı ve korumalı; metrikler görünür; with/without farkı ölçülmüş.

### v0.8: proje bilgisi ve bağlam yönlendirme (kod tamam, ölçüm dogfood'da)

Durum (16 Aralık 2026): `gate.py map` (taslak, `--write`, `--check`), `gate.py context`, `.sensei/project.md`, `setup/references/project-map.md`, retro ve metriklerde bağlam ölçümü, `scripts/context_replay.py` hazır. 50 test yeşil (6 senaryo: DTO, React component, backend endpoint, çok katmanlı, eşleşmesiz yeni iş, haritasız ve bayat haritalı repo).

- **Harita bir kez:** script taslağı ağaçtan çıkarır (model yok), model bir kez düzeltir. İçerik yalnızca repodan ucuza çıkmayan bilgi: katman adları, tür başına referans uygulama, ekip sözlüğü, kısıtlar. Komutlar `config.json`'da kalır. En fazla 60 satır.
- **Yönlendirme script'te:** görevin kelimeleri (camelCase ayrılır, tekil/çoğul), dosya adı > klasör > içerik puanı, tür kelimeleri (dto, endpoint, ekran), son 150 commit'te sık değişen dosyaya küçük bonus, göreli eşik. Ardından doğrudan bağımlılıklar (TS import, Python modül, C# tip adı = dosya adı), testler ve seçimde örneği olmayan türler için referans.
- **Tekrar okuma yok:** seçilen dosyaların blob hash'i state'te; değişmemişse "read earlier, unchanged". `/compact`, `/clear` ve yeni oturumda sıfırlanır.
- **Yaşam döngüsü:** `map --check` kayıp referansları ve haritasız kod klasörlerini bulur; oturum başı tek satır uyarır, retro yalnızca o satırların düzeltilmesini önerir. Yeniden üretim yalnızca elle (`--force`).
- **Ölçüm:** retro `context` (seçim, seçim dışı okuma, tekrar okuma), journal'a 8. sütun `ctx|noctx`, `metrics` boyut sınıfına göre `tokens_by_context`. Replay (RateFlow, son 40 commit, yalnızca commit başlığı): recall %18 → hot-file bonusuyla %30, en az bir isabet %53, seçim kod byte'larının %2,4'ü; sözlük eklenince %31. Commit başlığı zayıf bir görev tanımı; gerçek fark dogfood'daki `ctx`/`noctx` token karşılaştırmasından gelecek.
- Bitti kriteri: dogfood'da aynı boyut sınıfında `ctx` işlerinin token ortalaması `noctx`'ten düşük ve seçim dışı okuma oranı %50'nin altında.

### v0.11: üretim sağlamlığı (kod tamam)

Durum (19 Aralık 2026): `prod-hardening` dalında, push edilmedi. 143 test yeşil (Python 3.11 ve 3.9; söz dizimi 3.8 uyumlu). Sabit yük değişmedi (~400 token).

- **Paralel güvenlik:** state okuma-değiştirme-yazma bir kilit altında (`gate.lock`, en fazla 15 sn bekler, sonra kilitsiz devam eder); geçici dosya PID başına. 8 paralel düzenleme hook'u: önce 1/8 kayıt ve 5 çökme, şimdi 8/8.
- **Görünür config hatası:** bozuk JSON, yanlış tip, bilinmeyen anahtar, hook sınırını aşan timeout oturum başında, düzenleme sonrasında, commit'te ve `status`'ta söylenir. Kapılar yalnızca dosya parse edilemezken kapalı.
- **Açık düşen git hook'ları:** Python ya da eklenti yoksa commit geçer, "commit not checked" yazar; eski hook blokları oturum başında yenilenir; `install-git-hooks --remove`.
- **Test artığı:** testin bıraktığı log ve raporlar yeşili düşürmez (`test_leftovers`); kodu değiştiren test `changed_during_test` olur.
- **Tarama:** conflict işaretleri, yeni secret biçimleri, `.env` secret'ları, dokümanlardaki kod örnekleri muaf, Azurite anahtarı muaf, Go/Rust/XCTest/Cypress/JUnit/.NET test dosyaları ve skip'leri, iki satırlık Python `except: pass`.
- **Ölçüm:** flaky sayımı (`report`, `status`), retro'da kapı süresi, yavaş hızlı test ipucu, `origin` ve `defect` yardımcıları (fix akışı kullanıyor).
- **Look script'i:** spec önce doğrulanır, eksik araç adıyla söylenir, sunucu süreç ağacıyla kapanır (Ctrl-C dahil), çıkış kodları sabit.
- Açık: Windows'ta testler koşmuyor (test komutları `sh` varsayıyor); CI'da Windows yok.

### v0.12: paralel oturumlar ve görünürlük (kod tamam)

Durum (19 Aralık 2026): `prod-hardening` dalında, push edilmedi. 176 test yeşil (Python 3.9, 3.11; önceki tur 3.10, 3.14). Gerçek Claude Code ile denendi: başka oturumun dosyasına düzenleme reddi, oturum banner'ı, tur sonu ✅ satırı, Bash'te `CLAUDE_CODE_SESSION_ID`. Sabit yük değişmedi (~400 token).

- **Sorun:** aynı klasörde iki Claude oturumu. `touched`, blok sayacı ve kırmızı kabulü klasör başınaydı: A'nın Stop'u B'nin yarım dosyaları için test koşup A'ya B'nin kırmızısını düzelttiriyordu; commit kapısı bütün ağacı doğruladığı için B'nin yarım işi A'nın commit'ini kilitliyordu; aynı daldaki görev kartı ortaktı.
- **Çözüm:** dosya sahipliği oturum başına (`sessions` state'te, düzenleme anında). PreToolUse `pre-edit` başka canlı oturumun commit'lenmemiş dosyasını reddeder (`claim` ile devir). Stop, blok sayacı ve kırmızı kabulü oturum başına. Commit kapısı başka oturumun stage'lenmiş dosyasını reddeder; ağaç kırmızıyken diff'i yeşil görülmüş kısmi commit `carried` ile geçer (yeşil işaretini bütün ağaca yaymadan). `mine`, oturum başına görev kartı, SessionStart'ta worktree önerisi, `SessionEnd` ile serbest bırakma. `gates.sessions` kapatır.
- **Görünürlük:** her işte önce plan (görev listesi), `statusline` (görev, plan adımı, koşan test, doğrulanacak dosya, diğer oturumlar), oturum banner'ı ve tur sonu ✅/❌ satırları `systemMessage` ile: modele token yok.
- **Canlı demo bulguları (terminalde gerçek Claude Code, Sonnet):** (1) Model dosyaları `Edit` yerine `Bash(python3 …)` ile yazdı; düzenleme kancaları hiç çalışmadı, Stop doğrulamadı, sahiplik yazılmadı. (2) Aynı yoldan başka oturumun dosyasına (`src/auth.py`) yazdı; `pre-edit` reddi atlandı. (3) Oturum başındaki plan notu yetmedi: görev listesi hiç açılmadı. (4) Durum satırı 118 sütunda model adıyla taştı.
- **Düzeltmeler:** `pre-bash` başında `bash_started` (tool_use_id işareti), PostToolUse `post-bash` komutun değiştirdiği dosyaları oturumun düzenlemesi yazar (başka oturumun o sırada yazdığı dosya onda kalır). `bash_guard`: başka oturumun dosyasına açıkça yazan komut (`sed -i`, `>`, `tee`, `cp`, `rm`, `git checkout --`, yazan satır içi betik) ve başka oturumun işi varken herkesin işini atan/taşıyan git (`stash` yolsuz, `reset --hard`, `checkout .`, `restore <dizin>`, `clean -f`, dal değişimi) reddedilir; başka repo ve `stash push -- <kendi dosyaların>` geçer. Kaçan değişiklik `post-bash` ile `decision: block` + uyarı. Plan notu artık her istekte `UserPromptSubmit` `prompt` (~45 token, `gates.plan`); oturum başı notu kalktı. Sonnet bunu da atladı, numaralı 5 adımlı istekte bile: TaskCreate ertelenmiş araç, yüklemeye uğraşmıyor. Şimdi çok adımlı görünen istek (2+ madde ya da 160+ karakter) emir kipinde not alır, tam ToolSearch sorgusuyla; görev listesine dokunulmazsa ilk değişiklikten (çok adımlıda ilk komuttan) sonra PostToolUse bir kez daha söyler (transcript istek başına en çok bir kez okunur; `asked`/`plan_seen` state'te; alt ajanlara değil). Durum satırı: plan yüzde çubuğu (`███░░░░░ 40% <adım>`), model adı yok (kullanıcının kendi satırı gösterir). Skill'ler `GATE` yolunu her komutta açık yazar: değişkenli komut izin sordu. Kullanıcı geri bildirimi: durum satırında tek tek test ve dosya bilgisi istemiyor, yüzde çubuğu yeter: satır artık plan çubuğu + adım (plan yoksa görev), testler için tek kelime (⏳/✅/⚠️) ve `👥 +N`; tur sonu satırı `✅ tests green in Ns`, dosya sayısı yok. Asıl neden bulundu: terminal CLI'da (2.1.353) görev listesi aracı varsayılan kapalı; araç listesinde TaskCreate/TodoWrite yok, model `ToolSearch select:TaskCreate` deneyip "No matching deferred tools" aldı. `CLAUDE_CODE_ENABLE_TODO_TOOLS=1` (settings `env`) açıyor, `todoFeatureEnabled` açmıyor. `statusline --install` bunu da açar (kullanıcı kendisi koymadıysa), `--remove` yalnızca eklediğini geri alır; plan notları araç yoksa cevapta kısa numaralı plan ister. `/sensei:do` panosu tek komut: `GATE dashboard` (status, report, metrics, coach_mode, journal, git status); model zincir komutta yine değişken kullanıp izin sorduruyordu.
- Açık: `cd src && sed -i … invoice.py` gibi göreli yol ön kontrolden kaçar, `post-bash` sonradan yakalar. Masaüstü uygulamasında durum satırı görünmeyebilir; banner ve tur sonu satırları orada da var.

### Sonra

- Stack paketleri (.NET, React): kapı komutları, review kontrolleri, hook tarifleri.
- Ekip modu (L4): ortak çıta, ortak metrik.
- Büyüme: `progress` (journal ve repodaki kanıttan seviye haritası), `mission`.

## 0.13 kararı: kapıdan talimata

Ne değişti: hook'lar (edit check, Stop gate, commit gate, session ayrımı, plan hatırlatıcısı, status line) ve git hook'ları kaldırıldı. `do` ve `ship` testleri ve typecheck'i işin sonunda tek çağrıda kendileri koşar; geniş suite CI'ın işi.

Changelog'daki gerekçeler: kapılar uzun işlerde zamanın çoğunu yiyordu (0.12.5: yavaş typecheck ve testler her edit'te koşuyordu; 0.12.6: reddedilen her commit gerçek ship'lerde 4–5 dakika bekliyordu; 0.12.8: uzun bir `do`'dan sonra ship dakikalarca sürüyordu). Hook'ların karmaşıklığı (paralel oturumlar, Windows, status line) her sürümde büyüdü.

Bedeli: "doğrulanmamış iş imkânsız" hedefi artık yok. Doğrulama modelin akışa uymasına bağlı. Zorlama isteyen ekip bunu CI'a ya da kendi git hook'larına koyar.

Açık soru: zorlamanın ucuz bir kısmı (ör. commit'te sadece secret ve silencer taraması, test koşmadan) geri gelmeli mi?

## 0.17 kararı: müdürün gözü

Sorun: iş birimi bir çözüm ister, ekip onu yapar, müdür gerisini görür. Fark kodda değil, işin resminde.

- Resmin bir kısmı istekten ve koddan çıkar: başta *Söylenmeyen* satırı, sonda dışarıdan göz. İkisi de komut eklemez; `do`'nun içindedir.
- Resmin gerisi yalnızca müdürün kafasında. İçeri `.sensei/lead.md` ile girer: her sözü, bir üst seviyede bir soruya çevrilir. Dosyada isim yok; ekip ortak kullanır.
- Amaç kullanıcının o soruyu kendisinin sorması: koç notu cevabı değil soruyu verir, `journal.md` ilk kimin gördüğünü sayar.
- Dışarıdan göz tek ajan, tek tur, en fazla üç not. Puanlayan ve tekrar tekrar cilalayan `critic`'e dönülmedi.

Açık soru: `lead.md` gerçek repoda ne kadar hızlı doluyor ve soruları gerçekten yeni boşluk yakalıyor mu? Dogfood gösterecek.

## 0.19 kararı: küçülme

Küçük bir denemede (Sonnet, tek ekran, her kol tek koşu) farkı müdürün yazılı soruları yarattı: soruları bilen iki kol 5 üzerinden 4,5, bilmeyen kol 2 aldı. sensei puanda aynı soruları taşıyan CLAUDE.md'yi geçmedi. Karar: sorular kurulumun başına alındı (0.18), müdür gözüne hizmet etmeyen altı parça çıkarıldı (0.19): repo audit'i, Claude ayar checkup'ı, `compare`, seviye tablosu, `integrate`, look script'i. Yukarıdaki planlarda geçen bu parçalar tarihçedir. Çıkarılan parçaların kendi değeri ayrıca ölçülmedi.

## Açık kararlar

1. ~~Kapılar varsayılan açık mı olsun?~~ Karar: `setup` sonrası açık; `.sensei/config.json` yoksa her hook hemen çıkar.
2. Commit gate hangi diff boyutunda review'u zorunlu tutsun? Şimdilik 150 satır ya da paylaşılan kod (`review_threshold_lines`, `shared_paths`); dogfood'dan sonra ayarlanır.
3. `critic` hangi modelle çalışsın: sonnet mi, haiku mu? Eval karar verir.
4. ~~Eski komutlar için alias tutulsun mu?~~ Karar: hayır; README'de eşleme tablosu var.
5. `craft`'ın `paths` ile tetiklenmesi beklendiği gibi çalışıyor mu? Denenecek.
6. ~~Hook script'leri JSON'u neyle okusun?~~ Karar: tek bir `python3` script'i (3.8+, yalnızca standart kütüphane). `jq` gerekmiyor.
