# sensei — Claude Code plugin planı

## Hedef kitle

Mid ve senior developer. Yazılımı zaten biliyor; DI, SOLID, test ve mimari anlatılmaz.
Eksik olan şu: AI'ı **kaldıraç** olarak kullanmak ve AI ile **sistem kurmak**.

İki çıktı:
1. **Proje**: daha sağlam, daha test edilebilir, AI'ın içinde verimli çalışabildiği bir repo.
2. **Dev**: "Claude'a prompt yazan" seviyesinden "AI workflow'u ve AI özelliği tasarlayan" seviyesine.

## Ton ve davranış ilkeleri

- **Peer tonu.** Hoca değil, deneyimli bir meslektaş. Temel anlatım yok, trade-off konuşulur.
- **Varsayılan sessiz.** Akışı bölmez. Oturum başına en fazla 1 kısa "leverage notu".
- **Kanıta dayalı ilerleme.** Seviye atlamak için repoda somut bir çıktı gerekir (skill, hook, eval…).
- **Bağımlılık değil yetkinlik.** Ölçüt: dev AI'ı daha iyi yönetiyor mu, AI'ın hatasını daha hızlı yakalıyor mu?
- **Stack-agnostic çekirdek, stack paketleri ek.** İlk paketler .NET ve React.

## Plugin yapısı

```
sensei/
├── .claude-plugin/
│   ├── plugin.json
│   └── marketplace.json
├── skills/
│   ├── coach/            # model çağırır: iş sırasında leverage notları
│   │   └── SKILL.md
│   ├── onboard/          # /sensei:onboard — profil mülakatı
│   ├── audit/            # /sensei:audit — repo + AI-readiness denetimi
│   ├── checkup/          # /sensei:checkup — Claude dosyalarını incele ve düzelt
│   │   └── references/checks.md
│   │   └── references/ai-readiness-rubric.md
│   ├── review/           # /sensei:review — diff review (AI'ın yazdığı kod dahil)
│   ├── challenge/        # /sensei:challenge — tasarım kararını sorgula
│   ├── mission/          # /sensei:mission — müfredattan sıradaki görev
│   │   └── references/curriculum.md
│   ├── retro/            # /sensei:retro — oturum sonu değerlendirme
│   └── progress/         # /sensei:progress — seviye haritası
├── agents/
│   ├── repo-auditor.md       # read-only, ağır tarama
│   └── readiness-scorer.md   # rubric'e göre puanlama
├── hooks/
│   ├── hooks.json
│   └── session-start.sh      # profil + aktif görev özetini context'e ekler
├── stacks/
│   ├── dotnet.md
│   └── react.md
└── README.md
```

## Veri: nerede ne tutulur

| Veri | Yer | Neden |
|---|---|---|
| Dev profili, seviyeler, journal | `~/.claude/sensei/` | Kişiye ait, projeler arası taşınır |
| Proje audit sonuçları, aktif görev | `<repo>/.sensei/` | Projeye ait. Ekip paylaşmak isterse commit eder |

Profil özeti SessionStart hook ile 300 token altında enjekte edilir. Detay gerektiğinde dosyadan okunur.

## Bileşenler

### onboard
5-8 soruluk mülakat: stack, deneyim, AI kullanım alışkanlığı, hedef (ör. "ekibime AI workflow kurmak", "ürüne AI özelliği eklemek"). Ardından kısa bir repo taraması yapılır ve başlangıç seviyesi önerilir.

### coach (otomatik)
Sadece şu anlarda konuşur:
- Tekrarlayan bir iş görür: "Bu 3. benzer refactor, skill'e dönüştürülebilir."
- Doğrulamasız bir değişiklik görür: "Bunu kanıtlayacak bir test ya da hook yok."
- Context israfı görür: "CLAUDE.md'de bu bilgi olsaydı her seferinde aranmazdı."

Modlar: `off` / `light` (varsayılan) / `deep`.

### audit
İki eksende denetler:
- **Engineering:** mimari sınırlar, test oracle kalitesi, coupling, güvenlik kokuları.
- **AI-readiness:** CLAUDE.md kalitesi, modüllerin gezilebilirliği, testlerin AI'ın kendi kendini doğrulamasına yetip yetmediği, build/test komutlarının tek adımda çalışması, hook ve guardrail'ler.

Çıktı: öncelikli bulgu listesi. Her bulgu için "etki", "çözüm" ve "Claude ile nasıl yapılır".

