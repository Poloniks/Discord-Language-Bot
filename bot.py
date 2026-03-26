import discord
from discord.ext import commands, tasks
from discord import app_commands
from discord.app_commands import Choice
import random
import os
import json
import asyncio
import io
import aiohttp
from PIL import Image, ImageDraw, ImageFont
import time as time_module
from datetime import datetime, timedelta, time, timezone
from dotenv import load_dotenv

load_dotenv() 

# --- BOT AYARLARI ---
intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)

DILLER_KLASORU = "diller"
AYARLAR_DOSYASI = "ayarlar.json"
PROFILLER_DOSYASI = "profiller.json"

calisma_kanali_id = None
bot_arayuz_dili = "tr"
aktif_oturumlar = {}

if not os.path.exists(DILLER_KLASORU):
    os.makedirs(DILLER_KLASORU)

DIL_ISIMLERI = {
    "ingilizce": {"tr": "İngilizce", "eng": "English"},
    "english": {"tr": "İngilizce", "eng": "English"},
    "türkçe": {"tr": "Türkçe", "eng": "Turkish"},
    "turkish": {"tr": "Türkçe", "eng": "Turkish"},
    "almanca": {"tr": "Almanca", "eng": "German"},
    "german": {"tr": "Almanca", "eng": "German"}
}

def dil_cevir(dil):
    dil_kucuk = dil.lower()
    if dil_kucuk in DIL_ISIMLERI:
        return DIL_ISIMLERI[dil_kucuk].get(bot_arayuz_dili, dil.capitalize())
    return dil.capitalize()

# --- ÇOKLU DİL PAKETİ (i18n) ---
MESAJLAR = {
    "tr": {
        "yanlis_kanal": "⚠️ Lütfen yöneticiye `/kanal_ayarla` komutu ile kanalı ayarlamasını söyleyin!",
        "kelime_yok": "⚠️ **{dil}** kelime havuzu boş!",
        "quiz_yetersiz": "⚠️ Çoktan seçmeli sınav için kütüphanede en az **4 kelime** olmalıdır!",
        "calisma_var": "Zaten devam eden bir çalışman var! Bitirmek için `/durdur` yazabilirsin.",
        "basladi": "🚀 **{dil}** çalışması başladı {mention}! (Bitirmek için `/durdur`)",
        "quiz_basladi": "📝 **{dil}** çoktan seçmeli sınavı başladı {mention}! Şıklara tıkla.",
        "zaman_basladi": "⏳ **{dil}** Zamana Karşı yarış başladı {mention}! 60 saniyen var!",
        "hata_testi_basladi": "🛠️ Hata Telafi modu başladı {mention}! Son 14 gündeki yanlışlarından test ediliyorsun.",
        "zaman_doldu": "⏰ **Süre Doldu {mention}!**\nSkorun -> Doğru: **{dogru}** ✅ | Yanlış: **{yanlis}** ❌",
        "aktif_yok": "Şu an aktif bir çalışman yok.",
        "durduruldu": "Çalışma sonlandırıldı {mention}.",
        "ipucu_hata": "Şu an klasik test çözmüyorsun ki ipucu vereyim!",
        "ipucu_kisa": "Bu kelime ipucu vermek için çok kısa!",
        "ipucu_verildi": "💡 İpucu: **{ipucu}** (Doğru bilirsen 5 XP kazanacaksın)",
        "soru_tr": "(Türkçesi ne?)",
        "soru_yabanci": "({dil} karşılığı ne?)",
        "dogru": "✅",
        "yanlis": "❌ Yanlış! Doğrusu: **{cevap}** olacaktı.",
        "seri": "🔥 {mention}, bugünkü ilk doğru cevabını verdin! Günlük serin: **{seri}**",
        "seviye_atladi": "🎉 İNANILMAZ! {mention} çok çalıştı ve **{seviye}. Seviyeye** ulaştı! 🚀",
        "profil_yok": "Henüz hiç test çözmedin!",
        "baskasi_tikladi": "Bu senin sınavın değil!",
        "hatalar_bos": "🎉 Son 2 haftada hiç hata yapmamışsın, harika!",
        "hatalar_liste_baslik": "📓 Son 14 Günlük Hata Defteri",
        "hata_sil_secim": "🗑️ Tıkla ve silmek istediğin kelimeyi seç",
        "hata_silindi": "✅ **{kelime}** hata defterinden başarıyla silindi!",
        "hatalar_temizlendi": "🧹 Bütün hata geçmişin tertemiz yapıldı!"
    },
    "eng": {
        "yanlis_kanal": "⚠️ Please ask the admin to set the channel using `/set_channel`!",
        "kelime_yok": "⚠️ The **{dil}** word pool is empty!",
        "quiz_yetersiz": "⚠️ You need at least **4 words** in the library to start a quiz!",
        "calisma_var": "You already have an active session! Use `/stop` to finish.",
        "basladi": "🚀 **{dil}** session started {mention}! (Use `/stop` to stop)",
        "quiz_basladi": "📝 **{dil}** multiple choice quiz started {mention}! Click the options.",
        "zaman_basladi": "⏳ **{dil}** Time Attack started {mention}! You have 60 seconds!",
        "hata_testi_basladi": "🛠️ Mistake Recovery mode started {mention}! Testing your mistakes from the last 14 days.",
        "zaman_doldu": "⏰ **Time's Up {mention}!**\nYour Score -> Correct: **{dogru}** ✅ | Wrong: **{yanlis}** ❌",
        "aktif_yok": "You don't have an active session.",
        "durduruldu": "Session stopped {mention}.",
        "ipucu_hata": "You are not in a classic session to get a hint!",
        "ipucu_kisa": "This word is too short for a hint!",
        "ipucu_verildi": "💡 Hint: **{ipucu}** (You will earn 5 XP if correct)",
        "soru_tr": "(What is the Turkish meaning?)",
        "soru_yabanci": "(What is the {dil} meaning?)",
        "dogru": "✅",
        "yanlis": "❌ Wrong! The correct answer was: **{cevap}**.",
        "seri": "🔥 {mention}, you got your first correct answer today! Daily streak: **{seri}**",
        "seviye_atladi": "🎉 INCREDIBLE! {mention} worked hard and reached **Level {seviye}**! 🚀",
        "profil_yok": "You haven't solved any tests yet!",
        "baskasi_tikladi": "This is not your quiz!",
        "hatalar_bos": "🎉 You haven't made any mistakes in the last 2 weeks, awesome!",
        "hatalar_liste_baslik": "📓 14-Day Mistake Log",
        "hata_sil_secim": "🗑️ Click here to select a word to remove",
        "hata_silindi": "✅ **{kelime}** has been successfully removed from your mistake log!",
        "hatalar_temizlendi": "🧹 All your mistake history has been cleared!"
    }
}

