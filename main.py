import logging
import json
import os
import random
from datetime import datetime
from typing import Dict, List, Optional
from dataclasses import dataclass, asdict

from telegram import (
    Update, 
    InlineKeyboardButton, 
    InlineKeyboardMarkup,
    ReplyKeyboardMarkup,
    KeyboardButton
)
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    ConversationHandler,
    filters
)
from flask import Flask
from threading import Thread

app = Flask('')

@app.route('/')
def home():
    return "I am alive!"

def run():
  app.run(host='0.0.0.0', port=8080)

def keep_alive():
    t = Thread(target=run)
    t.start()

# ==================== CONFIGURATION ====================
BOT_TOKEN = os.getenv("BOT_TOKEN") # Replace with your bot token
ADMIN_ID = 1407442182
GROUP_ID = -1003858338722

# Service prices
SERVICES = {
    "tiktok": {
        "name": "⚙️ Tiktok Services",
        "options": [
            {"name": "💸 Myanmar Tiktok Like 1K", "price": 3500},
            {"name": "💸 Live/Like 1K", "price": 2500},
            {"name": "💸 View fypတက် 1K", "price": 2000},
            {"name": "💸 Follower (monetization ရ) 1K", "price": 30000},
            {"name": "💸 Live viewer 15min 1K", "price": 5000}
        ]
    },
    "facebook": {
        "name": "⚙️ Facebook Services",
        "options": [
            {"name": "💸 Myanmar profile/page follower 1k", "price": 25000},
            {"name": "💸 Profile/page follower 1k", "price": 9000},
            {"name": "💸 Live viewer 15min 1k", "price": 5000}
        ]
    },
    "telegram": {
        "name": "⚙️ Telegram Services",
        "options": [
            {"name": "💸 Group/Channel Members Myanmar 1month 1K", "price": 7000},
            {"name": "💸 Group/Channel Members lifetime 1K", "price": 12000}
        ]
    },
    "youtube": {
        "name": "⚙️ YouTube Services",
        "options": [
            {"name": "💸 YouTube Subscriber 1K", "price": 3000},
            {"name": "💸 YouTube Monetization View 1K", "price": 12000},
            {"name": "💸 YouTube Like 1K", "price": 8500}
        ]
    },
    "mlbb": {
        "name": "⚙️ MLBB Diamond Services",
        "options": [
            {"name": "🚖 Super Value Pass", "price": 3600},
            {"name": "💎 Weekly pass", "price": 6300},
            {"name": "💎 50 + 50 Diamond", "price": 3600},
            {"name": "💎 150+150 Diamond", "price": 9500},
            {"name": "💎 250+250 Diamond", "price": 1500},
            {"name": "💎 500+500 Diamond", "price": 30000},
            {"name": "🔷 Normal Starlight", "price": 12000},
            {"name": "🔷 Twilight Pass", "price": 31000},
            {"name": "💎 11 Diamond", "price": 1000},
            {"name": "💎 22 Diamond", "price": 2000},
            {"name": "💎 44 Diamond", "price": 4000},
            {"name": "💎 56 Diamond", "price": 4800},
            {"name": "💎 86 Diamond", "price": 5300},
            {"name": "💎 172 Diamond", "price": 9900},
            {"name": "💎 257 Diamond", "price": 14000},
            {"name": "💎 343 Diamond", "price": 18800},
            {"name": "💎 429 Diamond", "price": 23500},
            {"name": "💎 514 Diamond", "price": 27900}
        ]
    },
    "pubg": {
        "name": "⚙️ PUBG UC Services",
        "options": [
            {"name": "💸 60 UC Normal", "price": 4150},
            {"name": "💸 325 UC Normal", "price": 19750},
            {"name": "💸 660 UC Normal", "price": 37900},
            {"name": "💸 1800 UC Normal", "price": 94000},
            {"name": "💸 60 UC Special", "price": 4200},
            {"name": "💸 120 UC Special", "price": 9300},
            {"name": "💸 660 UC Special", "price": 37900},
            {"name": "💸 1800 UC Special", "price": 93000}
        ]
    }
}

# Swap service (View fypတက် 1K)
SWAP_SERVICE = {"name": "💸 View fypတက် 1k", "price": 2000}

# ==================== DATA MODELS ====================
@dataclass
class User:
    user_id: int
    username: str
    wallet: int = 0
    referrals: List[int] = None
    total_ads_claimed: int = 0
    created_at: str = None
    
    def __post_init__(self):
        if self.referrals is None:
            self.referrals = []
        if self.created_at is None:
            self.created_at = datetime.now().isoformat()

