#!/usr/bin/env python3
"""
Personal Coach Agent
Günlük kilonuzu girin → Claude sizin için öğün & egzersiz planı üretir → Notion'a kaydeder.

Kullanım:
    python coach.py --kilo 97
    python coach.py --kilo 97 --not "Dün bacak yorgunluğu vardı"
"""

import argparse
import os
import sys
from datetime import date, datetime

import anthropic
from dotenv import load_dotenv
from notion_client import Client as NotionClient

load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), ".env"))

# ---------------------------------------------------------------------------
# Konfigürasyon
# ---------------------------------------------------------------------------

ANTHROPIC_API_KEY   = os.getenv("ANTHROPIC_API_KEY", "")
NOTION_TOKEN        = os.getenv("NOTION_TOKEN", "")
NOTION_DATABASE_ID  = os.getenv("NOTION_DATABASE_ID", "")

BOY_CM              = os.getenv("BOY_CM", "175")
YAS                 = os.getenv("YAS", "28")
CINSIYET            = os.getenv("CINSIYET", "belirtilmedi")
HEDEF               = os.getenv("HEDEF", "form_koru")
AKTIVITE_SEVIYESI   = os.getenv("AKTIVITE_SEVIYESI", "orta")

MODEL               = "claude-sonnet-4-6"


def validate_env() -> None:
    missing = []
    if not ANTHROPIC_API_KEY:
        missing.append("ANTHROPIC_API_KEY")
    if not NOTION_TOKEN:
        missing.append("NOTION_TOKEN")
    if not NOTION_DATABASE_ID:
        missing.append("NOTION_DATABASE_ID")
    if missing:
        print(f"[HATA] .env dosyasında şu değişkenler eksik: {', '.join(missing)}")
        print("       .env.example dosyasını kopyalayıp doldurun.")
        sys.exit(1)


# ---------------------------------------------------------------------------
# Plan üretimi — Claude API (streaming + prompt cache)
# ---------------------------------------------------------------------------

SISTEM_PROMPTU = """\
Sen samimi, motive edici bir kişisel koçsun. \
Kullanıcının günlük verisine göre sade, anlaşılır ve uygulanabilir bir günlük plan hazırlarsın.

Kesin kurallar:
- Çıktı yalnızca Markdown olsun.
- HİÇBİR formül, hesaplama adımı, BMR/TDEE açıklaması, makro tablo yazma.
- Teknik jargon yok. Sıradan bir insan okuyup anında uygulayabilmeli.
- Her öğün için sadece ne yiyeceğini yaz, miktar belirt, kalori sayısı yazma.
- Egzersiz bölümünde sadece saat ve ne yapılacağı olsun; set/tekrar varsa yaz ama kısa tut.
- Su bölümünde günlük hedef litre ve ne zaman içileceği olsun.
- Pozitif, teşvik edici bir dil kullan. Kısa cümleler.
- Boş satır ve gereksiz tekrar olmasın.
"""

PLAN_SABLONU = """\
Aşağıdaki kişi için bugünün planını hazırla:

Kilo: {kilo} kg | Boy: {boy} cm | Yaş: {yas} | Cinsiyet: {cinsiyet}
Hedef: {hedef} | Aktivite seviyesi: {aktivite}
Tarih: {tarih}
{ek_not}

Planı tam olarak bu yapıda yaz, başka bölüm ekleme:

## 👤 Bugünün Profili
## 🍽️ Yemek Planı
### ☀️ Kahvaltı — 07:00
### 🥗 Öğle — 12:30
### 🌙 Akşam — 19:00
### 🍎 Ara Öğünler
## 🏃 Spor Programı
## 💧 Su
"""


def plan_uret(kilo: float, ek_not: str = "") -> str:
    """Claude API ile günlük plan üretir (streaming)."""
    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

    tarih_str  = date.today().strftime("%d %B %Y, %A")
    not_satiri = f"- **Not:** {ek_not}" if ek_not else ""

    kullanici_mesaji = PLAN_SABLONU.format(
        tarih    = tarih_str,
        kilo     = kilo,
        boy      = BOY_CM,
        yas      = YAS,
        cinsiyet = CINSIYET,
        hedef    = HEDEF.replace("_", " "),
        aktivite = AKTIVITE_SEVIYESI,
        ek_not   = not_satiri,
    )

    print("⏳  Claude planı hazırlıyor", end="", flush=True)

    plan_parcalari = []

    with client.messages.stream(
        model     = MODEL,
        max_tokens= 2048,
        system    = [
            {
                "type": "text",
                "text": SISTEM_PROMPTU,
                "cache_control": {"type": "ephemeral"},   # prompt cache
            }
        ],
        messages  = [{"role": "user", "content": kullanici_mesaji}],
    ) as stream:
        for metin in stream.text_stream:
            plan_parcalari.append(metin)
            print(".", end="", flush=True)

    print(" ✅\n")
    return "".join(plan_parcalari)


# ---------------------------------------------------------------------------
# Notion'a kayıt
# ---------------------------------------------------------------------------

