"""EGP beslemesi (egp.json): ZEKY ve portaldaki Ebeveyn Geliştirme Programı bu dosyayı canlı okur.

Her site derlenirken yalnızca YAYINDAKİ yazılarını ve podcast bölümlerini bu dosyaya yazar.
Aynı dosya beş sitede birebir aynıdır (montessori-okulu, evdemontessori, tuzla-rehber,
bircicekkoleji-site/tuzlaormanokulu); birinde değişirse ötekilere kopyalayın.

Biçim (surum 2):
  {"surum": 2, "site": "montessoriokulu.com", "ad": "Montessori Okulu", "guncelleme": ISO,
   "icerikler": [{"kod", "tur": "yazi"|"podcast", "baslik", "ozet", "kategori", "yazar",
                  "yayin": ISO (+03:00), "url", "gorsel", "okuma_dk", "ses_url", "sure_sn", "podcast"}]}
"""
import datetime as dt
import json
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Europe/Istanbul")
EN_COK = 80
ALANLAR = ("kod", "tur", "baslik", "ozet", "kategori", "yazar", "yayin", "url", "gorsel",
           "okuma_dk", "ses_url", "sure_sn", "podcast")


def zaman(tarih, saat="10:00"):
    """'2026-12-21' + '10:00' (İstanbul) → datetime; tarih yoksa None."""
    if not tarih:
        return None
    if isinstance(tarih, dt.datetime):
        return tarih if tarih.tzinfo else tarih.replace(tzinfo=TZ)
    if isinstance(tarih, str) and "T" in tarih:
        d = dt.datetime.fromisoformat(tarih)
        return d if d.tzinfo else d.replace(tzinfo=TZ)
    gun = tarih if isinstance(tarih, dt.date) else dt.date.fromisoformat(str(tarih)[:10])
    return dt.datetime.combine(gun, dt.time.fromisoformat(str(saat or "10:00")), tzinfo=TZ)


def https_mi(u):
    return isinstance(u, str) and u.startswith("https://") and not any(c in u for c in ' "\'<>')


def egp_json(site, ad, icerikler, simdi=None):
    """Yayın zamanı gelmemiş içerikleri ayıklar, yeniden eskiye sıralar ve JSON metni döner."""
    simdi = simdi or dt.datetime.now(TZ)
    temiz = []
    for i in icerikler:
        z = zaman(i.get("yayin"))
        if z and z > simdi:
            continue
        if not (i.get("baslik") and https_mi(i.get("url"))):
            continue
        k = {a: i.get(a) for a in ALANLAR}
        k["yayin"] = z.astimezone(TZ).isoformat() if z else None
        k["gorsel"] = k["gorsel"] if https_mi(k["gorsel"]) else None
        k["ses_url"] = k["ses_url"] if https_mi(k["ses_url"]) else None
        temiz.append({a: v for a, v in k.items() if v not in (None, "")})
    temiz.sort(key=lambda k: k.get("yayin") or "", reverse=True)
    return json.dumps({
        "surum": 2, "site": site, "ad": ad,
        "guncelleme": simdi.astimezone(TZ).replace(microsecond=0).isoformat(),
        "icerikler": temiz[:EN_COK],
    }, ensure_ascii=False, indent=1) + "\n"


def podcast_icerikleri(podcast_json_yolu, podcast_adi):
    """Sitenin podcast.json'undaki (yalnız yayındaki) bölümleri EGP biçimine çevirir."""
    try:
        veri = json.load(open(podcast_json_yolu, encoding="utf-8"))
    except FileNotFoundError:
        return []
    return [{
        "kod": b["kod"], "tur": "podcast", "baslik": b["baslik"], "ozet": b.get("ozet"),
        "kategori": b.get("kategori"), "yazar": b.get("yazar"), "yayin": b.get("yayin"),
        "url": b.get("sayfa_url"), "gorsel": b.get("kapak_url"), "ses_url": b.get("ses_url"),
        "sure_sn": b.get("sure_sn"), "podcast": veri.get("podcast") or podcast_adi,
    } for b in veri.get("icerikler", [])]
