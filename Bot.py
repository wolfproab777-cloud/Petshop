import asyncio
import json
import os
import threading
import uuid
from flask import Flask, jsonify, request, send_file
from flask_cors import CORS
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
)

# ====== SOZLAMALAR ======
BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
ADMIN_ID = int(os.environ.get("ADMIN_ID", "0"))
ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "").lstrip("@")
DATA_FILE = "pets.json"
ORDERS_FILE = "orders.json"
# ========================

# Bozor narxlari (1 kg uchun taxminiy asosiy narx — so'mda)
MARKET_BASE_PRICES = {
    "mimic octopus": 18000,
    "butterfly": 22000,
    "headless horseman": 13500,
    "capybara": 5400,
    "orca": 25000,
    "swan": 1800,
    "dragonfly": 10500,
    "reindeer": 1900,
    "new year's dragon": 18000,
    "ostrich": 3000,
    "brontosaurus": 15000,
    "t-rex": 13000,
    "triceratops": 3250,
    "phoenix": 12000,
    "yeti": 3000,
    "griffin": 11000,
    "elephant": 5500,
    "reaper": 11000,
    "french fry ferret": 8000,
    "rhino": 3000,
    "ruby squid": 5000,
    "mizuchi": 5000,
    "moon cat": 5000,
    "night owl": 4000,
    "seal": 4000,
    "nihonzaru": 4000,
    "bald eagle": 4000,
    "pachycephalosaurus": 3000,
    "sea otter": 2000,
    "cocoa cat": 2000,
    "woody": 1000,
}

DEFAULT_PETS = [
    {"id": 1, "name": "Mimic Octopus", "weights": [61.53, 10.53, 122.21], "category": "Yuqori / Titanic & Huge", "total": 111000, "filterTags": ["top", "huge"]},
    {"id": 2, "name": "Butterfly", "weights": [1.77, 0.91, 2.51], "category": "Yuqori", "total": 66000, "filterTags": ["top"]},
    {"id": 3, "name": "Headless Horseman", "weights": [1.45, 2.06], "category": "Yuqori", "total": 27000, "filterTags": ["top"]},
    {"id": 4, "name": "Capybara", "weights": [7.36, 6.61, 5.06, 5.40, 6.63], "category": "O'rta", "total": 27000, "filterTags": ["mid"]},
    {"id": 5, "name": "Orca", "weights": [180.16], "category": "Titanic", "total": 25000, "filterTags": ["huge", "top"]},
    {"id": 6, "name": "Swan", "weights": [4.32, 5.25, 4.47, 1.83, 7.00, 4.53, 8.79, 7.82, 8.02, 6.20, 6.65, 10.98], "category": "Bulk", "total": 22000, "filterTags": ["bulk"]},
    {"id": 7, "name": "Dragonfly", "weights": [2.30, 2.22], "category": "Yuqori", "total": 21000, "filterTags": ["top"]},
    {"id": 8, "name": "Reindeer", "weights": [5.55, 4.57, 2.67, 2.18, 10.81, 2.15, 1.55, 2.19, 2.07, 5.05, 1.47], "category": "Bulk", "total": 21000, "filterTags": ["bulk"]},
]

def load_json(path, fallback):
    if not os.path.exists(path):
        with open(path, "w", encoding="utf-8") as f:
            json.dump(fallback, f, ensure_ascii=False, indent=2)
        return fallback
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def calc_auto_price(pet_name: str, weight: float) -> int:
    """Bozor narxiga qarab avtomatik narx hisoblash (so'm)."""
    base = MARKET_BASE_PRICES.get(pet_name.strip().lower(), 5000)
    # Vazn oshgani sari multiplikator
    if weight >= 100:
        mult = 2.8
    elif weight >= 50:
        mult = 2.0
    elif weight >= 20:
        mult = 1.5
    elif weight >= 10:
        mult = 1.2
    else:
        mult = 1.0
    return int(round((base * mult) / 500) * 500)

def format_som(n: int) -> str:
    return f"{n:,}".replace(",", " ") + " so'm"

# ================= FLASK API =================
app = Flask(__name__)
CORS(app)

@app.route("/")
def index():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    candidates = [
        os.path.join(base_dir, "index.html"),
        os.path.join(base_dir, "Index.html"),
        os.path.join(os.getcwd(), "index.html"),
        os.path.join(os.getcwd(), "Index.html"),
    ]
    for path in candidates:
        if os.path.exists(path):
            return send_file(path)
    return f"index.html topilmadi! base_dir={base_dir}, files={os.listdir(base_dir)}"
    
