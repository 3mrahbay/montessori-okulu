# Saatli yayın ve Instagram Reels

`.github/workflows/yayin-takvimi.yml` her 15 dakikada bir çalışır:

1. **Site:** `podcast-kaynak/*.md` içinde `yayin` saati gelmiş ama sitede olmayan bölüm varsa site üreticileri çalışır, değişiklik `main`e gönderilir, Cloudflare yayına alır.
2. **Instagram:** `instagram/takvim.json` içinde `"onay": true`, `"durum": "bekliyor"` ve `zaman` saati geçmiş kayıt varsa Reels paylaşılır. Paylaşmadan önce anahtarın takvimdeki hesaba ait olduğu kontrol edilir. Sonuç (`durum`, `adres`) aynı dosyaya yazılır.

Pazartesi 09:00'da anahtarın hangi hesaba ait olduğu kontrol edilir ve süresi uzatılır.

## Kurallar
- `onay` değeri yalnızca Emrah'ın o paylaşım için açık onayıyla `true` yapılır.
- Yeni bölümde Reels saati, bölümün `yayin` saatiyle aynı yazılır (blog, podcast ve Reels aynı saatte).
- Video ve kapak `podcast/reels/` altında durur; Instagram onları sitenin adresinden indirir.

## Kurulum (bir kez, hesap sahibi yapar)
1. Instagram hesabı profesyonel hesap olmalı (İşletme veya İçerik üreticisi).
2. developers.facebook.com üzerinde bir uygulama oluşturulur ve Instagram API (Instagram ile giriş) eklenir.
3. "API setup with Instagram login" bölümünde "Generate access tokens" ile bu sitenin hesabı eklenir, izinler onaylanır, anahtar kopyalanır.
4. GitHub'da bu deponun Settings > Secrets and variables > Actions sayfasında `IG_ERISIM_ANAHTARI` adlı gizli bilgi olarak eklenir.

Anahtar hiçbir dosyaya, mesaja veya sohbete yazılmaz.
