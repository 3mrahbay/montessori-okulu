#!/usr/bin/env python3
"""Ortak Instagram yayın motoru (birden çok hesap; Reels, karusel, tek görsel).

GitHub Actions bunu 15 dakikada bir çalıştırır. instagram/takvim.json içindeki
kayıtlardan yalnızca "onay": true, "durum": "bekliyor" olan ve saati gelmiş olanlar
paylaşılır. Paylaşmadan önce her anahtarın gerçekten o hesaba ait olduğu kontrol edilir.

takvim.json:
{
  "hesaplar": {
    "<kisa-ad>": {"kullanici": "tuzlakrescomtr", "ig_kullanici_id": "1784...",
                  "anahtar_ortam": "IG_ERISIM_ANAHTARI_TUZLAKRES",
                  "site": "https://tuzlakres.com.tr", "anahtar_bitis": "2027-02-13"}
  },
  "paylasimlar": [
    {"kod": "kres-2026-12-21", "hesap": "<kisa-ad>", "tur": "reels" | "karusel" | "gorsel",
     "video": "/varliklar/ig/.../reels.mp4", "kapak": "/varliklar/ig/.../kapak.jpg",   # reels
     "gorseller": ["/varliklar/ig/.../01.jpg", ...],                                   # karusel (2-10) / gorsel (1)
     "aciklama": "...", "zaman": "2026-12-21T20:30:00+03:00",
     "onay": false, "durum": "bekliyor"}
  ]
}
Adresler sitenin köküne göredir; dosyalar paylaşım saatinde canlı sitede bulunmalıdır.
Instagram görsel olarak yalnızca JPEG kabul eder.

Gizli bilgiler yalnızca ortam değişkenlerinden (GitHub secrets) okunur; hiçbir yere yazılmaz.

Kullanım:
  python3 instagram/yayinla.py instagram         # zamanı gelen onaylı paylaşımları gönder
  python3 instagram/yayinla.py kontrol [hesap]   # anahtar hangi hesaba ait, süresi ne zaman bitiyor (paylaşım yok)
  python3 instagram/yayinla.py deneme            # hiçbir şey göndermeden ne yapılacağını yazar
  python3 instagram/yayinla.py dogrula           # takvim biçimini ve dosyaların depoda olduğunu kontrol eder
"""
import datetime as dt
import json
import re
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# IG_TAKVIM: depo köküne göre başka bir takvim dosyası (ör. instagram/gunluk-takvim.json)
TAKVIM = os.path.join(KOK, os.environ.get("IG_TAKVIM", "instagram/takvim.json"))
API = "https://graph.facebook.com/v21.0"
TR = dt.timezone(dt.timedelta(hours=3))
TURLER = ("reels", "karusel", "gorsel")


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


class Hata(Exception):
    pass


def istek(anahtar, yol, veri=None, yontem="GET"):
    veri = dict(veri or {}, access_token=anahtar)
    kod = urllib.parse.urlencode(veri)
    if yontem == "GET":
        req = urllib.request.Request(f"{API}/{yol}?{kod}")
    else:
        req = urllib.request.Request(f"{API}/{yol}", data=kod.encode(), method="POST")
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        govde = e.read().decode("utf-8", "replace").replace(anahtar, "***")
        raise Hata(f"Instagram API hatası {e.code} ({yol.split('/')[-1]}): {govde[:600]}")


def anahtar_al(h):
    anahtar = os.environ.get(h["anahtar_ortam"], "")
    if not anahtar:
        raise Hata(f"{h['anahtar_ortam']} tanımlı değil (GitHub > Settings > Secrets).")
    return anahtar


def hesap_dogrula(h, anahtar):
    ben = istek(anahtar, h["ig_kullanici_id"], {"fields": "username"})
    if ben.get("username", "").lower() != h["kullanici"].lower():
        raise Hata(f"Anahtar @{ben.get('username')} hesabına ait; takvimdeki hesap @{h['kullanici']}. Paylaşım durduruldu.")


def bekle(anahtar, kap, ad):
    for _ in range(60):  # en fazla ~10 dk
        durum = istek(anahtar, kap, {"fields": "status_code"}).get("status_code")
        if durum == "FINISHED":
            return
        if durum in ("ERROR", "EXPIRED"):
            raise Hata(f"Instagram {ad} dosyasını işleyemedi: {durum}")
        time.sleep(10)
    raise Hata(f"Instagram {ad} işleme süresi doldu.")