@app.route("/api/pets", methods=["GET"])
def api_get_pets():
    pets = load_json(DATA_FILE, DEFAULT_PETS)
    return jsonify(pets)

@app.route("/api/order", methods=["POST"])
def api_create_order():
    """Sayt lot bosganda shu endpointga yuboradi va order_id oladi."""
    body = request.get_json(force=True)
    items = body.get("items", [])
    if not items:
        return jsonify({"error": "Lot bo'sh"}), 400

    orders = load_json(ORDERS_FILE, {})
    order_id = uuid.uuid4().hex[:8]
    total = sum(int(i["price"]) for i in items)

    orders[order_id] = {
        "id": order_id,
        "items": items,
        "total": total,
        "user_id": None,
        "status": "pending",
    }
    save_json(ORDERS_FILE, orders)
    return jsonify({"order_id": order_id})

# ================= TELEGRAM BOT =================
async def start_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    args = context.args
    if args and args[0].startswith("lot_"):
        order_id = args[0].replace("lot_", "").strip()
        orders = load_json(ORDERS_FILE, {})
        order = orders.get(order_id)

        if not order:
            await update.message.reply_text("❌ Bu lot topilmadi yoki muddati o‘tgan.")
            return

        order["user_id"] = update.effective_user.id
        orders[order_id] = order
        save_json(ORDERS_FILE, orders)

        lines = ["🛒 <b>Sizning lotingiz:</b>\n"]
        for it in order["items"]:
            lines.append(f"• {it['name']} — {it['weight']} kg ({format_som(it['price'])})")
        lines.append(f"\n💰 <b>Jami: {format_som(order['total'])}</b>")

        kb = [
            [InlineKeyboardButton("💳 To‘lash (Adminga yozish)", callback_data=f"pay:{order_id}")],
        ]
        await update.message.reply_text(
            "\n".join(lines),
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup(kb),
        )
        return

    await update.message.reply_text(
        "Salom! Saytdan lot tanlab botga o‘ting.\n"
        "Admin uchun pet qo‘shish: <code>/add PetNomi kg</code>\n"
        "Masalan: <code>/add Mimic Octopus 45.5</code>",
        parse_mode="HTML",
    )

