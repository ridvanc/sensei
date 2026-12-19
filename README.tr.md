<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo-dark.png">
    <img alt="sensei" src="assets/logo-light.png" width="420">
  </picture>
</p>

<p align="center"><b>Claude Code için kalite kapıları ve kıdemli meslektaş iş akışı.</b></p>

<p align="center"><a href="README.md">English</a></p>

_Tanıtım videosu (İngilizce):_

https://github.com/user-attachments/assets/d1ca1557-f58c-4f53-b1c7-296acc533402

sensei'yi bir kez kurarsın, her işte kullanırsın. Üç komut var; komutları unutsan da hook'lar işi kontrol eder. Mid ve senior geliştiriciler için yapıldı, temel konuları anlatmaz.

- **Doğrulanmamış iş geçemez.** Her edit'ten sonra hızlı bir kontrol koşar. Kod değiştiren bir tur, hızlı testlerinle biter; testi modelin sözü değil, hook koşar. Commit'ler zayıflatılmış test, susturucu, debug artığı ve secret için taranır ve `Sensei-Verified` trailer'ı alır.
- **Sadece çalışan değil, kullanılan ekranlar.** Kullanıcının işini anlatan bir brief, tüm state'ler, gerçek ekrana bakış ve craft checklist'ine göre bir cila turu.
- **Her iş bir şey öğretir.** `ship` kısa bir retro ile biter. Retro kapıların topladığı verilerden yazılır: ne iyi gitti, zaman ya da token nereye gitti ve bir dahakine tek değişiklik. Bu değişiklik bir korumaya dönüşebilir.
- **Token'a özenli.** Oturum başına yaklaşık 400 token sabit yük. Yeşil kapı hiçbir şeye mal olmaz; kırmızı kapı en fazla 20 satır döner.

## Yenilikler

**0.13.6**: tek seferlik render; sahte veride düşerse bırakılır, kapanış ekranın görülmediğini söyler, `ship` tekrar denemez.

**0.13.5**: düzeltme dokunduğu dosyaların testini de koşar, `ship` tekrar koşmaz; `do` ve `craft` kapanışı en fazla sekiz satır.

**0.13.4**: `do` zaten baktıysa ve sonra değişiklik yoksa `ship` bakmaz; sonda retro satırı yok.

**0.13.3**: bütün akışların kuralları `do` ve `craft`'ın en üstünde; ekran işi de onlara uyar.

**0.13.2**: daha az tur.
- Görev listesi sadece büyük işte; `ship` hiç tutmaz.
- Testler ve typecheck tek shell çağrısında; en fazla iki geçici render.
- Satır sonu kontrolü yok; sadece büyük-küçük harfle ayrılan dosya adı yok.

**0.13.1**: git hook yok, geniş test koşusu yok.
- `/sensei:setup` git hook kurmaz, eski sürümün bıraktığı sensei bloklarını siler: commit'te Python koşmaz.
- `do` ve `ship` `test_fast` ya da tam suite koşmaz: sadece typecheck ve işin kendi test dosyaları. Geniş koşu CI'da.

