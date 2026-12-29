"""EngelRadar AI. Çalıştırmak için: streamlit run app04.py"""

import hmac
import html

import streamlit as st

from engelradar import eposta, gonder, harita
from engelradar.adres import adres_bul
from engelradar.analiz import AnalizHatasi, analiz_et
from engelradar.arayuz import durum_rozet, risk_rozet, stil_uygula, ust_baslik
from engelradar.ayar import ayar_oku
from engelradar.dilekce import dilekceyi_doldur
from engelradar.fotograf import fotograf_hazirla
from engelradar.kayit import COZULDU, INCELEMEDE, YONLENDIRILDI, Kayitlar, tarih_yaz
from engelradar.uyelik import EN_KISA_SIFRE, EN_UZUN_SIFRE, Uyeler, UyelikHatasi

VATANDAS, TAKIP, PANEL = "🧑 Vatandaş Portalı", "🔎 Bildirim Takibi", "🏛️ Belediye Paneli"
HESAP = "👤 Hesabım"


def giren_uye(kayitlar):
    """Giriş yapmış üyenin bilgileri, giriş yoksa None."""
    kullanici_id = st.session_state.get("kullanici_id")
    return Uyeler(kayitlar).bul(kullanici_id) if kullanici_id else None


def nokta_sec(nokta):
    st.session_state["nokta"] = nokta
    st.session_state["adres_sorulacak"] = True


def adresi_doldur(kutu):
    """Yeni seçilen noktanın adresini kutuya yazar. Kullanıcının kendi yazdığı metne dokunmaz."""
    if not st.session_state.pop("adres_sorulacak", False):
        return
    if st.session_state.get(kutu, "").strip() not in ("", st.session_state.get("bulunan_adres")):
        return
    with st.spinner("Adres bulunuyor..."):
        adres = adres_bul(st.session_state["nokta"])
    st.session_state["bulunan_adres"] = adres
    st.session_state[kutu] = adres or ""


# ================================================================ VATANDAŞ PORTALI
def vatandas_sayfasi(kayitlar):
    ust_baslik("YAPAY ZEKÂ DESTEKLİ",
               "Şehri gör, engeli bildir,<br><em>değişime ortak ol.</em>",
               "Fotoğrafı yükleyin; yapay zekâ sorunu ve risk puanını önersin, dilekçeniz hazırlansın.")

    sol, sag = st.columns([1.6, 1], gap="large")
    with sag:
        st.html("""
        <div class="card">
            <h3>💡 Nasıl Çalışır?</h3>
            <div class="step"><div class="num">1</div><div><b>Fotoğraf yükleyin</b><small>Sorunu net gösteren bir kare yeterli.</small></div></div>
            <div class="step"><div class="num">2</div><div><b>Yapay zekâ analiz eder</b><small>Sorun adı ve risk puanı önerilir.</small></div></div>
            <div class="step"><div class="num">3</div><div><b>Kontrol edip kaydedin</b><small>Yanlış bir şey varsa düzeltin.</small></div></div>
            <div class="step"><div class="num">4</div><div><b>Belediyeye gönderin</b><small>Konumdaki belediyeye tek dokunuşla gider.</small></div></div>
        </div>""")
    with sol:
        if "son_kayit" in st.session_state:
            kayit_sonucu(kayitlar)
        else:
            bildirim_formu(kayitlar)


def kayit_sonucu(kayitlar):
    kayit = kayitlar.bul(st.session_state["son_kayit"])
    if kayit:
        st.success(f"Bildiriminiz kaydedildi. Takip numaranız: **{kayit['no']}**")
        gonderim_bolumu(kayitlar, kayit)
    if st.button("➕ Yeni Bildirim"):
        for ad in ("son_kayit", "gonderim_hatasi"):
            st.session_state.pop(ad, None)
        st.rerun()


def kayit_noktasi(kayit):
    return (kayit["enlem"], kayit["boylam"]) if kayit["enlem"] is not None else None


def gonderen_bilgisi(kayitlar):
    """Dilekçeye yazılacak ad, adres ve iletişim. Üyede hesaptan, diğerlerinde formdan gelir."""
    uye = giren_uye(kayitlar)
    if uye:
        return {"ad": f"{uye['ad']} {uye['soyad']}", "adres": uye["adres"],
                "iletisim": uye["eposta"] or uye["telefon"]}
    return st.session_state.get("gonderen", {"ad": "", "adres": "", "iletisim": ""})


