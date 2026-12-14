<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo-dark.png">
    <img alt="sensei" src="assets/logo-light.png" width="420">
  </picture>
</p>

<p align="center"><b>Claude Code için AI-native mühendislik koçun.</b></p>

<p align="center"><a href="README.md">English</a></p>

<p align="center">
  <a href="assets/sensei-intro.mp4"><img src="assets/sensei-intro-poster.png" alt="73 saniyelik tanıtım videosunu izle (İngilizce)" width="270"></a>
</p>

İki geliştirici aynı AI'ı kullanıyor. Birinin ekranları sadece iş görüyor, diğerininkini insanlar kullanmayı seviyor. Fark modelde değil; brief'te, kalite çıtasında ve son rötuş turunda. sensei bu alışkanlıkları senin kendi kodun üzerinde öğretir. Mid ve senior geliştiriciler için yapıldı, temel konuları anlatmaz.

- **Daha iyi iş:** kullanıcının işini tarif eden brief'ler, yaptığın işe bir craft skoru ve işi "iş görüyor" seviyesinden "kullanması keyifli" seviyesine taşıyan bir polish turu. Var olan kodda da çalışır: bug düzeltme, var olan ekrana feature ekleme, ekranı baştan düzenleme ve her PR öncesi review.
- **Daha iyi repo:** mühendislik ve AI-readiness denetimi, ayrıca CLAUDE.md ve `.claude/` kurulumundaki bozuklukları bulan bir checkup.
- **Daha iyi sen:** altı gelişim track'i, kanıta dayalı seviyeler ve doğru anda tek satırlık koçluk notları. Varsayılan olarak sessizdir.

## Yenilikler

**0.4.0**
- `/sensei:do`: tek komut. Derdini kendi cümlelerinle yaz, sensei uygun akışı seçer.
- Var olan kod üzerinde çalışma desteği:
  - Bug'lar için `/sensei:fix`: önce hatayı yeniden üretir, sonra kök nedeni bulur ve regresyon testi yazar.
  - Commit ya da PR öncesi `/sensei:review`.
  - Beğenmediğin ekranlar için `/sensei:redesign`.
- `brief` var olan ekranlar için değişiklik moduna geçebiliyor. `polish` sadece değiştirdiğin kısmı puanlayabiliyor.

**0.3.0**: Craft track'i: `brief`, `polish`, `compare`, `help` ve `.sensei/taste.md` kalite çıtası.
**0.2.0**: CLAUDE.md ve `.claude/` dosyaları için `checkup`.
**0.1.0**: `onboard`, `audit` ve koç.

