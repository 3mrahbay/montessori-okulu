#!/usr/bin/env python3
"""Çocuğu İzle Podcast sayfalarını üretir (montessoriokulu.com).

Kaynak : podcast-kaynak/<kisa-ad>.md  (YAML bilgi bloğu + Markdown yazı)
         Ses dosyası: podcast/ses/*.mp3 (ileride Bunny.net adresi de yazılabilir)
Çıktı  : podcast.html                 (tüm bölümler, kategori süzgeci)
         podcast/<kisa-ad>.html       (bölüm sayfası = blog yazısı + oynatıcı + döküm)
         podcast.xml                  (RSS: Spotify, Apple Podcasts, YouTube Music, Amazon Music)
         podcast.json                 (ZEKY uygulamasındaki EGP sekmesi için besleme)
         index.html                   (ana sayfadaki podcast modülü ve Kitaplık > Blog kartları)

Kullanım: python3 podcast_uret.py            (yalnızca yayın saati gelmiş bölümler)
          python3 podcast_uret.py --hepsi    (ileri tarihli bölümler dahil; test önizlemesi için)
"""
import datetime as dt
import json
import os
import re
import sys

import podcast_cekirdek as pc
from rehber_uret import SITE, alt_bilgi, bas, ust_bar

KOK = os.path.dirname(os.path.abspath(__file__))

CFG = {
    "kisa": "cocugu-izle",
    "ad": "Çocuğu İzle Podcast",
    "aciklama": "Montessori, orman okulu, değerler ve erken İngilizce üzerine 5, 10 ve 15 dakikalık sohbetler. "
                "Çocuk Gelişimi ve Eğitimi Uzmanı Emrah Bay, araştırmaları sade bir dille anlatıyor; her bölümün okunabilir bir yazısı da var.",
    "yazar": "Emrah Bay · montessoriokulu.com",
    "sunucu": "Emrah Bay",
    "telif": "montessoriokulu.com",
    "eposta": "",                       # Apple Podcasts için gerekli; Emrah Bay'ın onayıyla yazılacak
    "site": SITE,
    "liste_yol": "/podcast",
    "kapak_3000": "", "kapak_1400": "", "kapak_600": "",
    "kategoriler": ["Montessori", "Orman okulu", "Değerler", "İngilizce"],
    "kategori_ikon": {"Montessori": "pembe-kule", "Orman okulu": "yaprak", "Değerler": "gul", "İngilizce": "zimpara-harf"},
    "kategori_zemin": {"Montessori": "#FBDAD5", "Orman okulu": "#DEEBDE", "Değerler": "#F6E8CB", "İngilizce": "#D9EAF7"},
    "platformlar": [{"ad": "Spotify", "url": ""}, {"ad": "Apple Podcasts", "url": ""},
                    {"ad": "YouTube Music", "url": ""}, {"ad": "Amazon Music", "url": ""}],
}
BYLINE = "Çocuk Gelişimi ve Eğitimi Uzmanı Emrah Bay, Bir Çiçek Koleji Anaokulu Kurucu Müdürü"
e = pc.e


def ikon(ad, kok, sinif="mi"):
    return f'<svg class="{sinif}" aria-hidden="true" viewBox="0 0 64 64"><use href="{kok}materyal-ikonlar.svg#m-{ad}"/></svg>'


def hazirla(bolumler):
    for b in bolumler:
        b["sayfa_yol"] = f"/podcast/{b['slug']}"
        b["ses_url_tam"] = b["ses"] if b["ses"].startswith("http") else SITE + b["ses"]
        b.setdefault("kim", CFG["sunucu"])


def kok_ayarla(bolumler, kok):
    """Sayfanın klasörüne göre göreli adresler (site, dosyadan da açılabilsin diye göreli bağlantı kullanıyor)."""
    for b in bolumler:
        b["sayfa_url"] = f"{kok}podcast/{b['slug']}.html"
        b["ses_url_sayfa"] = b["ses"] if b["ses"].startswith("http") else kok + b["ses"].lstrip("/")


def ikon_fn(kok):
    return lambda b: ikon(b.get("ikon") or CFG["kategori_ikon"].get(b["kategori"], "ses-kutusu"), kok, "")