def msg(anahtar, **kwargs):
    return MESAJLAR[bot_arayuz_dili].get(anahtar, anahtar).format(**kwargs)

# --- VERİ VE HATA YÖNETİMİ ---
def kelimeleri_yukle(dil):
    veriler = []
    dosya_yolu = os.path.join(DILLER_KLASORU, f"{dil.lower()}.txt")
    if os.path.exists(dosya_yolu):
        with open(dosya_yolu, "r", encoding="utf-8") as f:
            for satir in f:
                satir = satir.strip()
                if ":" in satir:
                    yabanci, tr = satir.split(":", 1)
                    veriler.append({"yabanci": yabanci.strip(), "tr": tr.strip()})
    return veriler

def ayarlari_yukle():
    global calisma_kanali_id, bot_arayuz_dili
    if os.path.exists(AYARLAR_DOSYASI):
        with open(AYARLAR_DOSYASI, "r", encoding="utf-8") as f:
            try:
                veri = json.load(f)
                calisma_kanali_id = veri.get("kanal_id")
                bot_arayuz_dili = veri.get("arayuz_dili", "tr")
            except: pass

def ayarlari_kaydet():
    with open(AYARLAR_DOSYASI, "w", encoding="utf-8") as f:
        json.dump({"kanal_id": calisma_kanali_id, "arayuz_dili": bot_arayuz_dili}, f)

def profilleri_yukle():
    if os.path.exists(PROFILLER_DOSYASI):
        with open(PROFILLER_DOSYASI, "r", encoding="utf-8") as f:
            try: return json.load(f)
            except: return {}
    return {}

def profilleri_kaydet(profiller):
    with open(PROFILLER_DOSYASI, "w", encoding="utf-8") as f:
        json.dump(profiller, f, indent=4)

def hata_kaydet(kullanici_id, secilen_kelime):
    profiller = profilleri_yukle()
    k_id = str(kullanici_id)
    bugun = str(datetime.now().date())
    
    if k_id not in profiller:
        profiller[k_id] = {"xp": 0, "seviye": 1, "seri": 0, "son_oynama": "", "hatalar": {}}
        
    p = profiller[k_id]
    if "hatalar" not in p: p["hatalar"] = {}
    if bugun not in p["hatalar"]: p["hatalar"][bugun] = []
        
    hata_obj = {"yabanci": secilen_kelime["yabanci"], "tr": secilen_kelime["tr"]}
    if hata_obj not in p["hatalar"][bugun]:
        p["hatalar"][bugun].append(hata_obj)
        
    profilleri_kaydet(profiller)

def hatalari_getir_ve_temizle(kullanici_id):
    profiller = profilleri_yukle()
    k_id = str(kullanici_id)
    if k_id not in profiller or "hatalar" not in profiller[k_id]:
        return []
        
    p = profiller[k_id]
    hatalar_dict = p.get("hatalar", {})
    guncel_hatalar = {}
    tum_hatali_kelimeler = []
    bugun_tarih = datetime.now().date()
    degisiklik_yapildi = False
    
    for tarih_str, kelime_listesi in hatalar_dict.items():
        try:
            tarih_obj = datetime.strptime(tarih_str, "%Y-%m-%d").date()
            if (bugun_tarih - tarih_obj).days <= 14:
                guncel_hatalar[tarih_str] = kelime_listesi
                for k in kelime_listesi:
                    if k not in tum_hatali_kelimeler:
                        tum_hatali_kelimeler.append(k)
            else:
                degisiklik_yapildi = True
        except:
            degisiklik_yapildi = True

    if degisiklik_yapildi:
        p["hatalar"] = guncel_hatalar
        profilleri_kaydet(profiller)
        
    return tum_hatali_kelimeler