def belediyeye_gonder(kayitlar, no):
    """Dilekçeyi ve fotoğrafı gönderir. Olmazsa nedenini ekranda göstermek üzere saklar."""
    kayit = kayitlar.bul(no)
    belediye = gonder.yakin_belediye(kayit_noktasi(kayit))
    kisi = gonderen_bilgisi(kayitlar)
    st.session_state.pop("gonderim_hatasi", None)
    if neden := eposta.engel(belediye):
        st.session_state["gonderim_hatasi"] = neden
        return
    gonderim_id = kayitlar.gonderim_ayir(no, belediye.ad, eposta.gercek_mi())
    if gonderim_id is None:
        st.session_state["gonderim_hatasi"] = "Bu dilekçe zaten gönderildi veya günlük gönderim sınırı doldu."
        return
    metin = dilekceyi_doldur(kayit["dilekce"], kisi["ad"], kisi["adres"], belediye.ad,
                             kayit_noktasi(kayit), iletisim=kisi["iletisim"])
    try:
        with st.spinner(f"{belediye.ad} için e-posta gönderiliyor..."):
            eposta.dilekce_gonder(belediye, f"Erişim engeli bildirimi: {kayit['sorun']} ({no})", metin,
                                  kayitlar.foto(no), f"{no}.jpg", kisi["iletisim"])
    except eposta.GonderimHatasi as hata:
        kayitlar.gonderim_iptal(gonderim_id)
        st.session_state["gonderim_hatasi"] = str(hata)


def gonderim_bolumu(kayitlar, kayit):
    belediye = gonder.yakin_belediye(kayit_noktasi(kayit))
    kisi = gonderen_bilgisi(kayitlar)
    gonderim = kayitlar.son_gonderim(kayit["no"])
    neden = eposta.engel(belediye)
    if gonderim and gonderim["gercek"]:
        st.success(f"📨 Dilekçeniz ve fotoğrafınız {tarih_yaz(gonderim['zaman'], saat=True)} tarihinde "
                   f"{gonderim['belediye']} adresine e-postayla gönderildi.")
    else:
        if gonderim:
            st.info(f"🧪 TEST: E-posta {gonderim['belediye']} yerine test adresine gönderildi. "
                    "Belediyeye bir şey gitmedi.")
        if hata := st.session_state.get("gonderim_hatasi"):
            st.warning(f"Belediyeye gönderilemedi. {hata}")
        elif neden:
            st.info(f"Belediyeye otomatik gönderilemiyor. {neden}")
        if not neden:
            if not (kisi["ad"] and kisi["adres"]):
                st.info("Göndermek için adınız ve adresiniz gerekli. Hesabım sayfasından ekleyin.")
            elif st.button("📨 Yeniden Gönder" if gonderim else f"📨 {belediye.ad}'ne Gönder"):
                belediyeye_gonder(kayitlar, kayit["no"])
                st.rerun()
    with st.expander("Dilekçeyi gör veya kendim göndereyim"):
        elle_gonderme(kayitlar, kayit, belediye, kisi)


def elle_gonderme(kayitlar, kayit, belediye, kisi):
    bilgiler = (kayit["dilekce"], kisi["ad"], kisi["adres"], belediye.ad if belediye else "",
                kayit_noktasi(kayit))
    metin = dilekceyi_doldur(*bilgiler, iletisim=kisi["iletisim"])
    st.text_area("Dilekçe metni", metin, height=300, disabled=True)
    # Baştaki işaret, Not Defteri ve Word'ün Türkçe harfleri doğru açmasını sağlar.
    st.download_button("📄 Dilekçeyi İndir", dilekceyi_doldur(*bilgiler, imza_yeri=True).encode("utf-8-sig"),
                       file_name=f"{kayit['no']}-dilekce.txt", mime="text/plain")
    if foto := kayitlar.foto(kayit["no"]):
        st.download_button("🖼️ Fotoğrafı İndir", foto, file_name=f"{kayit['no']}.jpg", mime="image/jpeg")
    if belediye:
        st.link_button("💬 WhatsApp'ta Aç", gonder.whatsapp_linki(belediye.whatsapp, metin))
        st.caption(f"{belediye.ad} WhatsApp hattı: +{belediye.whatsapp}. "
                   f"Güncel bilgi için [belediyenin iletişim sayfasına]({belediye.iletisim}) bakın.")