Zaten kurduysan güncelleme adımları için [Kurulu sensei'yi güncellemek](#kurulu-senseiyi-güncellemek) bölümüne bak.

---

## İçindekiler

1. [Gereksinimler](#1-gereksinimler)
2. [Kurulum](#2-kurulum)
3. [İlk 15 dakika](#3-ilk-15-dakika)
4. [Günlük döngü](#4-günlük-döngü)
5. [Komut referansı](#5-komut-referansı)
6. [Koçluk](#6-koçluk)
7. [sensei'nin oluşturduğu dosyalar](#7-senseinin-oluşturduğu-dosyalar)
8. [Ekiple kullanım](#8-ekiple-kullanım)
9. [Güncelleme ve kaldırma](#9-güncelleme-ve-kaldırma)
10. [Sorun giderme](#10-sorun-giderme)
11. [Sık sorulanlar](#11-sık-sorulanlar)

---

## 1. Gereksinimler

- Plugin destekleyen bir **Claude Code**. sensei, Claude Code'un çalıştığı her yerde çalışır: terminal, IDE eklentileri, masaüstü uygulaması.
- Oturum başı hook'u için **bash**. macOS ve Linux'ta zaten var. Windows'ta WSL ya da Git Bash kullan.
- **git** önerilir. Bazı komutlar çalışma ağacındaki değişikliklere bakar.

## 2. Kurulum

### A yolu: GitHub'dan (önerilen)

Claude Code içinde şunları çalıştır:

```
/plugin marketplace add ridvanc/sensei
```

```
/plugin install sensei@sensei-marketplace
```

Ardından Claude Code'u yeniden başlat.

### B yolu: yerel klondan

Değişiklik denemek ya da kendi fork'unu kullanmak için:

```bash
git clone https://github.com/ridvanc/sensei.git
```

```bash
claude --plugin-dir /path/to/sensei
```

Bu yolla plugin sadece o oturum boyunca aktif olur.

### Çalıştığını kontrol et

Claude Code'da `/sensei` yaz. `sensei:help`, `sensei:onboard`, `sensei:audit` ve diğer komutları görmelisin. Sonra şunu çalıştır:

```
/sensei:help
```

Komutlar görünmüyorsa [Sorun giderme](#10-sorun-giderme) bölümüne bak.

## 3. İlk 15 dakika

Claude Code'u boş bir klasörde değil, üzerinde çalıştığın gerçek bir projede aç.

### Adım 1: `/sensei:onboard` (~5 dakika)

İki kısa grup halinde şunları sorar:
- rolün, deneyimin ve kullandığın teknolojiler,
- AI'ı bugün nasıl kullandığın (autocomplete'ten kendi skill'lerini yazmaya kadar),
- önümüzdeki 3 ay için hedefin (örneğin "işlerim daha cilalı olsun"),
- AI'ın seni en çok nerede yarı yolda bıraktığı,
- koçun ne sıklıkla konuşmasını istediğin.

Repoya da hızlıca bakar: CLAUDE.md, `.claude/` klasörü, testler ve CI var mı. Sonra altı track için başlangıç seviyeleri önerir. Yanlış olanları düzeltebilirsin. Sonuç `~/.claude/sensei/profile.md` dosyasına kaydedilir.

### Adım 2: `/sensei:audit` (2-5 dakika)

İki salt-okunur agent repoyu paralel tarar: biri mühendislik kalitesine, diğeri AI-readiness'a bakar. Sonuçta şunları alırsın:
- 24 üzerinden bir AI-readiness skoru,
- ilk 3 öncelik: her biri için dosya referansı, neden önemli olduğu, nasıl düzeltileceği ve Claude ile nasıl yapılacağı,
- `.sensei/audit.md` dosyasına kaydedilmiş rapor.

Bir öncelik seç ve düzelt. İstersen Claude yapıp açıklar, istersen sen yazarsın ve Claude review eder.

### Adım 3: `/sensei:checkup` (1-2 dakika)

Repoda `CLAUDE.md`, `.claude/` ya da `.mcp.json` varsa bu dosyalarda şunları bulur:
- hiç tetiklenmeyen hook'lar,
- yazım hatalı izin kuralları,
- artık var olmayan komutlar,
- repoya girmiş secret'lar,
- boşa harcanan context.

Onayladığın düzeltmeleri uygular.

Kurulum tamam. Bundan sonra sen çağırana kadar sensei çoğunlukla sessiz kalır.

### Hatırlaman gereken tek komut

```
/sensei:do <ne istediğin ya da ne sorun olduğu, kendi cümlelerinle>
```

Hangi komutun uygun olduğunu bilmen gerekmez. Derdini yaz, sensei uygun akışı seçip çalıştırır. Hangi akışı neden seçtiğini de tek satırda söyler.

```
/sensei:do mapping ekranı yeni partnerda ZeroDivisionError ile patlıyor   → fix
/sensei:do mapping ekranına toplu export butonu ekle                      → brief (değişiklik modu), sonra geliştirme
/sensei:do mapping ekranını beğenmiyorum, fazla teknik                    → redesign
/sensei:do getData'nın adını fetchHotels yap                              → doğrudan yapar
```

Bir işte süreci atlamak istersen "direkt yap" demen yeterli. İş bitince sensei polish ya da review gibi sıradaki adımı önerir ama sen istemeden başlatmaz. Aşağıdaki özel komutlar, doğrudan kullanmak istediğinde orada.

## 4. Günlük döngü

sensei'nin asıl faydası burada. Kullanıcıya dokunan her işte kullan: bir ekran, bir akış ya da başkalarının çağırdığı bir API.

```
 brief  ──►  geliştir  ──►  polish  ──►  yayınla
   ▲                           │
   └──── taste.md ◄────────────┘
```

**1. Geliştirmeden önce brief yaz.**

```
/sensei:brief partner alan eşleştirme ekranı
```

sensei en fazla 5 soru sorar:
- Kim kullanacak?
- Ekranı açarken aklında hangi soru var?
- Başarı neye benziyor?
- Benzemesi gereken bir örnek var mı?
- Kısıtlar neler?

Sonra brief'i yazar ve tek satırlık isteğinde neyin eksik olduğunu gösterir. *Veriyi* tarif eden bir istek, veriyi gösteren bir ekran getirir. *Kullanıcının işini* tarif eden bir brief ise o iş için tasarlanmış bir ekran getirir.

**2. Geliştir.** Brief'le birlikte Claude'la her zamanki gibi çalış.

**3. Çalışınca polish yap.**

```
/sensei:polish src/pages/Mapping
```

sensei sonuca, kullanıcı nasıl görecekse öyle bakar. Uygulama çalışıyor ve tarayıcı aracı varsa ekranı açar, yoksa kodu okur. İşi 10 craft ilkesine göre puanlar, eksikleri listeler ve seçtiklerini 1-2 turda düzeltir. Örnek: "9/20 → 17/20".

**4. Öğrendiğini sakla.** Bir ilke tekrar tekrar karşına çıkınca sensei onu `.sensei/taste.md` dosyasına eklemeyi önerir. Sonraki her oturum bu ilkeleri yükler. Böylece çıta bir kez konur ve sonraki tüm işlere uygulanır.

**Birinin işi seninkinden iyi görünüyorsa** ikisini yan yana koy:

```
/sensei:compare ~/Desktop/onun-ekrani.png ~/Desktop/benim-ekranim.png
```

Ekran görüntülerini doğrudan prompt'a da yapıştırabilirsin. sensei somut farkları ve her farkın arkasındaki alışkanlığı açıklar: brief, iterasyon, sonucu gözle kontrol etmek ya da kalite çıtası.

### Var olan kod üzerinde çalışmak

Çoğu gün yeni ekran yapmazsın. Bug düzeltirsin, var olan bir ekrana bir şey eklersin ya da beğenmediğin bir ekranı yeniden düzenlersin. Her durumun kendi döngüsü var:

| Durum | Döngü |
|---|---|
| **Bug düzeltmek** | `/sensei:fix` ──► `/sensei:review` |
| **Var olan ekrana feature eklemek** | `/sensei:brief` (değişiklik modu) ──► geliştir ──► `/sensei:polish` (sadece değişen kısım) ──► `/sensei:review` |
| **Bir ekranı beğenmiyorsun** | `/sensei:redesign` ──► `/sensei:review` |
| **Çalışan bir ekranı toparlamak** | `/sensei:polish` ──► `/sensei:review` |

**Bug düzeltmek**

```
/sensei:fix yeni partnerlarda toplam NaN% görünüyor
```

Issue, hata mesajı ya da stack trace de yapıştırabilirsin. sensei şunları yapar:
1. Bug'ı önce başarısız bir testle yeniden üretir. Test kırmızı olmadan kodu değiştirmez.
2. Kök nedeni bulur ve üç satırda açıklar: belirti, neden, neden gözden kaçtığı.
3. En küçük düzeltmeyi yapar, araya refactor karıştırmaz.
4. Düzeltmeyi kanıtlar: test yeşile döner, ilgili testler de geçer.
5. Aynı hatanın kodda başka yerlerde olup olmadığını arar.
6. Commit mesajına hazır bir özet yazar.

Bir düzeltme sadece belirtiyi yamıyorsa bunu da söyler. Örneğin null kontrolünü, kötü değerin oluştuğu yere değil göründüğü yere koymak.

**Var olan ekrana feature eklemek**

```
/sensei:brief mapping ekranına toplu export butonu ekle
```

`brief` ekranın zaten var olduğunu fark eder ve değişiklik moduna geçer. Önce mevcut ekranı okur; bugünkü akışı, değişiklikten sonraki akışı ve "bozulmaması gerekenler" listesini yazar. Geliştirme bitince `/sensei:polish` sadece dokunduğun kısmı puanlar ve o bölgede en fazla iki küçük "bulduğundan iyi bırak" önerisi sunar. Sen istemedikçe ekranın tamamını yeniden tasarlamaz.

**Bir ekranı beğenmiyorsun**

```
/sensei:redesign src/pages/Mapping   fazla teknik, kullanıcı kayboluyor
```

sensei önce ekranın bugün yaptığı her şeyi listeler, böylece kullanıcıların alıştığı hiçbir şey kaybolmaz. Sonra kullanıcının işini yeniden kurar, yapısal sorunları teşhis eder ve wireframe olarak 2-3 farklı yön önerir. Sen birini seçersin, ekranı adım adım yeniden kurar: önce yapı, sonra durumlar, en son metinler. Sonunda önce/sonra skorunu gösterir, örneğin "6/20 → 16/20".

**Her commit ya da PR öncesi**

```
/sensei:review
```

sensei bir karar verir (Ship, Ship after fixes ya da Rework) ve en fazla 10 bulgu listeler. Şunlara bakar:
- AI'ın yazdığı kodda tipik hatalar: uydurma API'ler, geçsin diye bükülmüş testler, zaten var olan bir helper'ın kopyası;
- etki alanı: değiştirdiğin şeyi çağıran her yer;
- test kapsamı;
- dokunulan arayüzün craft kalitesi.

PR açıklamasını da taslak olarak yazar.

## 5. Komut referansı

| Komut | Ne zaman | Argüman | Çıktı |
|---|---|---|---|
| `/sensei:do` | Her şey: kendi cümlelerinle anlat | serbest metin, ekran görüntüsü, hata mesajı | sensei aşağıdaki akışlardan uygun olanı seçip çalıştırır |
| `/sensei:help` | Ne yapacağından emin değilsen | yok | Komut haritası ve önerilen tek sonraki adım |
| `/sensei:onboard` | İlk kez, ya da profili yenilemek için | yok | `~/.claude/sensei/profile.md` |
| `/sensei:brief` | Kullanıcıya dokunan bir şey yapmadan ya da var olan ekranı değiştirmeden önce | ne yapmak ya da değiştirmek istediğin | `.sensei/briefs/<tarih>-<isim>.md` |
| `/sensei:fix` | Düzeltilecek bir bug varsa | bug açıklaması, issue, hata mesajı ya da stack trace | Repro testi, kök neden, düzeltme, aynı hatanın diğer yerleri, commit özeti |
| `/sensei:redesign` | Var olan bir ekranı beğenmiyorsan | ekran (dosya, klasör, URL ya da ekran görüntüsü), istersen neyi beğenmediğin | Kaybedilmemesi gerekenler listesi, 2-3 wireframe yönü, adım adım yeniden kurulum |
| `/sensei:review` | Commit ya da PR öncesi | isteğe bağlı base branch, commit ya da PR | Karar, bulgular, PR açıklaması |
| `/sensei:polish` | Çalışıyor ama kaba ya da teknik duruyorsa | dosya, klasör, URL ya da ekran görüntüsü (varsayılan: commit edilmemiş değişiklikler) | Craft skoru, eksikler, onayladığın düzeltmeler |
| `/sensei:compare` | Başka bir iş seninkinden iyi görünüyorsa | önce referans, sonra seninki: görsel, yol, URL ya da PR | Fark tablosu, arkadaki alışkanlıklar, iyileştirme planı |
| `/sensei:audit` | Repo sağlığı için, ya da "önce neyi düzelteyim?" | isteğe bağlı yol ya da odak alanı | `.sensei/audit.md` |
| `/sensei:checkup` | Claude kurulumun tuhaf davranıyorsa | `~/.claude`'u da dahil etmek için `--user`, isteğe bağlı yol | Dört gruplu bulgular (broken, risk, drift, waste) ve onayladığın düzeltmeler |
| `/sensei:coach` | Koçun konuşma sıklığını değiştirmek için | `off`, `light` ya da `deep` | Profilini günceller |

Bazı skill'ler uygun durumda kendiliğinden devreye girer. Örneğin "hook'um neden tetiklenmiyor?" diye sorarsan `checkup`, "bu ekran fazla teknik" dersen `polish` başlar.

## 6. Koçluk

Her oturumun başında bir hook en fazla ~2.200 karakterlik bir özet yükler: profilin, projenin kalite çıtası ve açık audit öncelikleri. Bir iş bittikten sonra Claude tek bir satır ekleyebilir:

> sensei › Bu ekran iki şemayı yan yana gösteriyor. Kullanıcı hazır olup olmadığını bilmek istiyor; /sensei:polish bunu "ne eksik" satırı olan bir önizlemeye çevirebilir. (Track F)

Koç sadece net sinyallerde konuşur:
- bir skill'in devralabileceği tekrarlayan elle yapılan işler,
- doğrulanmadan giren bir değişiklik,
- Claude'un tekrar keşfetmek zorunda kaldığı, aslında CLAUDE.md'de olması gereken bilgiler,
- fazla büyük bir görev,
- bir hook'un yapabileceği elle yapılan bir kontrol,
- kullanıcının işi yerine veri modelini gösteren bir ekran,
- polish turu yapılmadan kabul edilmiş bir ilk taslak.

| Mod | Davranış |
|---|---|
| `off` | Sessiz, sadece sorarsan konuşur. Kalite çıtası yine uygulanır. |
| `light` (varsayılan) | Oturum başına en fazla 1 not. |
| `deep` | Oturum başına 3 nota kadar, ayrıca ~10 dakikalık alıştırmalar önerir. |

Her zaman doğrudan da sorabilirsin: "Bunu Claude ile nasıl daha iyi yapardım?"

### Track'ler ve seviyeler

| Track | Odak |
|---|---|
| A. Context engineering | CLAUDE.md, reponun gezilebilirliği, memory |
| B. Verification | Doğrulama aracı olarak testler, AI çıktısının review'ı, guardrail hook'ları |
| C. Delegation | Planlama, görevleri boyutlandırma, subagent'lar, paralel çalışma |
| D. Extending | Skill'ler, hook'lar, MCP, ekip plugin'leri |
| E. AI product building | Claude API, tool use, agent'lar, eval'ler |
| F. Craft | Brief, kalite çıtası, polish turları, taste |

Her track'te dört seviye var: L1 kullanır, L2 yapılandırır, L3 inşa eder, L4 ekip için standartlaştırır. Bir seviyeye çıkmak için niyet yetmez, repoda kanıt gerekir.

## 7. sensei'nin oluşturduğu dosyalar

| Dosya | İçerik | Commit edilsin mi? |
|---|---|---|
| `~/.claude/sensei/profile.md` | Profilin, seviyelerin, koç modu | Hayır: kişisel, repo dışında durur |
| `~/.claude/sensei/journal.md` | Koçluk notlarının kaydı | Hayır: kişisel |
| `.sensei/taste.md` | Projenin kalite çıtası | **Evet**: ekip aynı çıtayla çalışır |
| `.sensei/audit.md` | Son audit raporu | İsteğe bağlı |
| `.sensei/briefs/` | Brief'ler | İsteğe bağlı, PR açıklamalarında işe yarar |

Kalite çıtası dışındaki her şeyi git dışında tutmak için `.gitignore` dosyasına şunu ekle:

```gitignore
.sensei/*
!.sensei/taste.md
```

Hepsi düz Markdown dosyası, elle düzenleyebilirsin. Örneğin bir seviyeyi düşürebilir ya da `taste.md` dosyasına doğrudan ilke ekleyebilirsin.

## 8. Ekiple kullanım

Repoyu açan herkese Claude Code'un sensei'yi önermesi için projenin `.claude/settings.json` dosyasına şunu ekle:

```json
{
  "extraKnownMarketplaces": {
    "sensei-marketplace": {
      "source": { "source": "github", "repo": "ridvanc/sensei" }
    }
  },
  "enabledPlugins": {
    "sensei@sensei-marketplace": true
  }
}
```

Sonra:
- `.sensei/taste.md` dosyasını commit et. Böylece tüm ekip tek bir kalite çıtasıyla çalışır.
- Birkaç haftada bir `/sensei:audit` çalıştır. Rapor bir önceki çalıştırmaya göre farkı gösterir.
- Her geliştirici bir kez `/sensei:onboard` çalıştırır. Profiller kişisel kalır.

## 9. Güncelleme ve kaldırma

### Kurulu sensei'yi güncellemek

Güncelleme iki adımda yapılır: önce marketplace'i yenilersin, böylece Claude Code yeni sürümün varlığını öğrenir; sonra plugin'i güncellersin. Terminalden:

```bash
claude plugin marketplace update sensei-marketplace
```

```bash
claude plugin update sensei@sensei-marketplace
```

Claude Code'u yeniden başlat. Sonra sürümü kontrol et:

```bash
claude plugin list
```

Aynısını Claude Code içinden de yapabilirsin: `/plugin marketplace update sensei-marketplace` çalıştır, sonra `/plugin` menüsünü aç, kurulu plugin'ler altında sensei'yi seç ve güncelle.

Yerel bir klonu `--plugin-dir` ile kullanıyorsan klonun içinde `git pull` yapman yeterli. Sonra Claude Code'u yeniden başlat.

Kaldırmak için:

```
/plugin uninstall sensei@sensei-marketplace
```

```
/plugin marketplace remove sensei-marketplace
```

Kişisel verilerini de silmek için:

```bash
rm -rf ~/.claude/sensei
```

Proje dosyaları her reponun `.sensei/` klasöründe durur. Artık istemiyorsan oradan sil.

## 10. Sorun giderme

**`/sensei:...` komutları görünmüyor.**
Claude Code'u yeniden başlat. Sonra `/plugin` menüsünü aç ve `sensei`'nin kurulu ve etkin olduğunu kontrol et. `--plugin-dir` kullanıyorsan yolun `.claude-plugin/` klasörünü içeren klasörü gösterdiğinden emin ol.

**Koç hiç konuşmuyor.**
Bu genelde bilerek böyle: varsayılan ayarda oturum başına en fazla 1 not düşer, o da sadece net sinyallerde. `~/.claude/sensei/profile.md` dosyasındaki `coach_mode` değerinin `off` olmadığını kontrol et ya da bir süreliğine `/sensei:coach deep` moduna geç.

**Koç fazla konuşuyor.**

```
/sensei:coach off
```

**Oturum başı context'i gelmiyor.**
Hook'un çalışması için `bash` gerekir. Çıktısını görmek için hook'u elle çalıştır:

```bash
bash /path/to/sensei/hooks/session-start.sh
```

Windows'ta Claude Code'u WSL ya da Git Bash içinden çalıştır.

**Seviyelerim yanlış.**
`~/.claude/sensei/profile.md` dosyasındaki `## Levels` tablosunu düzenle ya da `/sensei:onboard` komutunu tekrar çalıştırıp "güncelle" seçeneğini seç.

**Audit büyük bir monorepo'da çok uzun sürüyor.**
Tek bir alana odakla: `/sensei:audit src/billing`.

## 11. Sık sorulanlar

**sensei kodumu bir yere gönderiyor mu?**
Hayır. sensei sadece Markdown talimatlardan ve bir bash script'inden oluşur, kendi başına hiçbir ağ çağrısı yapmaz. Kodun sadece Claude Code'un zaten gönderdiği yere gider.

**Token harcatır mı?**
Biraz. Oturum başı context'i en fazla ~2.200 karakter. Komutlar, aynı büyüklükteki herhangi bir Claude görevi kadar tutar. Audit iki agent'ı daha küçük bir modelle çalıştırır.

**.NET, Java, Python, Go ile çalışır mı?**
Evet. Kontroller teknolojiden bağımsızdır. Audit, .NET ve React için ek ipuçları da içerir.

**Kontrol listelerini değiştirebilir miyim?**
Evet. Repoyu fork'la ve `skills/*/references/` altındaki dosyaları düzenle: craft kontrol listesi, AI-readiness rubric'i ve seviyeler. Projeye özel kurallar içinse `.sensei/taste.md` dosyasını kullan.

---

MIT Lisansı · [Yol haritası](PLAN.md)