def hatadan_kelime_sil(kullanici_id, silinecek_yabanci):
    profiller = profilleri_yukle()
    k_id = str(kullanici_id)
    if k_id not in profiller or "hatalar" not in profiller[k_id]:
        return False

    silindi = False
    hatalar = profiller[k_id]["hatalar"]
    for tarih in list(hatalar.keys()):
        yeni_liste = [k for k in hatalar[tarih] if k["yabanci"].lower() != silinecek_yabanci.lower()]
        if len(yeni_liste) != len(hatalar[tarih]):
            silindi = True
        hatalar[tarih] = yeni_liste
        if not hatalar[tarih]: 
            del hatalar[tarih]

    if silindi:
        profilleri_kaydet(profiller)
    return silindi

def hatalari_komple_sil(kullanici_id):
    profiller = profilleri_yukle()
    k_id = str(kullanici_id)
    if k_id in profiller:
        profiller[k_id]["hatalar"] = {}
        profilleri_kaydet(profiller)

def siradaki_seviye_hedefi(seviye):
    return 50 * (seviye ** 2) + 50 * seviye

# --- GÖRSEL PROFİL KARTI ---
async def profil_karti_olustur(kullanici, seviye, xp, seri):
    hedef_xp = siradaki_seviye_hedefi(seviye)
    onceki_hedef = siradaki_seviye_hedefi(seviye - 1) if seviye > 1 else 0
    seviye_ici_xp = xp - onceki_hedef
    seviye_ici_hedef = hedef_xp - onceki_hedef
    
    img = Image.new('RGB', (800, 250), color=(43, 45, 49))
    draw = ImageDraw.Draw(img)
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(kullanici.display_avatar.url) as resp:
                avatar_bytes = await resp.read()
        avatar = Image.open(io.BytesIO(avatar_bytes)).resize((150, 150))
        img.paste(avatar, (40, 50))
    except: pass 
        
    try:
        font_isim = ImageFont.truetype("arial.ttf", 45)
        font_bilgi = ImageFont.truetype("arial.ttf", 30)
        font_xp = ImageFont.truetype("arial.ttf", 20)
    except:
        font_isim = font_bilgi = font_xp = ImageFont.load_default()
        
    draw.text((220, 50), f"{kullanici.display_name}", fill=(255, 255, 255), font=font_isim)
    bilgi_yazisi = f"Seviye / Level: {seviye}    Seri / Streak: {seri}"
    draw.text((220, 110), bilgi_yazisi, fill=(185, 187, 190), font=font_bilgi)
    
    bar_x = 220; bar_y = 170; bar_w = 530; bar_h = 30
    progress = seviye_ici_xp / seviye_ici_hedef if seviye_ici_hedef > 0 else 1
    progress = min(1, max(0, progress))
    
    draw.rectangle([bar_x, bar_y, bar_x + bar_w, bar_y + bar_h], fill=(30, 31, 34), outline=(100, 100, 100), width=2)
    draw.rectangle([bar_x, bar_y, bar_x + (bar_w * progress), bar_y + bar_h], fill=(88, 101, 242))
    
    yuzde_metin = f"{int(seviye_ici_xp)} / {int(seviye_ici_hedef)} XP (%{int(progress * 100)})"
    draw.text((bar_x + 10, bar_y + 4), yuzde_metin, fill=(255, 255, 255), font=font_xp)
    
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    buffer.seek(0)
    return buffer

async def xp_islemleri(kanal, kullanici, kazanilan_xp):
    profiller = profilleri_yukle()
    kullanici_id = str(kullanici.id)
    bugun = str(datetime.now().date())
    
    if kullanici_id not in profiller:
        profiller[kullanici_id] = {"xp": 0, "seviye": 1, "seri": 0, "son_oynama": "", "hatalar": {}}
        
    p = profiller[kullanici_id]
    p["xp"] += kazanilan_xp 
    
    if p["son_oynama"] != bugun:
        dun = str((datetime.now() - timedelta(days=1)).date())
        if p["son_oynama"] == dun:
            p["seri"] += 1 
        else:
            p["seri"] = 1 
        p["son_oynama"] = bugun
        await kanal.send(msg("seri", mention=kullanici.mention, seri=p['seri']))
    
    hedef_xp = siradaki_seviye_hedefi(p["seviye"])
    if p["xp"] >= hedef_xp:
        p["seviye"] += 1
        await kanal.send(msg("seviye_atladi", mention=kullanici.mention, seviye=p['seviye']))
        
    profilleri_kaydet(profiller)

