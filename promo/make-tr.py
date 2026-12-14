# Builds index.tr.html from index.html by swapping on-screen copy to Turkish.
import pathlib
here = pathlib.Path(__file__).parent
s = (here / 'index.html').read_text()
R = [
 ('<html lang="en">', '<html lang="tr">'),
 ('Two developers.<br>Same AI.', 'İki geliştirici.<br>Aynı AI.'),
 ('One ships screens that <em style="font-style:normal" class="w">work</em>.', 'Birinin ekranları sadece <em style="font-style:normal" class="w">iş görüyor</em>.'),
 ('The other ships screens people <span class="acc">love</span>.', 'Diğerininkini insanlar <span class="acc">seviyor</span>.'),
 ("The difference<br>isn't the model.", 'Fark modelde değil.'),
 (">It's</div>", '>Fark</div>'),
 ('<span class="acc">the brief</span>,', '<span class="acc">brief\'te</span>,'),
 ('<span class="acc">the quality bar</span>,', '<span class="acc">kalite çıtasında</span>'),
 ('and <span class="acc">the polish pass</span>.', 've <span class="acc">polish turunda</span>.'),
 ('Your AI-native engineering coach for Claude Code', 'Claude Code için AI-native mühendislik koçun'),
 ('Brief before you build.', 'Önce brief, sonra kod.'),
 ("Five questions turn a one-line request into the user's job.", 'Beş soru, tek satırlık isteği kullanıcının işine çevirir.'),
 ('From “works” to “pleasant to use”.', '“İş görüyor”dan “kullanması keyifli”ye.'),
 ('Scored on 10 craft principles. You pick the fixes.', '10 craft ilkesine göre puanlanır. Düzeltmeleri sen seçersin.'),
 ('/ 20 craft score', '/ 20 craft skoru'),
 ('Outcome over structure', 'Yapıdan önce sonuç'),
 ('Status answers the question', 'Durum soruyu cevaplar'),
 ("The user's language", 'Kullanıcının dili'),
 ('The next step is obvious', 'Sonraki adım belli'),
 ('Every state is designed', 'Her durum tasarlanmış'),
 ('Copy that helps', 'Yardımcı olan metin'),
 ('Know what to fix first.', 'Önce neyi düzelteceğini bil.'),
 ('Engineering quality and AI-readiness, scanned in parallel.', 'Mühendislik kalitesi ve AI-readiness, paralel taranır.'),
 ('Top 3 priorities', 'İlk 3 öncelik'),
 ('CLAUDE.md has no commands or map', "CLAUDE.md'de komut ve harita yok"),
 ('No one-command test loop for agents', 'Agent için tek komutluk test yok'),
 ('Decisions live in chat, not in ADRs', "Kararlar ADR'de değil, sohbette"),
 ('04 · GROW', '04 · GELİŞİM'),
 ('Silent by default.<br>Sharp when it counts.', 'Varsayılan olarak sessiz.<br>Gerektiğinde net.'),
 ("'? Who opens this screen?'", "'? Bu ekranı kim açıyor?'"),
 ("'  Partner integration lead, weekly'", "'  Partner entegrasyon sorumlusu, haftada bir'"),
 ("'? What question do they bring?'", "'? Hangi soruyla geliyor?'"),
 ("'  \"Is this partner ready to go live?\"'", "'  \"Bu partner canlıya hazır mı?\"'"),
 ("'? What does done look like?'", "'? Bitmiş hali neye benziyor?'"),
 ("'  Every required field mapped, gaps named'", "'  Zorunlu alanlar eşlenmiş,\\n  eksikler adıyla'"),
 ("'✓ Brief saved\\n  .sensei/briefs/field-mapping.md'", "'✓ Brief kaydedildi\\n  .sensei/briefs/field-mapping.md'"),
 ("'  Your request described data.'", "'  İsteğin veriyi tarif ediyordu.'"),
 ("'  The brief describes the user\\'s job.'", "'  Brief kullanıcının işini tarif ediyor.'"),
 ("'Looking at it the way its user would…'", "'Kullanıcısının gözüyle bakılıyor…'"),
 ("'sensei › This screen shows both schemas side by side. The user wants to know if they\\'re ready; /sensei:polish can turn it into a preview with a \"what\\'s missing\" line.'",
  "'sensei › Bu ekran iki şemayı yan yana gösteriyor. Kullanıcı hazır olup olmadığını bilmek istiyor; /sensei:polish bunu \"ne eksik\" satırı olan bir önizlemeye çevirebilir.'"),
]
for a, b in R:
    assert s.count(a) == 1, a
    s = s.replace(a, b)
(here / 'index.tr.html').write_text(s)
print('wrote index.tr.html')
