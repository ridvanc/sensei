<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo-dark.png">
    <img alt="sensei" src="assets/logo-light.png" width="420">
  </picture>
</p>

<p align="center"><b>Claude Code için kıdemli meslektaş iş akışı.</b></p>

<p align="center"><a href="README.md">English</a> · <a href="CHANGELOG.md">Changelog</a></p>

sensei, Claude Code için üç komuttur: repo başına bir kez `setup`, her iş için `do`, işi bitirmek için `ship`. Mid ve senior geliştiriciler için yapıldı; temel konuları anlatmaz.

Dürüst haliyle ne olduğu: Claude'un nasıl çalıştığını belirleyen Markdown talimatları ve skill'lerin çağırdığı küçük bir Python yardımcısı. **Hiç hook çalıştırmaz.** Komutlar arasında işi kendiliğinden kontrol eden ya da bir commit'i durduran bir şey yok. Kalite, Claude'un izlediği akıştan gelir: düzeltmeden önce kırmızı bir test, işin kendi testleri ve typecheck'in sonda bir kez koşması, gerçek ekrana bir bakış ve commit'ten önce kısa bir review. Geniş test koşusu CI'ın işi.

- **Müdürünün işe nasıl baktığını öğrenir, sana da öğretir.** İşin kalbi bu. Her "bunu niye görmediniz?" `.sensei/lead.md`'de bir soruya dönüşür ve uyduğu bir sonraki işten önce sorulur. Koç sana sadece cevabı değil soruyu verir, sen onu ilk soran olana kadar.
- **Tek giriş noktası.** `/sensei:do` ne dediğini okur ve akışı seçer: fix, yeni ekran, değişiklik, redesign, polish, refactor, kural, audit ya da doğrudan düzenleme.
- **İsteğin söylemediğini görür.** Claude işe başlarken kimsenin söylemediğini söyler: kısmen ödenmiş fatura, başka rakam gösteren ekstre, sadece yazılım için duran buton. İş bitince, o işi yapmamış bir ajan sonuca dışarıdan bakar.
- **Sadece çalışan değil, kullanılan ekranlar.** Kullanıcının işini anlatan bir brief, ürünün kendi bileşenleri, her durumun kurulması ve gerçek ekrana bir bakış.
- **Tek ekip, tek Claude.** Ekip kuralları, proje haritası ve UX kalıpları commit'lenen `.sensei/` içinde durur; her geliştiricinin Claude'u aynı şekilde çalışır.
- **Az token, az tur.** İş yapılırken hiçbir şey koşmaz; kontroller sonda tek shell çağrısında bir kez koşar. Oturum başına sabit maliyetin 700 token'ın altında kaldığı CI'da kontrol edilir.

## Gereksinimler

- Plugin desteği olan Claude Code: terminal, IDE eklentileri ya da masaüstü uygulaması.
- git.
- python3 (3.8 ya da üstü), `/sensei:setup` ve `learn` akışı için.
- Projede Node ve Playwright, sadece look script'i için. Bunlar yoksa Claude ekrana başka bir yolla bakar ya da ekranın görülmediğini söyler.

## Kurulum

Claude Code içinde:

```
/plugin marketplace add ridvanc/sensei
```

```
/plugin install sensei@sensei-marketplace
```

Claude Code'u yeniden başlat ve `/sensei` yaz: `sensei:setup`, `sensei:do` ve `sensei:ship` görünmeli.

Yerel bir klondan: `claude --plugin-dir /path/to/sensei` (sadece o oturum için).

## Repoyu kurmak

```
/sensei:setup
```

Repo başına bir kez, yaklaşık beş dakika:

