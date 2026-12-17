#!/usr/bin/env python3
"""egp.json'u üretir: ZEKY/portal EGP'si için yayındaki Anne Rehberi yazıları + Çocuğu İzle Podcast bölümleri.
rehber_uret.py (her sabah, gunluk-yazi.yml) ve podcast yayını (instagram/takvim.json site_ureticileri) sonrası çalışır."""
import pathlib

import egp_besleme as egp
import rehber_uret as r

KOK = pathlib.Path(__file__).resolve().parent


def main():
    icerikler = [{
        "kod": f"mo-{d['kisa_ad']}", "tur": "yazi", "baslik": d["baslik"], "ozet": d.get("ozet"),
        "kategori": d.get("kategori"), "yazar": d.get("yazar") or "Emrah Bay",
        "yayin": egp.zaman(d.get("tarih"), d.get("saat", "10:00")), "okuma_dk": d.get("okuma_dk"),
        "url": f"{r.SITE}/rehber/anne/{d['kisa_ad']}",
    } for d in r.yazilari_oku()["anne"]]
    icerikler += egp.podcast_icerikleri(KOK / "podcast.json", "Çocuğu İzle Podcast")
    metin = egp.egp_json("montessoriokulu.com", "Montessori Okulu", icerikler)
    (KOK / "egp.json").write_text(metin, encoding="utf-8")
    print(f"egp.json: {metin.count(chr(34) + 'kod' + chr(34))} içerik")


if __name__ == "__main__":
    main()
