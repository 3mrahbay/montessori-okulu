/* Podcast oynatıcısı — Çocuğu İzle Podcast ve Evde Montessori Podcast için ortak.
 * Sayfadaki <script type="application/json" id="podcast-veri"> içinden bölümleri okur.
 * [data-pc-kart]      : büyük oynatıcı kartı (data-kod: açılışta gösterilecek bölüm)
 * [data-pc-sec="kod"] : bölüm satırı; tıklanınca karta yükler ve çalar
 * [data-pc-git="sn"]  : "Bu kısmı dinle" düğmesi (data-kod ile bölüm seçilebilir)
 * [data-pc-filtre]    : kategori süzgeci düğmeleri (data-kat; satırlarda data-kat)
 * Çalma başlayıp kart ekrandan çıkınca altta küçük oynatıcı açılır.
 */
(function () {
  'use strict';
  var veriEl = document.getElementById('podcast-veri');
  if (!veriEl) return;
  var VERI = JSON.parse(veriEl.textContent);
  var BOLUMLER = VERI.bolumler || [];
  if (!BOLUMLER.length) return;
  var SITE = VERI.site || 'podcast';
  var bul = function (kod) { for (var i = 0; i < BOLUMLER.length; i++) if (BOLUMLER[i].kod === kod) return BOLUMLER[i]; return null; };
  var sureYaz = function (sn) {
    sn = Math.max(0, Math.floor(sn || 0));
    return Math.floor(sn / 60) + ':' + ('0' + (sn % 60)).slice(-2);
  };
  var anahtar = function (kod) { return 'pc-konum:' + SITE + ':' + kod; };
  var konumOku = function (kod) { try { return parseFloat(localStorage.getItem(anahtar(kod))) || 0; } catch (e) { return 0; } };
  var konumYaz = function (kod, sn) { try { localStorage.setItem(anahtar(kod), String(Math.floor(sn))); } catch (e) {} };

  var ses = new Audio();
  ses.preload = 'none';
  var aktif = null;          // çalan / yüklü bölüm
  var basladi = false;       // kullanıcı bir kez oynattı mı
  var kapatildi = false;     // mini çubuk kapatıldı mı
  var hizlar = [1, 1.25, 1.5];
  var hiz = 0;
  var kartlar = [].slice.call(document.querySelectorAll('[data-pc-kart]'));
  var anaKart = kartlar[0] || null;

  /* ---------- mini çubuk ---------- */
  var mini = document.createElement('div');
  mini.className = 'pc-mini';
  mini.setAttribute('role', 'region');
  mini.setAttribute('aria-label', 'Podcast oynatıcısı');
  mini.hidden = true;
  mini.innerHTML =
    '<div class="pc-mini-ic">' +
    '<button type="button" class="pc-mini-oynat" data-pc-oynat aria-label="Oynat"></button>' +
    '<div class="pc-mini-bilgi"><span class="pc-mini-ad" data-pc-baslik></span>' +
    '<span class="pc-mini-zaman"><span data-pc-konum>0:00</span> / <span data-pc-sure>0:00</span></span>' +
    '<span class="pc-mini-cubuk"><span data-pc-dolgu></span></span></div>' +
    '<button type="button" class="pc-mini-dugme" data-pc-geri aria-label="15 saniye geri">' +
    '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 5V2L7 6l5 4V7a6 6 0 1 1-6 6" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/><text x="12" y="16.5" text-anchor="middle" font-size="7" font-weight="800" fill="currentColor">15</text></svg></button>' +
    '<a class="pc-mini-liste" href="' + (VERI.liste_url || '#podcast') + '" data-pc-listeye>Bölümler</a>' +
    '<button type="button" class="pc-mini-dugme" data-pc-kapat aria-label="Oynatıcıyı kapat">' +
    '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg></button>' +
    '</div>';
  document.body.appendChild(mini);

  var IKON_OYNAT = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8.5 5.5v13l10.5-6.5z" fill="currentColor"/></svg>';
  var IKON_DURAKLAT = '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="6.5" y="5" width="4" height="14" rx="1" fill="currentColor"/><rect x="13.5" y="5" width="4" height="14" rx="1" fill="currentColor"/></svg>';

  var hepsi = function (sec) { return [].slice.call(document.querySelectorAll(sec)); };

  function goster() {
    var b = aktif;
    if (!b) return;
    var caliyor = !ses.paused && !ses.ended;
    var konum = ses.src && ses.currentTime ? ses.currentTime : konumOku(b.kod);
    var sure = (ses.duration && isFinite(ses.duration)) ? ses.duration : b.sure_sn;
    hepsi('[data-pc-oynat]').forEach(function (d) {
      d.innerHTML = caliyor ? IKON_DURAKLAT : IKON_OYNAT;
      d.setAttribute('aria-label', caliyor ? 'Duraklat' : 'Oynat');
      d.setAttribute('aria-pressed', caliyor ? 'true' : 'false');
    });
    hepsi('[data-pc-baslik]').forEach(function (d) { d.textContent = b.baslik; });
    hepsi('[data-pc-kim]').forEach(function (d) { d.textContent = b.kim; });
    hepsi('[data-pc-kat]').forEach(function (d) { d.textContent = b.kategori + ' · ' + b.uzunluk; });
    hepsi('[data-pc-ikon]').forEach(function (d) { d.innerHTML = b.ikon || ''; d.style.background = b.zemin || ''; });
    hepsi('[data-pc-yazi]').forEach(function (d) { d.href = b.sayfa; });
    hepsi('[data-pc-konum]').forEach(function (d) { d.textContent = sureYaz(konum); });
    hepsi('[data-pc-sure]').forEach(function (d) { d.textContent = sureYaz(sure); });
    hepsi('[data-pc-ilerleme]').forEach(function (d) {
      d.max = String(Math.floor(sure));
      if (!d._surukleniyor) d.value = String(Math.floor(konum));
      d.style.setProperty('--dolu', (sure ? (konum / sure) * 100 : 0) + '%');
    });
    hepsi('[data-pc-dolgu]').forEach(function (d) { d.style.width = (sure ? (konum / sure) * 100 : 0) + '%'; });
    hepsi('[data-pc-sec]').forEach(function (d) {
      var bu = d.getAttribute('data-pc-sec') === b.kod;
      d.classList.toggle('pc-secili', bu);
      d.classList.toggle('pc-caliyor', bu && caliyor);
      d.setAttribute('aria-current', bu ? 'true' : 'false');
    });
    hepsi('[data-pc-hiz]').forEach(function (d) { d.textContent = hizlar[hiz] + 'x'; });
    var etiket = hepsi('[data-pc-etiket]');
    etiket.forEach(function (d) {
      var ilk = BOLUMLER[0] && BOLUMLER[0].kod === b.kod;
      if (!d.hasAttribute('data-ilk')) d.setAttribute('data-ilk', d.textContent);
      var sabit = d.getAttribute('data-ilk');
      var kart = d.closest('[data-pc-kart]');
      var kendi = kart && kart.getAttribute('data-kod') === b.kod;
      d.textContent = caliyor ? 'ŞİMDİ ÇALIYOR' : (kendi && sabit !== 'SON BÖLÜM' ? sabit : (ilk ? 'SON BÖLÜM' : 'SEÇİLEN BÖLÜM'));
    });
    miniGuncelle();
  }

  function yukle(kod) {
    var b = bul(kod);
    if (!b) return false;
    if (aktif && aktif.kod === b.kod && ses.src) return true;
    if (aktif && ses.src) konumYaz(aktif.kod, ses.currentTime);
    aktif = b;
    ses.src = b.ses_url;
    var k = konumOku(b.kod);
    if (k && k < b.sure_sn - 5) {
      var bir = function () { ses.currentTime = k; ses.removeEventListener('loadedmetadata', bir); };
      ses.addEventListener('loadedmetadata', bir);
    }
    if ('mediaSession' in navigator) {
      navigator.mediaSession.metadata = new MediaMetadata({ title: b.baslik, artist: b.kim, album: VERI.ad,
        artwork: VERI.kapak ? [{ src: VERI.kapak, sizes: '600x600', type: 'image/jpeg' }] : [] });
    }
    goster();
    return true;
  }

  function oynat(kod) {
    if (kod) yukle(kod); else if (!ses.src && aktif) yukle(aktif.kod);
    basladi = true;
    kapatildi = false;
    ses.playbackRate = hizlar[hiz];
    var p = ses.play();
    if (p && p.catch) p.catch(function () { goster(); });
  }

  function degistir() { if (ses.paused) oynat(); else ses.pause(); }

  function git(sn, kod) {
    if (kod && (!aktif || aktif.kod !== kod)) yukle(kod);
    else if (!ses.src && aktif) yukle(aktif.kod);
    var ata = function () { ses.currentTime = sn; };
    if (ses.readyState >= 1) ata(); else ses.addEventListener('loadedmetadata', function f() { ata(); ses.removeEventListener('loadedmetadata', f); });
    oynat();
  }

  /* ---------- mini çubuğun görünmesi ---------- */
  var kartGorunur = true;
  function miniGuncelle() {
    mini.hidden = !(basladi && !kapatildi && !kartGorunur);
    document.documentElement.classList.toggle('pc-mini-acik', !mini.hidden);
  }
  if (anaKart && 'IntersectionObserver' in window) {
    new IntersectionObserver(function (g) {
      kartGorunur = g[0].isIntersecting;
      miniGuncelle();
    }, { threshold: 0.15 }).observe(anaKart);
  } else {
    kartGorunur = false;
  }

  /* ---------- olaylar ---------- */
  document.addEventListener('click', function (o) {
    var d = o.target.closest('[data-pc-oynat],[data-pc-sec],[data-pc-git],[data-pc-geri],[data-pc-kapat],[data-pc-hiz],[data-pc-filtre],[data-pc-listeye]');
    if (!d) return;
    if (d.hasAttribute('data-pc-oynat')) { degistir(); }
    else if (d.hasAttribute('data-pc-sec')) {
      var kod = d.getAttribute('data-pc-sec');
      if (aktif && aktif.kod === kod && !ses.paused) ses.pause(); else oynat(kod);
    }
    else if (d.hasAttribute('data-pc-git')) { git(parseFloat(d.getAttribute('data-pc-git')) || 0, d.getAttribute('data-kod')); }
    else if (d.hasAttribute('data-pc-geri')) { ses.currentTime = Math.max(0, ses.currentTime - 15); goster(); }
    else if (d.hasAttribute('data-pc-kapat')) { ses.pause(); kapatildi = true; miniGuncelle(); }
    else if (d.hasAttribute('data-pc-hiz')) { hiz = (hiz + 1) % hizlar.length; ses.playbackRate = hizlar[hiz]; goster(); }
    else if (d.hasAttribute('data-pc-listeye')) {
      if (anaKart) { o.preventDefault(); anaKart.scrollIntoView({ behavior: 'smooth', block: 'center' }); }
    }
    else if (d.hasAttribute('data-pc-filtre')) {
      var kat = d.getAttribute('data-kat');
      hepsi('[data-pc-filtre]').forEach(function (f) { var s = f === d; f.classList.toggle('aktif', s); f.setAttribute('aria-pressed', s ? 'true' : 'false'); });
      hepsi('[data-pc-satir]').forEach(function (s) { s.hidden = !(kat === 'hepsi' || s.getAttribute('data-kat') === kat); });
    }
  });

  hepsi('[data-pc-ilerleme]').forEach(function (r) {
    r.addEventListener('input', function () {
      r._surukleniyor = true;
      hepsi('[data-pc-konum]').forEach(function (d) { d.textContent = sureYaz(r.value); });
    });
    r.addEventListener('change', function () {
      r._surukleniyor = false;
      git(parseFloat(r.value) || 0, aktif && aktif.kod);
    });
  });

  var sonKayit = 0;
  ses.addEventListener('timeupdate', function () {
    if (aktif && Date.now() - sonKayit > 4000) { konumYaz(aktif.kod, ses.currentTime); sonKayit = Date.now(); }
    goster();
  });
  ['play', 'pause', 'loadedmetadata', 'durationchange'].forEach(function (t) { ses.addEventListener(t, goster); });
  ses.addEventListener('ended', function () { if (aktif) konumYaz(aktif.kod, 0); goster(); });
  window.addEventListener('pagehide', function () { if (aktif && ses.src) konumYaz(aktif.kod, ses.currentTime); });

  if ('mediaSession' in navigator) {
    try {
      navigator.mediaSession.setActionHandler('play', function () { oynat(); });
      navigator.mediaSession.setActionHandler('pause', function () { ses.pause(); });
      navigator.mediaSession.setActionHandler('seekbackward', function () { ses.currentTime = Math.max(0, ses.currentTime - 15); });
      navigator.mediaSession.setActionHandler('seekforward', function () { ses.currentTime = ses.currentTime + 15; });
    } catch (e) {}
  }

  /* ---------- açılış ---------- */
  var ilk = (anaKart && anaKart.getAttribute('data-kod')) || BOLUMLER[0].kod;
  aktif = bul(ilk) || BOLUMLER[0];
  goster();
})();
