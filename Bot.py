import json
import os
import threading
import uuid
import requests
from flask import Flask, jsonify, request, send_file
from flask_cors import CORS
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
)

# ====== SOZLAMALAR (Render Environment Variables) ======
BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
ADMIN_ID = int(os.environ.get("ADMIN_ID", "0"))
ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "").lstrip("@").strip()
SITE_URL = os.environ.get("SITE_URL", "https://genbloxrb.onrender.com").rstrip("/")

FIREBASE_DB_URL = os.environ.get("FIREBASE_DB_URL", "").rstrip("/")
FIREBASE_AUTH = os.environ.get("FIREBASE_AUTH", "").strip()

DATA_FILE = "pets.json"
ORDERS_FILE = "orders.json"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# ========================================================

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
    {"id": 9, "name": "New Year's Dragon", "weights": [1.97], "category": "Yuqori", "total": 18000, "filterTags": ["top"]},
    {"id": 10, "name": "Ostrich", "weights": [5.22, 5.06, 4.81, 4.76, 1.64], "category": "O'rta", "total": 15000, "filterTags": ["mid"]},
    {"id": 11, "name": "Brontosaurus", "weights": [3.89], "category": "Yuqori", "total": 15000, "filterTags": ["top"]},
    {"id": 12, "name": "T-Rex", "weights": [6.23], "category": "Yuqori", "total": 13000, "filterTags": ["top"]},
    {"id": 13, "name": "Triceratops", "weights": [7.33, 10.10, 7.24, 6.82], "category": "O'rta", "total": 13000, "filterTags": ["mid"]},
    {"id": 14, "name": "Phoenix", "weights": [4.06], "category": "Yuqori", "total": 12000, "filterTags": ["top"]},
    {"id": 15, "name": "Yeti", "weights": [4.30, 1.23, 1.73, 1.95], "category": "O'rta", "total": 12000, "filterTags": ["mid"]},
    {"id": 16, "name": "Griffin", "weights": [2.17], "category": "Yuqori", "total": 11000, "filterTags": ["top"]},
    {"id": 17, "name": "Elephant", "weights": [6.85, 3.62], "category": "O'rta", "total": 11000, "filterTags": ["mid"]},
    {"id": 18, "name": "Reaper", "weights": [8.31], "category": "Yuqori", "total": 11000, "filterTags": ["top"]},
    {"id": 19, "name": "French Fry Ferret", "weights": [4.73], "category": "O'rta", "total": 8000, "filterTags": ["mid"]},
    {"id": 20, "name": "Rhino", "weights": [7.60, 6.32], "category": "O'rta", "total": 6000, "filterTags": ["mid"]},
    {"id": 21, "name": "Ruby Squid", "weights": [5.75], "category": "O'rta", "total": 5000, "filterTags": ["mid"]},
    {"id": 22, "name": "Mizuchi", "weights": [2.11], "category": "O'rta", "total": 5000, "filterTags": ["mid"]},
    {"id": 23, "name": "Moon Cat", "weights": [1.88], "category": "O'rta", "total": 5000, "filterTags": ["mid"]},
    {"id": 24, "name": "Night Owl", "weights": [5.10], "category": "O'rta", "total": 4000, "filterTags": ["mid"]},
    {"id": 25, "name": "Seal", "weights": [7.92], "category": "O'rta", "total": 4000, "filterTags": ["mid"]},
    {"id": 26, "name": "Nihonzaru", "weights": [23.69], "category": "Semi-Huge", "total": 4000, "filterTags": ["huge", "mid"]},
    {"id": 27, "name": "Bald Eagle", "weights": [5.14], "category": "O'rta", "total": 4000, "filterTags": ["mid"]},
    {"id": 28, "name": "Pachycephalosaurus", "weights": [5.31], "category": "O'rta", "total": 3000, "filterTags": ["mid"]},
    {"id": 29, "name": "Sea Otter", "weights": [1.04], "category": "O'rta", "total": 2000, "filterTags": ["mid"]},
    {"id": 30, "name": "Cocoa Cat", "weights": [2.46], "category": "O'rta", "total": 2000, "filterTags": ["mid"]},
    {"id": 31, "name": "Woody", "weights": [4.00], "category": "Bulk", "total": 1000, "filterTags": ["bulk"]},
]