**0.13.0**: sade. İşi yap, ekrana bak, öneri ver, bitti.
- Çalışırken hook ve Python yok: `do` ve `ship` profili, `team.md`'yi, config'i ve proje haritasını kendileri bir kez okur. Python durum çubuğu yok. Sadece `/sensei:setup` script'ini koşmaya devam eder.
- `do` ve `ship` yardımcı script koşmaz: sadece git, editör ve projenin kendi komutları.
- Kontroller toplu: yazarken hiçbir şey koşmaz; sonda işin testleri tek komutta, typecheck bir kez.
- craft: yap, sonra gerçek ekranı bir kez render et. İstenmedikçe puanlama turu, critic ve state spec yok.
- ship: kapsam, sonuca bir bakış ve en fazla üç öneri, typecheck ve hızlı testler tek çağrıda, commit. Verifier, test-validity, tam paket (CI'ın işi) ve commit kapısı yok.

**0.12.8**: uzun bir do'dan sonra ship birkaç dakikada kalır.
- Ship'in bütçesi beş dakika; `do`'nun yaptığı hiçbir şeyi tekrar etmez.
- Büyük işte tam test paketi Scope'tan hemen sonra arka planda başlar, doğrulama ve review sürerken koşar; kontrol adımı onu bekler, sonra son ağaçta hızlı testleri koşar.
- Diff'te mantık için test zaten varsa verifier koşmaz.
- Kırmızı çıkan tam koşu baştan tekrarlanmaz: sadece kırmızı dosyalar ve hızlı testler koşar.
- `test-validity` sadece yeni test dosyalarını koşar; checkout'un `node_modules`'u (ve `.venv`, `vendor`) temel worktree'ye bağlanır. Önceden temelde bağımlılık yoktu, her test orada düşüyor ve "valid" bir şey ifade etmiyordu.

**0.12.7**: ekran işi kısa yolda da kalitesini korur.
- Ekran işi ilk düzenlemeden önce her zaman craft skill'ini okur; hızlı bir koşu onu atlamıştı.
- "Ekran çok kalabalık" isteğinin hedefi sabit: dururken tek özet satırı, başlıktan açılıp kapanır; engelleyen bir şey olunca kendiliğinden açılır; tek öğe de çok öğe de aynı düzende; aynı anda tek detay açık. Ortak listeler ortak bileşen klasörüne gider; açma/kapama kuralı tek küçük test alır.
- Bitmeden önce sadece yeni parça değil, gerçek üst ekran bir kez render edilir.

**0.12.6**: daha kısa ship.
- Commit gate testleri en sona bırakır: eksik review, stage'lenmiş bir secret veya başka oturumun dosyası yüzünden reddedilecek bir commit artık önce dakikalarca test beklemez. Gerçek ship'lerde bu, reddedilen her commit için 4–5 dakikaydı.
- Ship'in kontrolü boyuta göre: küçük ve orta işte `test_fast`, tam `test` sadece büyük işte. Bir kez, son stage'lenmiş diff üzerinde koşar; ondan sonra yapılan stash veya düzenleme commit gate'e testleri yeniden koşturuyordu.
- İşin dosyaları dışındaki kırmızı bir test bir kez yeniden koşulur ve bildirilir, debug edilmez.
- Boyuta göre adımlar: küçük iş scope, kontrol, commit ve tek satır retro. PR açıklaması sadece istenince yazılır. Konuşmanın zaten bildiği bir şey yeniden aranmaz.

**0.12.5**: her kontrol bir kez.
- Oturum başında Claude'a gate'lerin neyi zaten doğruladığı ve hangi komutları (build, lint) her düzenlemeden sonra değil, iş bitince bir kez koşacağı söylenir: yavaş bir typecheck ya da test suite'inde uzun bir işin zamanının çoğu buydu.
- Yeni test sadece karşılığını verdiği yerde: bug'a önce fail eden test, yeni mantığa (hesaplama, validasyon, state veya onay geçişi, veri erişimi) test yazılır, sunuma (layout, metin, stil) yazılmaz. UI tek başına bir değişikliği büyük yapmaz, yani bir ekran değişikliği artık verifier'ı ve `test-validity`'yi başlatmaz; craft'ın state spec'i sadece yeni ekranlar için.
- `"gates": {"verifier": false}` bir repo için verifier'ı, `test-validity`'yi ve state spec'i kapatır.
- Komut önce aynı checkout'a geçse de (`cd <repo> && ...`) tekrar eden kontrol yakalanır.
- Düzeltme: `"gates": {"repeat": false}` bilinmeyen gate diye reddediliyordu.

**0.12.4**: daha hızlı hook'lar, tekrar eden kontrol yok.
- Hook'lar depoyu bulmak için artık git başlatmıyor: her biri yaklaşık iki kat hızlı, ve her araç çağrısı iki hook çalıştırır. Hızlı açılan bir Python için `SENSEI_PYTHON`'ı (`~/.claude/settings.json` içinde `env`) ayarla, örneğin Windows'ta Microsoft Store yerine python.org kurulumu: hook'lar ve masaüstü durum çubuğu onu kullanır.
- Oturumun aynı, değişmemiş ağaçta zaten koştuğu bir kontrol (typecheck, lint, test) önceki çıktıyı göstererek reddedilir: aynı sonucu tekrar basardı. Önce kodu değiştir, ya da kararsız bir koşu için komutun başına `SENSEI_SKIP=1` ekle. `"gates": {"repeat": false}` kapatır.
- Terminal durum satırı UTF-8 olmayan Windows konsolunda çalışır, ve önceden var olan bir durum satırını fazladan ayırıcı olmadan korur.

**0.12.3**: güncellemeden sonra çalıştırılacak bir şey yok.
- Eski bir sensei'nin kurduğu durum satırı sonraki oturum açılışında bir kez güncellenir; banner neyin değiştiğini söyler (0.12.0'dan: 5 saniyelik yenileme, Windows'ta ileri eğik çizgiler). Sonradan değiştirdiğin ayar senin bıraktığın gibi kalır.
- `/sensei:setup`, durum satırı zaten kurulu olsa da odak görünümünü sorar.

**0.12.2**: Windows'ta durum satırı.
- Claude Code Windows'ta durum satırı komutunu Git Bash'te çalıştırır, Git Bash de ters eğik çizgileri yutar: `statusline --install` artık yolları ileri eğik çizgiyle yazar; sensei'den önceki durum satırın da Git Bash'te çalışır. Windows'ta daha önce kurduysan `statusline --install`'ı bir kez daha koş.

**0.12.1**: her Claude Code uygulamasında durum çubuğu, akışta kod yok.
- Masaüstü uygulamasında ve VS Code'da durum çubuğu: Claude Code durum satırını yalnızca terminalde çizer; sensei aynı satırı orada istem kutusunun altına sabitler ve Claude çalışırken, uzun bir `/sensei:ship` dahil, güncel tutar. Masaüstünde yüzde çubuğu uygulamanın kendi plan listesini izler. Kurulacak bir şey yok: eklentiyle gelir (bir hooks modülü, `hooks/bar.ts`); terminal kendi durum satırını korur.
- Terminal durum satırı mesajlar arasında da güncel kalır: Claude Code onu yalnızca yeni bir mesajdan sonra yeniden çalıştırır, bu yüzden uzun bir test koşusunda ya da sessiz bir oturumda donuyordu. `statusline --install` artık Claude Code'dan onu 5 saniyede bir yeniden çalıştırmasını ister (`refreshInterval`; bir çalışma yaklaşık 0,1 sn), ya da senin satırın daha sık istediyse o kadar. Almak için `statusline --install`'ı bir kez daha koş.
- `/sensei:ship` adımlarını (kapsam ve boyut, inceleme, tam kontrol, commit, PR açıklaması, retro) görev listesine yazar ve her birini biter bitmez işaretler; durum çubuğu ship'in nerede olduğunu gösterir.
- Odak görünümü: `gate.py focus --install` (setup önerir; `statusline --install --focus` ikisini birden yapar) Claude Code'un odak görünümünü açar: istemin, her araç çağrısı için +/- sayılarıyla tek satır ve cevap; kod yok. `~/.claude/settings.json` içine `viewMode`: `focus` ve `tui`: `fullscreen` (odak görünümü bu çiziciyi ister), VS Code'un kullanıcı ayarlarına Windows, macOS ve Linux'ta `claudeCode.focusView` yazar; senin koyduğun değere dokunmaz. `/focus` adımları yeniden gösterir; `focus --remove` yalnızca kurulumun eklediğini geri alır. Masaüstü uygulaması Normal görünümde araç çağrılarını zaten kapalı tutar.

**0.12.0**: aynı klasörde birden fazla Claude oturumu ve iş sürerken görünen durum.
- Paralel oturumlar: sensei hangi dosyayı hangi oturumun düzenlediğini bilir. Bir oturum başka bir oturumun commit'lenmemiş dosyasını düzenleyemez: düzenleme, dosyanın kimde olduğu ve ne zamandan beri olduğuyla reddedilir; `gate.py claim <dosya>` senin sözünle devreder. Tur sonu testleri yalnızca bir şey değiştiren oturum için koşar; başka oturumun dosyalarından gelen kırmızı "düzeltilmez", adıyla söylenir. Commit kapısı başka oturumun stage'lenmiş dosyalarını reddeder; başka oturumun işi kırmızıyken bile bir oturum kendi doğrulanmış dosyalarını commit'ler (`Sensei-Verified: build,test,carried`). `gate.py mine`, `ship`'e neyi stage'leyeceğini söyler. Shell komutları da sayılır: bir komutun değiştirdiği dosya o oturumun düzenlemesidir; başka oturumun dosyasına yazan (`sed -i`, yönlendirme, satır içi betik) ya da herkesin commit'lenmemiş işini atacak (`git stash`, `reset --hard`, `checkout .`, dal değiştirme) komut reddedilir; yine de yapılan bir değişiklik adıyla söylenir. Paylaşılan dalda görev kartı oturum başınadır. Oturum başında Claude diğer oturumun ne üzerinde çalıştığını duyar ve ayrı iş için worktree önerir. Biten oturumun dosyaları serbest kalır. `"gates": {"sessions": false}` kapatır.
- Önce plan: her istekte Claude'a birden fazla adımlı işi ilk değişiklikten önce görev listesine yazması, sonra beklemeden devam etmesi hatırlatılır (istek başına yaklaşık 45 token; `"gates": {"plan": false}` kapatır). Birden fazla adım gibi okunan istek (numaralı maddeler ya da uzun metin) bunu yüklenecek aracı adıyla söyleyen bir emir olarak alır (yaklaşık 75 token). Görev listesine yine dokunulmazsa Claude isteğin ilk komutundan ya da değişikliğinden sonra bir kez daha duyar. Canlı denemelerde oturum başında bir kez söylenen ya da öneri gibi yazılan not atlandı.
- Durum satırı: `gate.py statusline --install` (setup önerir) planı yüzde çubuğu ve o anki adımla (plan yoksa görevi), testler için tek kelime (⏳ koşuyor, ✅ yeşil, ⚠️ doğrulanamadı) ve diğer oturumları gösterir; tek tek dosya göstermez. Senin durum satırını asla değiştirmez: `--install --combine` sensei'nin kısmını seninkinin arkasına ekler, `--remove` seninkini geri koyar. Kurulum Claude Code'un görev listesini de açar (`env.CLAUDE_CODE_ENABLE_TODO_TOOLS`): terminal CLI'da varsayılan kapalıdır, kapalıyken gösterilecek plan olmaz. `--remove` yalnızca kurulumun eklediğini geri alır.
- Görünen kapılar: oturum başında bir banner, turun testleri geçince ✅, işi geri gönderince ❌ satırı ve `/sensei:do` için ikonlu pano. Hepsi senin için; model token'ı harcamaz.
- Düzeltme: `"gates": {"edit": false}` artık tur sonu testlerini de kapatmıyor.

**0.11.0**: gerçek kullanımda dayanan kapılar ve kaçan bug'ın geldiği commit'e kadar izlenmesi.
- Paralel güvenli: aynı anda tetiklenen hook'lar (paralel düzenlemeler, subagent'lar, aynı repoda iki oturum) artık birbirinin state'ini ezmez.
- Bozuk bir `.sensei/config.json` asla sessiz kalmaz. Oturum başı, düzenleme kontrolü, commit kapısı ve durum çıktısı sorunu söyler: geçersiz JSON (satır ve sütunla), yanlış tip, bilinmeyen anahtar ("şunu mu demek istedin …"), hook'unun izin verdiğinden uzun bir timeout. Hatalı değerler düşer, gerisi geçerli kalır. `"gates": {"edit": false}` yalnızca düzenleme kontrolünü kapatır.
- Git hook'ları açık kalarak düşer: Python ya da eklenti yoksa commit bloklanmaz, "commit not checked" yazıp geçer. Eskimiş hook'lar oturum başında yenilenir; `gate.py install-git-hooks --remove` onları kaldırır.
- Log ya da rapor bırakan hızlı test yeşilini korur; durum çıktısı `.gitignore`'a eklenecek dosyaları listeler. Kodu yeniden yazan bir test adıyla gösterilir ve sonraki tur yeniden kontrol eder.
- Commit kapısı artık `bash -c "git commit …"`, `sudo`, `env` ve `time` önekleri ile subshell'leri de görür.
- Daha geniş commit taraması: conflict işaretleri; Stripe, GitHub, Slack, Google, npm, Azure ve AWS secret'ları, commit'lenen `.env` dosyalarındaki secret değerler; Go, Rust, XCTest, Cypress, JUnit ve .NET test dosyaları ile skip işaretleri; daha fazla debugger artığı; yalnızca `pass` içeren Python `except:`. `sensei-allow` artık bulunduğu satırı her kuraldan muaf tutar.
- Ölçülen: flaky çalıştırmalar (değişiklik olmadan aynı ağaçta önce kırmızı, sonra yeşil) `report` ve durum çıktısında; iş başına kapı süresi retro'da; hızlı test yavaşsa ve `test_files` yoksa bir ipucu.
- Fix akışı: `gate.py origin <dosya>:<satır>` o satırları yazan commit'leri ve bir kapının onları görüp görmediğini söyler; `gate.py defect` `.sensei/defects.md` kaydını yazar.
- Look script'i: spec'teki her sorunu tek seferde listeler, eksik aracı söyler, düşen dev sunucusunun son satırlarını gösterir ve script bittikten sonra sunucuyu asla açık bırakmaz (Ctrl-C dahil).
- Bakım: olay günlüğü 1 MB'ta döner, 30 günden eski review işaretleri silinir, düzenleme kontrolü hook'unun süre sınırı içinde kalır.