def bildirim_formu(kayitlar):
    sira = st.session_state.setdefault("form_no", 0)  # Artınca bütün form alanları boşalır.
    st.subheader("📝 Sorun Bildirim Formu")
    if not st.session_state.get("kullanici_id"):
        st.caption("Üye olmadan da bildirebilirsiniz. Hesabım sayfasından giriş yaparsanız adınız ve "
                   "adresiniz her seferinde sorulmaz.")
    yuklenen = st.file_uploader("Sorunun fotoğrafı (JPG veya PNG)", type=["jpg", "jpeg", "png"],
                                max_upload_size=20, key=f"foto_{sira}")
    st.caption("Fotoğraf, analiz için Google Gemini'ye gönderilir ve bu uygulamada saklanır. "
               "İnsan yüzü ve araç plakası görünmemesine dikkat edin.")

    foto = foto_oku(yuklenen)
    if foto:
        st.image(foto, caption="Yüklenen görsel", width="stretch")

    adresi_doldur(f"konum_{sira}")
    konum = st.text_input("📍 Konum / Adres (haritada işaretlerseniz isteğe bağlı)", placeholder="Örn: Merkez Mah. Atatürk Cad. No:12",
                          max_chars=200, key=f"konum_{sira}").strip()
    nokta_alani(sira)
    if not konum and (nokta := st.session_state.get("nokta")):
        konum = f"Haritada işaretlenen nokta ({nokta[0]:.5f}, {nokta[1]:.5f})"

    if st.button("🚀 Analiz Et"):
        eksikler = ([] if foto else ["bir fotoğraf yükleyin"]) + (
            [] if konum else ["adresi yazın veya haritada bir nokta seçin"])
        if eksikler:
            st.warning(f"Lütfen {' ve '.join(eksikler)}.")
        else:
            with st.spinner("Yapay zekâ fotoğrafı analiz ediyor..."):
                st.session_state["taslak"] = taslak_hazirla(foto)

    if foto and "taslak" in st.session_state:
        onay_formu(kayitlar, foto, konum)


def foto_oku(yuklenen):
    """Yeni bir dosya gelince bir kez işler. Eski fotoğrafın analizi yeni fotoğrafa taşınmaz."""
    kimlik = yuklenen.file_id if yuklenen else None
    if st.session_state.get("foto_kimlik") != kimlik:
        st.session_state["foto_kimlik"] = kimlik
        st.session_state["foto"] = None
        st.session_state.pop("taslak", None)
        if yuklenen:
            try:
                st.session_state["foto"], nokta = fotograf_hazirla(yuklenen.getvalue())
                if nokta:
                    nokta_sec(nokta)
            except ValueError:
                pass
    if yuklenen and not st.session_state["foto"]:
        st.error("Bu dosya fotoğraf olarak açılamadı. Lütfen başka bir JPG veya PNG deneyin.")
    return st.session_state.get("foto")


def nokta_alani(sira):
    st.markdown("**Haritada işaretleyin**")
    if nokta := harita.konum_dugmesi():
        nokta_sec(nokta)
        st.rerun()  # Adres kutusu yukarıda, dolması için sayfa baştan çizilir.
    tik = harita.konum_secici(st.session_state.get("nokta"), f"secici_{sira}")
    # Harita son tıklamayı her yenilemede tekrar bildirir, yalnızca yeni tıklama dikkate alınır.
    if tik and tik != st.session_state.get("son_tik"):
        st.session_state["son_tik"] = tik
        nokta_sec(tik)
        st.rerun()
    if nokta := st.session_state.get("nokta"):
        st.caption(f"Seçilen nokta: {nokta[0]:.5f}, {nokta[1]:.5f}. Değiştirmek için haritaya dokunun. "
                   "Adres OpenStreetMap'ten bulunur, yanlışsa yukarıda düzeltin.")
    else:
        st.caption("Nokta seçmezseniz bildirim kaydedilir ama haritada görünmez.")