1. **Profil** (ilk seferde): rolün, AI'ı nasıl kullandığın, hedeflerin, koç modu.
2. **Müdürünün soruları**: aklında kalan iki üç söz ("bunu niye görmediniz") ilk sorulara dönüşür. Aklına gelmiyorsa beş soruluk hazır liste, müdürünün git'teki düzeltmeleri, review yorumları ya da ona göndereceğin bir mesaj.
3. **Komutlar**: sensei build ve test-files komutlarını tahmin eder, sen tek seferde onaylarsın. `.sensei/config.json`'a yazılır.
4. **Ekip kuralları**, varsa, `.sensei/team.md`'ye.
5. **Temizlik**: eski bir sensei'nin kurduklarını kaldırır (bkz. [0.12 ve öncesinden geçiş](#012-ve-öncesinden-geçiş)).
6. CLAUDE.md ve `.claude/` için **hızlı checkup**.
7. **UI haritası** ve **proje haritası**: ürünün bileşenleri ve altın ekran, her iş türü için bir referans dosya.
8. Mühendislik kalitesi ve AI'a hazırlık **audit**'i, istersen şimdi.

`/sensei:setup <bölüm>` tek bir bölümü yeniden çalıştırır: `profile`, `commands`, `cleanup`, `ui`, `map`, `lead`, `audit`.

## Günlük kullanım

```
/sensei:do <ne istediğin ya da ne bozuk>
/sensei:ship
```

| Ne dersen… | Akış |
|---|---|
| "bu kolon neden eklenmiş", "kim değiştirmiş", "ne yapılabilir yaz, kodlama yapma" | **ask**: önce cevap, geçmişi PR'ıyla birlikte, karşı tarafa atabileceğin bir metin. Dosya değişmez |
| stack trace, "X NaN gösteriyor", "çalışmıyor" | **fix**: önce kırmızı test, kök neden, en küçük düzeltme, aynı bug başka yerde var mı |
| "bir ayarlar sayfası ekle" | **craft, yeni**: kısa bir brief, ürünün bileşenleriyle kurulur, ekrana bir bakış |
| "fatura tablosuna export butonu ekle" | **craft, değişiklik**: aynısı, artı nelerin bozulmaması gerektiği |
| "çok kalabalık", "bu ekranı sevmiyorum", "daha güzel yap" | **craft**: kalabalık ekran, redesign (iki üç yön, sen seçersin, sonra yapar), polish |
| "benimki de Ayşe'nin sipariş ekranı kadar kolay olsun" | **craft, learn**: onun ekranları `.sensei/taste.md`'de kalıba dönüşür |
| "kural: sadece ilgili test projesini koş" | **rule**: `.sensei/team.md`'ye eklenir, her geliştiricinin Claude'u uyar |
| "müdürüm niye görmediniz dedi", "müdürüm işlere nasıl bakıyor öğren" | **lead**: sözün arkasındaki soru `.sensei/lead.md`'ye yazılır, bug düzeltilir, aynı boşluğun olduğu en fazla üç yer listelenir |
| "neyi kaçırdım", "buna dışarıdan bak" | bir değişikliğe, plana, PR'a ya da fikre **dışarıdan göz** |
| "müdürüme ne kadar yakınım" | açık noktaları ilk kim gördü: sen, sensei ya da müdürün; bugün ve iki ay önce |
| "refactor…", "worktree'leri birleştir" | **refactor**, **integrate** |
| "önce neyi düzelteyim", "hook'um tetiklenmiyor" | **audit**, Claude kurulumunun **checkup**'ı |
| küçük her şey | **direct**, tören yok |

Süreci atlamak için "just do it" de. `/sensei:do` yazmadan düz cümleyle istersen Claude gizli `craft` ve `fix` skill'lerini kendisi yükler.

Argümansız `/sensei:do` repoda neyin kurulu olduğunu, commit'lenmemiş işi, audit'in açık önceliklerini ve tek bir sonraki adımı gösterir.

`/sensei:ship` işi bitirir: sadece bu işin dosyalarını stage'ler, sonuca bir kez bakar (en fazla üç öneri), typecheck'i ve işin testlerini tek çağrıda koşar ve commit'ler. Dışarıdan bakılmamış bir iş varsa ona burada bakılır. `/sensei:ship pr` push'a ve PR'a kadar gider. Bunun için kendi komutun varsa `.sensei/config.json`'da `publish` olarak yaz; ship işi ona devreder.

### Müdürün gibi bakmak

İş birimi bir şey ister, sen ticket'ı çözersin, müdürün gerisini niye kimsenin görmediğini sorar. sensei bu farkı üç anda kapatır:

1. **Başta** tek satır, *Söylenmeyen*: isteğin açık bıraktığı noktalar. "Bedel tutarın tamamından mı, kalan borçtan mı? Müşterinin ekstresinde de görünecek mi?" Claude devam eder, biliyorsan cevap verirsin. Sadece yapılan iş çöpe gidecekse ya da geri dönüşü zorsa durur; örneğin üründe o ekran zaten varsa.
2. **Ekranda** işi bir kez kullanıcısı gibi baştan sona yapar; sadece yazılım için duran her tıklamayı, beklemeyi ve ikinci yeri çıkarır. Preview butonu, eli takip eden bir sonuca dönüşür.
3. **Sonda** *dışarıdan göz*: yalnızca isteğini ve sonucu bilen, gerekçeleri bilmeyen bir ajan. Asıl dert çözülmüş mü, mantık tuhaf durumlarda da tutuyor mu, aynı veriyi başka kim kullanıyor? En fazla üç not. Hatalar düzeltilir; kimsenin karar vermediği bir kural, iş birimine olduğu gibi gönderebileceğin bir soru olarak döner. Cevabın `.sensei/lead.md`'de kalır, bir daha sorulmaz. Tek dosyada birkaç satır, refactor ya da kendi testi olan küçük bir düzeltme, iş kuralı değişmiyorsa bu bakışa girmez.

Sadece müdürünün bildiği şey bir kez içeri girmek zorunda. Her sözünü `/sensei:do`'ya yapıştır ("müdürüm eskiler ne olacak dedi"); listeyi `/sensei:setup lead` başlatır. Değerin nerede olduğunu küçük bir denememiz gösterdi: aynı yeni ekranda, müdürün beş sorusunu bilen iki sürüm bunların 4,5'ini karşıladı, bilmeyen 2'sini. Her biri tek koşuydu ve aynı soruları taşıyan bir CLAUDE.md sensei kadar puan aldı. İşi sorular yapıyor; sensei onları toplamak ve sormak için var. Koç modu `deep` iken Claude kendi listesini göstermeden önce *senin* ne gördüğünü sorar.

Daha çok görmek süre ve token ister: test koşularımızda orta boy bir iş yaklaşık 15 saniye uzadı ve maliyeti yaklaşık yarısı kadar arttı. Dışarıdan bakış testlerinle aynı anda koşar; testler yavaşsa onu neredeyse hiç beklemezsin. "just do it" hepsini atlar.

Claude çalışan uygulamana bakarken sadece açar, filtreler ve kaydırır: gerçek kayıtlar salt okunurdur.

## sensei'nin oluşturduğu dosyalar

| Dosya | İçinde ne var | Commit'lenir mi? |
|---|---|---|
| `~/.claude/sensei/profile.md` | Profilin, seviyelerin, koç modu | Hayır: kişisel |
| `~/.claude/sensei/journal.md` | Koç notları ve her açık noktayı ilk kimin gördüğü | Hayır: kişisel |
| `.sensei/config.json` | Projenin komutları | **Evet** |
| `.sensei/team.md` | Claude'un burada herkes için nasıl çalıştığı | **Evet** |
| `.sensei/lead.md` | İşin nasıl yürüdüğü ve müdürünün sorduğu sorular. İsim yok | **Evet** |
| `.sensei/taste.md` | Kalite çıtası ve ekibin UX kalıpları | **Evet** |
| `.sensei/project.md` | Proje haritası: katmanlar, referans dosyalar, sözlük, kısıtlar | **Evet** |
| `.sensei/ui.md`, `.sensei/ref/` | UI yapı taşları ve altın ekran | **Evet** |
| `.sensei/defects.md` | Kaçan bug'lar ve her birine eklenen koruma | **Evet** |
| `.sensei/look/` | Look spec'leri (commit'lenir) ve ekran görüntüleri (ignore) | Sadece spec'ler |
| `.sensei/audit.md` | Son audit | İsteğe bağlı |

## Ekiple kullanmak

Claude Code'un repoyu açan herkese sensei'yi önermesi için projenin `.claude/settings.json` dosyasına şunu ekle:

