"""Podcast çekirdeği — montessoriokulu.com ve evdemontessori.com için ortak.

Bölüm kaynakları: podcast-kaynak/*.md (YAML ön bilgi + Markdown yazı).
Bu modül bölümleri okur ve sayfa parçalarını (oynatıcı kartı, bölüm listesi, süzgeç,
"bu kısmı dinle" düğmeleri, döküm), RSS beslemesini ve ZEKY/EGP için JSON beslemesini üretir.
Sayfa iskeletini (üst bar, alt bilgi) her site kendi podcast_uret.py dosyasında verir.
"""
import datetime as dt
import html
import json
import os
import re
from email.utils import format_datetime
from xml.sax.saxutils import escape as xe

import markdown
import yaml

e = lambda s: html.escape(str(s if s is not None else ""), quote=True)


def sure_yaz(sn):
    sn = int(round(sn or 0))
    return f"{sn // 60}:{sn % 60:02d}"


def uzunluk(sn):
    dk = max(1, round((sn or 0) / 60))
    return f"{dk} DK"


def bolumleri_oku(kok, simdi=None, hepsi=False):
    """Yayın zamanı gelmiş bölümleri yeniden eskiye döndürür. hepsi=True ise ileri tarihlileri de alır."""
    simdi = simdi or dt.datetime.now(dt.timezone.utc)
    liste = []
    klasor = os.path.join(kok, "podcast-kaynak")
    for ad in sorted(os.listdir(klasor)) if os.path.isdir(klasor) else []:
        if not ad.endswith(".md"):
            continue
        ham = open(os.path.join(klasor, ad), encoding="utf-8").read()
        m = re.match(r"^---\n(.*?)\n---\n(.*)$", ham, re.S)
        if not m:
            raise SystemExit(f"Ön bilgi bulunamadı: {ad}")
        b = yaml.safe_load(m.group(1))
        b["slug"] = ad[:-3]
        b["govde_md"] = m.group(2)
        y = b["yayin"]
        b["yayin_dt"] = y if isinstance(y, dt.datetime) else dt.datetime.fromisoformat(str(y))
        if b.get("taslak") and not hepsi:
            continue
        if b["yayin_dt"] > simdi and not hepsi:
            continue
        # ses dosyasının boyutu
        ses = b["ses"]
        yerel = os.path.join(kok, ses.lstrip("/")) if not ses.startswith("http") else None
        b["ses_var"] = bool(yerel and os.path.exists(yerel)) or ses.startswith("http")
        if yerel and os.path.exists(yerel):
            b["bayt"] = os.path.getsize(yerel)
        liste.append(b)
    liste.sort(key=lambda b: b["yayin_dt"], reverse=True)
    return liste


def govde_html(b, sayfa_kodu_ile=True):
    """Yazı gövdesi; kısım başlıklarının yanına "Bu kısmı dinle" düğmesi ekler."""
    h = markdown.markdown(b["govde_md"], extensions=["sane_lists", "smarty", "md_in_html"],
                          extension_configs={"smarty": {"smart_angled_quotes": False}})
    for k in b.get("kisimlar") or []:
        if not k.get("yazidaki"):
            continue
        bas = html.escape(k["yazidaki"], quote=False)
        dugme = (f' <button type="button" class="pc-kisim pc-baslik-dinle" data-pc-git="{k["sn"]}" data-kod="{e(b["kod"])}"'
                 f' aria-label="{e(k["yazidaki"])} kısmını dinle">Bu kısmı dinle · {sure_yaz(k["sn"])}</button>')
        h = h.replace(f"<h2>{bas}</h2>", f"<h2>{bas}{dugme}</h2>", 1)
    return h


def kisim_dugmeleri(b):
    return "".join(f'<button type="button" class="pc-kisim" data-pc-git="{k["sn"]}" data-kod="{e(b["kod"])}">'
                   f'{e(k["ad"])} · {sure_yaz(k["sn"])}</button>' for k in b.get("kisimlar") or [])


def dokum_html(b):
    satirlar = []
    for p in (b.get("dokum") or "").strip().split("\n"):
        p = p.strip()
        if not p:
            continue
        if p.startswith("[") and p.endswith("]"):
            satirlar.append(f'<p class="pc-ara">{e(p.strip("[]"))}</p>')
        else:
            satirlar.append(f"<p>{e(p)}</p>")
    if not satirlar:
        return ""
    return ('<details class="pc-dokum"><summary>Bölümün metni</summary>' + "".join(satirlar) + "</details>")