def gonder(h, anahtar, k):
    ig = h["ig_kullanici_id"]
    site = h["site"].rstrip("/")
    if k["tur"] == "reels":
        veri = {"media_type": "REELS", "video_url": site + k["video"],
                "caption": k["aciklama"], "share_to_feed": "true"}
        if k.get("kapak"):
            veri["cover_url"] = site + k["kapak"]
        kap = istek(anahtar, f"{ig}/media", veri, "POST")["id"]
        bekle(anahtar, kap, "video")
    elif k["tur"] == "gorsel":
        kap = istek(anahtar, f"{ig}/media", {"image_url": site + k["gorseller"][0],
                                             "caption": k["aciklama"]}, "POST")["id"]
        bekle(anahtar, kap, "görsel")
    else:  # karusel
        cocuklar = []
        for g in k["gorseller"]:
            c = istek(anahtar, f"{ig}/media", {"image_url": site + g, "is_carousel_item": "true"}, "POST")["id"]
            bekle(anahtar, c, "kare")
            cocuklar.append(c)
        kap = istek(anahtar, f"{ig}/media", {"media_type": "CAROUSEL", "children": ",".join(cocuklar),
                                             "caption": k["aciklama"]}, "POST")["id"]
        bekle(anahtar, kap, "karusel")
    medya = istek(anahtar, f"{ig}/media_publish", {"creation_id": kap}, "POST")["id"]
    bilgi = istek(anahtar, medya, {"fields": "permalink"})
    return medya, bilgi.get("permalink")


ETIKET_SINIRI = 5  # Instagram Aralık 2025'ten beri bir paylaşımda en çok 5 etiket kabul ediyor


def etiket_sayisi(metin):
    return len(re.findall(r"(?<![\w&])#\w+", metin))


def sirada(t):
    return [k for k in t["paylasimlar"]
            if k.get("onay") is True and k.get("durum") == "bekliyor"
            and k.get("zaman") and zaman(k["zaman"]) <= simdi()]


def instagram(deneme=False):
    t = takvim_oku()
    liste = sirada(t)
    if not liste:
        print("Instagram: zamanı gelmiş onaylı paylaşım yok.")
        return
    hatalar = []
    dogrulanan = {}
    for k in liste:
        h = t["hesaplar"][k["hesap"]]
        if etiket_sayisi(k.get("aciklama", "")) > ETIKET_SINIRI:
            hatalar.append(f"{k['kod']}: {ETIKET_SINIRI}'ten fazla etiket var, paylaşılmadı")
            print(f"Instagram: {k['kod']} atlandı: {ETIKET_SINIRI}'ten fazla etiket var")
            continue
        if deneme:
            print(f"Instagram (deneme): @{h['kullanici']} hesabına {k['kod']} ({k['tur']}) paylaşılırdı.")
            continue
        try:
            anahtar = anahtar_al(h)
            if k["hesap"] not in dogrulanan:
                hesap_dogrula(h, anahtar)
                dogrulanan[k["hesap"]] = True
            k["durum"] = "gonderiliyor"  # aynı kaydı ikinci kez göndermemek için önce işaretle
            takvim_yaz(t)
            medya, adres = gonder(h, anahtar, k)
            k.update(durum="paylasildi", medya_id=medya, adres=adres,
                     paylasildi=simdi().astimezone(TR).isoformat(timespec="minutes"))
            takvim_yaz(t)
            print(f"Instagram: @{h['kullanici']} {k['kod']} paylaşıldı: {adres}")
        except Hata as e:
            if k.get("durum") == "gonderiliyor":
                k["durum"] = "hata"
                k["hata"] = str(e)[:300]
                takvim_yaz(t)
            hatalar.append(f"{k['kod']}: {e}")
            print(f"Instagram: {k['kod']} gönderilemedi: {e}")
    if hatalar:
        sys.exit("Bazı paylaşımlar gönderilemedi:\n" + "\n".join(hatalar))