```json
{
  "extraKnownMarketplaces": {
    "sensei-marketplace": { "source": { "source": "github", "repo": "ridvanc/sensei" } }
  },
  "enabledPlugins": { "sensei@sensei-marketplace": true }
}
```

`.sensei/`'yi commit'le. Her geliştirici `/sensei:setup`'ı bir kez çalıştırır; var olanları atlar.

- **Kurallar**: `/sensei:do kural: <kural>` bir çalışma şeklini `team.md`'ye ekler; bir sonraki konuşmadan itibaren her geliştiricinin Claude'u buna uyar.
- **Kalıplar**: `/sensei:do <bir ekrandan, PR'dan ya da kişiden> öğren` bir takım arkadaşının işini iyi yapan şeyleri `taste.md`'ye yazar; o kişi Claude kullanmasa bile.
- **Birden fazla repo**: ortak kuralları tutan repoyu `team.md` ve `taste.md` içinde `## Extends` altına yaz:

```markdown
## Extends
- ../shared-repo
```

## Güncelleme ve kaldırma

```bash
claude plugin marketplace update sensei-marketplace
claude plugin update sensei@sensei-marketplace
```

Claude Code'u yeniden başlat. Yeni sürümleri açılışta almak için `/plugin`'i aç, `sensei-marketplace`'i seç ve Enable auto-update'i seç.

### 0.12 ve öncesinden geçiş

Eski sürümler, bir commit gate çalıştıran ve her commit'e `Sensei-Verified` trailer'ı ekleyen git hook'ları, isteğe bağlı olarak da bir status line kuruyordu. sensei artık ikisini de kullanmıyor. Setup çalıştırdığın her repoda bir kez şunu çalıştır:

```
/sensei:setup cleanup
```

Git hook'larından sadece `# sensei-gate` bloklarını çıkarır (kendi hook'ların kalır) ve `~/.claude/settings.json`'dan sensei'nin status line'ını kaldırır (öncesinde senin bir line'ın varsa geri gelir). Eski bir setup'ın `.sensei/config.json`'a yazdığı anahtarlar okunmaz; setup bunları silmeyi önerir.

### Kaldırma

0.12 ya da öncesini kullandıysan önce `/sensei:setup cleanup`'ı çalıştır, sonra:

```
/plugin uninstall sensei@sensei-marketplace
/plugin marketplace remove sensei-marketplace
rm -rf ~/.claude/sensei
```

## sensei geliştirmek

`evals/` içindeki eval suite Claude Code'un kendi `claude plugin eval`'i ile koşar; `python3 scripts/eval.py` tek komutta koşturur ve her case'in skorunu, tur sayısını ve süresini `evals/RESULTS.md`'ye, her koşu için bir geçmiş satırıyla yazar. `speed` case'leri (`--tag speed`) küçük bir düzeltme daha fazla tur, okuma ya da task list'e kaymaya başlayınca kırmızı olur. Cevapları Sonnet değerlendirir; varsayılan hakem açıkça geçen bazı cevapları kaldı saydı. Sürüm öncesi koştur ve `RESULTS.md`'yi değişiklikle birlikte commit'le. Her koşu modeli senin hesabınla çağırır.

## SSS

**sensei işimi otomatik kontrol ediyor mu?**
Hayır. 0.13'ten beri hiç hook çalıştırmıyor: komutlarını kullandığında Claude'un izlediği bir iş akışı. Zorlama istiyorsan CI'a ya da kendi git hook'larına koy.

**sensei kodumu bir yere gönderiyor mu?**
Hayır. Markdown talimatları ve sadece standart kütüphaneyi kullanan bir Python script'i; ağ çağrısı yok. Komutların senin adına, yerelde çalışır.

**.NET, Java, Python, Go… ile çalışıyor mu?**
Evet. Setup .NET, Node, Python, Go ve Rust'ı tanır; gerisini sen yazarsın.

**Checklist'leri değiştirebilir miyim?**
Fork'la ve `skills/*/references/` altındaki dosyaları düzenle. Proje kuralları için `.sensei/team.md` ve `.sensei/taste.md`'yi kullan.

---

MIT Lisansı · [Plan](PLAN.md)
