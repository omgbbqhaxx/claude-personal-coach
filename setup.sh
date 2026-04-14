#!/usr/bin/env bash
# Personal Coach — Kurulum & Yapılandırma

set -e

# Renkler
BOLD="\033[1m"
GREEN="\033[32m"
YELLOW="\033[33m"
CYAN="\033[36m"
RESET="\033[0m"

clear
echo ""
echo -e "${BOLD}╔══════════════════════════════════════╗${RESET}"
echo -e "${BOLD}║     🏋️   Personal Coach Kurulum      ║${RESET}"
echo -e "${BOLD}╚══════════════════════════════════════╝${RESET}"
echo ""

# ---------------------------------------------------------------------------
# 1. Python kontrolü
# ---------------------------------------------------------------------------
if ! command -v python3 &>/dev/null; then
    echo "[HATA] python3 bulunamadı. Lütfen https://python.org adresinden kurun."
    exit 1
fi

# ---------------------------------------------------------------------------
# 2. Sanal ortam & bağımlılıklar
# ---------------------------------------------------------------------------
echo -e "${CYAN}→ Sanal ortam hazırlanıyor...${RESET}"
if [ ! -d ".venv" ]; then
    python3 -m venv .venv
fi
source .venv/bin/activate
pip install -q --upgrade pip
pip install -q -r requirements.txt
echo -e "${GREEN}✓ Bağımlılıklar yüklendi.${RESET}"
echo ""

# ---------------------------------------------------------------------------
# 3. .env zaten varsa sadece test et, çıkma
# ---------------------------------------------------------------------------
if [ -f ".env" ]; then
    echo -e "${YELLOW}⚠  .env dosyası zaten mevcut.${RESET}"
    echo -n "   Yeniden yapılandırmak ister misin? (e/H): "
    read -r yeniden
    if [[ ! "$yeniden" =~ ^[Ee]$ ]]; then
        echo ""
        echo -e "${GREEN}✅  Kurulum tamamlandı! Kullanım:${RESET}"
        echo ""
        echo "   ./coach --kilo 78.5"
        echo "   ./coach --kilo 78.5 --not 'Dün az uyudum'"
        echo ""
        exit 0
    fi
fi

# ---------------------------------------------------------------------------
# 4. Zorunlu bilgiler
# ---------------------------------------------------------------------------
echo -e "${BOLD}─── API Anahtarları ───────────────────────────────${RESET}"
echo ""

echo -e "${CYAN}Anthropic API Key${RESET}"
echo "   → https://console.anthropic.com adresinden alın"
echo -n "   Yapıştırın: "
read -r ANTHROPIC_API_KEY
while [ -z "$ANTHROPIC_API_KEY" ]; do
    echo -n "   [Boş bırakılamaz] Tekrar girin: "
    read -r ANTHROPIC_API_KEY
done
echo ""

echo -e "${CYAN}Notion Integration Token${RESET}"
echo "   → https://www.notion.so/my-integrations → New integration"
echo -n "   Yapıştırın: "
read -r NOTION_TOKEN
while [ -z "$NOTION_TOKEN" ]; do
    echo -n "   [Boş bırakılamaz] Tekrar girin: "
    read -r NOTION_TOKEN
done
echo ""

echo -e "${CYAN}Notion Database ID${RESET}"
echo "   → Notion'da bir tam sayfa tablosu aç"
echo "   → Sağ üst ··· → Copy link"
echo "   → URL'deki uzun hex kısmı (notion.so/.../BURASI?v=...)"
echo -n "   Yapıştırın: "
read -r NOTION_DATABASE_ID
while [ -z "$NOTION_DATABASE_ID" ]; do
    echo -n "   [Boş bırakılamaz] Tekrar girin: "
    read -r NOTION_DATABASE_ID
done
echo ""

# ---------------------------------------------------------------------------
# 5. Kişisel bilgiler (opsiyonel)
# ---------------------------------------------------------------------------
echo -e "${BOLD}─── Kişisel Bilgiler (Enter = varsayılan) ─────────${RESET}"
echo ""