def bas_ek(kok, ld=None):
    ek = f'<link rel="stylesheet" href="{kok}podcast/oynatici.css">\n<link rel="stylesheet" href="{kok}podcast/podcast.css">\n'
    ek += f'<link rel="alternate" type="application/rss+xml" title="{e(CFG["ad"])}" href="{SITE}/podcast.xml">\n'
    if ld:
        ek += "".join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>\n' for x in ld)
    return ek


def sayfa_sonu(kok, bolumler):
    return (pc.veri_json(CFG, bolumler, ikon_fn(kok), f"{kok}podcast.html")
            + f'\n<script src="{kok}podcast/oynatici.js" defer></script>\n')


# ---------------------------------------------------------------- tüm bölümler
def liste_sayfasi(bolumler):
    kok = ""
    kok_ayarla(bolumler, kok)
    son = bolumler[0]
    satirlar = "".join(pc.satir_html(CFG, b, ikon_fn(kok), ozet=True) for b in bolumler)
    ld = [{"@context": "https://schema.org", "@type": "PodcastSeries", "name": CFG["ad"], "url": SITE + "/podcast",
           "description": CFG["aciklama"], "inLanguage": "tr", "webFeed": SITE + "/podcast.xml",
           "author": {"@type": "Person", "name": "Emrah Bay"},
           "publisher": {"@type": "Organization", "@id": f"{SITE}/#org", "name": "Montessori Okulu", "url": SITE}}]
    s = bas(f"{CFG['ad']} — Montessori Okulu", CFG["aciklama"], SITE + "/podcast", kok, bas_ek(kok, ld), "website")
    s += ust_bar(kok, "podcast")
    s += f'''
<main class="pd-sayfa">
  <section class="pd-ust"><div class="icerik pd-izgara">
    <div class="pd-sol">
      <div class="etiket"><span class="karo karo-g">P</span> Podcast</div>
      <div class="pd-ad">{ikon("can", kok, "mi pd-can")}<h1 class="baslik-1 pd-h1">{e(CFG["ad"])}</h1></div>
      <p class="govde pd-aciklama">{e(CFG["aciklama"])}</p>
    </div>
    <div class="pd-sag">{pc.kart_html(CFG, son, ikon_fn(kok))}</div>
  </div></section>
  <section class="pd-bolumler"><div class="icerik">
    <h2 class="baslik-2">Tüm bölümler</h2>
    {pc.filtre_html(CFG, bolumler, lambda k: ikon(CFG["kategori_ikon"][k], kok, ""))}
    <div class="pc-liste">{satirlar}</div>
    <p class="pd-not">Yeni bölümler her hafta geliyor. Her bölümün okunabilir bir yazısı ve kaynakları bölüm sayfasında.</p>
  </div></section>
</main>'''
    s += alt_bilgi(kok) + sayfa_sonu(kok, bolumler) + "</body>\n</html>\n"
    return s


