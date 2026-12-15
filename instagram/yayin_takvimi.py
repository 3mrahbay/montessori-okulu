#!/usr/bin/env python3
"""Saatli yayın: podcast bölümünü sitede açar, onaylı Reels'i Instagram'a gönderir.

GitHub Actions bunu 15 dakikada bir çalıştırır (.github/workflows/yayin-takvimi.yml).

1) Site: yayın saati gelmiş ama henüz üretilmemiş bölüm varsa site üreticileri
   çalışır. Değişiklik varsa iş akışı commit edip gönderir; Cloudflare yayına alır.
2) Instagram: instagram/takvim.json içindeki kayıtlardan yalnızca
   "onay": true olan, "durum": "bekliyor" olan ve saati gelmiş olanlar paylaşılır.
   Paylaşmadan önce anahtarın gerçekten takvimdeki hesaba ait olduğu kontrol edilir.

Gizli bilgiler yalnızca GitHub "secrets" içinden okunur:
  IG_ERISIM_ANAHTARI  Instagram (Instagram ile giriş) uzun ömürlü erişim anahtarı

Kullanım:
  python3 instagram/yayin_takvimi.py site       # 1. adım
  python3 instagram/yayin_takvimi.py instagram  # 2. adım
  python3 instagram/yayin_takvimi.py kontrol    # anahtar hangi hesaba ait, süresi uzatılır
  python3 instagram/yayin_takvimi.py deneme     # hiçbir şey göndermeden ne yapılacağını yazar
"""
import datetime as dt
import glob
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TAKVIM = os.path.join(KOK, "instagram", "takvim.json")
API_ADRESLERI = {
    # Instagram ile giriş anahtarı
    "instagram": "https://graph.instagram.com/v21.0",
    # Facebook / birleşik giriş (sistem kullanıcısı) anahtarı
    "facebook": "https://graph.facebook.com/v21.0",
}


def ayar():
    return takvim_oku()["ayar"]


def api():
    return API_ADRESLERI[ayar().get("api", "instagram")]
TR = dt.timezone(dt.timedelta(hours=3))


def simdi():
    return dt.datetime.now(dt.timezone.utc)


def zaman(s):
    return dt.datetime.fromisoformat(s) if s else None


def takvim_oku():
    with open(TAKVIM, encoding="utf-8") as f:
        return json.load(f)


def takvim_yaz(t):
    with open(TAKVIM, "w", encoding="utf-8") as f:
        json.dump(t, f, ensure_ascii=False, indent=2)
        f.write("\n")


# ---------------------------------------------------------------- 1) site
def yayin_saati_gelmis_kodlar():
    kodlar = set()
    for yol in glob.glob(os.path.join(KOK, "podcast-kaynak", "*.md")):
        metin = open(yol, encoding="utf-8").read()
        m_kod = re.search(r"^kod:\s*\"?([\w-]+)", metin, re.M)
        m_yay = re.search(r"^yayin:\s*\"?([0-9T:+\-]+)", metin, re.M)
        if m_kod and m_yay and zaman(m_yay.group(1)) <= simdi():
            kodlar.add(m_kod.group(1))
    return kodlar


def sitedeki_kodlar():
    with open(os.path.join(KOK, "podcast.json"), encoding="utf-8") as f:
        return {i["kod"] for i in json.load(f).get("icerikler", [])}


def site(deneme=False):
    eksik = sorted(yayin_saati_gelmis_kodlar() - sitedeki_kodlar())
    if not eksik:
        print("Site: yayın saati gelip de eksik kalan bölüm yok.")
        return
    print("Site: yayına alınacak bölümler:", ", ".join(eksik))
    if deneme:
        return
    komutlar = json.load(open(TAKVIM, encoding="utf-8"))["ayar"]["site_ureticileri"]
    for k in komutlar:
        subprocess.run([sys.executable] + k.split(), cwd=KOK, check=True)
    kalan = sorted(yayin_saati_gelmis_kodlar() - sitedeki_kodlar())
    if kalan:
        sys.exit("Site: üretimden sonra hâlâ eksik bölüm var: " + ", ".join(kalan))


# ------------------------------------------------------------ 2) instagram
def istek(yol, veri=None, yontem="GET"):
    anahtar = os.environ.get("IG_ERISIM_ANAHTARI", "")
    if not anahtar:
        sys.exit("IG_ERISIM_ANAHTARI tanımlı değil (GitHub > Settings > Secrets).")
    veri = dict(veri or {}, access_token=anahtar)
    kod = urllib.parse.urlencode(veri)
    if yontem == "GET":
        req = urllib.request.Request(f"{api()}/{yol}?{kod}")
    else:
        req = urllib.request.Request(f"{api()}/{yol}", data=kod.encode(), method="POST")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        govde = e.read().decode("utf-8", "replace")
        # anahtar hata metnine karışmasın
        sys.exit(f"Instagram API hatası {e.code} ({yol}): {govde.replace(anahtar, '***')[:600]}")