# ================= FIREBASE + FAYL BAZASI =================
def _fb_url(node: str) -> str:
    url = f"{FIREBASE_DB_URL}/{node}.json"
    return f"{url}?auth={FIREBASE_AUTH}" if FIREBASE_AUTH else url

def load_json(path: str, fallback):
    node = path.replace(".json", "")
    if FIREBASE_DB_URL:
        try:
            r = requests.get(_fb_url(node), timeout=10)
            if r.ok:
                data = r.json()
                if data is not None:
                    if node == "pets" and isinstance(data, dict):
                        data = [v for v in data.values() if v is not None]
                    return data
                save_json(path, fallback)
                return fallback
        except Exception as e:
            print("Firebase GET xato:", e)

    local_path = os.path.join(BASE_DIR, path)
    if not os.path.exists(local_path):
        with open(local_path, "w", encoding="utf-8") as f:
            json.dump(fallback, f, ensure_ascii=False, indent=2)
        return fallback
    with open(local_path, "r", encoding="utf-8") as f:
        return json.load(f)

def save_json(path: str, data):
    node = path.replace(".json", "")
    if FIREBASE_DB_URL:
        try:
            r = requests.put(_fb_url(node), json=data, timeout=10)
            if not r.ok:
                print("Firebase PUT xato:", r.status_code, r.text)
        except Exception as e:
            print("Firebase PUT xato:", e)

    local_path = os.path.join(BASE_DIR, path)
    with open(local_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def calc_auto_price(pet_name: str, weight: float) -> int:
    base = MARKET_BASE_PRICES.get(pet_name.strip().lower(), 5000)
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
    return f"{int(n):,}".replace(",", " ") + " so'm"

# ================= FLASK API =================
app = Flask(__name__)
CORS(app)

def _find_html_file():
    candidates = [
        os.path.join(BASE_DIR, "index.html"),
        os.path.join(BASE_DIR, "Index.html"),
        os.path.join(os.getcwd(), "index.html"),
        os.path.join(os.getcwd(), "Index.html"),
    ]
    for path in candidates:
        if os.path.exists(path):
            return path
    return None

@app.route("/")
def index():
    html_path = _find_html_file()
    if html_path:
        return send_file(html_path)
    return f"index.html topilmadi! base_dir={BASE_DIR}, files={os.listdir(BASE_DIR)}", 404

@app.route("/health")
def health():
    return "OK", 200

@app.route("/api/pets", methods=["GET"])
def api_get_pets():
    pets = load_json(DATA_FILE, DEFAULT_PETS)
    return jsonify(pets)

@app.route("/api/pets", methods=["POST"])
def api_add_pet():
    body = request.get_json(force=True) or {}
    name = str(body.get("name", "")).strip()
    try:
        weight = float(body.get("weight", 0))
        total = int(body.get("total", 0))
    except (TypeError, ValueError):
        return jsonify({"error": "Noto'g'ri qiymat"}), 400
    if not name or weight <= 0:
        return jsonify({"error": "Nom va vazn majburiy"}), 400

    category = str(body.get("category", "O'rta")).strip() or "O'rta"
    pets = load_json(DATA_FILE, DEFAULT_PETS)
    existing = next((p for p in pets if p["name"].lower() == name.lower()), None)
    if existing:
        existing.setdefault("weights", []).append(weight)
        existing["total"] = int(existing.get("total", 0)) + total
    else:
        next_id = max((int(p.get("id", 0)) for p in pets), default=0) + 1
        tags = ["huge", "top"] if weight >= 20 else ["mid"]
        pets.insert(0, {
            "id": next_id,
            "name": name,
            "weights": [weight],
            "category": category,
            "total": total,
            "filterTags": tags,
        })
    save_json(DATA_FILE, pets)
    return jsonify({"ok": True})

@app.route("/api/order", methods=["POST"])
def api_create_order():
    body = request.get_json(force=True) or {}
    items = body.get("items", [])
    if not items:
        return jsonify({"error": "Lot bo'sh"}), 400

    orders = load_json(ORDERS_FILE, {})
    if not isinstance(orders, dict):
        orders = {}

    order_id = uuid.uuid4().hex[:8]
    total = sum(int(i.get("price", 0)) for i in items)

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
        order_id = args[0].replace("lot_", "", 1).strip()
        orders = load_json(ORDERS_FILE, {})
        order = orders.get(order_id) if isinstance(orders, dict) else None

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

        kb = [[InlineKeyboardButton("💳 To‘lash", callback_data=f"pay:{order_id}")]]
        await update.message.reply_text(
            "\n".join(lines),
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup(kb),
        )
        return

    kb = [[InlineKeyboardButton("🌐 Saytga o‘tish", url=SITE_URL)]]
    await update.message.reply_text(
        "Salom! Saytdan lot tanlab botga o‘ting.\n\n"
        f"🔗 Sayt: {SITE_URL}\n"
        "📌 Buyruqlar:\n"
        "• /start — bosh menyu\n"
        "• /profil — profilingiz va buyurtmalar statistikasi",
        reply_markup=InlineKeyboardMarkup(kb),
    )

async def profil_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    orders = load_json(ORDERS_FILE, {})

    confirmed_orders = 0
    rejected_orders = 0
    confirmed_items = 0
    rejected_items = 0

    if isinstance(orders, dict):
        for order in orders.values():
            if not isinstance(order, dict):
                continue
            if order.get("user_id") != user.id:
                continue
            status = order.get("status")
            items_count = len(order.get("items") or [])
            if status == "confirmed":
                confirmed_orders += 1
                confirmed_items += items_count
            elif status == "rejected":
                rejected_orders += 1
                rejected_items += items_count

    text = (
        "👤 <b>Profil ma’lumotlari</b>\n\n"
        f"• Ism: <b>{user.full_name}</b>\n"
        f"• ID: <code>{user.id}</code>\n"
        f"• Tasdiqlangan tovarlar: <b>{confirmed_items} ta</b> ({confirmed_orders} ta lot)\n"
        f"• Rad etilgan tovarlar: <b>{rejected_items} ta</b> ({rejected_orders} ta lot)"
    )
    await update.message.reply_text(text, parse_mode="HTML")

async def admin_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        await update.message.reply_text("⛔ Bu buyruq faqat admin uchun.")
        return

    await update.message.reply_text(
        "🛠 <b>Admin buyruqlari:</b>\n"
        "• <code>/add PetNomi kg</code> — inventarga pet qo‘shish",
        parse_mode="HTML",
    )

async def add_pet_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        await update.message.reply_text("⛔ Bu buyruq faqat admin uchun.")
        return

    if len(context.args) < 2:
        await update.message.reply_text("Ishlatish: <code>/add PetNomi kg</code>", parse_mode="HTML")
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
        existing.setdefault("weights", []).append(weight)
        existing["total"] = int(existing.get("total", 0)) + auto_price
        save_json(DATA_FILE, pets)
        await update.message.reply_text(
            f"✅ <b>{existing['name']}</b> ga {weight} kg qo‘shildi! (+{format_som(auto_price)})",
            parse_mode="HTML",
        )
    else:
        next_id = max((int(p.get("id", 0)) for p in pets), default=0) + 1
        tags = ["huge", "top"] if weight >= 20 else ["mid"]
        pets.insert(0, {
            "id": next_id,
            "name": pet_name,
            "weights": [weight],
            "category": "Titanic / Huge" if weight >= 20 else "O'rta",
            "total": auto_price,
            "filterTags": tags,
        })
        save_json(DATA_FILE, pets)
        await update.message.reply_text(
            f"🆕 <b>{pet_name}</b> ({weight} kg) qo‘shildi — {format_som(auto_price)}",
            parse_mode="HTML",
        )

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data

    if data.startswith("pay:"):
        order_id = data.split(":", 1)[1]
        orders = load_json(ORDERS_FILE, {})
        order = orders.get(order_id) if isinstance(orders, dict) else None
        if not order:
            await query.edit_message_text("❌ Lot topilmadi.")
            return

        user = update.effective_user
        items_text = "\n".join(
            f"• {i['name']} — {i['weight']} kg ({format_som(i['price'])})"
            for i in order["items"]
        )

        buttons = []
        if ADMIN_USERNAME:
            buttons.append([InlineKeyboardButton("👤 Adminga yozish", url=f"https://t.me/{ADMIN_USERNAME}")])

        await query.edit_message_text(
            f"💳 <b>To‘lov uchun adminga yozing:</b>\n\n{items_text}\n\n"
            f"💰 Jami: <b>{format_som(order['total'])}</b>\n"
            f"🆔 Lot: <code>#{order_id}</code>",
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup(buttons) if buttons else None,
        )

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
                f"💰 Jami: <b>{format_som(order['total'])}</b>"
            ),
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup(admin_kb),
        )

    elif data.startswith("confirm:"):
        if update.effective_user.id != ADMIN_ID:
            return
        order_id = data.split(":", 1)[1]
        orders = load_json(ORDERS_FILE, {})
        order = orders.get(order_id) if isinstance(orders, dict) else None
        if not order or order.get("status") != "pending":
            await query.edit_message_text("Bu buyurtma allaqachon ko‘rib chiqilgan.")
            return

        pets = load_json(DATA_FILE, DEFAULT_PETS)
        for item in order["items"]:
            pet = next((p for p in pets if p["id"] == item.get("petId")), None)
            if pet:
                w_target = float(item["weight"])
                weights = pet.get("weights", [])
                for idx, w in enumerate(weights):
                    if abs(float(w) - w_target) < 0.01:
                        weights.pop(idx)
                        pet["total"] = max(0, int(pet.get("total", 0)) - int(item.get("price", 0)))
                        break
                if not weights:
                    pets.remove(pet)

        save_json(DATA_FILE, pets)
        order["status"] = "confirmed"
        save_json(ORDERS_FILE, orders)

        await query.edit_message_text(f"✅ Buyurtma #{order_id} tasdiqlandi.")
        if order.get("user_id"):
            await context.bot.send_message(chat_id=order["user_id"], text=f"✅ Buyurtmangiz (#{order_id}) tasdiqlandi!")

    elif data.startswith("reject:"):
        if update.effective_user.id != ADMIN_ID:
            return
        order_id = data.split(":", 1)[1]
        orders = load_json(ORDERS_FILE, {})
        order = orders.get(order_id) if isinstance(orders, dict) else None
        if not order or order.get("status") != "pending":
            await query.edit_message_text("Bu buyurtma allaqachon ko‘rib chiqilgan.")
            return

        order["status"] = "rejected"
        save_json(ORDERS_FILE, orders)

        await query.edit_message_text(f"❌ Buyurtma #{order_id} rad etildi.")
        if order.get("user_id"):
            await context.bot.send_message(chat_id=order["user_id"], text="❌ Tovar rad etildi.")

def run_flask():
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False, use_reloader=False)

def main():
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN Environment Variable kiritilmagan!")

    threading.Thread(target=run_flask, daemon=True).start()

    tg_app = Application.builder().token(BOT_TOKEN).build()
    tg_app.add_handler(CommandHandler("start", start_cmd))
    tg_app.add_handler(CommandHandler("profil", profil_cmd))
    tg_app.add_handler(CommandHandler("admin", admin_cmd))
    tg_app.add_handler(CommandHandler("add", add_pet_cmd))
    tg_app.add_handler(CallbackQueryHandler(button_handler))

    print("Bot va Flask API ishga tushdi!")
    tg_app.run_polling(drop_pending_updates=True)

if __name__ == "__main__":
    main()