# --- ARAYÜZ (UI) GÖRÜNÜMLERİ ---
class SayfaliGorev(discord.ui.View):
    def __init__(self, veri, baslik):
        super().__init__(timeout=120)
        self.veri = veri
        self.baslik = baslik
        self.sayfa = 0
        self.max_sayfa = max(0, (len(veri) - 1) // 10)

    async def guncelle(self, interaction):
        embed = discord.Embed(title=self.baslik, color=discord.Color.blue())
        sayfa_verisi = self.veri[self.sayfa * 10 : (self.sayfa + 1) * 10]
        icerik = "".join([f"• **{k['yabanci']}** = {k['tr']}\n" for k in sayfa_verisi])
        embed.description = icerik if icerik else "Boş / Empty"
        embed.set_footer(text=f"Sayfa {self.sayfa + 1} / {self.max_sayfa + 1} | Toplam: {len(self.veri)}")
        
        self.children[0].disabled = (self.sayfa == 0)
        self.children[1].disabled = (self.sayfa == self.max_sayfa)
        await interaction.response.edit_message(embed=embed, view=self)

    @discord.ui.button(label="◀️", style=discord.ButtonStyle.primary, disabled=True)
    async def onceki_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.sayfa -= 1
        await self.guncelle(interaction)

    @discord.ui.button(label="▶️", style=discord.ButtonStyle.primary)
    async def sonraki_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.sayfa += 1
        await self.guncelle(interaction)

class HataGosterimView(discord.ui.View):
    def __init__(self, veri, baslik, kullanici_id, komut_dili):
        super().__init__(timeout=120)
        self.veri = veri
        self.baslik = baslik
        self.kullanici_id = kullanici_id
        self.komut_dili = komut_dili 
        self.sayfa = 0

    async def guncelle(self, interaction):
        self.max_sayfa = max(0, (len(self.veri) - 1) // 10)
        if self.sayfa > self.max_sayfa: self.sayfa = self.max_sayfa
        
        self.clear_items()
        
        btn_prev = discord.ui.Button(label="◀️", style=discord.ButtonStyle.primary, disabled=(self.sayfa == 0))
        btn_prev.callback = self.onceki_btn
        self.add_item(btn_prev)

        btn_next = discord.ui.Button(label="▶️", style=discord.ButtonStyle.primary, disabled=(self.sayfa == self.max_sayfa))
        btn_next.callback = self.sonraki_btn
        self.add_item(btn_next)

        sayfa_verisi = self.veri[self.sayfa * 10 : (self.sayfa + 1) * 10]
        
        if not self.veri:
            icerik = MESAJLAR[self.komut_dili]["hatalar_bos"]
        else:
            icerik = "".join([f"• **{k['yabanci']}** = {k['tr']}\n" for k in sayfa_verisi])
            options = []
            for k in sayfa_verisi:
                options.append(discord.SelectOption(label=k['yabanci'], description=f"Anlamı: {k['tr'][:50]}", value=k['yabanci']))
            
            if options:
                secim_metni = MESAJLAR[self.komut_dili]["hata_sil_secim"]
                select = discord.ui.Select(placeholder=secim_metni, options=options)
                select.callback = self.select_callback
                self.add_item(select)

        embed = discord.Embed(title=self.baslik, color=discord.Color.orange())
        embed.description = icerik
        
        yanlis_kelimesi = "Yanlış" if self.komut_dili == "tr" else "Mistakes"
        embed.set_footer(text=f"Sayfa {self.sayfa + 1} / {self.max_sayfa + 1} | Toplam: {len(self.veri)} {yanlis_kelimesi}")
        
        if interaction:
            await interaction.response.edit_message(embed=embed, view=self)
        return embed

    async def select_callback(self, interaction: discord.Interaction):
        if interaction.user.id != self.kullanici_id:
            await interaction.response.send_message(MESAJLAR[self.komut_dili]["baskasi_tikladi"], ephemeral=True)
            return

        secilen_kelime = interaction.data['values'][0]
        hatadan_kelime_sil(self.kullanici_id, secilen_kelime)
        self.veri = [k for k in self.veri if k['yabanci'] != secilen_kelime]
        
        silindi_mesaji = MESAJLAR[self.komut_dili]["hata_silindi"].format(kelime=secilen_kelime)
        await interaction.channel.send(silindi_mesaji, delete_after=3)
        await self.guncelle(interaction)

    async def onceki_btn(self, interaction: discord.Interaction):
        self.sayfa -= 1
        await self.guncelle(interaction)

    async def sonraki_btn(self, interaction: discord.Interaction):
        self.sayfa += 1
        await self.guncelle(interaction)

class QuizView(discord.ui.View):
    def __init__(self, kanal, kullanici, dogru_cevap, secenekler):
        super().__init__(timeout=None)
        self.kanal = kanal
        self.kullanici = kullanici
        self.dogru_cevap = dogru_cevap
        
        emojiler = ["🇦", "🇧", "🇨", "🇩"]
        for i, secenek in enumerate(secenekler):
            btn = discord.ui.Button(label=secenek, style=discord.ButtonStyle.secondary, emoji=emojiler[i], custom_id=f"quiz_{i}")
            btn.callback = self.create_callback(secenek)
            self.add_item(btn)

    def create_callback(self, secilen_cevap):
        async def callback(interaction: discord.Interaction):
            if interaction.user.id != self.kullanici.id:
                await interaction.response.send_message(msg("baskasi_tikladi"), ephemeral=True)
                return

            oturum = aktif_oturumlar.get(self.kullanici.id)
            if not oturum or oturum.get("mod") != "quiz":
                await interaction.response.send_message(msg("aktif_yok"), ephemeral=True)
                return

            oturum["toplam"] += 1
            dogru_mu = (secilen_cevap == self.dogru_cevap)

            for child in self.children:
                child.disabled = True
                if child.label == self.dogru_cevap:
                    child.style = discord.ButtonStyle.success 
                elif child.label == secilen_cevap and not dogru_mu:
                    child.style = discord.ButtonStyle.danger 
            
            await interaction.response.edit_message(view=self)

            if dogru_mu:
                oturum["dogru"] += 1
                await xp_islemleri(self.kanal, self.kullanici, 10)
            else:
                oturum["yanlis"] += 1
                hata_kaydet(self.kullanici.id, oturum["secilen_kelime_objesi"]) 
                await self.kanal.send(msg("yanlis", cevap=self.dogru_cevap))

            await siradaki_soruyu_sor(self.kanal, self.kullanici)
        return callback

# --- BOT BAŞLATMA ---
@bot.event
async def on_ready():
    ayarlari_yukle()
    try:
        synced = await bot.tree.sync()
        print(f"✅ {len(synced)} adet Slash (/) komutu senkronize edildi.")
    except Exception as e:
        print(f"❌ Senkronizasyon hatası: {e}")
    print(f"✅ {bot.user.name} olarak Discord'a giriş yapıldı! Dil: {bot_arayuz_dili.upper()}")

async def zamana_karsi_sayaci(kullanici_id, kanal, oturum_id):
    await asyncio.sleep(60) 
    oturum = aktif_oturumlar.get(kullanici_id)
    if oturum and oturum.get("oturum_id") == oturum_id:
        aktif_oturumlar.pop(kullanici_id)
        await kanal.send(msg("zaman_doldu", dogru=oturum["dogru"], yanlis=oturum["yanlis"], mention=f"<@{kullanici_id}>"))

# --- ÇEKİRDEK FONKSİYONLAR ---
async def core_start(interaction: discord.Interaction, dil: str, mod="klasik"):
    global calisma_kanali_id
    dil_dosya = dil.lower()
    dil_gosterim = dil_cevir(dil_dosya)
    
    if calisma_kanali_id is None or interaction.channel_id != calisma_kanali_id:
        await interaction.response.send_message(msg("yanlis_kanal"), ephemeral=True)
        return

    if mod == "hata_testi":
        kelimeler = hatalari_getir_ve_temizle(interaction.user.id)
        if not kelimeler:
            await interaction.response.send_message(msg("hatalar_bos"), ephemeral=True)
            return
    else:
        kelimeler = kelimeleri_yukle(dil_dosya)
        if mod == "quiz" and len(kelimeler) < 4:
            await interaction.response.send_message(msg("quiz_yetersiz"), ephemeral=True)
            return
        elif not kelimeler:
            await interaction.response.send_message(msg("kelime_yok", dil=dil_gosterim), ephemeral=True)
            return

    if interaction.user.id in aktif_oturumlar:
        await interaction.response.send_message(msg("calisma_var"), ephemeral=True)
        return

    oturum_id = time_module.time()
    aktif_oturumlar[interaction.user.id] = {
        "mod": mod, 
        "dil": dil_dosya, "dogru": 0, "yanlis": 0, "toplam": 0,
        "beklenen_cevap": "", "sorulan": "", "ipucu_kullandi": False,
        "oturum_id": oturum_id,
        "ozel_kutuphane": kelimeler if mod == "hata_testi" else None
    }
    
    if mod == "quiz": baslama_mesaji = "quiz_basladi"
    elif mod == "zamana_karsi": baslama_mesaji = "zaman_basladi"
    elif mod == "hata_testi": baslama_mesaji = "hata_testi_basladi"
    else: baslama_mesaji = "basladi"
    
    await interaction.response.send_message(msg(baslama_mesaji, dil=dil_gosterim, mention=interaction.user.mention))
    if mod == "zamana_karsi":
        bot.loop.create_task(zamana_karsi_sayaci(interaction.user.id, interaction.channel, oturum_id))
        
    await siradaki_soruyu_sor(interaction.channel, interaction.user)

async def core_stop(interaction: discord.Interaction, komut_dili="tr"):
    if interaction.user.id not in aktif_oturumlar:
        await interaction.response.send_message(MESAJLAR[komut_dili]["aktif_yok"], ephemeral=True)
        return
        
    oturum = aktif_oturumlar.pop(interaction.user.id)
    if komut_dili == "tr":
        baslik, soru_isim, dogru_isim, yanlis_isim = "Çalışma Özeti", "Sorulan Soru", "Doğru ✅", "Yanlış ❌"
    else:
        baslik, soru_isim, dogru_isim, yanlis_isim = "Session Summary", "Questions", "Correct ✅", "Wrong ❌"
        
    embed = discord.Embed(title=f"📊 {baslik}", color=discord.Color.red())
    embed.add_field(name=soru_isim, value=str(oturum['toplam']), inline=False)
    embed.add_field(name=dogru_isim, value=str(oturum['dogru']), inline=True)
    embed.add_field(name=yanlis_isim, value=str(oturum['yanlis']), inline=True)
    bitis_mesaji = MESAJLAR[komut_dili]["durduruldu"].format(mention=interaction.user.mention)
    await interaction.response.send_message(bitis_mesaji, embed=embed)

async def core_hatalarim(interaction: discord.Interaction, komut_dili="tr"):
    hatalar = hatalari_getir_ve_temizle(interaction.user.id)
    if not hatalar:
        await interaction.response.send_message(MESAJLAR[komut_dili]["hatalar_bos"], ephemeral=True)
        return
        
    baslik = MESAJLAR[komut_dili]["hatalar_liste_baslik"]
    view = HataGosterimView(hatalar, baslik, interaction.user.id, komut_dili)
    embed = await view.guncelle(None)
    await interaction.response.send_message(embed=embed, view=view)

async def core_kelimeler(interaction: discord.Interaction, dil: str):
    dil_dosya = dil.lower()
    dil_gosterim = dil_cevir(dil_dosya)
    kelimeler = kelimeleri_yukle(dil_dosya)
    
    if not kelimeler:
        await interaction.response.send_message(msg("kelime_yok", dil=dil_gosterim), ephemeral=True)
        return

    baslik = f"📚 {dil_gosterim} Sözlüğü" if bot_arayuz_dili == "tr" else f"📚 {dil_gosterim} Dictionary"
    view = SayfaliGorev(kelimeler, baslik)
    embed = await view.guncelle(interaction)
    # Guncelle metodu interaction gönderilirse edit yapıyor, ilk defa ise biz send_message atalım
    # Yukarıda view.guncelle içine interaction gönderirsek patlayabilir, manuel oluşturalım:
    embed = discord.Embed(title=baslik, color=discord.Color.blue())
    icerik = "".join([f"• **{k['yabanci']}** = {k['tr']}\n" for k in kelimeler[:10]])
    embed.description = icerik if icerik else "Boş / Empty"
    embed.set_footer(text=f"Sayfa 1 / {view.max_sayfa + 1} | Toplam: {len(kelimeler)}")
    
    if view.max_sayfa == 0: view.children[1].disabled = True
    await interaction.response.send_message(embed=embed, view=view)

async def core_hata_temizle(interaction: discord.Interaction, komut_dili="tr"):
    hatalari_komple_sil(interaction.user.id)
    await interaction.response.send_message(MESAJLAR[komut_dili]["hatalar_temizlendi"], ephemeral=True)

# --- SLASH KOMUTLARI ---
@bot.tree.command(name="zamana_karsi", description="60 saniyelik hızlı cevaplama yarışını başlatır.")
@app_commands.describe(dil="Hangi dilde test çözmek istiyorsun? (Örn: ingilizce)")
async def cmd_zamana_karsi(interaction: discord.Interaction, dil: str): await core_start(interaction, dil, mod="zamana_karsi")

@bot.tree.command(name="time_attack", description="Starts a 60-second fast-paced vocabulary test.")
@app_commands.rename(dil="language")
@app_commands.describe(dil="Which language do you want to practice? (e.g. english)")
async def cmd_time_attack(interaction: discord.Interaction, dil: str): await core_start(interaction, dil, mod="zamana_karsi")

@bot.tree.command(name="sınav", description="Çoktan seçmeli 4 şıklı kelime testi başlatır.")
@app_commands.describe(dil="Hangi dilde test çözmek istiyorsun? (Örn: ingilizce)")
async def cmd_sinav(interaction: discord.Interaction, dil: str): await core_start(interaction, dil, mod="quiz")

@bot.tree.command(name="quiz", description="Starts a multiple-choice vocabulary test.")
@app_commands.rename(dil="language")
@app_commands.describe(dil="Which language do you want to practice? (e.g. english)")
async def cmd_quiz(interaction: discord.Interaction, dil: str): await core_start(interaction, dil, mod="quiz")

@bot.tree.command(name="başla", description="İstediğin dilde (klasik klavyeli) kelime testini başlatır.")
@app_commands.describe(dil="Hangi dilde test çözmek istiyorsun? (Örn: ingilizce)")
async def cmd_basla(interaction: discord.Interaction, dil: str): await core_start(interaction, dil, mod="klasik")

@bot.tree.command(name="start", description="Starts the classic keyboard vocabulary test.")
@app_commands.rename(dil="language")
@app_commands.describe(dil="Which language do you want to practice? (e.g. english)")
async def cmd_start(interaction: discord.Interaction, dil: str): await core_start(interaction, dil, mod="klasik")

@bot.tree.command(name="hata_testi", description="Son 14 gündeki yanlış bildiğin kelimelerden seni sınar.")
async def cmd_hata_testi(interaction: discord.Interaction): await core_start(interaction, dil="hata", mod="hata_testi")

@bot.tree.command(name="mistake_test", description="Tests you on the mistakes you made in the last 14 days.")
async def cmd_mistake_test(interaction: discord.Interaction): await core_start(interaction, dil="hata", mod="hata_testi")

@bot.tree.command(name="hatalarim", description="Son 14 günde yanlış bildiğin tüm kelimeleri listeler.")
async def cmd_hatalarim(interaction: discord.Interaction): await core_hatalarim(interaction, komut_dili="tr")

@bot.tree.command(name="my_mistakes", description="Lists all the mistakes you made in the last 14 days.")
async def cmd_my_mistakes(interaction: discord.Interaction): await core_hatalarim(interaction, komut_dili="eng")

@bot.tree.command(name="hata_temizle", description="Son 14 günlük tüm hata geçmişini tamamen siler.")
async def cmd_hata_temizle(interaction: discord.Interaction): await core_hata_temizle(interaction, komut_dili="tr")

@bot.tree.command(name="clear_mistakes", description="Clears all your mistake history from the last 14 days.")
async def cmd_clear_mistakes(interaction: discord.Interaction): await core_hata_temizle(interaction, komut_dili="eng")

@bot.tree.command(name="durdur", description="Devam eden kelime testini durdurur.")
async def cmd_durdur(interaction: discord.Interaction): await core_stop(interaction, komut_dili="tr")

@bot.tree.command(name="stop", description="Stops the active vocabulary test.")
async def cmd_stop(interaction: discord.Interaction): await core_stop(interaction, komut_dili="eng")

@bot.tree.command(name="xp", description="Seviyeni, XP'ni ve ilerleme durumunu görsel kart ile gösterir.")
async def cmd_xp(interaction: discord.Interaction):
    profiller = profilleri_yukle()
    k_id = str(interaction.user.id)
    if k_id not in profiller:
        await interaction.response.send_message(msg("profil_yok"), ephemeral=True)
        return
        
    await interaction.response.defer()
    p = profiller[k_id]
    resim_dosyasi = await profil_karti_olustur(interaction.user, p.get("seviye", 1), p.get("xp", 0), p.get("seri", 0))
    await interaction.followup.send(file=discord.File(fp=resim_dosyasi, filename="profil.png"))

@bot.tree.command(name="kelimeler", description="Kütüphanedeki kelimeleri sayfalar halinde gösterir.")
@app_commands.describe(dil="Hangi dilin sözlüğünü görmek istiyorsun?")
async def cmd_kelimeler(interaction: discord.Interaction, dil: str = "ingilizce"): await core_kelimeler(interaction, dil)

@bot.tree.command(name="words", description="Shows the vocabulary list in pages.")
@app_commands.rename(dil="language")
@app_commands.describe(dil="Which language dictionary do you want to see?")
async def cmd_words(interaction: discord.Interaction, dil: str = "english"): await core_kelimeler(interaction, dil)

@bot.tree.command(name="dil_sec", description="Botun arayüz dilini ayarlar (Sadece Admin).")
@app_commands.choices(secim=[Choice(name="Türkçe (tr)", value="tr"), Choice(name="İngilizce (ing)", value="eng")])
@app_commands.default_permissions(administrator=True)
async def cmd_dil_sec(interaction: discord.Interaction, secim: Choice[str]):
    global bot_arayuz_dili
    bot_arayuz_dili = secim.value
    ayarlari_kaydet()
    cevap = "✅ Bot arayüz dili **Türkçe** olarak ayarlandı!" if secim.value == "tr" else "✅ Bot interface language set to **English**!"
    await interaction.response.send_message(cevap)

@bot.tree.command(name="set_lang", description="Sets the bot's interface language (Admin only).")
@app_commands.rename(secim="language")
@app_commands.choices(secim=[Choice(name="English (eng)", value="eng"), Choice(name="Turkish (tr)", value="tr")])
@app_commands.default_permissions(administrator=True)
async def cmd_set_lang(interaction: discord.Interaction, secim: Choice[str]):
    global bot_arayuz_dili
    bot_arayuz_dili = secim.value
    ayarlari_kaydet()
    cevap = "✅ Bot arayüz dili **Türkçe** olarak ayarlandı!" if secim.value == "tr" else "✅ Bot interface language set to **English**!"
    await interaction.response.send_message(cevap)

@bot.tree.command(name="kanal_ayarla", description="Botun çalışacağı kanalı ayarlar (Sadece Admin).")
@app_commands.default_permissions(administrator=True)
async def cmd_kanal_ayarla(interaction: discord.Interaction):
    global calisma_kanali_id
    calisma_kanali_id = interaction.channel_id
    ayarlari_kaydet()
    cevap = "✅ Kanal ayarlandı!" if bot_arayuz_dili == "tr" else "✅ Channel set successfully!"
    await interaction.response.send_message(cevap)

@bot.tree.command(name="set_channel", description="Sets the working channel for the bot (Admin only).")
@app_commands.default_permissions(administrator=True)
async def cmd_set_channel(interaction: discord.Interaction): await cmd_kanal_ayarla(interaction)

@bot.tree.command(name="dil_ekle", description="Sisteme yeni bir dil dosyası oluşturur (Sadece Admin).")
@app_commands.describe(dil_adi="Oluşturulacak dilin adı (Örn: almanca)")
@app_commands.default_permissions(administrator=True)
async def cmd_dil_ekle(interaction: discord.Interaction, dil_adi: str):
    dil_adi = dil_adi.lower()
    dil_gosterim = dil_cevir(dil_adi)
    dosya_yolu = os.path.join(DILLER_KLASORU, f"{dil_adi}.txt")
    
    if os.path.exists(dosya_yolu):
        await interaction.response.send_message(msg("yanlis_kanal"), ephemeral=True) 
    else:
        open(dosya_yolu, 'a', encoding="utf-8").close()
        await interaction.response.send_message(f"✅ **{dil_gosterim}** sisteme eklendi!")

@bot.tree.command(name="add_lang", description="Creates a new language file in the system (Admin only).")
@app_commands.rename(dil_adi="language_name")
@app_commands.describe(dil_adi="Name of the language to create (e.g. german)")
@app_commands.default_permissions(administrator=True)
async def cmd_add_lang(interaction: discord.Interaction, dil_adi: str): await cmd_dil_ekle(interaction, dil_adi)

@bot.tree.command(name="ekle", description="Belirtilen dile kelime ekler (Sadece Admin).")
@app_commands.describe(dil="Kelimenin ekleneceği dil", yabanci="Yabancı dildeki kelime", tr="Türkçe karşılığı")
@app_commands.default_permissions(administrator=True)
async def cmd_ekle(interaction: discord.Interaction, dil: str, yabanci: str, tr: str):
    dil = dil.lower()
    dosya_yolu = os.path.join(DILLER_KLASORU, f"{dil}.txt")
    if not os.path.exists(dosya_yolu):
        await interaction.response.send_message(f"❌ Dil bulunamadı! `/dil_ekle {dil}`", ephemeral=True)
        return
    with open(dosya_yolu, "a", encoding="utf-8") as f:
        f.write(f"{yabanci}:{tr}\n")
    await interaction.response.send_message(f"➕ Eklendi: **{yabanci}** = **{tr}**")

@bot.tree.command(name="add_word", description="Adds a word to the specified language (Admin only).")
@app_commands.rename(dil="language", yabanci="word", tr="translation")
@app_commands.describe(dil="Language to add the word to", yabanci="The foreign word", tr="The translation")
@app_commands.default_permissions(administrator=True)
async def cmd_add_word(interaction: discord.Interaction, dil: str, yabanci: str, tr: str): await cmd_ekle(interaction, dil, yabanci, tr)

# --- SORU SORMA VE CEVAP KONTROLÜ ---
async def siradaki_soruyu_sor(kanal, kullanici):
    oturum = aktif_oturumlar[kullanici.id]
    oturum["ipucu_kullandi"] = False 
    
    if oturum.get("mod") == "hata_testi":
        kelimeler = oturum["ozel_kutuphane"]
        dil_gosterim = "Hata"
    else:
        dil_dosya = oturum["dil"]
        dil_gosterim = dil_cevir(dil_dosya) 
        kelimeler = kelimeleri_yukle(dil_dosya)
        
    secilen = random.choice(kelimeler)
    oturum["secilen_kelime_objesi"] = secilen 
    mode = random.randint(0, 1)

    if mode == 0:
        oturum["sorulan"] = secilen["yabanci"]
        oturum["beklenen_cevap"] = secilen["tr"]
        ipucu = msg("soru_tr")
        cevap_anahtari = "tr"
    else:
        oturum["sorulan"] = secilen["tr"]
        oturum["beklenen_cevap"] = secilen["yabanci"]
        ipucu = msg("soru_yabanci", dil=dil_gosterim)
        cevap_anahtari = "yabanci"

    if oturum.get("mod") == "quiz":
        digerleri = random.sample([k for k in kelimeler if k != secilen], min(3, len(kelimeler)-1))
        secenekler = [secilen[cevap_anahtari]] + [k[cevap_anahtari] for k in digerleri]
        random.shuffle(secenekler) 
        view = QuizView(kanal, kullanici, oturum["beklenen_cevap"], secenekler)
        await kanal.send(f"❓ **{oturum['sorulan']}** {ipucu}", view=view)
    else:
        oturum["beklenen_cevap"] = oturum["beklenen_cevap"].lower()
        await kanal.send(f"❓ **{oturum['sorulan']}** {ipucu}")

@bot.event
async def on_message(message):
    if message.author == bot.user:
        return

    if message.author.id in aktif_oturumlar and message.channel.id == calisma_kanali_id:
        oturum = aktif_oturumlar[message.author.id]
        
        if oturum.get("mod") == "quiz":
            return
            
        kullanici_cevabi = message.content.strip().lower()
        oturum["toplam"] += 1
        
        if kullanici_cevabi == oturum["beklenen_cevap"]:
            oturum["dogru"] += 1
            await message.add_reaction("✅") 
            kazanilan_xp = 5 if oturum["ipucu_kullandi"] else 10
            await xp_islemleri(message.channel, message.author, kazanilan_xp)
        else:
            oturum["yanlis"] += 1
            hata_kaydet(message.author.id, oturum["secilen_kelime_objesi"])
            await message.channel.send(msg("yanlis", cevap=oturum['beklenen_cevap']))

        await siradaki_soruyu_sor(message.channel, message.author)

TOKEN = os.getenv("DISCORD_TOKEN")
if TOKEN is None:
    print("❌ HATA: .env dosyasında DISCORD_TOKEN bulunamadı!")
else:
    bot.run(TOKEN)