async def add_pet_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin: /add PetNomi kg"""
    if update.effective_user.id != ADMIN_ID:
        await update.message.reply_text("⛔ Bu buyruq faqat admin uchun.")
        return

    if len(context.args) < 2:
        await update.message.reply_text(
            "Ishlatish: <code>/add PetNomi kg</code>\nMasalan: <code>/add Kitsune 18.5</code>",
            parse_mode="HTML",
        )
        return

    try:
        weight = float(context.args[-1].replace(",", "."))
    except ValueError:
        await update.message.reply_text("❌ Oxirgi qiymat vazn (kg) raqami bo‘lishi kerak.")
        return

    pet_name = " ".join(context.args[:-1]).strip()
    auto_price = calc_auto_price(pet_name, weight)

    pets = load_json(DATA_FILE, DEFAULT_PETS)
    existing = next((p for p in pets if p["name"].lower() == pet_name.lower()), None)

    if existing:
        existing["weights"].append(weight)
        existing["total"] = int(existing.get("total", 0)) + auto_price
        if weight >= 20 and "huge" not in existing.get("filterTags", []):
            existing.setdefault("filterTags", []).append("huge")
        save_json(DATA_FILE, pets)
        await update.message.reply_text(
            f"✅ <b>{existing['name']}</b> ga yangi vazn qo‘shildi!\n"
            f"➕ {weight} kg (bozor narxi: +{format_som(auto_price)})\n"
            f"📊 Yangi jami: {format_som(existing['total'])}",
            parse_mode="HTML",
        )
    else:
        next_id = max((p["id"] for p in pets), default=0) + 1
        tags = ["huge", "top"] if weight >= 20 else ["mid"]
        category = "Titanic / Huge" if weight >= 20 else "O'rta"
        new_pet = {
            "id": next_id,
            "name": pet_name,
            "weights": [weight],
            "category": category,
            "total": auto_price,
            "filterTags": tags,
        }
        pets.insert(0, new_pet)
        save_json(DATA_FILE, pets)
        await update.message.reply_text(
            f"🆕 Yangi pet qo‘shildi!\n"
            f"🐾 <b>{pet_name}</b> — {weight} kg\n"
            f"💰 Avto bozor narxi: {format_som(auto_price)}",
            parse_mode="HTML",
        )

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data

    # 1. User "To'lash" tugmasini bosganda
    if data.startswith("pay:"):
        order_id = data.split(":", 1)[1]
        orders = load_json(ORDERS_FILE, {})
        order = orders.get(order_id)
        if not order:
            await query.edit_message_text("❌ Lot topilmadi.")
            return

        user = update.effective_user
        items_text = "\n".join(
            f"• {i['name']} — {i['weight']} kg ({format_som(i['price'])})"
            for i in order["items"]
        )

        # Userga admin Telegram havolasi
        user_kb = [[InlineKeyboardButton("👤 Adminga yozish", url=f"https://t.me/{ADMIN_USERNAME}")]]
        await query.edit_message_text(
            f"💳 <b>To‘lov uchun adminga yozing:</b>\n\n{items_text}\n\n"
            f"💰 Jami: <b>{format_som(order['total'])}</b>\n"
            f"🆔 Lot: <code>#{order_id}</code>",
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup(user_kb),
        )

        # Adminga "Ha / Yo'q" tugmalari bilan xabar
        admin_kb = [[
            InlineKeyboardButton("✅ Ha, to‘landi", callback_data=f"confirm:{order_id}"),
            InlineKeyboardButton("❌ Yo‘q, rad etish", callback_data=f"reject:{order_id}"),
        ]]
        await context.bot.send_message(
            chat_id=ADMIN_ID,
            text=(
                f"🔔 <b>Yangi buyurtma #{order_id}</b>\n"
                f"👤 Xaridor: {user.full_name} (@{user.username or 'yo‘q'})\n\n"
                f"{items_text}\n\n"
                f"💰 Jami: <b>{format_som(order['total'])}</b>\n\n"
                f"❓ <b>Tovar to‘landimi?</b>"
            ),
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup(admin_kb),
        )

    # 2. Admin "Ha" tugmasini bosganda -> Saytdan o'chirish
    elif data.startswith("confirm:"):
        if update.effective_user.id != ADMIN_ID:
            return
        order_id = data.split(":", 1)[1]
        orders = load_json(ORDERS_FILE, {})
        order = orders.get(order_id)
        if not order or order["status"] != "pending":
            await query.edit_message_text("Bu buyurtma allaqachon ko‘rib chiqilgan.")
            return

        pets = load_json(DATA_FILE, DEFAULT_PETS)
        for item in order["items"]:
            pet = next((p for p in pets if p["id"] == item["petId"]), None)
            if pet:
                # Mos vaznni o'chirish
                w_target = float(item["weight"])
                for idx, w in enumerate(pet["weights"]):
                    if abs(float(w) - w_target) < 0.01:
                        pet["weights"].pop(idx)
                        pet["total"] = max(0, int(pet["total"]) - int(item["price"]))
                        break
                if not pet["weights"]:
                    pets.remove(pet)

        save_json(DATA_FILE, pets)
        order["status"] = "confirmed"
        save_json(ORDERS_FILE, orders)

        await query.edit_message_text(f"✅ Buyurtma #{order_id} tasdiqlandi! Tovar saytdan o‘chirildi.")
        if order.get("user_id"):
            await context.bot.send_message(
                chat_id=order["user_id"],
                text=f"✅ Buyurtmangiz (#{order_id}) tasdiqlandi! Rahmat!",
            )

    # 3. Admin "Yo'q" tugmasini bosganda -> Tovar turaveradi, userga rad etildi
    elif data.startswith("reject:"):
        if update.effective_user.id != ADMIN_ID:
            return
        order_id = data.split(":", 1)[1]
        orders = load_json(ORDERS_FILE, {})
        order = orders.get(order_id)
        if not order or order["status"] != "pending":
            await query.edit_message_text("Bu buyurtma allaqachon ko‘rib chiqilgan.")
            return

        order["status"] = "rejected"
        save_json(ORDERS_FILE, orders)

        await query.edit_message_text(f"❌ Buyurtma #{order_id} rad etildi. Tovar saytda qoldi.")
        if order.get("user_id"):
            await context.bot.send_message(
                chat_id=order["user_id"],
                text="❌ Tovar rad etildi.",
            )

def run_flask():
    app.run(host="0.0.0.0", port=5000, debug=False, use_reloader=False)

def main():
    # Flaskni alohida thread'da ishga tushiramiz
    threading.Thread(target=run_flask, daemon=True).start()

    tg_app = Application.builder().token(BOT_TOKEN).build()
    tg_app.add_handler(CommandHandler("start", start_cmd))
    tg_app.add_handler(CommandHandler("add", add_pet_cmd))
    tg_app.add_handler(CallbackQueryHandler(button_handler))

    print("Bot va Sayt API (http://localhost:5000) ishga tushdi!")
    tg_app.run_polling()

if __name__ == "__main__":
    main()