**0.10.2**: `gate.py` her konsolda UTF-8 yazar. Windows'ta `learn-from` artık ASCII dışı harf içeren commit mesajında çökmez.

**0.10.1**: çalışan bir uygulamanın kilitlediği çıktı yüzünden düşen build (`MSB3027`, "being used by another process", `EBUSY`) kırmızı değil "doğrulanamadı" olarak raporlanır. `detect` .NET için `--artifacts-path` önerir, böylece build'ler çalışan uygulamanın `bin/` klasörüne dokunmaz.

**0.10.0**: Claude kullanmasa bile işini bir ekip arkadaşınınki gibi yap; kapılarda daha kısa bekleme.
- `/sensei:craft learn <isim>`: `gate.py learn-from "<isim>"` o kişinin en çok dokunduğu dosyaları türüne göre bulur (component, hook, endpoint, servis, test). Ekranları `.sensei/taste.md` içinde UX deseni olur; dosyaları `.sensei/project.md` içinde sonraki her işin örnek aldığı referans uygulama olur.
- Daha kısa bekleme: `commands.test_files` ile tur sonunda yalnızca bu işte yazılan ya da değişen test dosyaları koşar (değişen yoksa hiçbir şey koşmaz); tam hızlı test bir kez, commit'te koşar. `ship` tam testi `gate.py run test` ile koşar ve yeşil sonucu kaydeder, böylece commit kapısı testleri ikinci kez koşmaz. `detect` vitest, jest, pytest, dotnet ve go için `test_files` önerir.
- Kontrol edilebilir desenler: bir desen ``Check: `<glob>` ~ `<regex>` `` taşıyabilir. `gate.py patterns` glob'a uyup deseni taşımayan değişmiş dosyaları listeler; craft bunu kurduktan sonra çalıştırır, `ship` her birini review bulgusu yapar.