# ---------------------------------------------------------------- bölüm sayfası (blog yazısı)
def bolum_sayfasi(b, bolumler):
    kok = "../"
    kok_ayarla(bolumler, kok)
    adres = SITE + b["sayfa_yol"]
    tarih = b["yayin_dt"].date()
    ld = [{
        "@context": "https://schema.org", "@type": "Article", "headline": b["baslik"], "description": b["ozet"],
        "inLanguage": "tr", "mainEntityOfPage": adres, "datePublished": b["yayin_dt"].isoformat(),
        "author": {"@type": "Person", "name": "Emrah Bay", "jobTitle": "Çocuk Gelişimi ve Eğitimi Uzmanı"},
        "publisher": {"@type": "Organization", "@id": f"{SITE}/#org", "name": "Montessori Okulu", "url": SITE,
                      "logo": {"@type": "ImageObject", "url": f"{SITE}/logo-moc.png"}},
        "image": SITE + (b.get("paylasim") or "/og-image.png"), "citation": [k["url"] for k in b.get("kaynaklar") or []],
        "audio": {"@type": "AudioObject", "contentUrl": b["ses_url_tam"], "encodingFormat": "audio/mpeg",
                  "duration": f"PT{int(b['sure_sn']) // 60}M{int(b['sure_sn']) % 60}S"},
    }, {
        "@context": "https://schema.org", "@type": "PodcastEpisode", "name": b["baslik"], "url": adres,
        "episodeNumber": b.get("bolum_no", 1), "datePublished": tarih.isoformat(), "description": b["ozet"],
        "partOfSeries": {"@type": "PodcastSeries", "name": CFG["ad"], "url": SITE + "/podcast"},
        "associatedMedia": {"@type": "MediaObject", "contentUrl": b["ses_url_tam"]},
    }]
    kaynak = "".join(f'<li><a href="{e(k["url"])}" target="_blank" rel="noopener">{e(k["ad"])}</a></li>'
                     for k in b.get("kaynaklar") or [])
    digerleri = [d for d in bolumler if d["kod"] != b["kod"]][:3]
    diger = ""
    if digerleri:
        diger = ('<section class="pd-diger"><div class="icerik m-dar"><h2 class="m-kardes-baslik">Sıradaki bölümler</h2><div class="pc-liste">'
                 + "".join(pc.satir_html(CFG, d, ikon_fn(kok)) for d in digerleri)
                 + f'</div><p><a class="pd-tumu" href="{kok}podcast.html">Tüm bölümler →</a></p></div></section>')
    s = bas(f"{b['baslik']} · {CFG['ad']} — Montessori Okulu", b["ozet"], adres, kok, bas_ek(kok, ld))
    if b.get("paylasim"):
        s = s.replace(f'content="{SITE}/og-image.png"', f'content="{SITE}{b["paylasim"]}"')
    s += ust_bar(kok, "podcast")
    s += f'''
<main>
  <article class="m-makale">
    <div class="icerik m-dar">
      <nav class="m-yol" aria-label="Konum"><a href="{kok}podcast.html">Podcast</a> <span>/</span> <a href="{kok}podcast.html">{e(b["kategori"])}</a></nav>
      <div class="m-ust">
        <div class="m-ikon">{ikon(b.get("ikon") or CFG["kategori_ikon"][b["kategori"]], kok)}</div>
        <div>
          <div class="r-kat">{e(CFG["ad"])} · Bölüm {b.get("bolum_no", 1)}</div>
          <h1 class="m-baslik">{e(b["baslik"])}</h1>
          <div class="m-meta"><span>{e(b["kategori"])}</span><span>{b.get("okuma_dk", 5)} dk okuma</span><span>{pc.sure_yaz(b["sure_sn"])} dinleme</span></div>
        </div>
      </div>
      <p class="pd-imza">{e(BYLINE)}</p>
      <section class="pd-dinle" aria-label="Bu konuyu dinleyin">
        <p class="pd-dinle-etiket">BU KONUYU DİNLEYİN</p>
        {pc.kart_html(CFG, b, ikon_fn(kok), etiket=f"BÖLÜM {b.get('bolum_no', 1)} · {pc.sure_yaz(b['sure_sn'])}", yazi_bagi=False)}
        <div class="pc-kisimlar" aria-label="Bölümün kısımları">{pc.kisim_dugmeleri(b)}</div>
      </section>
      <p class="m-ozet">{e(b["ozet"])}</p>
      <div class="m-kisa"><span class="m-kisa-etiket">Kısaca</span>{e(b["kisa_cevap"])}</div>
      <div class="m-govde">{pc.govde_html(b)}</div>
      {pc.dokum_html(b)}
      <section class="m-bolum m-kaynaklar"><h2>Kaynaklar</h2>
        <p class="m-not">Bu yazı aşağıdaki kaynaklardan yararlanılarak, kendi cümlelerimizle hazırlandı; çeviri değildir.</p>
        <ol>{kaynak}</ol></section>
      <section class="m-topluluk">
        {ikon("ses-kutusu", kok)}
        <div><h2>Bu konuda aklına takılan bir şey mi var?</h2>
          <p>Topluluğa sor; ekibimiz ve deneyimli üyeler cevaplasın. Kendi deneyimini paylaşmak da başkalarına yol gösterir.</p></div>
        <div class="m-topluluk-dugme"><a class="dugme dugme-somon" href="{kok}topluluk.html?yaz=soru">Toplulukta sor</a>
          <a class="dugme dugme-hayalet" href="{kok}topluluk.html?yaz=deneyim">Deneyimini paylaş</a></div>
      </section>
    </div>
  </article>
  {diger}
</main>'''
    s += alt_bilgi(kok) + sayfa_sonu(kok, bolumler) + "</body>\n</html>\n"
    return s