### review
Diff review. Senior'a özel açı: **AI'ın yazdığı kodun tipik hataları** (aşırı soyutlama, uydurma API, sessiz davranış değişikliği, testi geçmek için kodu bükmek). Amaç dev'in AI çıktısını review etme kasını geliştirmek.

### challenge
Dev bir tasarım kararı söyler, sensei sorgular: alternatifler, failure mode'lar, geri dönülebilirlik. Kararı ADR'a yazdırır.

### mission
Müfredattan bir sonraki görevi dev'in **kendi reposuna** uyarlayarak verir. Tamamlanma kriteri net olur ve repoda doğrulanabilir.

### retro
Oturum sonunda: ne yapıldı, AI nerede hızlandırdı ve nerede yanılttı, bir dahakine ne değişmeli. Journal'a yazar, profili günceller.

### progress
Track × seviye matrisini, son kanıtları ve önerilen sıradaki görevi gösterir.

## Müfredat (mid/senior)

Beş track, her birinde dört seviye:

| Track | Konu |
|---|---|
| **A. Context engineering** | CLAUDE.md, repo navigability, memory, prompt yapısı |
| **B. Verification** | Test-as-oracle, AI ile TDD, AI çıktısı review, guardrail hook'ları |
| **C. Delegation** | Plan mode, task boyutlama, subagent, paralel session ve worktree |
| **D. Extending** | Skill, command, hook, MCP server, ekip plugin'i |
| **E. AI product building** | Claude API, tool use, agent tasarımı, RAG, evals, maliyet ve latency |

Seviyeler:
- **L1 Kullanır**: hazır özelliği bilinçli kullanır.
- **L2 Yapılandırır**: kendi reposuna göre ayarlar.
- **L3 İnşa eder**: yeni bir skill, hook, MCP ya da AI özelliği yazar.
- **L4 Standartlaştırır**: ekibe yayar, ölçer, eval kurar.

Örnek görev (D-L3): "Bu repo için migration'ları kontrol eden bir hook yaz. Kriter: hatalı migration'da hook işlemi bloklar."

## Fazlar

**MVP** (kendi projende dogfood)
- plugin iskeleti, `onboard`, `audit` + rubric, `coach` (light), SessionStart hook
- Bitti kriteri: gerçek bir .NET/React reposunda audit anlamlı ve uygulanabilir 5+ bulgu üretiyor; coach bir oturumda en fazla 1 kez konuşuyor.

**v0.2** (eklendi)
- `checkup`: CLAUDE.md, `.claude/` ayarları, hook, skill, agent ve `.mcp.json` dosyalarını inceler; broken, risk, drift ve waste olarak raporlar, onaylanan düzeltmeleri uygular.

**v0.3** (eklendi)
- Track F: Craft. `brief` (iş odaklı brief), `polish` (craft skoru ve 1-2 tur iyileştirme), `compare` (iki işi karşılaştırıp arkasındaki alışkanlığı bulur), `help` (sıradaki adımı önerir).
- `.sensei/taste.md`: projenin kalite çıtası; SessionStart hook her oturuma yükler.

**v0.4** (eklendi)
- Var olan kod üzerinde çalışma: `fix` (önce repro, kök neden, regresyon testi, aynı hatanın kardeşleri), `review` (commit/PR öncesi: doğruluk, AI kodunun tipik hataları, etki alanı, PR açıklaması), `redesign` (beğenilmeyen ekran: 2-3 wireframe yönü, kaybedilmemesi gerekenler listesi, adım adım yeniden kurma).
- `brief`'e değişiklik modu, `polish`'e sadece değişen kısmı puanlayan diff modu.

**v0.4 ek**
- `do`: tek giriş noktası. Kullanıcı derdini yazar, sensei uygun akışı (fix, brief+build, redesign, polish, review, compare, audit, checkup, onboard ya da doğrudan yapmak) seçip çalıştırır.

**v2**
- `mission` + müfredat, `retro`, `progress`, `review`
- Bitti kriteri: 2 haftalık kullanımda en az 3 görev tamamlanmış, journal birikmiş.

**v3**
- `challenge` + ADR, stack paketleri, evals (skill tetikleme ve çıktı kalitesi), marketplace yayını

## Açık kararlar

1. İsim: `sensei` mı, başka bir şey mi?
2. Skill içerik dili İngilizce, kullanıcıyla konuşma dili otomatik. Onay?
3. MVP için test reposu hangisi?
4. Ekip modu (ortak `.sensei/` ve ekip seviye haritası) MVP dışı mı kalsın?
