from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ContextTypes,
    filters,
)
from datetime import datetime
import random
import json
import os

TOKEN ="8084510723:AAHk6ZUqk4rGvH0mojEVc5uWiEDnr2dQMDQ"
CHANNEL_LINK = "https://t.me/elitearners66"
CHANNEL_USERNAME = "@eliteearnersstockbotnews"
ADMIN_CHAT_ID = 1927811621
ORDERS_FILE = "orders.json"
STOCK_FILE = "stock.json"
CONFIG_FILE = "config.json"

order_mode_users = set()


def load_json_file(filename: str, default):
    if not os.path.exists(filename):
        return default
    try:
        with open(filename, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def save_json_file(filename: str, data) -> None:
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)


def load_orders() -> dict:
    return load_json_file(ORDERS_FILE, {})


def save_orders(orders: dict) -> None:
    save_json_file(ORDERS_FILE, orders)


def load_stock() -> dict:
    return load_json_file(STOCK_FILE, {})


def save_stock(stock: dict) -> None:
    save_json_file(STOCK_FILE, stock)


def load_config() -> dict:
    return load_json_file(CONFIG_FILE, {})


def save_config(config: dict) -> None:
    save_json_file(CONFIG_FILE, config)


orders = load_orders()
config = load_config()


def generate_order_id() -> str:
    while True:
        order_id = f"EE-{random.randint(100000, 999999)}"
        if order_id not in orders:
            return order_id


def format_stock_text() -> str:
    stock = load_stock()

    if not stock:
        return "Stock data is currently unavailable."

    lines = ["Current prepaid stock:\n"]

    for provider, data in stock.items():
        balance = float(data.get("balance", 0))
        cards = int(data.get("cards", 0))
        lines.append(f"{provider}: ${balance:,.2f} | {cards} Cards")

    lines.append("\nTo place an order, use the Order Request button.")

    return "\n".join(lines)


def get_command_parts(update: Update) -> list[str]:
    if not update.message or not update.message.text:
        return []
    return update.message.text.strip().split()


def get_order_id_from_command(update: Update) -> str | None:
    parts = get_command_parts(update)
    if len(parts) < 2:
        return None
    return parts[1].strip()


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    keyboard = [
        [InlineKeyboardButton("Available Stock", callback_data="stock")],
        [InlineKeyboardButton("Order Request", callback_data="order")],
        [InlineKeyboardButton("Services", callback_data="services")],
        [InlineKeyboardButton("Support", callback_data="support")],
        [InlineKeyboardButton("Main Channel", url=CHANNEL_LINK)],
    ]

    reply_markup = InlineKeyboardMarkup(keyboard)

    text = (
        "Welcome to Elite Earners Stock Bot.\n\n"
        "Use the menu below to browse stock, submit an order request, or contact support."
    )

    await update.message.reply_text(text, reply_markup=reply_markup)


async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()

    if query.data == "stock":
        text = format_stock_text()

    elif query.data == "order":
        user = query.from_user
        username = f"@{user.username}" if user.username else "No username"
        full_name = user.full_name
        user_id = user.id

        order_mode_users.add(user_id)

        admin_text = (
            "New order request started.\n\n"
            f"Name: {full_name}\n"
            f"Username: {username}\n"
            f"User ID: {user_id}"
        )

        await context.bot.send_message(chat_id=ADMIN_CHAT_ID, text=admin_text)

        text = (
            "Please send your order details now.\n\n"
            "Format:\n"
            "- provider name\n"
            "- amount or quantity\n"
            "- your Telegram username\n\n"
            "Example:\n"
            "MyPrepaidCenter\n"
            "$500 x 2\n"
            "@yourusername\n\n"
            "After you send one message, it will be forwarded to admin."
        )

    elif query.data == "services":
        text = (
            "Available sections:\n"
            "- Prepaid Visa / Mastercard Stock\n"
            "- Custom Requests\n"
            "- Order Support\n\n"
            "More services may be added over time."
        )

    elif query.data == "support":
        text = (
            "For support, send your message in this format:\n\n"
            "Issue:\n"
            "Order ID:\n"
            "Message:"
        )

    else:
        text = "Unknown option."

    await query.message.reply_text(text)


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "Available commands:\n"
        "/start - Open the main menu\n"
        "/help - Show available commands\n"
        "/myid - Show your chat ID\n"
        "/paid ORDER_ID - Mark payment received\n"
        "/done ORDER_ID - Mark order completed\n"
        "/cancel ORDER_ID - Mark order cancelled\n"
        "/orderlist - Show recent orders\n"
        "/orderinfo ORDER_ID - Show full order details\n"
        "/poststock - Post or update stock in channel\n"
        "/setbalance PROVIDER AMOUNT - Update provider balance\n"
        "/setcards PROVIDER COUNT - Update provider card count"
    )