**0.9.0**: tek ekip, tek Claude.
- Ekip kuralları: `.sensei/team.md` her geliştiricinin oturumuna yüklenir ve kişisel tercihlerin önüne geçer. `/sensei:do`'ya "rule: …" de ya da Claude'u düzelttikten sonra gelen öneriyi kabul et; `gate.py rule "<kural>"` kuralı adın ve tarihle ekler.
- Ekip arkadaşının ekranından öğren: `/sensei:craft learn <dosya, branch, PR, URL ya da ekran görüntüsü>` ekranı kolay yapan şeyleri (varsayılanlar, hatırlanan filtreler, toplu işlemler, satır içi düzenleme, klavye yolları) `.sensei/taste.md` içinde `## Patterns` altına tek satırlık desenler olarak yazar. Sonra kim yaparsa yapsın her ekran, uyan desenleri brief'ine alır ve critic onları kontrol eder.
- Repolar arası paylaşım: `team.md` ya da `taste.md` içindeki `## Extends` başka bir reponun kurallarını ve desenlerini çeker (örneğin bir API ve onun arayüzü). `gate.py taste` birleşik çıtayı basar.
- `.sensei/` dosyaları git'te değilse oturum başı ve `status` uyarır; aksi halde ekip arkadaşları onları almaz.

**0.8.1**: worktree'lerde de çalışan kapılar.
- Kendi `.sensei/` klasörü olmayan bir worktree, ana worktree'nin config, kalite çıtası ve haritasını kullanır.
- Doğrulama değişiklikle birlikte taşınır: worktree'deki commit, ana worktree'de birebir aynı diff'i yeşil ya da review edilmiş dosyalar için test ve review kontrolünü geçer. Trailer `carried` ile biter.
- Commit kapısı `git -C <dir>`, `cd <dir> &&` ve `git add <yollar>` komutlarını izler, hiçbir şey stage edilmemiş `--amend` için çalışma ağacını yargılamaz, PowerShell komutlarında da çalışır.
- Eksik git hook'ları oturum başında yeniden kurulur. `ship` commit'i senin skill'ine devredebilir (config'de `publish`). `retro --ref` başka bir commit'i okur, `retro --log` commit başına tek satır yazar.

