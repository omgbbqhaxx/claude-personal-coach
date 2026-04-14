# 🏋️ Personal Coach Agent

Sabah kilonuzu girin → Claude o güne özel yemek ve spor planı üretir → Notion'a otomatik kaydeder.

---

## Örnek Çıktı

```
## 👤 Bugünün Profili
Merhaba! 97 kg'dan hedefe doğru sağlam bir adım atıyorsun...

## 🍽️ Yemek Planı
### ☀️ Kahvaltı — 07:00
- 3 haşlanmış yumurta
- 2 ince dilim tam buğday ekmeği
...

## 🏃 Spor Programı
- 18:00 — Tempolu yürüyüş: 35 dakika
- 18:40 — Squat 3×12, Şınav 3×10, Plank 3×20sn

## 💧 Su
Günlük hedef: 3 litre
...
```

---

## Kurulum

### 1. Gereksinimler

- Python 3.9+
- [Anthropic API anahtarı](https://console.anthropic.com) — ücretli, ~$5 kredi yeterli
- [Notion hesabı](https://notion.so) — ücretsiz

### 2. Setup scriptini çalıştır

```bash
bash setup.sh
```

Script şunları yapar:
1. Python sanal ortamını (`.venv`) kurar
2. Bağımlılıkları yükler
3. API anahtarlarını ve kişisel bilgilerini **sana sorarak** `.env` dosyasını oluşturur
4. Anthropic ve Notion bağlantılarını test eder

Setup sırasında şunlar sorulur:

| Soru | Zorunlu | Açıklama |
|---|---|---|
| Anthropic API Key | ✅ | console.anthropic.com → API Keys |
| Notion Token | ✅ | notion.so/my-integrations → New integration |
| Notion Database ID | ✅ | Aşağıya bakın |
| Boyunuz (cm) | Enter = 175 | Plan kalitesini artırır |
| Yaşınız | Enter = 28 | |
| Cinsiyet | Enter = erkek | |
| Hedef | Enter = form koru | kilo ver / kilo al / form koru |
| Aktivite seviyesi | Enter = orta | düşük / orta / yüksek |

---

## Notion Database Nasıl Kurulur?

1. Notion'da yeni bir sayfa aç
2. `/` yaz → **Table** seç → **Full page** olarak ekle
3. Sağ üst **···** → **Copy link** — URL'yi kopyala:
   ```
   https://www.notion.so/YOUR_WORKSPACE/BURASI_DATABASE_ID?v=...
   ```
   `?v=` den önceki hex kısmı Database ID'dir.
4. **Kritik adım:** Database sayfasında sağ üst **···** → **Connections** → integration'ınızı seçin (bu olmadan Notion'a yazılamaz)

---

## Kullanım

```bash
# Temel
./coach --kilo 78.5

# Güne özel not ile (plan buna göre uyarlanır)
./coach --kilo 78.5 --not "Dün az uyudum, hafif olsun"
./coach --kilo 78.5 --not "Bugün koşu yarışmam var"

# Sadece terminalde gör, Notion'a kaydetme
./coach --kilo 78.5 --sadece-plan
```

`source .venv/bin/activate` yapmaya gerek yok — `./coach` sanal ortamı otomatik aktive eder.

---

## Güvenlik

Gizli anahtarlarınız `.env` dosyasında saklanır. Bu dosya `.gitignore` ile git'ten hariç tutulmuştur — **asla commit edilmez.**

```
.env          ← sizin anahtarlarınız, git görmez
.env.example  ← boş şablon, git'e eklenebilir
```

Takıma paylaşmak veya başka bir cihazda kurmak için `.env.example` dosyasını doldurun ve `bash setup.sh` çalıştırın.

---

## Proje Yapısı

```
personal-coach/
├── coach           ← Çalıştırılabilir wrapper (./coach --kilo 78.5)
├── coach.py        ← Ana ajan — Claude API + Notion entegrasyonu
├── setup.sh        ← İnteraktif kurulum scripti
├── requirements.txt
├── .env.example    ← Şablon (anahtarlar boş)
├── .env            ← Sizin anahtarlarınız (.gitignore'da gizli)
├── .gitignore      ← .env ve .venv git'e gönderilmez
└── README.md
```

---

## Sorun Giderme

| Hata | Çözüm |
|---|---|
| `ModuleNotFoundError` | `bash setup.sh` tekrar çalıştırın |
| `credit balance is too low` | console.anthropic.com → Billing → kredi ekleyin |
| `is a page, not a database` | Notion'da tablo oluşturun (sayfa değil), Database ID'yi kullanın |
| `Name is not a property` | Database ID doğru ama integration bağlı değil → Connections'dan ekleyin |
| `AssertionError` (dotenv) | `./coach` kullanın, `python coach.py` değil |