async def myid(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(f"Your chat ID is: {update.effective_chat.id}")


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.message.text:
        return

    text = update.message.text

    if text.startswith("/"):
        return

    user = update.message.from_user
    user_id = user.id

    if user_id not in order_mode_users:
        return

    username = f"@{user.username}" if user.username else "No username"
    full_name = user.full_name
    order_id = generate_order_id()
    order_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    chat_id = update.effective_chat.id

    orders[order_id] = {
        "chat_id": chat_id,
        "name": full_name,
        "username": username,
        "user_id": user_id,
        "details": text,
        "time": order_time,
        "status": "new",
    }

    save_orders(orders)

    admin_text = (
        "New customer order received.\n\n"
        f"Order ID: {order_id}\n"
        f"Time: {order_time}\n"
        f"Status: new\n"
        f"Name: {full_name}\n"
        f"Username: {username}\n"
        f"User ID: {user_id}\n\n"
        f"Order Details:\n{text}"
    )

    await context.bot.send_message(chat_id=ADMIN_CHAT_ID, text=admin_text)

    order_mode_users.remove(user_id)

    await update.message.reply_text(
        f"Your order request has been received and forwarded to admin.\n\n"
        f"Order ID: {order_id}"
    )


async def paid_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.effective_chat.id != ADMIN_CHAT_ID:
        return

    order_id = get_order_id_from_command(update)
    if not order_id:
        await update.message.reply_text("Usage: /paid EE-123456")
        return

    if order_id not in orders:
        await update.message.reply_text("Order not found.")
        return

    customer_chat_id = orders[order_id]["chat_id"]
    orders[order_id]["status"] = "paid"
    save_orders(orders)

    await context.bot.send_message(
        chat_id=customer_chat_id,
        text=(
            f"Payment received for your order.\n\n"
            f"Order ID: {order_id}\n"
            f"Your order is now being processed."
        ),
    )

    await update.message.reply_text(f"Customer notified: payment received for {order_id}")


async def done_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.effective_chat.id != ADMIN_CHAT_ID:
        return

    order_id = get_order_id_from_command(update)
    if not order_id:
        await update.message.reply_text("Usage: /done EE-123456")
        return

    if order_id not in orders:
        await update.message.reply_text("Order not found.")
        return

    customer_chat_id = orders[order_id]["chat_id"]
    orders[order_id]["status"] = "done"
    save_orders(orders)

    await context.bot.send_message(
        chat_id=customer_chat_id,
        text=(
            f"Your order has been completed.\n\n"
            f"Order ID: {order_id}\n"
            f"Thank you for choosing Elite Earners."
        ),
    )

    await update.message.reply_text(f"Customer notified: order completed for {order_id}")


async def cancel_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.effective_chat.id != ADMIN_CHAT_ID:
        return

    order_id = get_order_id_from_command(update)
    if not order_id:
        await update.message.reply_text("Usage: /cancel EE-123456")
        return

    if order_id not in orders:
        await update.message.reply_text("Order not found.")
        return

    customer_chat_id = orders[order_id]["chat_id"]
    orders[order_id]["status"] = "cancelled"
    save_orders(orders)

    await context.bot.send_message(
        chat_id=customer_chat_id,
        text=(
            f"Your order has been cancelled.\n\n"
            f"Order ID: {order_id}\n"
            f"Please contact support if you need more information."
        ),
    )

    await update.message.reply_text(f"Customer notified: order cancelled for {order_id}")


async def orderlist_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.effective_chat.id != ADMIN_CHAT_ID:
        return

    if not orders:
        await update.message.reply_text("No orders found.")
        return

    items = list(orders.items())[-10:]
    lines = ["Recent orders:\n"]

    for order_id, data in reversed(items):
        status = data.get("status", "unknown")
        name = data.get("name", "Unknown")
        order_time = data.get("time", "Unknown time")
        lines.append(f"{order_id} | {status} | {name} | {order_time}")

    await update.message.reply_text("\n".join(lines))


async def orderinfo_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.effective_chat.id != ADMIN_CHAT_ID:
        return

    order_id = get_order_id_from_command(update)
    if not order_id:
        await update.message.reply_text("Usage: /orderinfo EE-123456")
        return

    if order_id not in orders:
        await update.message.reply_text("Order not found.")
        return

    data = orders[order_id]

    text = (
        "Order details:\n\n"
        f"Order ID: {order_id}\n"
        f"Status: {data.get('status', 'unknown')}\n"
        f"Time: {data.get('time', 'unknown')}\n"
        f"Name: {data.get('name', 'unknown')}\n"
        f"Username: {data.get('username', 'unknown')}\n"
        f"User ID: {data.get('user_id', 'unknown')}\n"
        f"Chat ID: {data.get('chat_id', 'unknown')}\n\n"
        f"Order Details:\n{data.get('details', '')}"
    )

    await update.message.reply_text(text)


async def poststock_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.effective_chat.id != ADMIN_CHAT_ID:
        return

    global config
    stock_text = format_stock_text()

    try:
        stock_message_id = config.get("stock_message_id")

        if stock_message_id:
            await context.bot.edit_message_text(
                chat_id=CHANNEL_USERNAME,
                message_id=stock_message_id,
                text=stock_text,
            )
            await update.message.reply_text("Stock message updated in channel.")
        else:
            sent_message = await context.bot.send_message(
                chat_id=CHANNEL_USERNAME,
                text=stock_text,
            )
            config["stock_message_id"] = sent_message.message_id
            save_config(config)
            await update.message.reply_text("Stock message posted to channel.")
    except Exception as e:
        await update.message.reply_text(f"Poststock error: {e}")


async def setbalance_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.effective_chat.id != ADMIN_CHAT_ID:
        return

    parts = get_command_parts(update)
    if len(parts) < 3:
        await update.message.reply_text("Usage: /setbalance ProviderName 1234.56")
        return

    provider = parts[1]
    try:
        amount = float(parts[2])
    except ValueError:
        await update.message.reply_text("Balance must be a number.")
        return

    stock = load_stock()

    if provider not in stock:
        stock[provider] = {"balance": 0.0, "cards": 0}

    stock[provider]["balance"] = amount
    save_stock(stock)

    await update.message.reply_text(
        f"Balance updated.\n{provider}: ${amount:,.2f}"
    )


async def setcards_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.effective_chat.id != ADMIN_CHAT_ID:
        return

    parts = get_command_parts(update)
    if len(parts) < 3:
        await update.message.reply_text("Usage: /setcards ProviderName 123")
        return

    provider = parts[1]
    try:
        count = int(parts[2])
    except ValueError:
        await update.message.reply_text("Card count must be a whole number.")
        return

    stock = load_stock()

    if provider not in stock:
        stock[provider] = {"balance": 0.0, "cards": 0}

    stock[provider]["cards"] = count
    save_stock(stock)

    await update.message.reply_text(
        f"Card count updated.\n{provider}: {count} Cards"
    )


def main() -> None:
    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("myid", myid))
    app.add_handler(CommandHandler("paid", paid_command))
    app.add_handler(CommandHandler("done", done_command))
    app.add_handler(CommandHandler("cancel", cancel_command))
    app.add_handler(CommandHandler("orderlist", orderlist_command))
    app.add_handler(CommandHandler("orderinfo", orderinfo_command))
    app.add_handler(CommandHandler("poststock", poststock_command))
    app.add_handler(CommandHandler("setbalance", setbalance_command))
    app.add_handler(CommandHandler("setcards", setcards_command))
    app.add_handler(CallbackQueryHandler(button_handler))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    print("Bot is running...")
    app.run_polling()


if __name__ == "__main__":
    main()