def veri_json(cfg, bolumler, ikon_fn, liste_url):
    """Oynatıcının okuduğu sayfa içi veri."""
    v = {"site": cfg["kisa"], "ad": cfg["ad"], "liste_url": liste_url, "kapak": cfg.get("kapak_600", ""),
         "bolumler": [{
             "kod": b["kod"], "baslik": b["baslik"], "kim": b.get("kim", cfg["sunucu"]),
             "kategori": b["kategori"], "uzunluk": uzunluk(b["sure_sn"]), "sure_sn": b["sure_sn"],
             "ses_url": b["ses_url_sayfa"], "sayfa": b["sayfa_url"],
             "ikon": ikon_fn(b), "zemin": cfg["kategori_zemin"].get(b["kategori"], "#eee"),
         } for b in bolumler]}
    return ('<script type="application/json" id="podcast-veri">'
            + json.dumps(v, ensure_ascii=False).replace("</", "<\\/") + "</script>")


def kart_html(cfg, b, ikon_fn, etiket="SON BÖLÜM", yazi_bagi=True):
    platformlar = ""
    for p in cfg["platformlar"]:
        ic = '<span class="arti" aria-hidden="true">+</span><span class="logo" aria-hidden="true"></span>' + f"<span>{e(p['ad'])}</span>"
        if p.get("url"):
            platformlar += f'<a class="pc-platform" href="{e(p["url"])}" target="_blank" rel="noopener" aria-label="{e(p["ad"])} üzerinden takip et">{ic}</a>'
        else:
            platformlar += f'<span class="pc-platform" aria-disabled="true" title="Yakında">{ic}</span>'
    bag = (f'<a class="pc-yazi-bag" data-pc-yazi href="{e(b["sayfa_url"])}">Yazıyı oku →</a>' if yazi_bagi else "")
    return f'''<div class="pc-kart" data-pc-kart data-kod="{e(b["kod"])}">
  <div class="pc-ust">
    <span class="pc-ikon" data-pc-ikon aria-hidden="true" style="background:{cfg["kategori_zemin"].get(b["kategori"], "#eee")}">{ikon_fn(b)}</span>
    <div class="pc-bilgi">
      <div class="pc-etiket" data-pc-etiket>{e(etiket)}</div>
      <div class="pc-baslik" data-pc-baslik>{e(b["baslik"])}</div>
      <div class="pc-kim" data-pc-kim>{e(b.get("kim", cfg["sunucu"]))}</div>
    </div>
    <button type="button" class="pc-oynat" data-pc-oynat aria-label="Oynat"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8.5 5.5v13l10.5-6.5z" fill="currentColor"/></svg></button>
  </div>
  <input class="pc-ilerleme" type="range" min="0" max="{int(b["sure_sn"])}" value="0" step="1" data-pc-ilerleme aria-label="Bölümde ilerle">
  <div class="pc-zaman"><span data-pc-konum>0:00</span><span style="display:flex;gap:12px;align-items:center">{bag}<button type="button" class="pc-hiz" data-pc-hiz aria-label="Dinleme hızı">1x</button></span><span data-pc-sure>{sure_yaz(b["sure_sn"])}</span></div>
  <div class="pc-takip">
    <div class="pc-takip-baslik">Takip et, yeni bölümü kaçırma</div>
    <div class="pc-platformlar">{platformlar}</div>
  </div>
</div>'''


def satir_html(cfg, b, ikon_fn, yazi_bagi=True, ozet=False):
    oz = f'<span class="pc-satir-ozet">{e(b["ozet"])}</span>' if ozet else ""
    bag = f'<a class="pc-satir-yazi" href="{e(b["sayfa_url"])}">Yazıyı oku</a>' if yazi_bagi else ""
    return (f'<div class="pc-satir" data-pc-satir data-kat="{e(b["kategori"])}">'
            f'<button type="button" class="pc-satir-sec" data-pc-sec="{e(b["kod"])}" aria-label="{e(b["baslik"])} bölümünü oynat">'
            f'<span class="pc-satir-ikon" aria-hidden="true" style="background:{cfg["kategori_zemin"].get(b["kategori"], "#eee")}">{ikon_fn(b)}</span>'
            f'<span class="pc-satir-metin"><span class="pc-satir-kat">{e(b["kategori"])} · {uzunluk(b["sure_sn"])}</span>'
            f'<span class="pc-satir-ad">{e(b["baslik"])}</span>{oz}</span></button>{bag}</div>')