def taslak_hazirla(foto):
    try:
        sonuc = analiz_et(foto)
    except AnalizHatasi as hata:
        return {"uyari": f"{hata} Sorunu aşağıya kendiniz yazabilirsiniz.",
                "sorun": "", "aciklama": "", "risk": 3}
    if not sonuc.sorun_var:
        return {"uyari": "Yapay zekâ bu fotoğrafta bir sorun görmedi. Yanılıyorsa sorunu "
                         "aşağıya kendiniz yazabilirsiniz.",
                "sorun": "", "aciklama": "", "risk": 1}
    return {"uyari": None, "sorun": sonuc.sorun, "aciklama": sonuc.aciklama, "risk": sonuc.risk}


def gonderen_alanlari(kayitlar, belediye):
    """Üyeye bilinen bilgisi sorulmaz. (ad, adres, iletişim) döndürür."""
    if eposta.gercek_mi():
        st.markdown(f"📮 Dilekçe ve fotoğraf **{belediye.ad}** adresine e-postayla gönderilecek.")
    else:
        st.markdown(f"🧪 Test modu: e-posta **{belediye.ad}** yerine test adresine gidecek.")
    kisi = gonderen_bilgisi(kayitlar)
    if giren_uye(kayitlar):
        if kisi["adres"]:
            st.caption(f"Gönderen: {kisi['ad']}. Bilgiler hesabınızdan alınır.")
            return kisi["ad"], kisi["adres"], kisi["iletisim"]
        adres = st.text_input("Kendi adresiniz", max_chars=200, autocomplete="street-address")
        st.caption("Adresiniz hesabınıza kaydedilir, bir daha sorulmaz.")
        return kisi["ad"], adres.strip(), kisi["iletisim"]
    ad = st.text_input("Adınız ve soyadınız", kisi["ad"], max_chars=130, autocomplete="name")
    adres = st.text_input("Kendi adresiniz", kisi["adres"], max_chars=200, autocomplete="street-address")
    iletisim = st.text_input("Cevap için e-posta veya telefon (isteğe bağlı)", kisi["iletisim"], max_chars=120)
    st.caption("Bu bilgiler yalnızca dilekçeye yazılır, veritabanına kaydedilmez.")
    return tuple(" ".join(d.split()) for d in (ad, adres, iletisim))


def onay_formu(kayitlar, foto, konum):
    taslak = st.session_state["taslak"]
    if taslak["uyari"]:
        st.warning(taslak["uyari"])
    else:
        st.success("Analiz tamamlandı. Kontrol edin, gerekiyorsa düzeltin.")
    with st.form("onay"):
        sorun = st.text_input("Sorun", taslak["sorun"], max_chars=80)
        aciklama = st.text_area("Açıklama", taslak["aciklama"], max_chars=500)
        risk = st.slider("Risk puanı (1 düşük, 5 kritik)", 1, 5, taslak["risk"])
        belediye = gonder.yakin_belediye(st.session_state.get("nokta"))
        neden = eposta.engel(belediye)
        ad, adres, iletisim = ("", "", "") if neden else gonderen_alanlari(kayitlar, belediye)
        if neden:
            st.caption(f"Bildirim kaydedilir ama belediyeye otomatik gönderilmez. {neden}")
        kaydet = st.form_submit_button("✅ Bildirimi Kaydet" if neden else "📨 Kaydet ve Belediyeye Gönder")
    if not kaydet:
        return
    if not sorun.strip() or not konum:
        st.warning("Lütfen sorunun adını yazın." if konum else
                   "Lütfen adresi yazın veya haritada bir nokta seçin.")
        return
    if not neden and not (ad and adres):
        st.warning("Dilekçe için adınızı ve adresinizi yazın.")
        return
    kullanici_id = st.session_state.get("kullanici_id")
    if not neden and kullanici_id:
        Uyeler(kayitlar).adres_yaz(kullanici_id, adres)
    elif not neden:
        st.session_state["gonderen"] = {"ad": ad, "adres": adres, "iletisim": iletisim}
    st.session_state["son_kayit"] = kayitlar.ekle(
        sorun, aciklama, konum, st.session_state.get("nokta"), risk, foto,
        kullanici_id)
    if not neden:
        belediyeye_gonder(kayitlar, st.session_state["son_kayit"])
    for ad in ("taslak", "foto", "foto_kimlik", "nokta", "son_tik", "adres_sorulacak",
               "bulunan_adres"):
        st.session_state.pop(ad, None)
    st.session_state["form_no"] += 1
    st.rerun()