# ---------------------------------------------------------------- ana sayfa
def isaretli(metin, bas_, son, yeni):
    a, b = f"<!--{bas_}-->", f"<!--{son}-->"
    i, j = metin.index(a), metin.index(b)
    return metin[: i + len(a)] + yeni + metin[j:]


def ana_modul(bolumler):
    kok = ""
    kok_ayarla(bolumler, kok)
    son = bolumler[0]
    satirlar = "".join(pc.satir_html(CFG, b, ikon_fn(kok)) for b in bolumler[:4])
    if len(bolumler) < 3:
        satirlar += '<p class="pc-bos">Yeni bölümler her hafta geliyor.</p>'
    return f'''
<section class="bolum podcast-modul" id="podcast">
  <div class="icerik pm-izgara">
    <div class="pm-sol">
      <div class="etiket"><span class="karo karo-g">P</span> Podcast</div>
      <div class="pm-baslik">{ikon("can", kok, "mi pm-can")}<h2 class="baslik-2">Yolda, mutfakta, uyumadan önce dinle.</h2></div>
      <p class="govde">{e(CFG["ad"])}: 5, 10 ve 15 dakikalık Montessori sohbetleri.</p>
      {pc.kart_html(CFG, son, ikon_fn(kok))}
    </div>
    <div class="pm-sag">
      <div class="pm-sag-bas"><h3>Bölümler</h3><a href="podcast.html">Tüm bölümler →</a></div>
      <div class="pc-liste">{satirlar}</div>
    </div>
  </div>
</section>
'''


def blog_kartlari(bolumler):
    kart = ""
    for i, b in enumerate(bolumler[:2]):
        kat_ikon = b.get("ikon") or CFG["kategori_ikon"][b["kategori"]]
        kart += (f'\n      <a class="kitap kitap-bag" href="podcast/{b["slug"]}.html"><div class="kitap-gorsel kg-{1 + i % 4}"><span class="kg-ikon">{ikon(kat_ikon, "")}</span><span class="kitap-tur">Blog · Podcast</span></div>'
                 f'\n        <div class="kitap-ic"><div class="kitap-kat">{e(b["kategori"])}</div><div class="kitap-ad">{e(b["baslik"])}</div>'
                 f'\n        <div class="kitap-meta"><span>{b.get("okuma_dk", 5)} dk okuma · {pc.sure_yaz(b["sure_sn"])} dinleme</span><b class="yeni">Yeni</b></div></div></a>')
    return kart + "\n      "


def ana_sayfa(bolumler):
    yol = os.path.join(KOK, "index.html")
    s = open(yol, encoding="utf-8").read()
    s = isaretli(s, "PODCAST-BASLA", "PODCAST-BITIR", ana_modul(bolumler))
    s = isaretli(s, "BLOG-PODCAST-BASLA", "BLOG-PODCAST-BITIR", blog_kartlari(bolumler))
    kok_ayarla(bolumler, "")
    s = isaretli(s, "PODCAST-VERI-BASLA", "PODCAST-VERI-BITIR", "\n" + sayfa_sonu("", bolumler))
    open(yol, "w", encoding="utf-8").write(s)


def main():
    hepsi = "--hepsi" in sys.argv
    bolumler = pc.bolumleri_oku(KOK, hepsi=hepsi)
    if not bolumler:
        print("Yayında bölüm yok; sayfalar değiştirilmedi.")
        return
    hazirla(bolumler)
    os.makedirs(os.path.join(KOK, "podcast"), exist_ok=True)
    for b in bolumler:
        open(os.path.join(KOK, "podcast", f"{b['slug']}.html"), "w", encoding="utf-8").write(bolum_sayfasi(b, bolumler))
    open(os.path.join(KOK, "podcast.html"), "w", encoding="utf-8").write(liste_sayfasi(bolumler))
    open(os.path.join(KOK, "podcast.xml"), "w", encoding="utf-8").write(pc.rss(CFG, bolumler))
    open(os.path.join(KOK, "podcast.json"), "w", encoding="utf-8").write(pc.egp_json(CFG, bolumler))
    ana_sayfa(bolumler)
    eksik = [b["kod"] for b in bolumler if not b["ses_var"]]
    print(f"Üretildi: {len(bolumler)} bölüm, podcast.html, podcast.xml, podcast.json, ana sayfa modülü"
          + (f" · ses dosyası eksik: {', '.join(eksik)}" if eksik else ""))


if __name__ == "__main__":
    main()