**0.8.0**: proje bilgisi ve bağlam yönlendirme.
- `.sensei/project.md`: kısa bir proje haritası (katmanlar, her dosya türü için bir referans uygulama, ekibin sözlüğü, önemli bağımlılıklar, kısıtlar). `/sensei:setup map`'te script taslağı yazar, bir kez düzeltilir, commit'lenir. Her işte yeniden üretilmez.
- `gate.py context "<iş>"`: `do` kodu okumadan önce hangi dosyaların önemli olduğunu script'e sorar: isim ve içerik eşleşmeleri, doğrudan import ve tip referansları, testleri, hiçbir şey yoksa örnek alınacak desen. Ek model çağrısı yok. Okunmuş ve değişmemiş dosyalar işaretlenir, tekrar okunmaz (`/compact` ve `/clear` sonrası sıfırlanır).
- Bayat harita tespiti: kayıp referanslar ve yeni kod klasörleri oturum başında ve retro'da görünür; yalnızca o satırlar düzeltilir.
- İddia değil ölçüm: retro seçimin içinde ve dışında kalan okumaları sayar, journal her işi `ctx` ya da `noctx` diye işaretler, `do` boyut sınıfına göre iş başına token'ı karşılaştırır. `scripts/context_replay.py` geçmiş commit'leri yönlendiriciden geçirir (1.9k dosyalık .NET + React reposunda: yalnızca commit başlığından değişen dosyaların %30'u bulundu, seçim kod byte'larının ~%2,4'ü).
- Haritası olmayan repolar çalışmaya devam eder: yönlendirici isim ve içerik eşleşmesine düşer.

**0.7.0**: derinlik ve ölçüm.
- `verifier` ajanı: büyük değişiklikleri yalnızca görev kartı ve diff'e bakarak edge-case testleriyle kırmaya çalışır.
- Test geçerliliği: yeni testler base commit'te kırmızı, şimdi yeşil olmalı (`gate.py test-validity`).
- SubagentStop kapısı: worktree'deki ajan kırmızı işi teslim edemez.
- Kaçan bug'lar, onları kaçıran katmanla birlikte `.sensei/defects.md`'ye yazılır; desen düzeyindeki bug'a koruma eklenir.
- `do` içinde `refactor` (önce davranışı sabitle) ve `integrate` (paralel worktree branch'lerini birleştir).
- `/sensei:do`'da metrikler: yapılan iş, doğrulanma oranı, kaçan bug, iş başına token.

**0.6.0**: kullanılan ekranlar.
- `setup` ürünün UI yapı taşlarını `.sensei/ui.md`'ye çıkarır ve bir altın ekran tutar.
- Look script'i her state'i sahte API cevaplarıyla çizer; console hatası, taşma ve erişilebilirliği model token'ı harcamadan kontrol eder.
- `critic` ajanı ekran görüntülerini kodu görmeden brief'e göre puanlar; en fazla iki cila turu.
- Playwright state spec'i kanıt olarak repoda kalır. Ham renk, inline style ve keyfi değerler için tutarlılık kontrolü. Craft checklist'ine erişilebilirlik eklendi.

**0.5.0**: üç komut ve kapılar. Kırıcı bir sürüm.
- `/sensei:setup`, `/sensei:do` ve `/sensei:ship`, 0.4'teki 12 komutun yerini alıyor ([eşleme](#eski-komutlar)).
- Hook'lar: edit kontrolü, Stop'ta doğrulama kapısı, commit kapısı, git hook'ları ve `Sensei-Verified` trailer'ı.
- Her branch için bir görev kartı; `/compact` ve `/clear` sonrasında geri gelir.
- `ship` sonunda retro; boyut, doğrulama ve token bilgisiyle journal'a yazılır.
- Oturum başına sabit yük ~1.560 token'dan ~270 token'a indi.

**0.4.0**: `do`, `fix`, `review`, `redesign`; `brief` ve `polish` için değişiklik modu.
**0.3.0**: craft track'i: `brief`, `polish`, `compare`, `.sensei/taste.md`.
**0.2.0**: `checkup`. **0.1.0**: `onboard`, `audit`, koç.

---

## İçindekiler

1. [Gereksinimler](#1-gereksinimler)
2. [Kurulum](#2-kurulum)
3. [Repoyu kurmak](#3-repoyu-kurmak)
4. [Günlük kullanım](#4-günlük-kullanım)
5. [Kapılar](#5-kapılar)
6. [Retro ve koçluk](#6-retro-ve-koçluk)
7. [sensei'nin oluşturduğu dosyalar](#7-senseinin-oluşturduğu-dosyalar)
8. [Ekiple kullanmak](#8-ekiple-kullanmak)
9. [Güncelleme ve kaldırma](#9-güncelleme-ve-kaldırma)
10. [Sorun giderme](#10-sorun-giderme)
11. [SSS](#11-sss)

---

## 1. Gereksinimler

- Plugin destekli **Claude Code**: terminal, IDE eklentileri ya da masaüstü uygulaması.
- Yalnızca ekran hattının look adımı için projede **Node ve Playwright**. Yoksa craft state'leri koddan çıkarır.
- Hook'lar için **python3** (3.8 ya da üstü). Xcode komut satırı araçları kurulu macOS'ta ve çoğu Linux dağıtımında hazır gelir. Windows'ta Python kurulu WSL ya da Git Bash kullan.
- **git**. Kapılar yalnızca git repolarında çalışır.

## 2. Kurulum

### Seçenek A: GitHub'dan (önerilen)

Claude Code içinde:

```
/plugin marketplace add ridvanc/sensei
```

```
/plugin install sensei@sensei-marketplace
```

Claude Code'u yeniden başlat.

### Seçenek B: yerel bir klondan

```bash
git clone https://github.com/ridvanc/sensei.git
```

```bash
claude --plugin-dir /path/to/sensei
```

Plugin yalnızca o oturumda etkin olur.

### Çalıştığını kontrol et

Claude Code'da `/sensei` yaz. `sensei:setup`, `sensei:do` ve `sensei:ship` görünmeli. Sonra `/sensei:do` komutunu argümansız çalıştır: durumu gösterir.

## 3. Repoyu kurmak

```
/sensei:setup
```

Repo başına bir kez, yaklaşık beş dakika:

1. **Profil**: sensei'yi ilk kullandığında iki kısa soru grubu. Rolün, AI'ı nasıl kullandığın, hedeflerin ve koç modu.
2. **Komutlar**: sensei repoyu okur ve build, test, lint komutlarını tahmin eder. Tek seferde onaylarsın: **hızlı test** (değişiklik yapılan her turun sonunda koşar; 2 dakikanın altında olsun), **tam test** (`ship`'te koşar), dosya başına **kontroller** ve her zaman review isteyen **paylaşılan kod** yolları.
3. **Kapılar**: `.sensei/config.json` yazılır ve git hook'ları kurulur.
4. CLAUDE.md ve `.claude/` için **hızlı checkup**.
5. İstersen hemen mühendislik kalitesi ve AI-readiness **audit**'i.

`.sensei/config.json` olmayan repolarda kapılar kapalıdır. Bu yüzden plugin'i kullanıcı genelinde kurmak güvenlidir.

## 4. Günlük kullanım

```
/sensei:do <ne istiyorsun ya da ne bozuk>
/sensei:ship
```

`do` cümleni okur ve akışı seçer:

| Dediğin… | Akış |
|---|---|
| stack trace, "X NaN gösteriyor", "çalışmıyor" | **fix**: kırmızı testle yeniden üret, kök neden, en küçük düzeltme, regresyon testi, aynı bug başka yerde var mı |
| "ayarlar sayfası ekle" | **craft, yeni**: brief (en fazla dört soru, tahminler hazır), ürünün component'leriyle kurulum (`.sensei/ui.md`), tüm state'leri look script'i çizer, critic puanlar, en fazla iki cila turu, kanıt olarak state spec'i |
| "faturalar tablosuna export butonu ekle" | **craft, değişiklik**: aynısı, üstüne bugünkü akış ve bozulmaması gerekenler |
| "bu ekranı beğenmiyorum" | **craft, redesign**: 2-3 wireframe yönü, adım adım yeniden kurma |
| "çalışıyor ama kaba" | **craft, cila**: craft skoru ve bir iki tur |
| "benimki de Ana'nın sipariş ekranı kadar kolay olsun", "Ana'dan öğren" | **craft, learn**: ekranları `.sensei/taste.md` içinde desen, dosyaları `.sensei/project.md` içinde referans olur; sonraki her ekrana uygulanır, `ship`'te kontrol edilir |
| "rule: yalnızca ilgili test projesini çalıştır" | **rule**: `.sensei/team.md`'ye eklenir, her geliştiricinin Claude'u uyar |
| "önce neyi düzelteyim" | **audit** |
| "hook'um çalışmıyor" | Claude kurulumunun **checkup**'ı |
| "refactor…" | **refactor**: davranış testlerle sabitlenir, sonra küçük adımlar |
| "ajanların worktree'lerini birleştir" | **integrate**: önce çakışmalar, sonra entegrasyon branch'ine tek tek merge |
| küçük ya da diğer her şey | **direkt**, tören yok |

Süreci atlamak için "just do it" de. Kapılar yine çalışır.

Orta ve büyük işlerde `do`, `.sensei/now/<branch>.md` dosyasına üç satırlık bir **görev kartı** yazar: niyet, bitti sayılma koşulu, bozulmaması gerekenler. Kart `/compact` ve `/clear` sonrasında geri gelir; uzun işte kararlar kaybolmaz.

`/sensei:do` yazmak zorunda değilsin. Düz cümleyle sorarsan ("fatura ekranını yap", "şu patlıyor") Claude gizli **craft** ve **fix** skill'lerini kendisi yükler. Kapılar her iki yolda da çalışır.

`/sensei:ship` işi bitirir:

1. Bu işe ait olanı stage'ler, geri kalanı ayırmayı önerir.
2. Diff'in boyutuna göre review yapar: küçük diff'te commit taraması yeter; orta diff'te tam review (doğruluk, AI kodu hataları, etki alanı, testler, craft); büyük diff önce edge-case testleri yazan `verifier` ajanına gider ve yeni testlerin base commit'te kırmızı olduğu kontrol edilir.
3. Tam testi ve tanımlı diğer komutları koşar.
4. Commit kapısından geçerek commit'ler.
5. PR açıklamasını yazar; push etmeden ya da PR açmadan önce sorar.
6. Retro'yu koşar.

Argümansız `/sensei:do` durumu gösterir: kapılar, görev kartı, doğrulanmamış dosyalar, doğrulanmış commit'ler, kapı blokları ve yanlış pozitifler, yapılan iş, kaçan bug'lar, iş başına token ve tek bir sonraki adım.

### Aynı klasörde birden fazla oturum

Aynı klasördeki iki Claude oturumu işlerini karıştırıyordu: bir oturumun testleri diğerinin yarım dosyalarında patlıyor, bir commit ikisinin işini birden alıyordu. sensei onları ayrı tutar:

| | Ne olur |
|---|---|
| Düzenleme | Her düzenleme onu yapan oturuma yazılır. Başka oturumun commit'lenmemiş dosyası, kimde olduğu ve ne zamandan beri olduğuyla reddedilir. `gate.py claim <dosya>` senin sözünle devreder. |
| Shell komutu | Komutun değiştirdiği dosya o oturumun düzenlemesi sayılır. Başka oturumun dosyasına yazan komut (`sed -i`, `>`, `tee`, `cp`, `rm`, satır içi betik) reddedilir; herkesin commit'lenmemiş işini atacak ya da taşıyacak komut da: `git stash`, `reset --hard`, `checkout .`, `restore .`, `clean -f`, dal değiştirme. `git stash push -- <senin dosyaların>` geçer. Bir komut yine de başka oturumun dosyasını değiştirirse Claude'a hemen söylenir. |
| Tur sonu | Testler yalnızca bir şey değiştiren oturum için koşar. Başka oturumun dosyalarında patlarsa Claude bunu söyler ve o dosyalara dokunmaz. |
| Commit | Başka oturumun stage'lenmiş dosyaları reddedilir. Başka oturumun işi kırmızıyken bile kendi doğrulanmış dosyaların commit'lenir: trailer `carried` der. `ship`, `gate.py mine` ile stage'ler. |
| Görev kartı | Paylaşılan dalda oturum başına bir tane (`.sensei/now/<dal>@<oturum>.md`). |
| Oturum başı | Claude diğer oturumun ne üzerinde çalıştığını duyar ve ayrı iş için kendi testleri ve commit'leri olan bir worktree önerir (`claude -w <ad>`). |
| Oturum sonu | Dosyaları serbest kalır. Kapanmadan duran bir oturumun dosyaları 12 saat sonra ya da süreci bittiği anda serbest kalır. |

Ayrı işler yine ayrı worktree'lerde olmalı: `claude -w <ad>`, ya da Claude'dan worktree'de çalışmasını iste. Bir oturumun ilk düzenlemesinden ya da komutundan önce değişmiş dosyalar hiçbir oturuma yazılmaz; `mine` onları senin karar vermen için listeler. `"gates": {"sessions": false}` bunu kapatır.

### Çalışırken ne görürsün

- Oturum başı: `🥋 sensei · 🛡️ gates on · ✅ tests green 3m ago · 📋 <görev> · 👥 1 other session here`.
- Plan: birden fazla adımlı iş Claude'un görev listesinde bir planla başlar ve beklemeden devam eder. Durum satırı onu yüzde çubuğu olarak gösterir.
- Tur sonu: `🥋 sensei ✅ tests green in 12s` ya da `❌ tests red: sent back to Claude to fix (try 1 of 2)`.
- Terminalde Claude Code'un durum satırı, `/sensei:setup` ya da `gate.py statusline --install` ile (zaten bir durum satırın varsa `--combine`: sensei'nin kısmı seninkinin arkasına gelir):

```
🥋 sensei │ ███░░░░░ 40% Writing the tests │ ⏳ tests running │ 👥 +1 session
```

Bu satırlar senin için; model token'ı harcamaz.

<a id="eski-komutlar"></a>
**0.4'ten geçenler için:**

| 0.4 | 0.5 |
|---|---|
| `onboard`, `checkup` | `/sensei:setup` (tam checkup: `/sensei:do claude kurulumumu kontrol et`) |
| `audit` | `/sensei:setup`, sonradan `/sensei:do bu repoyu denetle` |
| `brief`, `polish`, `redesign`, `compare` | `/sensei:do <istek>` ya da düz cümleyle sor |
| `fix` | `/sensei:do <bug>` ya da bug'ı anlat |
| `review` | `/sensei:ship` |
| `help` | argümansız `/sensei:do` |
| `coach off\|light\|deep` | `/sensei:do koç modunu off yap` |

## 5. Kapılar

| Kapı | Ne zaman | Ne yapar |
|---|---|---|
| Edit kontrolü | her Edit ya da Write sonrası | Eşleşen dosya kontrollerini koşar. Kırmızı kontrol son 20 satırı Claude'a döner. |
| Ajan | bir subagent bitirirken, çoğunlukla kendi worktree'sinde | Aynı kontrol: ajan kırmızı işi teslim edemez. |
| Doğrulama | Claude kod değiştiren bir turu bitirirken | Bu ağaç daha önce geçmediyse hızlı testi koşar; `test_files` varsa yalnızca bu işte yazılan ya da değişen test dosyalarını. Kırmızıysa Claude çalışmaya devam eder, turda en fazla iki kez; sonra değişiklik doğrulanmamış olarak işaretlenir. Veritabanı ya da servis kapalıysa sonuç kırmızı değil "doğrulanamadı" olarak raporlanır. |
| Commit | `git commit` sırasında, Claude'dan da terminalden de | Stage'lenmiş diff'i tarar, bu ağaç için hızlı testin yeşil olduğundan emin olur, büyük ya da paylaşılan değişiklikte review ister. |
| Trailer | git hook'larıyla her commit'te | `Sensei-Verified: build,test,review` ya da `skipped`. |
| Oturumlar | her Edit, Write ya da shell komutu öncesi, tur sonunda, commit'te | Aynı klasördeki paralel Claude oturumlarını birbirinin commit'lenmemiş dosyalarından uzak tutar ([ayrıntı](#aynı-klasörde-birden-fazla-oturum)). |
| Plan | her istekte | Claude'a birden fazla adımlı işi önce görev listesine yazmasını hatırlatır; sen de durum satırı da işin nerede olduğunu görürsünüz. İstek başına yaklaşık 45 token. |
| Tutarlılık | bir UI dosyası düzenlendikten sonra | Token dosyaları dışındaki ham hex renkleri, inline style'ları ve keyfi değerleri (`w-[37px]`) gösterir. Varsayılan olarak ipucudur; `"consistency": "block"` commit kuralına çevirir. |

Commit taraması şunları bloklar:
- **zayıflatılmış testler**: assertion kaybeden test dosyası, yeni `.skip(` / `.only(` / `[Ignore]` / `Skip =` / `@Disabled` / `t.Skip(` / `#[ignore]` / `@pytest.mark.skip`, silinen test dosyası, aynı anda üçten fazla snapshot güncellemesi;
- **gerekçesiz susturucular**: `@ts-ignore`, `as any`, `eslint-disable`, `#pragma warning disable`, `null!`, `# type: ignore` ve boş `catch` blokları. Aynı satırdaki bir gerekçe (`// eslint-disable-next-line no-console -- CLI çıktısı`) ya da hemen üstteki yorum satırı geçmesine izin verir;
- **debug artıkları**: `console.log`, `debugger`, `Debug.WriteLine`, `breakpoint()`, `pdb.set_trace(`, `binding.pry` (`allow_debug` yollarında serbest);
- **secret'lar**: bulut anahtarları, private key'ler, token'lar ve commit'lenen bir `.env` dosyasındaki secret değerler (`.env.example` ve `VITE_` gibi public önekler geçer). Hiçbir zaman tam yazdırılmaz;
- merge'den kalan **conflict işaretleri**.

Dokümanlarda (`.md`, `.rst`, `.txt`) kod örnekleri artık ya da susturucu sayılmaz; secret'lar ve conflict işaretleri yine sayılır. Azure Storage emülatörünün herkese açık anahtarı geçer.

Bir satırdaki `sensei-allow` o satırı her kural için geçirir. Bir kapıyı bilerek atlamak istersen söyle; Claude komutun başına `SENSEI_SKIP=1` koyar ve commit `skipped` olarak işaretlenir. Atlamalar gizlenmez, sayılır.

Tüm ayarlar `.sensei/config.json` içindedir; bkz. [`skills/setup/references/config.md`](skills/setup/references/config.md).

## 6. Retro ve koçluk

`ship`'in son adımı retro'dur. Verileri bir script toplar: diff boyutu, commit trailer'ı, her kapının kaç kez çalıştığı ve işin başından beri harcanan token. Hiçbir şey yeniden okunmaz.

- Temiz ve küçük iş tek satır alır: `Retro: temiz. 1 dosya, 12 satır, doğrulandı, ~38k token.`
- Diğer durumlarda en fazla üç satır: ne iyi gitti, zaman ya da token nereye gitti, bir dahakine tek değişiklik. Değişiklik bir korumaya dönüşebiliyorsa (lint kuralı, kontrol, CLAUDE.md satırı, `taste.md` ilkesi) sensei önerir ve yalnızca onaylarsan uygular.

Her retro `~/.claude/sensei/journal.md` dosyasına bir satır ekler: tarih, repo, tür, boyut, doğrulama, token, ders ve işin bağlam seçimiyle başlayıp başlamadığı.

Koç yalnızca `do`'nun kapanışında ve retro içinde, yalnızca net bir sinyal olduğunda konuşur; `light` modda oturumda en fazla bir kez. Modlar: `off`, `light` (varsayılan), `deep`.

### Track'ler ve seviyeler

| Track | Odak |
|---|---|
| A. Context engineering | CLAUDE.md, repoda gezinilebilirlik, memory |
| B. Verification | Test kâhin olarak, AI çıktısını review etmek, koruma hook'ları |
| C. Delegation | Planlama, görev boyutlama, subagent, paralel iş |
| D. Extending | Skill, hook, MCP, ekip plugin'leri |
| E. AI product building | Claude API, tool use, ajanlar, eval |
| F. Craft | Brief, kalite çıtası, cila turları, zevk |

Seviyeler: L1 kullanır, L2 yapılandırır, L3 inşa eder, L4 ekip için standartlaştırır. Seviye için repoda kanıt gerekir.

## 7. sensei'nin oluşturduğu dosyalar

| Dosya | İçerik | Commit'lensin mi? |
|---|---|---|
| `~/.claude/sensei/profile.md` | Profil, seviyeler, koç modu | Hayır: kişisel |
| `~/.claude/sensei/journal.md` | Retro satırları ve koç notları | Hayır: kişisel |
| `.sensei/config.json` | Komutlar, kontroller, kapı ayarları | **Evet**: ekip aynı kapılarla çalışır |
| `.sensei/team.md` | Ekip kuralları: Claude'un burada herkes için nasıl çalıştığı | **Evet** |
| `.sensei/taste.md` | Projenin kalite çıtası ve ekibin UX desenleri | **Evet** |
| `.sensei/ui.md`, `.sensei/ref/` | UI yapı taşları ve altın ekran | **Evet** |
| `.sensei/defects.md` | Kaçan bug'lar: nereden geldi, hangi katman kaçırdı, hangi koruma eklendi | **Evet** |
| `.sensei/project.md` | Proje haritası: katmanlar, referans uygulamalar, sözlük, kısıtlar | **Evet** |
| `.sensei/review.md` | Kaçan bug'lardan sonra eklenen proje review maddeleri | **Evet** |
| `.sensei/look/` | Look spec'leri (commit'lenir) ve ekran görüntüleri (ignore) | Yalnızca spec'ler |
| `.sensei/audit.md` | Son audit | İsteğe bağlı |
| `.sensei/briefs/` | Brief'ler | İsteğe bağlı |
| `.sensei/now/` | Görev kartları, branch başına bir tane | Hayır (setup ignore eder) |
| `.sensei/state/` | Kapı durumu: son yeşil koşu, review işaretleri | Hayır (setup ignore eder) |

## 8. Ekiple kullanmak

Repoyu açan herkese Claude Code'un sensei'yi önermesi için projenin `.claude/settings.json` dosyasına ekle:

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

Sonra `.sensei/config.json`, `.sensei/team.md` ve `.sensei/taste.md` dosyalarını commit'le. Her geliştirici `/sensei:setup`'ı bir kez çalıştırır: var olan kısımları atlar ve git hook'larını yerelde kurar.

### Herkes için aynı davranış, aynı kalite

Her geliştiricinin kendi Claude'u var; ortak olan, commit'lenmiş `.sensei/` içindedir:

- **Claude nasıl çalışır** (`team.md`): bir geliştirici bir çalışma şeklini belirlediğinde ("yalnızca ilgili test projesini çalıştır", "migration'a dokunmadan önce sor") `/sensei:do rule: <kural>` onu ekler. Sonraki oturumdan itibaren herkesin Claude'u ona uyar.
- **İyi neye benzer** (`taste.md`): bir ekip arkadaşı kullanımı kolay bir ekran yaptığında `/sensei:craft learn <o ekran>` desenlerini yazar. Kim yaparsa yapsın sonraki ekran onlarla, brief'inde başlar.
- **Claude kullanmayan bir ekip arkadaşı**: `/sensei:craft learn <adı>` onun işini git geçmişinden okur. En iyi ekranlarını ve dosyalarını seç; desenleri ve referans dosyaları sana geçer, `ship` birini kaçıran değişmiş dosyayı işaretler.
- **Birden çok repo**: ortak kuralları tutan repoyu her reponun `team.md` ve `taste.md` dosyasında `## Extends` altına yaz; yol repo köküne göre göreli ya da mutlak olabilir:

```markdown
## Extends
- ../shared-repo
```

`.sensei/` `.gitignore` ya da `.git/info/exclude` içindeyse bunların hiçbiri ekibe ulaşmaz; oturum başı bunu söyler.

## 9. Güncelleme ve kaldırma

### Kurulu sensei'yi güncellemek

Önce marketplace'i yenile, sonra plugin'i güncelle:

```bash
claude plugin marketplace update sensei-marketplace
```

```bash
claude plugin update sensei@sensei-marketplace
```

Claude Code'u yeniden başlat ve sürümü kontrol et:

```bash
claude plugin list
```

`--plugin-dir` ve yerel klonla çalışıyorsan `git pull` yeterli. Kurulu git hook'ları yeni sürümü kendileri bulur.

Güncellemeden sonra çalıştırılacak başka bir şey yok. İlk oturum sensei'nin önceden kurduklarını günceller: git hook'larını ve durum satırını bir kez (banner neyin değiştiğini söyler). Masaüstü uygulamasında ve VS Code'da durum çubuğu eklentiyle gelir. Odak görünümü senin seçimin: `/sensei:setup` sorar, ya da `gate.py focus --install` koş.

Claude Code, Anthropic'in olmayan bir marketplace'i yalnızca sen isteyince günceller. Yeni sürümleri iki komut olmadan açılışta almak için `/plugin`'i aç, `sensei-marketplace`'i seç ve Enable auto-update de.

Kaldırma:

```
/plugin uninstall sensei@sensei-marketplace
```

```
/plugin marketplace remove sensei-marketplace
```

Kaldırmadan önce setup çalıştırdığın her repodan git hook'larını çıkar (yalnızca `# sensei-gate` blokları silinir, kendi hook'ların kalır):

```bash
python3 "$(ls -d ~/.claude/plugins/cache/sensei-marketplace/sensei/*/hooks/gate.py | sort -V | tail -1)" install-git-hooks --remove
```

Yerel klonla: `python3 <klon>/hooks/gate.py install-git-hooks --remove`. Geride kalan hook'lar commit'i bloklamaz: eklenti yoksa "commit not checked" yazıp commit'i geçirir. Durum satırını ya da odak görünümünü açtıysan aynı komutu bir kez `statusline --remove` ya da `focus --remove` ile koş. Sonra kişisel verini sil:

```bash
rm -rf ~/.claude/sensei
```

## 10. Sorun giderme

**`/sensei:...` komutları görünmüyor.**
Claude Code'u yeniden başlat. `/plugin`'i aç ve `sensei`'nin kurulu ve etkin olduğunu kontrol et.

**Hiçbir şey kontrol edilmiyor.**
Kapılar repoda `.sensei/config.json` ister. Durumu görmek için argümansız `/sensei:do` çalıştır.

**sensei `.sensei/config.json` geçerli JSON değil diyor.**
Dosya parse edilene kadar kapılar kapalı kalır; mesaj satırı ve sütunu söyler. Diğer sorunlar (yanlış tip, bilinmeyen anahtar) yalnızca o değeri düşürür; oturum başında ve durum çıktısında listelenir.

**Commit "commit not checked" yazdı.**
Git hook'u Python 3.8+ ya da sensei bulamadı (taşınmış ya da kaldırılmış) ve commit'i trailer'sız geçirdi. sensei'yi yeniden kur ya da hook'ları [Güncelleme ve kaldırma](#9-güncelleme-ve-kaldırma) bölümündeki gibi kaldır.

**Durum çıktısında `test_leftovers` var.**
Hızlı test git'in ignore etmediği dosyalar yazıyor (log, rapor, coverage). Yeşil yine sayılır; bunları `.gitignore`'a ekle. `changed_during_test`, testin kodu ya da takip edilen dosyaları değiştirdiği anlamına gelir; sonraki tur yeniden doğrular.

**Doğrulama kapısı zaten kırmızı olan bir testte blokluyor.**
Hızlı test temiz bir checkout'ta yeşil olmalı; setup bunu kontrol eder. `.sensei/config.json` içindeki `commands.test_fast` komutunu daralt ya da testi düzelt. Aynı hata yalnızca bir kez bloklanır, her turda tekrar etmez.

**Hızlı test çok yavaş.**
`commands.test_files` ekle (örneğin `npx --no-install vitest run {files}` ya da `dotnet test App.sln --filter "{names}"`): tur sonunda yalnızca bu işte yazılan ya da değişen testler koşar, hızlı test bir kez, commit'te koşar. Ayrıca `test_fast`'i yalnızca unit testlere yönlendir, örneğin tek bir test projesi ya da `npm run test:unit`. Tam suite `test`'e aittir; onu yalnızca `ship` koşar.

**Uygulama IDE'de çalışırken build'ler düşüyor.**
Çalışan uygulama `bin/` dosyalarını kilitler. `.sensei/config.json` içindeki .NET build ve test komutlarına `--artifacts-path artifacts/sensei` ekle (ve `artifacts/`'ı ignore et): build'ler başka yere yazar. O zamana kadar sensei bu çalıştırmaları bloklamak yerine "doğrulanamadı" olarak raporlar.

**Bir tarama kuralı bu satır için yanlış.**
Gerekçe yorumu ekle ya da satıra `sensei-allow` yaz. Bir kural sık yanılıyorsa satırla birlikte issue aç.

**Hook'lar "python3: command not found" ile düşüyor.**
Python 3.8 ya da üstünü kur ve `python3`'ün Claude Code'un gördüğü PATH'te olduğundan emin ol.

## 11. SSS

**sensei kodumu bir yere gönderiyor mu?**
Hayır. sensei Markdown talimatları ve yalnızca standart kütüphaneyi kullanan tek bir Python script'inden oluşur. Ağ çağrısı yapmaz. Komutların yerelde, senin kullanıcınla koşar.

**Maliyeti ne?**
Skill ve ajan açıklamaları için oturum başına yaklaşık 400 token, artı kısa bir oturum başı özeti (en fazla ~1.600 karakter). Yeşil kapı hiçbir şeye mal olmaz. Kırmızı kapı en fazla 20 satır döner.

**.NET, Java, Python, Go ile çalışıyor mu?**
Evet. Komutlar setup sırasında repodan gelir. Setup .NET, Node, Python, Go ve Rust'ı kendisi tanır; diğerlerini sen yazarsın.

**Checklist'leri değiştirebilir miyim?**
Fork'la ve `skills/*/references/` altındaki dosyaları düzenle. Projeye özel kurallar için `.sensei/taste.md` ve `.sensei/config.json` kullan.

---

MIT Lisansı · [Yol haritası](PLAN.md)