@dataclass
class Order:
    order_id: str
    user_id: int
    username: str
    service_type: str
    service_name: str
    amount: int
    status: str = "pending"
    created_at: str = None
    link: str = ""
    
    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.now().isoformat()

@dataclass
class Ad:
    ad_id: str
    message: str
    media_type: str = "text"
    media_id: str = ""
    claimed_by: List[int] = None
    
    def __post_init__(self):
        if self.claimed_by is None:
            self.claimed_by = []

# ==================== DATA STORAGE ====================
class DataStorage:
    def __init__(self):
        self.users_file = "users.json"
        self.orders_file = "orders.json"
        self.ads_file = "ads.json"
        self.users = {}
        self.orders = {}
        self.ads = {}
        self.order_counter = 0
        self.load_data()
    
    def load_data(self):
        try:
            if os.path.exists(self.users_file):
                with open(self.users_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    for user_id, user_data in data.items():
                        self.users[int(user_id)] = User(**user_data)
        except Exception as e:
            print(f"Error loading users: {e}")
            
        try:
            if os.path.exists(self.orders_file):
                with open(self.orders_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    for order_id, order_data in data.items():
                        self.orders[order_id] = Order(**order_data)
                        # Update order counter
                        try:
                            order_num = int(order_id[-6:])
                            if order_num > self.order_counter:
                                self.order_counter = order_num
                        except:
                            pass
        except Exception as e:
            print(f"Error loading orders: {e}")
            
        try:
            if os.path.exists(self.ads_file):
                with open(self.ads_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    for ad_id, ad_data in data.items():
                        self.ads[ad_id] = Ad(**ad_data)
        except Exception as e:
            print(f"Error loading ads: {e}")
    
    def save_users(self):
        data = {str(uid): asdict(user) for uid, user in self.users.items()}
        with open(self.users_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    
    def save_orders(self):
        data = {oid: asdict(order) for oid, order in self.orders.items()}
        with open(self.orders_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    
    def save_ads(self):
        data = {aid: asdict(ad) for aid, ad in self.ads.items()}
        with open(self.ads_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

# ==================== GLOBALS ====================
storage = DataStorage()
logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)

# Conversation states
SELECTING_SERVICE, SELECTING_OPTION, GETTING_LINK, GETTING_SLIP, GETTING_AMOUNT, SWAP_CONFIRMATION = range(6)

# ==================== HELPER FUNCTIONS ====================
def generate_order_id():
    storage.order_counter += 1
    return f"ORD{storage.order_counter:06d}"

def generate_ad_id():
    return f"AD{random.randint(10000, 99999)}"

def format_number(num):
    return f"{num:,}"

def get_main_menu_keyboard():
    keyboard = [
        [InlineKeyboardButton("Tiktok", callback_data="main_tiktok")],
        [InlineKeyboardButton("Facebook", callback_data="main_facebook")],
        [InlineKeyboardButton("Telegram", callback_data="main_telegram")],
        [InlineKeyboardButton("YouTube", callback_data="main_youtube")],
        [InlineKeyboardButton("Game Coin", callback_data="main_gamecoin")]
    ]
    return InlineKeyboardMarkup(keyboard)

def get_reply_keyboard():
    keyboard = [
        [KeyboardButton("Wallet"), KeyboardButton("Referral System")]
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True, one_time_keyboard=False)

def get_back_to_menu_keyboard():
    keyboard = [[
        InlineKeyboardButton("Back Main Menu", callback_data="back_main")
    ]]
    return InlineKeyboardMarkup(keyboard)

def get_game_coin_keyboard():
    keyboard = [
        [InlineKeyboardButton("MLBB Diamond", callback_data="game_mlbb")],
        [InlineKeyboardButton("PUBG UC", callback_data="game_pubg")],
        [InlineKeyboardButton("Back Main Menu", callback_data="back_main")]
    ]
    return InlineKeyboardMarkup(keyboard)

def get_wallet_keyboard():
    keyboard = [[
        InlineKeyboardButton("Swap wallet balance", callback_data="swap_wallet")
    ]]
    return InlineKeyboardMarkup(keyboard)

def get_swap_confirmation_keyboard():
    keyboard = [
        [
            InlineKeyboardButton("Confirm Swap", callback_data="confirm_swap"),
            InlineKeyboardButton("Cancel", callback_data="cancel_swap")
        ]
    ]
    return InlineKeyboardMarkup(keyboard)

def get_wallet_info(user_id: int) -> str:
    user = storage.users.get(user_id)
    if not user:
        return "Account not found."
    
    return f"""👤 Username: {user.username}
🆔 User ID: {user.user_id}
💰 Balance: {format_number(user.wallet)} MMK

💵 Earn more balance from:
1. Referral System - 20 MMK per referral
2. Ads System - 20 MMK per ad"""

# ==================== HANDLERS ====================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    user_id = user.id
    username = user.username or user.first_name or "User"
    
    # Register new user
    if user_id not in storage.users:
        referral_id = context.args[0] if context.args else None
        new_user = User(user_id=user_id, username=username, wallet=0)
        
        if referral_id and referral_id.isdigit():
            referral_id = int(referral_id)
            if referral_id in storage.users and referral_id != user_id:
                # Add referral bonus to new user
                new_user.wallet += 20
                # Add referral bonus to referrer
                if referral_id in storage.users:
                    storage.users[referral_id].wallet += 20
                    storage.users[referral_id].referrals.append(user_id)
                    storage.save_users()
                else:
                    # If referrer not in storage, add to new user's data only
                    pass
        
        storage.users[user_id] = new_user
        storage.save_users()
    
    # Forward user info to group
    try:
        await context.bot.forward_message(
            chat_id=GROUP_ID,
            from_chat_id=update.effective_chat.id,
            message_id=update.message.message_id
        )
        await context.bot.send_message(
            chat_id=GROUP_ID,
            text=f"🆕 New user started bot:\n👤 ID: {user_id}\n📛 Username: @{username}\n⏰ Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        )
    except Exception as e:
        logging.error(f"Error forwarding message: {e}")
    
    welcome_message = f"""မင်္ဂလာပါ {username} ရှင့်...
လူကြီးမင်းတို့၏ လုပ်ငန်းကိုမြှင့်တင်ဖို့အတွက် Social God MM မှ နွေးထွေးစွာကြိုဆိုပါတယ်ရှင့်🥰"""
    
    await update.message.reply_text(
        welcome_message, 
        reply_markup=get_main_menu_keyboard()
    )
    await update.message.reply_text(
        "Please select a service:",
        reply_markup=get_reply_keyboard()
    )
    return ConversationHandler.END

async def handle_main_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    if query.data == "back_main":
        await query.edit_message_text(
            "Please select a service:",
            reply_markup=get_main_menu_keyboard()
        )
        return ConversationHandler.END
    
    elif query.data == "main_tiktok":
        message = """⚙️Tiktok Service 
💸 Myanmar Tiktok Like 1K =3500 MMK
💸 Live/Like 1K  =2500 MMK
💸 View fypတက် 1K =2000 MMK
💸 Follower (monetization ရ) 1K =30000 MMK
💸 Live viewer 15min 1K =5000 MMK

Tiktok Japan region acc နှင့်  အခြားဝန်ဆောင်မှုများသိရှိလိုပါက @thetkhaingmin ကိုဆက်သွယ်မေးမြန်းနိုင်ပါတယ်ရှင့်"""
        
        keyboard = []
        for idx, option in enumerate(SERVICES["tiktok"]["options"], 1):
            keyboard.append([InlineKeyboardButton(
                f"{idx}. {option['name']} - {format_number(option['price'])} MMK",
                callback_data=f"service_tiktok_{idx-1}"
            )])
        keyboard.append([InlineKeyboardButton("Back Main Menu", callback_data="back_main")])
        
        await query.edit_message_text(message, reply_markup=InlineKeyboardMarkup(keyboard))
        return SELECTING_OPTION
        
    elif query.data == "main_facebook":
        message = """⚙️Facebook Services 
💸Myanmar profile/page follower 1k =25000 MMK
💸Profile/page follower 1k = 9000 MMK
💸Live viewer 15min 1k =5000 MMK

Facebook နှင့် ပတ်သက်တဲ့ ဝန်ဆောင်မှုများသိရှိလိုပါက @thetkhaingmin ကိုဆက်သွယ်မေးမြန်းနိုင်ပါတယ်ရှင့်"""
        
        keyboard = []
        for idx, option in enumerate(SERVICES["facebook"]["options"], 1):
            keyboard.append([InlineKeyboardButton(
                f"{idx}. {option['name']} - {format_number(option['price'])} MMK",
                callback_data=f"service_facebook_{idx-1}"
            )])
        keyboard.append([InlineKeyboardButton("Back Main Menu", callback_data="back_main")])
        
        await query.edit_message_text(message, reply_markup=InlineKeyboardMarkup(keyboard))
        return SELECTING_OPTION
        
    elif query.data == "main_telegram":
        message = """⚙️ Telegram Services
💸 Group/Channel Members Myanmar  1month 1K =7000MMK
💸 Group/Channel Members lifetime 1K =12000MMK

Telegram နှင့် ပတ်သက်‌တဲ့ အခြားဝန်ဆောင်မှုများသိရှိလိုပါက @thetkhaingmin ကိုဆက်သွယ်မေးမြန်းနိုင်ပါတယ်ရှင့်"""
        
        keyboard = []
        for idx, option in enumerate(SERVICES["telegram"]["options"], 1):
            keyboard.append([InlineKeyboardButton(
                f"{idx}. {option['name']} - {format_number(option['price'])} MMK",
                callback_data=f"service_telegram_{idx-1}"
            )])
        keyboard.append([InlineKeyboardButton("Back Main Menu", callback_data="back_main")])
        
        await query.edit_message_text(message, reply_markup=InlineKeyboardMarkup(keyboard))
        return SELECTING_OPTION
        
    elif query.data == "main_youtube":
        message = """⚙️ YouTube Services
💸 YouTube Subscriber 1K= 3000 MMK
💸 YouTube Monetization View 1K =12000 MMK
💸 YouTube Like 1K =8500 MMK"""
        
        keyboard = []
        for idx, option in enumerate(SERVICES["youtube"]["options"], 1):
            keyboard.append([InlineKeyboardButton(
                f"{idx}. {option['name']} - {format_number(option['price'])} MMK",
                callback_data=f"service_youtube_{idx-1}"
            )])
        keyboard.append([InlineKeyboardButton("Back Main Menu", callback_data="back_main")])
        
        await query.edit_message_text(message, reply_markup=InlineKeyboardMarkup(keyboard))
        return SELECTING_OPTION
        
    elif query.data == "main_gamecoin":
        await query.edit_message_text(
            "🎮 Please select game:",
            reply_markup=get_game_coin_keyboard()
        )
        return SELECTING_SERVICE

async def handle_game_selection(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    if query.data == "back_main":
        await query.edit_message_text(
            "Please select a service:",
            reply_markup=get_main_menu_keyboard()
        )
        return ConversationHandler.END
    
    elif query.data == "game_mlbb":
        message = """⚙️ MLBB Diamond Services
🚖 Super Value Pass = 3600 MMK 
💎 Weekly pass= 6300 MMK

📣Double Diamond Plan📣
💎 50 + 50=3600 MMK
💎150+150 =9500 MMK
💎250+250 =1500 MMK
💎500+500 =30000 MMK
🔷Normal Starlight = 12000 MMK
🔷Twilight Pass = 31000 MMK

📣 Simple Diamond Plan📣
💎 11 = 1000 MMK
💎 22 = 2000 MMK
💎44 =4000 MMK
💎 56 = 4800 MMK
💎 86 = 5300 MMK
💎 172 = 9900 MMK
💎 257 = 14000 MMK
💎 343 = 18800 MMK
💎 429 = 23500 MMK
💎 514 = 27900 MMK

MLBB Diamond နဲ့ ပတ်သက်တဲ့ အခြားဝန်ဆောင်မှုများသိရှိလိုပါက @thetkhaingmin ကိုဆက်သွယ်မေးမြန်းနိုင်ပါတယ်ရှင့်"""
        
        keyboard = []
        for idx, option in enumerate(SERVICES["mlbb"]["options"], 1):
            keyboard.append([InlineKeyboardButton(
                f"{idx}. {option['name']} - {format_number(option['price'])} MMK",
                callback_data=f"service_mlbb_{idx-1}"
            )])
        keyboard.append([InlineKeyboardButton("Back Main Menu", callback_data="back_main")])
        
        await query.edit_message_text(message, reply_markup=InlineKeyboardMarkup(keyboard))
        return SELECTING_OPTION
        
    elif query.data == "game_pubg":
        message = """⚙️ PUBG UC Services 
📣Pubg Uc ရိုးရိုး📣
💸60     = 4150 MMK
💸325   = 19750 MMK
💸660   = 37900 MMK
💸1800 = 94000 MMK

📣PUBG Uc Special Price📣
💸60 - 4200 MMK
💸120 - 9300 MMK
💸660 - 37900 MM
💸1800 - 93000 MMK

PUBG UC နဲ့ ပတ်သက်တဲ့ အခြားဝန်ဆောင်မှုများသိရှိလိုပါက @thetkhaingmin ကိုဆက်သွယ်မေး�မြန်းနိုင်ပါတယ်ရှင့်"""
        
        keyboard = []
        for idx, option in enumerate(SERVICES["pubg"]["options"], 1):
            keyboard.append([InlineKeyboardButton(
                f"{idx}. {option['name']} - {format_number(option['price'])} MMK",
                callback_data=f"service_pubg_{idx-1}"
            )])
        keyboard.append([InlineKeyboardButton("Back Main Menu", callback_data="back_main")])
        
        await query.edit_message_text(message, reply_markup=InlineKeyboardMarkup(keyboard))
        return SELECTING_OPTION

async def handle_service_selection(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    if query.data == "back_main":
        await query.edit_message_text(
            "Please select a service:",
            reply_markup=get_main_menu_keyboard()
        )
        return ConversationHandler.END
    
    data = query.data.split("_")
    service_type = data[1]
    option_idx = int(data[2])
    
    service_info = SERVICES[service_type]
    selected_option = service_info["options"][option_idx]
    
    # Store in context
    context.user_data["selected_service"] = {
        "type": service_type,
        "name": selected_option["name"],
        "price": selected_option["price"]
    }
    
    # Ask for link or ID
    if service_type in ["mlbb", "pubg"]:
        await query.edit_message_text("🎮 Please send your Game ID:")
    else:
        await query.edit_message_text("🔗 Please send your link (URL):")
    
    return GETTING_LINK

async def handle_reply_buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    
    if text == "Wallet":
        user_id = update.effective_user.id
        wallet_info = get_wallet_info(user_id)
        await update.message.reply_text(wallet_info, reply_markup=get_wallet_keyboard())
        return ConversationHandler.END
        
    elif text == "Referral System":
        user_id = update.effective_user.id
        referral_link = f"https://t.me/{(await context.bot.get_me()).username}?start={user_id}"
        message = f"""👥 Referral System
1 Referral = 20 MMK

🔗 Your referral link:
{referral_link}

📤 Share this link to earn 20 MMK for each friend who joins!"""
        await update.message.reply_text(message)
        return ConversationHandler.END

async def handle_link(update: Update, context: ContextTypes.DEFAULT_TYPE):
    link = update.message.text
    context.user_data["link"] = link
    
    service = context.user_data["selected_service"]
    message = f"""လူကြီးမင်းရယူသော ဝန်ဆောင်မှုမှာ {format_number(service['price'])}ကျသင့်ပါတယ်။ 

ဝန်ဆောင်မှာအတွက်ငွေပေးချေရန်
💳 ငွေလွှဲရန် အကောင့် 
🔵 KPay / 🟡 Wave / 🔴AYAPAY
📲 09764438785
👨‍💼 Mg Thet Khaing Min
📸လုပ်ဆောင်ရမည့်အဆင့်များ
1. အထက်ပါ အကောင့်သို့ ငွေလွှဲပါ
2. ငွေလွှဲပြေစာ ဓာတ်ပုံကို ဤနေရာတွင် ပို့ပါ။ ငွေအရေအတွက်အတည်ပြုပါ။
3. စစ်ဆေးပြီးနောက် ငွေရောက်လာပါမည်!

⛔️ငွေလွှဲပြီး 10မိနစ်အတွင်း ပြေစာပို့ပါ＄"""
    
    await update.message.reply_text(message)
    return GETTING_SLIP

async def handle_slip(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message.photo:
        await update.message.reply_text("Please send a photo of your payment slip.")
        return GETTING_SLIP
    
    # Store photo file_id
    context.user_data["slip_file_id"] = update.message.photo[-1].file_id
    
    await update.message.reply_text(
        "📸ငွေလွှဲပြေစာ ဓာတ်ပုံ လက်ခံရရှိပါပြီ!\n\n"
        "💰 သင်ပေးပို့ခဲ့သော ငွေပမာဏ(ကျပ်)ကို ရေးပို့ပါ။\n"
        "✅ ဥပမာ:2000,10000\n"
        "(မှားရေး�မိပါက ငွေရှုံးပါ)"
    )
    return GETTING_AMOUNT

async def handle_amount(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        amount = int(update.message.text.replace(",", ""))
    except:
        await update.message.reply_text("Invalid amount. Please send a valid number.")
        return GETTING_AMOUNT
    
    user = update.effective_user
    service = context.user_data["selected_service"]
    order_id = generate_order_id()
    order_number = order_id[-6:]
    
    # Create order
    order = Order(
        order_id=order_id,
        user_id=user.id,
        username=user.username or user.first_name,
        service_type=service["type"],
        service_name=service["name"],
        amount=amount,
        link=context.user_data.get("link", "")
    )
    
    storage.orders[order_id] = order
    storage.save_orders()
    
    # Send to admin group
    try:
        await context.bot.send_photo(
            chat_id=GROUP_ID,
            photo=context.user_data["slip_file_id"],
            caption=f"""🆕 New Order #{order_number}
👤 User: @{user.username or user.first_name} ({user.id})
💰 Amount: {format_number(amount)} MMK
📦 Service: {service['name']}
🔗 Link/ID: {context.user_data.get('link', 'N/A')}
📋 Order ID: {order_number}

To confirm: /confirm {user.id}"""
        )
    except Exception as e:
        logging.error(f"Error sending to group: {e}")
    
    message = f"""🔄 သင့်ငွေလွှဲတောင်းဆိုမှုကို စစ်ဆေးနေပါပြီ။ စစ်ပြီးပါက စာပြန်ပို့ပါမည်။
📋 ငွေတောင်းခံလွှာ: {order_number}
👤 အသုံးပြုသူအမည်: {user.username or user.first_name} {user.id}
💰 ငွေပမာဏ: {format_number(amount)}ကျပ်

Social God MM ကို အသုံးပြုသည့်အတွက် ကျေးဇူးတင်ပါသည်🎉"""
    
    await update.message.reply_text(message)
    await update.message.reply_text(
        "Please select a service:",
        reply_markup=get_main_menu_keyboard()
    )
    
    # Clear user data
    context.user_data.clear()
    
    return ConversationHandler.END

async def handle_wallet_swap(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    if query.data == "swap_wallet":
        user_id = update.effective_user.id
        user = storage.users.get(user_id)
        
        if not user:
            await query.edit_message_text("User not found.")
            return ConversationHandler.END
        
        if user.wallet < SWAP_SERVICE["price"]:
            await query.edit_message_text(
                "wallet ထဲတွင် balance မလုံလောက်ပါ...\n"
                "Referral & Ads မှာတဆင့် Wallet Bill ရယူပါ...",
                reply_markup=get_wallet_keyboard()
            )
            return ConversationHandler.END
        
        # Show swap confirmation
        context.user_data["swap_service"] = SWAP_SERVICE
        message = f"""💸 Swap Service Available:
{SWAP_SERVICE['name']} = {format_number(SWAP_SERVICE['price'])} MMK

💰 Your wallet balance: {format_number(user.wallet)} MMK
💵 After swap: {format_number(user.wallet - SWAP_SERVICE['price'])} MMK

Do you want to proceed?"""
        
        await query.edit_message_text(message, reply_markup=get_swap_confirmation_keyboard())
        return SWAP_CONFIRMATION
    
    elif query.data == "confirm_swap":
        user_id = update.effective_user.id
        user = storage.users.get(user_id)
        service = context.user_data.get("swap_service", SWAP_SERVICE)
        
        if user.wallet >= service["price"]:
            # Deduct from wallet
            user.wallet -= service["price"]
            storage.save_users()
            
            await query.edit_message_text(
                "🔗 Please send your Tiktok post link:",
                reply_markup=None
            )
            context.user_data["swap_in_progress"] = True
            return GETTING_LINK
        else:
            await query.edit_message_text(
                "Insufficient balance. Transaction cancelled.",
                reply_markup=get_wallet_keyboard()
            )
            return ConversationHandler.END
    
    elif query.data == "cancel_swap":
        await query.edit_message_text(
            "Swap cancelled.",
            reply_markup=get_wallet_keyboard()
        )
        return ConversationHandler.END

async def handle_swap_link(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.user_data.get("swap_in_progress"):
        return await handle_link(update, context)
    
    link = update.message.text
    user = update.effective_user
    service = SWAP_SERVICE
    
    # Process swap order
    order_id = generate_order_id()
    order_number = order_id[-6:]
    order = Order(
        order_id=order_id,
        user_id=user.id,
        username=user.username or user.first_name,
        service_type="tiktok",
        service_name=service["name"],
        amount=service["price"],
        status="completed",
        link=link
    )
    
    storage.orders[order_id] = order
    storage.save_orders()
    
    # Notify admin group
    try:
        await context.bot.send_message(
            chat_id=GROUP_ID,
            text=f"""🔄 New Swap Order #{order_number}
👤 User: @{user.username or user.first_name} ({user.id})
📦 Service: {service['name']}
💰 Amount: {format_number(service['price'])} MMK (Paid from wallet)
🔗 Link: {link}
📋 Order ID: {order_number}"""
        )
    except Exception as e:
        logging.error(f"Error sending to group: {e}")
    
    message = """လူကြီးမင်း ရယူသော ဝန်ဆောင်မှုကို အမြန်ဆုံးဆောင်ရွက်ပေးနေပါတယ်ရှင့်...
Social God MM ကိုအသုံးပြုသည့်အတွက် အထူးကျေးဇူးတင်ပါတယ်။သာယာသောနေ့လေးဖြစ်ပါစေရှင့်...."""
    
    await update.message.reply_text(message)
    await update.message.reply_text(
        "Please select a service:",
        reply_markup=get_main_menu_keyboard()
    )
    
    # Clear context
    context.user_data.clear()
    
    return ConversationHandler.END

async def confirm_order(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        await update.message.reply_text("Admin only command.")
        return
    
    if not context.args:
        await update.message.reply_text("Usage: /confirm <user_id>")
        return
    
    user_id = int(context.args[0])
    
    # Find latest pending order for this user
    order_to_confirm = None
    for order_id, order in storage.orders.items():
        if order.user_id == user_id and order.status == "pending":
            order_to_confirm = order
            order.status = "confirmed"
            break
    
    if not order_to_confirm:
        await update.message.reply_text("No pending order found for this user.")
        return
    
    storage.save_orders()
    
    # Generate order number from order_id
    order_num = order_to_confirm.order_id[-6:]
    
    # Send confirmation to user
    message = f"""ငွေလက်ခံရှိပါတယ်ရှင့်...
Order အမှတ်: {order_num}
လူကြီးမင်းရယူထားသော {order_to_confirm.service_name}ကို အမြန်ဆုံး ဆောင်ရွက်နေပါသည်..."""
    
    try:
        await context.bot.send_message(chat_id=user_id, text=message)
        await update.message.reply_text(f"✅ Order confirmed and user notified.")
    except Exception as e:
        await update.message.reply_text(f"Error: {e}")

async def send_notification(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        await update.message.reply_text("Admin only command.")
        return
    
    if not context.args:
        await update.message.reply_text("Usage: /noti <message>")
        return
    
    message = " ".join(context.args)
    success = 0
    failed = 0
    
    for user_id in storage.users.keys():
        try:
            await context.bot.send_message(user_id, f"📢 Notification:\n\n{message}")
            success += 1
        except:
            failed += 1
    
    await update.message.reply_text(f"📊 Notification sent: {success} success, {failed} failed")

async def send_ads(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        await update.message.reply_text("Admin only command.")
        return
    
    # Check if there's media (photo or video) with caption
    message_text = update.message.caption or ""
    if not message_text and context.args:
        message_text = " ".join(context.args)
    
    ad_id = generate_ad_id()
    
    # Create ad
    if update.message.photo:
        media_id = update.message.photo[-1].file_id
        media_type = "photo"
    elif update.message.video:
        media_id = update.message.video.file_id
        media_type = "video"
    else:
        media_id = ""
        media_type = "text"
    
    ad = Ad(
        ad_id=ad_id,
        message=message_text,
        media_type=media_type,
        media_id=media_id
    )
    
    storage.ads[ad_id] = ad
    storage.save_ads()
    
    # Create claim button
    keyboard = InlineKeyboardMarkup([[InlineKeyboardButton("Claim Rewards", callback_data=f"claim_ad_{ad_id}")]])
    
    success = 0
    failed = 0
    
    for user_id in storage.users.keys():
        try:
            if media_type == "photo":
                await context.bot.send_photo(
                    chat_id=user_id,
                    photo=media_id,
                    caption=f"📢 Ad:\n\n{message_text}" if message_text else "📢 Ad:",
                    reply_markup=keyboard
                )
            elif media_type == "video":
                await context.bot.send_video(
                    chat_id=user_id,
                    video=media_id,
                    caption=f"📢 Ad:\n\n{message_text}" if message_text else "📢 Ad:",
                    reply_markup=keyboard
                )
            else:
                await context.bot.send_message(
                    user_id, 
                    f"📢 Ad:\n\n{message_text}",
                    reply_markup=keyboard
                )
            success += 1
        except Exception as e:
            logging.error(f"Error sending ad to {user_id}: {e}")
            failed += 1
    
    await update.message.reply_text(f"📊 Ad sent: {success} success, {failed} failed")

async def claim_ad_reward(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    data = query.data.split("_")
    if len(data) != 3:
        await query.edit_message_text("Invalid claim request.")
        return
    
    ad_id = data[2]
    user_id = update.effective_user.id
    
    if ad_id not in storage.ads:
        await query.edit_message_text("This ad reward has expired.")
        return
    
    ad = storage.ads[ad_id]
    
    if user_id not in ad.claimed_by:
        ad.claimed_by.append(user_id)
        
        # Add to user wallet
        if user_id in storage.users:
            storage.users[user_id].wallet += 20
            storage.users[user_id].total_ads_claimed += 1
            storage.save_users()
            storage.save_ads()
            
            await query.edit_message_text(
                f"✅ You claimed 20 MMK!\n💰 Current balance: {format_number(storage.users[user_id].wallet)} MMK"
            )
        else:
            await query.edit_message_text("Error: User not found.")
    else:
        await query.edit_message_text("You have already claimed this ad reward.")

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Cancelled.")
    await update.message.reply_text(
        "Please select a service:",
        reply_markup=get_main_menu_keyboard()
    )
    context.user_data.clear()
    return ConversationHandler.END

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # Forward all user messages to group
    user = update.effective_user
    try:
        await context.bot.forward_message(
            chat_id=GROUP_ID,
            from_chat_id=update.effective_chat.id,
            message_id=update.message.message_id
        )
        await context.bot.send_message(
            chat_id=GROUP_ID,
            text=f"📩 Message from: @{user.username or user.first_name} ({user.id})"
        )
    except Exception as e:
        logging.error(f"Error forwarding message: {e}")

# ==================== MAIN FUNCTION ====================
def main():
    # Create application
    application = Application.builder().token(BOT_TOKEN).build()
    
    # Conversation handler for ordering
    conv_handler = ConversationHandler(
        entry_points=[
            CallbackQueryHandler(handle_main_menu, pattern="^main_"),
            CallbackQueryHandler(handle_game_selection, pattern="^game_"),
            CallbackQueryHandler(handle_service_selection, pattern="^service_"),
            MessageHandler(filters.TEXT & ~filters.COMMAND, handle_reply_buttons)
        ],
        states={
            SELECTING_SERVICE: [
                CallbackQueryHandler(handle_game_selection, pattern="^game_"),
                CallbackQueryHandler(handle_main_menu, pattern="^back_main")
            ],
            SELECTING_OPTION: [
                CallbackQueryHandler(handle_service_selection, pattern="^service_"),
                CallbackQueryHandler(handle_main_menu, pattern="^back_main")
            ],
            GETTING_LINK: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, handle_swap_link),
                CallbackQueryHandler(handle_wallet_swap, pattern="^(confirm_swap|cancel_swap)$")
            ],
            GETTING_SLIP: [MessageHandler(filters.PHOTO, handle_slip)],
            GETTING_AMOUNT: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_amount)],
            SWAP_CONFIRMATION: [
                CallbackQueryHandler(handle_wallet_swap, pattern="^(confirm_swap|cancel_swap)$")
            ]
        },
        fallbacks=[CommandHandler("cancel", cancel)]
    )
    
    # Add handlers
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("confirm", confirm_order))
    application.add_handler(CommandHandler("noti", send_notification))
    application.add_handler(CommandHandler("ads", send_ads, filters=filters.PHOTO | filters.VIDEO | filters.TEXT))
    application.add_handler(CallbackQueryHandler(claim_ad_reward, pattern="^claim_ad_"))
    application.add_handler(CallbackQueryHandler(handle_wallet_swap, pattern="^swap_wallet$"))
    application.add_handler(conv_handler)
    
    # Add handler for forwarding messages (except commands and menu texts)
    application.add_handler(MessageHandler(
        filters.ALL & ~filters.COMMAND & ~filters.Regex("^(Wallet|Referral System)$"),
        handle_message
    ))
    keep_alive()
# သင့်ရဲ့ Bot code များ...

    # Run bot
    print("✅ Bot is running...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()