import os
import time
import json
import requests
from datetime import datetime

# ============================================================
# CONFIGURAÇÕES — personalize aqui
# ============================================================

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "8498728461:AAFUf3vU2QyGxqBuMCjEZ83oggCa6rvYxdg")

# Seu canal: https://t.me/Fhuntingtreasures
# O CHAT_ID normalmente começa com -100xxxxxxxxxx
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "1003314741609")

# Prefixo do link de afiliado Mercado Livre (100% pronto)
ML_AFFILIATE_PREFIX = (
    "https://www.mercadolivre.com.br/ofertas?"
    "matt_tool=14175293&matt_word=fhuntingtreasures&redirect="
)

# IDs dos produtos do Mercado Livre que deseja monitorar
PRODUCT_IDS = [
    "MLB123456789",   # troque pelos produtos que você quer monitorar
    "MLB987654321"
]

HISTORY_FILE = "ml_history.json"
MIN_DISCOUNT_PERCENT = 20  # % mínimo de desconto para enviar ao canal
SLEEP_SECONDS = 1800        # 30 min entre varreduras


# ============================================================
# FUNÇÕES AUXILIARES
# ============================================================

def load_history():
    if not os.path.exists(HISTORY_FILE):
        return {}
    with open(HISTORY_FILE, "r") as f:
        return json.load(f)


def save_history(hist):
    with open(HISTORY_FILE, "w") as f:
        json.dump(hist, f)


def fetch_ml_product(pid):
    url = f"https://api.mercadolibre.com/items/{pid}"
    r = requests.get(url)
    if r.status_code != 200:
        return None
    return r.json()


def send_telegram(text):
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": text,
        "parse_mode": "Markdown",
        "disable_web_page_preview": False
    }
    requests.post(url, json=payload)


def format_message(title, old_price, new_price, discount, link):
    return (
        f"🔥 *OFERTA MERCADO LIVRE!*\n"
        f"*{title}*\n\n"
        f"De ~~R$ {old_price:,.2f}~~ por *R$ {new_price:,.2f}* 😱\n"
        f"*Desconto*: {discount:.0f}%\n\n"
        f"👉 [Ver oferta]({link})\n\n"
        f"⚠️ Pode acabar a qualquer momento!"
    )


# ============================================================
# LOOP PRINCIPAL
# ============================================================

def main_loop():
    print("BOT DE PROMOÇÕES ML INICIADO…")
    history = load_history()

    while True:
        print(f"\n[{datetime.now()}] Varredura iniciada...")

        for pid in PRODUCT_IDS:
            try:
                data = fetch_ml_product(pid)
                if not data:
                    print(f"{pid}: falha ao consultar API.")
                    continue

                title = data.get("title", "Produto")
                current_price = data.get("price")

                if not current_price:
                    print(f"{pid}: sem preço.")
                    continue

                if pid not in history:
                    history[pid] = {"prices": []}

                prices = history[pid]["prices"]
                prices.append(current_price)

                if len(prices) > 200:
                    prices.pop(0)

                avg_price = sum(prices) / len(prices)
                discount = (avg_price - current_price) / avg_price * 100

                print(f"{pid}: atual R$ {current_price:.2f}, média R$ {avg_price:.2f}, desc {discount:.1f}%")

                if discount >= MIN_DISCOUNT_PERCENT:
                    link = f"{ML_AFFILIATE_PREFIX}https://mercadolivre.com.br/item/{pid}"
                    msg = format_message(title, avg_price, current_price, discount, link)
                    send_telegram(msg)
                    print(f"➡️ Enviado para o canal: {title}")

            except Exception as e:
                print(f"Erro no produto {pid}: {e}")

        save_history(history)
        print(f"Aguardando {SLEEP_SECONDS/60:.0f} min...")
        time.sleep(SLEEP_SECONDS)


if __name__ == "__main__":
    main_loop()