# ================================================================ BİLDİRİM TAKİBİ
def gecmis_goster(kayitlar, no):
    satirlar = "".join(f"<li><b>{html.escape(g['durum'])}</b>"
                       f"<small>{tarih_yaz(g['zaman'], saat=True)}</small></li>"
                       for g in kayitlar.gecmis(no))
    st.html(f'<ul class="gecmis">{satirlar}</ul>')


def takip_sayfasi(kayitlar):
    ust_baslik("BİLDİRİM TAKİBİ", "Bildiriminiz <em>ne durumda?</em>",
               "Kayıt sırasında verilen takip numarasını yazın.")
    no = st.text_input("Takip numarası", placeholder="Örn: ENG-482910", max_chars=20)
    if not no.strip():
        return
    kayit = kayitlar.bul(no)
    if not kayit:
        st.warning("Bu numarayla bir bildirim bulunamadı.")
        return
    st.html(f'<div class="card"><h3>{html.escape(kayit["sorun"])}</h3>'
            f'{risk_rozet(kayit["risk"])} {durum_rozet(kayit["durum"])}</div>')
    gecmis_goster(kayitlar, kayit["no"])


# ================================================================ HESABIM
def hesap_sayfasi(kayitlar):
    ust_baslik("VATANDAŞ HESABI", "Bildirimleriniz <em>tek yerde.</em>",
               "E-posta adresiniz veya telefon numaranızla giriş yapın.")
    uye = giren_uye(kayitlar)
    if uye:
        uye_bildirimleri(kayitlar, uye)
        return
    giris, kayit = st.tabs(["Giriş Yap", "Üye Ol"])
    with giris:
        giris_formu(Uyeler(kayitlar))
    with kayit:
        uyelik_formu(Uyeler(kayitlar))


def oturum_ac(kullanici_id):
    st.session_state["kullanici_id"] = kullanici_id
    st.rerun()


def oturum_kapat():
    """Ortak bilgisayarda sonraki kişiye bilgi kalmaması için bütün oturumu boşaltır."""
    st.session_state.clear()
    st.rerun()


def giris_formu(uyeler):
    with st.form("uye_girisi"):
        kimlik = st.text_input("E-posta veya telefon", max_chars=120, autocomplete="username")
        sifre = st.text_input("Şifre", type="password", autocomplete="current-password")
        gonderildi = st.form_submit_button("Giriş Yap")
    if gonderildi:
        try:
            kullanici_id = uyeler.giris(kimlik, sifre)
        except UyelikHatasi as hata:
            st.error(str(hata))
        else:
            oturum_ac(kullanici_id)


def uyelik_formu(uyeler):
    with st.form("uye_kaydi"):
        ad = st.text_input("Ad", max_chars=60, autocomplete="given-name")
        soyad = st.text_input("Soyad", max_chars=60, autocomplete="family-name")
        st.markdown("E-posta veya telefondan **en az biri** gerekli. İkisini de yazabilirsiniz.")
        eposta = st.text_input("E-posta", max_chars=120, autocomplete="email")
        telefon = st.text_input("Telefon", max_chars=20, placeholder="05XX XXX XX XX", autocomplete="tel")
        sifre = st.text_input(f"Şifre belirleyin (en az {EN_KISA_SIFRE} karakter)", type="password",
                              max_chars=EN_UZUN_SIFRE, autocomplete="new-password")
        tekrar = st.text_input("Şifre tekrar", type="password", max_chars=EN_UZUN_SIFRE,
                               autocomplete="new-password")
        st.caption("Bilgileriniz yalnızca bu uygulamada saklanır. Hesabınızı istediğiniz zaman "
                   "silebilirsiniz. Şifrenizi unutursanız şimdilik sıfırlanamaz, not edin.")
        gonderildi = st.form_submit_button("Üye Ol")
    if gonderildi:
        try:
            if sifre != tekrar:
                raise UyelikHatasi("İki şifre aynı değil.")
            kullanici_id = uyeler.uye_ol(ad, soyad, eposta, telefon, sifre)
        except UyelikHatasi as hata:
            st.error(str(hata))
        else:
            oturum_ac(kullanici_id)