echo -n "   Boyunuz (cm) [175]: "
read -r BOY_CM
BOY_CM=${BOY_CM:-175}

echo -n "   Yaşınız [28]: "
read -r YAS
YAS=${YAS:-28}

echo -n "   Cinsiyetiniz (erkek/kadın) [erkek]: "
read -r CINSIYET
CINSIYET=${CINSIYET:-erkek}

echo ""
echo "   Hedefiniz:"
echo "     1) Kilo ver"
echo "     2) Kilo al"
echo "     3) Formu koru"
echo -n "   Seçin (1/2/3) [3]: "
read -r hedef_sec
case "$hedef_sec" in
    1) HEDEF="kilo_ver" ;;
    2) HEDEF="kilo_al"  ;;
    *)  HEDEF="form_koru" ;;
esac

echo ""
echo "   Aktivite seviyeniz:"
echo "     1) Düşük  (masa başı, haftada 0–1 spor)"
echo "     2) Orta   (haftada 2–3 spor)"
echo "     3) Yüksek (haftada 4+ spor / fiziksel iş)"
echo -n "   Seçin (1/2/3) [2]: "
read -r aktivite_sec
case "$aktivite_sec" in
    1) AKTIVITE_SEVIYESI="dusuk"  ;;
    3) AKTIVITE_SEVIYESI="yuksek" ;;
    *)  AKTIVITE_SEVIYESI="orta"   ;;
esac
echo ""

# ---------------------------------------------------------------------------
# 6. .env dosyasını oluştur
# ---------------------------------------------------------------------------
cat > .env <<EOF
# Anthropic API
ANTHROPIC_API_KEY=${ANTHROPIC_API_KEY}

# Notion
NOTION_TOKEN=${NOTION_TOKEN}
NOTION_DATABASE_ID=${NOTION_DATABASE_ID}

# Kişisel bilgiler
BOY_CM=${BOY_CM}
YAS=${YAS}
CINSIYET=${CINSIYET}
HEDEF=${HEDEF}
AKTIVITE_SEVIYESI=${AKTIVITE_SEVIYESI}
EOF

echo -e "${GREEN}✓ .env dosyası oluşturuldu.${RESET}"
echo ""

# ---------------------------------------------------------------------------
# 7. Bağlantı testi
# ---------------------------------------------------------------------------
echo -e "${CYAN}→ API bağlantıları test ediliyor...${RESET}"

python3 - <<PYEOF
import sys, os
from dotenv import load_dotenv
load_dotenv(dotenv_path=os.path.join(os.path.dirname(os.path.abspath(".")), ".env"))
load_dotenv(dotenv_path=".env")

errors = []

# Anthropic testi
try:
    import anthropic
    client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
    client.models.list()
    print("  ✓ Anthropic API — OK")
except Exception as e:
    print(f"  ✗ Anthropic API — HATA: {e}")
    errors.append("anthropic")

# Notion testi
try:
    from notion_client import Client
    notion = Client(auth=os.getenv("NOTION_TOKEN"))
    notion.databases.retrieve(database_id=os.getenv("NOTION_DATABASE_ID"))
    print("  ✓ Notion API   — OK")
except Exception as e:
    print(f"  ✗ Notion API   — HATA: {e}")
    errors.append("notion")

if errors:
    print("")
    print("[UYARI] Bazı bağlantılar başarısız. .env dosyasını kontrol edin.")
    sys.exit(1)
PYEOF

echo ""
echo -e "${BOLD}╔══════════════════════════════════════╗${RESET}"
echo -e "${BOLD}║  ✅  Kurulum tamamlandı!             ║${RESET}"
echo -e "${BOLD}╚══════════════════════════════════════╝${RESET}"
echo ""
echo "  Sabah kilonuzu girerek başlayın:"
echo ""
echo -e "  ${GREEN}./coach --kilo 78.5${RESET}"
echo -e "  ${GREEN}./coach --kilo 78.5 --not 'Dün az uyudum'${RESET}"
echo ""