def filtre_html(cfg, bolumler, kat_ikon_fn):
    var_olan = {b["kategori"] for b in bolumler}
    d = '<button type="button" class="pc-filtre hepsi aktif" data-pc-filtre data-kat="hepsi" aria-pressed="true">Tümü</button>'
    for k in cfg["kategoriler"]:
        if k not in var_olan:
            continue
        d += (f'<button type="button" class="pc-filtre" data-pc-filtre data-kat="{e(k)}" aria-pressed="false">'
              f'{kat_ikon_fn(k)}{e(k)}</button>')
    return f'<div class="pc-filtreler" role="group" aria-label="Kategoriye göre süz">{d}</div>'


def rss(cfg, bolumler):
    S = cfg["site"]
    ogeler = ""
    for b in bolumler:
        if not b.get("ses_var"):
            continue
        ogeler += (
            f'<item><title>{xe(b["baslik"])}</title><description>{xe(b["ozet"])}</description>'
            f'<link>{S}{b["sayfa_yol"]}</link><guid isPermaLink="false">{xe(cfg["kisa"])}-{xe(b["kod"])}</guid>'
            f'<pubDate>{format_datetime(b["yayin_dt"])}</pubDate>'
            f'<enclosure url="{xe(b["ses_url_tam"])}" length="{b.get("bayt", 0)}" type="audio/mpeg"/>'
            f'<itunes:duration>{int(b["sure_sn"])}</itunes:duration><itunes:episodeType>full</itunes:episodeType>'
            f'<itunes:episode>{b.get("bolum_no", 1)}</itunes:episode><itunes:season>{b.get("sezon", 1)}</itunes:season>'
            + (f'<itunes:image href="{S}{b["kapak"]}"/>' if b.get("kapak") else '')
            + f'<itunes:explicit>false</itunes:explicit></item>')
    sahip = ""
    if cfg.get("eposta"):
        sahip = f'<itunes:owner><itunes:name>{xe(cfg["yazar"])}</itunes:name><itunes:email>{xe(cfg["eposta"])}</itunes:email></itunes:owner>'
    kapak = ""
    if cfg.get("kapak_3000"):
        kapak = (f'<itunes:image href="{S}{cfg["kapak_3000"]}"/><image><url>{S}{cfg["kapak_1400"]}</url>'
                 f'<title>{xe(cfg["ad"])}</title><link>{S}{cfg["liste_yol"]}</link></image>')
    return (f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd" '
            f'xmlns:atom="http://www.w3.org/2005/Atom"><channel>'
            f'<title>{xe(cfg["ad"])}</title><link>{S}{cfg["liste_yol"]}</link><language>tr</language>'
            f'<description>{xe(cfg["aciklama"])}</description><atom:link href="{S}/podcast.xml" rel="self" type="application/rss+xml"/>'
            f'<itunes:author>{xe(cfg["yazar"])}</itunes:author><itunes:summary>{xe(cfg["aciklama"])}</itunes:summary>{sahip}{kapak}'
            f'<itunes:category text="Kids &amp; Family"><itunes:category text="Parenting"/></itunes:category><itunes:category text="Education"/>'
            f'<itunes:explicit>false</itunes:explicit><itunes:type>episodic</itunes:type>'
            f'<copyright>© {dt.date.today().year} {xe(cfg["telif"])}</copyright>{ogeler}</channel></rss>\n')


def egp_json(cfg, bolumler):
    """ZEKY uygulamasının EGP sekmesi için herkese açık besleme (blog + podcast)."""
    S = cfg["site"]
    return json.dumps({
        "surum": 1,
        "kaynak": cfg["kisa"],
        "podcast": cfg["ad"],
        "site": S,
        "guncelleme": dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat(),
        "icerikler": [{
            "kod": b["kod"], "tur": "blog+podcast", "baslik": b["baslik"], "ozet": b["ozet"],
            "kategori": b["kategori"], "yazar": b.get("kim", cfg["sunucu"]),
            "yayin": b["yayin_dt"].isoformat(), "sayfa_url": S + b["sayfa_yol"],
            "ses_url": b["ses_url_tam"] if b.get("ses_var") else None, "sure_sn": int(b["sure_sn"]),
            "kapak_url": (S + b["kapak"]) if b.get("kapak") else None,
        } for b in bolumler],
    }, ensure_ascii=False, indent=1) + "\n"