def uye_bildirimleri(kayitlar, uye):
    st.subheader("Bildirimlerim")
    liste = [k for k in kayitlar.listele() if k["kullanici_id"] == uye["id"]]
    if liste:
        bildirim_tablosu(liste)
        no = st.selectbox("Bildirim seçin", [k["no"] for k in liste])
        st.markdown("**Durum geçmişi**")
        gecmis_goster(kayitlar, no)
        if st.session_state.get("hata_no") != no:
            st.session_state["hata_no"] = no  # Bir bildirimin hatası diğerinde görünmesin.
            st.session_state.pop("gonderim_hatasi", None)
        gonderim_bolumu(kayitlar, next(k for k in liste if k["no"] == no))
    else:
        st.info("Henüz bildiriminiz yok. Vatandaş Portalı sayfasından ilk bildiriminizi yapabilirsiniz.")
    st.divider()
    st.subheader("Hesap")
    st.text(f"{uye['ad']} {uye['soyad']}\n" + "\n".join(filter(None, (uye["eposta"], uye["telefon"]))))
    with st.form("adresim"):
        adres = st.text_input("Adresim (dilekçelere yazılır)", uye["adres"], max_chars=200,
                              autocomplete="street-address")
        if st.form_submit_button("Adresi Kaydet"):
            Uyeler(kayitlar).adres_yaz(uye["id"], adres)
            st.rerun()
    if st.button("Çıkış Yap"):
        oturum_kapat()
    with st.expander("Hesabımı sil"):
        st.write("Adınız, adresiniz, iletişim bilgileriniz ve şifreniz silinir. Bildirimleriniz ve fotoğrafları "
                 "adınıza bağlı olmadan kalır.")
        onay = st.checkbox("Hesabımı silmek istiyorum")
        if st.button("Hesabı Kalıcı Olarak Sil", disabled=not onay):
            Uyeler(kayitlar).sil(uye["id"])
            oturum_kapat()


# ================================================================ BELEDİYE PANELİ
def panel_girisi():
    """Panel gösterilebilecekse True döndürür."""
    sifre = ayar_oku("ENGELRADAR_PANEL_SIFRESI")
    if not sifre:
        st.warning("Panel şifresi tanımlı değil, bu sayfayı herkes açabilir. Uygulamayı internete "
                   "koymadan önce .env dosyasına ENGELRADAR_PANEL_SIFRESI satırını ekleyin.")
        return True
    if st.session_state.get("panel_acik"):
        if st.sidebar.button("Panelden Çık"):
            del st.session_state["panel_acik"]
            st.rerun()
        return True
    with st.form("giris"):
        girilen = st.text_input("Panel şifresi", type="password")
        gonder = st.form_submit_button("Giriş Yap")
    if gonder:
        if hmac.compare_digest(girilen.encode(), sifre.encode()):
            st.session_state["panel_acik"] = True
            st.rerun()
        st.error("Şifre yanlış.")
    return False