def markdown_to_notion_blocks(md: str) -> list[dict]:
    """
    Basit Markdown → Notion block dönüştürücü.
    Desteklenen: ## başlık, - madde, --- ayırıcı, düz paragraf, tablo satırı.
    """
    blocks: list[dict] = []

    for satir in md.splitlines():
        stripped = satir.strip()

        if not stripped:
            continue

        # --- ayırıcı
        if stripped.startswith("---"):
            blocks.append({"object": "block", "type": "divider", "divider": {}})
            continue

        # ## Başlık 2
        if stripped.startswith("## "):
            metin = stripped[3:]
            blocks.append({
                "object": "block",
                "type":   "heading_2",
                "heading_2": {"rich_text": [{"type": "text", "text": {"content": metin}}]},
            })
            continue

        # ### Başlık 3
        if stripped.startswith("### "):
            metin = stripped[4:]
            blocks.append({
                "object": "block",
                "type":   "heading_3",
                "heading_3": {"rich_text": [{"type": "text", "text": {"content": metin}}]},
            })
            continue

        # - madde
        if stripped.startswith("- ") or stripped.startswith("* "):
            metin = stripped[2:]
            blocks.append({
                "object": "block",
                "type":   "bulleted_list_item",
                "bulleted_list_item": {"rich_text": [{"type": "text", "text": {"content": metin}}]},
            })
            continue

        # Tablo satırı (| col | col |) → kod bloğu olarak göster
        if stripped.startswith("|"):
            blocks.append({
                "object": "block",
                "type":   "code",
                "code": {
                    "rich_text": [{"type": "text", "text": {"content": satir}}],
                    "language":  "plain text",
                },
            })
            continue

        # Düz paragraf
        blocks.append({
            "object": "block",
            "type":   "paragraph",
            "paragraph": {"rich_text": [{"type": "text", "text": {"content": stripped}}]},
        })

    return blocks


def notion_a_kaydet(kilo: float, plan_md: str) -> str:
    """Notion database'e yeni bir sayfa ekler; sayfa URL'sini döndürür."""
    notion = NotionClient(auth=NOTION_TOKEN)

    bugun       = date.today().isoformat()
    sayfa_basligi = f"🏋️ {bugun} — {kilo} kg"

    # Notion API'si tek seferde max 100 blok kabul eder; dilimlere böl
    tum_bloklar = markdown_to_notion_blocks(plan_md)
    ilk_bloklar = tum_bloklar[:100]

    print("📤  Notion'a kaydediliyor...", end="", flush=True)

    # Title property adını bul: önce database schema'dan dene, bulamazsan sırayla dene
    title_prop = "Name"
    try:
        db_meta = notion.databases.retrieve(database_id=NOTION_DATABASE_ID)
        if "properties" in db_meta:
            title_prop = next(
                (ad for ad, prop in db_meta["properties"].items() if prop["type"] == "title"),
                "Name"
            )
    except Exception:
        pass

    # Olası title property adlarını sırayla dene
    adaylar = [title_prop, "Name", "İsim", "Başlık", "Title", "Ad"]
    yanit = None
    for aday in adaylar:
        try:
            yanit = notion.pages.create(
                parent     = {"database_id": NOTION_DATABASE_ID},
                properties = {
                    aday: {
                        "title": [{"type": "text", "text": {"content": sayfa_basligi}}]
                    },
                },
                children   = ilk_bloklar,
            )
            break
        except Exception as e:
            if "not a property" in str(e) or "does not exist" in str(e):
                continue
            raise

    if yanit is None:
        # Hiçbir property adı işe yaramadıysa properties olmadan kaydet
        yanit = notion.pages.create(
            parent   = {"database_id": NOTION_DATABASE_ID},
            children = ilk_bloklar,
        )

    sayfa_id = yanit["id"]

    # Kalan blokları parça parça ekle
    for i in range(100, len(tum_bloklar), 100):
        dilim = tum_bloklar[i:i + 100]
        notion.blocks.children.append(block_id=sayfa_id, children=dilim)

    sayfa_url = yanit.get("url", "")
    print(f" ✅\n🔗  {sayfa_url}\n")
    return sayfa_url


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Personal Coach — günlük kilo → öğün & egzersiz planı → Notion"
    )
    parser.add_argument(
        "--kilo", "-k",
        type    = float,
        required= True,
        help    = "Sabah ölçüm kilonuz (kg), örn: 78.5",
    )
    parser.add_argument(
        "--not", "-n",
        dest    = "ek_not",
        type    = str,
        default = "",
        help    = "Güne özel not (isteğe bağlı), örn: 'Dün bacak yorgunluğu vardı'",
    )
    parser.add_argument(
        "--sadece-plan",
        action  = "store_true",
        help    = "Planı terminale yazdır, Notion'a kaydetme",
    )

    args = parser.parse_args()
    validate_env()

    print(f"\n🏃 Personal Coach başlatıldı — {date.today()} | Kilo: {args.kilo} kg\n")

    plan = plan_uret(args.kilo, args.ek_not)

    # Her zaman terminale de yaz
    print("=" * 70)
    print(plan)
    print("=" * 70 + "\n")

    if not args.sadece_plan:
        notion_a_kaydet(args.kilo, plan)


if __name__ == "__main__":
    main()