def kontrol(yalniz=None):
    t = takvim_oku()
    sorun = []
    for ad, h in t["hesaplar"].items():
        if yalniz and ad != yalniz:
            continue
        if not os.environ.get(h["anahtar_ortam"]):
            print(f"@{h['kullanici']}: anahtar henüz eklenmedi ({h['anahtar_ortam']}).")
            continue
        try:
            hesap_dogrula(h, anahtar_al(h))
        except Hata as e:
            sorun.append(f"@{h['kullanici']}: {e}")
            continue
        mesaj = f"@{h['kullanici']}: anahtar bu hesaba ait."
        if h.get("anahtar_bitis"):
            bitis = dt.datetime.fromisoformat(h["anahtar_bitis"]).replace(tzinfo=TR)
            kalan = (bitis - simdi()).days
            mesaj += f" {bitis:%d.%m.%Y} tarihine kadar geçerli ({kalan} gün)."
            if kalan < 14:
                sorun.append(f"@{h['kullanici']}: anahtarın süresi {bitis:%d.%m.%Y} tarihinde bitiyor; Meta'da yenisi alınıp {h['anahtar_ortam']} güncellenmeli.")
        print(mesaj)
    if sorun:
        sys.exit("\n".join(sorun))


def dogrula():
    t = takvim_oku()
    sorun = []
    kodlar = set()
    for k in t["paylasimlar"]:
        kod = k.get("kod", "?")
        if kod in kodlar:
            sorun.append(f"{kod}: kod iki kez kullanılmış")
        kodlar.add(kod)
        if k.get("hesap") not in t["hesaplar"]:
            sorun.append(f"{kod}: bilinmeyen hesap {k.get('hesap')}")
        if k.get("tur") not in TURLER:
            sorun.append(f"{kod}: bilinmeyen tür {k.get('tur')}")
        if not k.get("aciklama"):
            sorun.append(f"{kod}: açıklama yok")
        elif len(k["aciklama"]) > 2200:
            sorun.append(f"{kod}: açıklama 2200 karakteri aşıyor")
        elif etiket_sayisi(k["aciklama"]) > ETIKET_SINIRI:
            sorun.append(f"{kod}: {ETIKET_SINIRI}'ten fazla etiket var (Instagram Aralık 2025'ten beri en çok {ETIKET_SINIRI} etiket kabul ediyor)")
        if k.get("zaman"):
            try:
                if zaman(k["zaman"]).tzinfo is None:
                    sorun.append(f"{kod}: zamanda saat dilimi yok (+03:00)")
            except ValueError:
                sorun.append(f"{kod}: zaman okunamadı")
        dosyalar = ([k.get("video"), k.get("kapak")] if k.get("tur") == "reels" else k.get("gorseller") or [])
        if k.get("tur") == "karusel" and not 2 <= len(dosyalar) <= 10:
            sorun.append(f"{kod}: karusel 2–10 kare olmalı")
        for d in filter(None, dosyalar):
            if k.get("tur") != "reels" and not d.lower().endswith((".jpg", ".jpeg")):
                sorun.append(f"{kod}: {d} JPEG değil (Instagram yalnızca JPEG kabul eder)")
            # "yerel": {"/varliklar/": "ortak/varliklar/"} sitedeki adresi depodaki dosyaya eşler
            h = t["hesaplar"].get(k.get("hesap"), {})
            for onek, klasor in t.get("yerel", {}).items():
                klasor = klasor.replace("{site}", h.get("site_klasoru", ""))
                if d.startswith(onek) and not os.path.exists(os.path.join(KOK, klasor, d[len(onek):])):
                    sorun.append(f"{kod}: {d} depoda yok")
    if sorun:
        sys.exit("Takvim sorunları:\n" + "\n".join(sorun))
    print(f"Takvim düzgün: {len(t['paylasimlar'])} paylaşım, {len(t['hesaplar'])} hesap.")


if __name__ == "__main__":
    is_ = sys.argv[1] if len(sys.argv) > 1 else "deneme"
    try:
        if is_ == "instagram":
            instagram()
        elif is_ == "kontrol":
            kontrol(sys.argv[2] if len(sys.argv) > 2 else None)
        elif is_ == "dogrula":
            dogrula()
        else:
            dogrula()
            instagram(deneme=True)
    except Hata as e:
        sys.exit(str(e))