def hesap_dogrula(beklenen):
    a = ayar()
    if a.get("api") == "facebook":
        ig_id = a["ig_kullanici_id"]
        ben = istek(ig_id, {"fields": "username"})
    else:
        ben = istek("me", {"fields": "user_id,username"})
        ig_id = ben.get("user_id")
    if ben.get("username", "").lower() != beklenen.lower():
        sys.exit(f"Anahtar @{ben.get('username')} hesabına ait; takvimdeki hesap @{beklenen}. Paylaşım durduruldu.")
    return ig_id


def instagram(deneme=False):
    t = takvim_oku()
    site_adresi = t["ayar"]["site"].rstrip("/")
    sirada = [k for k in t["reels"]
              if k.get("onay") is True and k.get("durum") == "bekliyor"
              and k.get("zaman") and zaman(k["zaman"]) <= simdi()]
    if not sirada:
        print("Instagram: zamanı gelmiş onaylı Reels yok.")
        return
    if deneme:
        for k in sirada:
            print(f"Instagram (deneme): @{t['ayar']['hesap']} hesabına {k['kod']} paylaşılırdı.")
        return
    ig_id = hesap_dogrula(t["ayar"]["hesap"])
    for k in sirada:
        # aynı kaydı ikinci kez göndermemek için önce durumu işaretle
        k["durum"] = "gonderiliyor"
        takvim_yaz(t)
        veri = {"media_type": "REELS", "video_url": site_adresi + k["video"],
                "caption": k["aciklama"], "share_to_feed": "true"}
        if k.get("kapak"):
            veri["cover_url"] = site_adresi + k["kapak"]
        kap = istek(f"{ig_id}/media", veri, "POST")["id"]
        for _ in range(60):  # en fazla ~10 dk
            durum = istek(kap, {"fields": "status_code,status"}).get("status_code")
            if durum == "FINISHED":
                break
            if durum in ("ERROR", "EXPIRED"):
                k["durum"] = "hata"
                takvim_yaz(t)
                sys.exit(f"Instagram videoyu işleyemedi ({k['kod']}): {durum}")
            time.sleep(10)
        else:
            k["durum"] = "hata"
            takvim_yaz(t)
            sys.exit(f"Instagram video işleme süresi doldu ({k['kod']}).")
        medya = istek(f"{ig_id}/media_publish", {"creation_id": kap}, "POST")["id"]
        bilgi = istek(medya, {"fields": "permalink"})
        k.update(durum="paylasildi", medya_id=medya, adres=bilgi.get("permalink"),
                 paylasildi=simdi().astimezone(TR).isoformat(timespec="minutes"))
        takvim_yaz(t)
        print(f"Instagram: {k['kod']} paylaşıldı: {bilgi.get('permalink')}")


def kontrol():
    t = takvim_oku()
    hesap_dogrula(t["ayar"]["hesap"])
    print(f"Anahtar @{t['ayar']['hesap']} hesabına ait.")
    anahtar = os.environ["IG_ERISIM_ANAHTARI"]
    if t["ayar"].get("api") == "facebook":
        # Sistem kullanıcısı anahtarı uzatılamaz; süresi bitmeden Meta'da yenisi alınıp secret güncellenir.
        # Meta bitiş tarihini bu anahtarla göstermiyor; anahtar alınırken not edilen tarih kullanılır.
        yazili = t["ayar"].get("anahtar_bitis")
        if not yazili:
            print("Anahtarın bitiş tarihi takvimde yazılı değil.")
            return
        bitis = int(dt.datetime.fromisoformat(yazili).replace(tzinfo=TR).timestamp())
        kalan = (dt.datetime.fromtimestamp(bitis, dt.timezone.utc) - simdi()).days
        tarih = dt.datetime.fromtimestamp(bitis, TR).strftime("%d.%m.%Y")
        if kalan < 14:
            sys.exit(f"Instagram anahtarının süresi {tarih} tarihinde bitiyor ({kalan} gün). Meta'da yeni anahtar alıp IG_ERISIM_ANAHTARI güncellenmeli.")
        print(f"Anahtar {tarih} tarihine kadar geçerli ({kalan} gün).")
        return
    try:
        r = urllib.request.urlopen("https://graph.instagram.com/refresh_access_token?" + urllib.parse.urlencode(
            {"grant_type": "ig_refresh_token", "access_token": anahtar}), timeout=60)
    except urllib.error.HTTPError as e:
        # 24 saatten yeni anahtarlar uzatılamaz; bu bir sorun değil
        print("Süre uzatılamadı:", e.read().decode("utf-8", "replace").replace(anahtar, "***")[:300])
        return
    yeni = json.load(r)
    gun = int(yeni.get("expires_in", 0)) // 86400
    if yeni.get("access_token") and yeni["access_token"] != anahtar:
        sys.exit(f"Instagram yeni bir anahtar verdi ({gun} gün geçerli). GitHub'daki IG_ERISIM_ANAHTARI güncellenmeli.")
    print(f"Anahtarın süresi uzatıldı: {gun} gün geçerli.")


if __name__ == "__main__":
    is_ = sys.argv[1] if len(sys.argv) > 1 else "deneme"
    if is_ == "site":
        site()
    elif is_ == "instagram":
        instagram()
    elif is_ == "kontrol":
        kontrol()
    else:
        site(deneme=True)
        instagram(deneme=True)