def panel_sayfasi(kayitlar):
    ust_baslik("BELEDİYE PANELİ", "Belediye Yönetim &amp; <em>Operasyon Paneli</em>",
               "Gelen bildirimleri haritada görün, inceleyin ve durumlarını güncelleyin.")
    if not panel_girisi():
        return

    # Düğme mesajı sayfa yenilendikten sonra gösterilir, yoksa hiç görünmez.
    if "mesaj" in st.session_state:
        st.success(st.session_state.pop("mesaj"))

    liste = kayitlar.listele()
    acik = [k for k in liste if k["durum"] != COZULDU]
    kpiler = [("", "Toplam Bildirim", len(liste), "Bütün kayıtlar"),
              ("red", "Kritik İhbar", sum(k["risk"] >= 4 for k in acik), "Çözüm bekleyen, risk 4-5"),
              ("green", "Çözülen İhbar", len(liste) - len(acik), "Tamamlanan")]
    for kol, (renk, ad, deger, alt) in zip(st.columns(3), kpiler):
        kol.html(f'<div class="card kpi {renk}" lang="tr"><div class="label">{ad}</div>'
                 f'<div class="value">{deger}</div><div class="delta">{alt}</div></div>')

    if any(k["ornek"] for k in liste):
        st.caption("Listede tanıtım için eklenmiş örnek kayıtlar var.")
        if st.button("Örnek Kayıtları Sil"):
            kayitlar.ornekleri_sil()
            st.session_state["mesaj"] = "Örnek kayıtlar silindi."
            st.rerun()
    if not liste:
        st.info("Henüz bildirim yok.")
        return

    sekme1, sekme2 = st.tabs(["🗺️ Öncelik Haritası", "📋 Bildirimler ve Dilekçeler"])
    with sekme1:
        haritadakiler = [k for k in liste if k["enlem"] is not None]
        harita.panel_haritasi(haritadakiler)
        st.html('<span class="badge b-red">● Kritik</span> <span class="badge b-yel">● Orta</span> '
                '<span class="badge b-grn">● Düşük</span> <span class="badge b-gri">● Çözüldü</span>')
        if eksik := len(liste) - len(haritadakiler):
            st.caption(f"{eksik} bildirimde harita noktası seçilmediği için burada görünmüyor.")
    with sekme2:
        bildirim_tablosu(liste)
        st.divider()
        bildirim_detayi(kayitlar, liste)


def bildirim_tablosu(liste):
    satirlar = "".join(
        f"<tr><td class='mono'>{k['no']}{' <span class=ornek>örnek</span>' if k['ornek'] else ''}</td>"
        f"<td>{tarih_yaz(k['zaman'])}</td><td><b>{html.escape(k['sorun'])}</b></td>"
        f"<td>{html.escape(k['konum'])}</td><td>{risk_rozet(k['risk'])}</td>"
        f"<td>{durum_rozet(k['durum'])}</td></tr>" for k in liste)
    st.html(f"""<div class="card tbl-kap" lang="tr"><table class="tbl">
        <tr><th>Takip No</th><th>Tarih</th><th>Sorun</th><th>Konum</th><th>Risk</th><th>Durum</th></tr>
        {satirlar}</table></div>""")


def bildirim_detayi(kayitlar, liste):
    kayit = {k["no"]: k for k in liste}[
        st.selectbox("🔍 İncelemek için takip numarası seçin", [k["no"] for k in liste])]
    no = kayit["no"]
    sol, sag = st.columns([1.4, 1], gap="large")
    with sol:
        st.text_area("Dilekçe metni", kayit["dilekce"], height=360, key=f"dilekce_{no}")
    with sag:
        if foto := kayitlar.foto(no):
            st.image(foto, caption="Bildirim fotoğrafı", width="stretch")
        st.markdown("**Durum geçmişi**")
        gecmis_goster(kayitlar, no)

    islemler = [("🔎 İncelemeye Al", INCELEMEDE), ("🚀 Saha Ekibi Yönlendir", YONLENDIRILDI),
                ("✅ Çözüldü Olarak İşaretle", COZULDU)]
    for kol, (ad, durum) in zip(st.columns(3), islemler):
        if kol.button(ad, disabled=kayit["durum"] == durum):
            kayitlar.durum_degistir(no, durum)
            st.session_state["mesaj"] = f"{no} numaralı bildirimin durumu: {durum}"
            st.rerun()


# ================================================================ UYGULAMA
st.set_page_config(page_title="EngelRadar AI", page_icon="♿", layout="wide")
stil_uygula()

with st.sidebar:
    st.html('<div class="brand">♿ Engel<span>Radar</span> AI</div>'
            '<div class="tag">Kentsel erişilebilirlik bildirimi</div>')
    sayfa = st.radio("Sayfa", [VATANDAS, HESAP, TAKIP, PANEL], label_visibility="collapsed")
    st.divider()
    st.caption("Prototip" if eposta.gercek_mi() else "Prototip. Test modunda belediyeye e-posta gitmez.")

{VATANDAS: vatandas_sayfasi, HESAP: hesap_sayfasi,
 TAKIP: takip_sayfasi, PANEL: panel_sayfasi}[sayfa](Kayitlar())
