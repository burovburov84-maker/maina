import asyncio
import logging
import sqlite3
import os
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import CommandStart, StateFilter, Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton
from aiogram.methods import SetMyCommands
from aiogram.types import BotCommand
from aiogram.client.default import DefaultBotProperties
import random
from datetime import datetime, timedelta

# --- Конфигурация ---
BOT_TOKEN = os.getenv("BOT_TOKEN", "7979379366:AAHmH4xNXyaU1qvdJJspF5bdyCNiaMT8UPk")
ADMIN_ID = int(os.getenv("ADMIN_ID", 8496451328))
GAME_FIELD_SIZE = 5
BOMB_COUNT = 8
START_BALANCE = 1500
CURRENCY = "BotHub Coin"
WIN_MULTIPLIERS = [0, 1.25, 1.5, 1.75, 2.0, 2.5, 3.0, 3.5, 3.75, 4.0, 4.5, 4.75]
GRANNY_GAME_REWARD = 560
GRANNY_GAME_PENALTY = 450
DATABASE_NAME = "bot_hub_games.db"
TRANSFER_FEE = 0.05
BONUS_AMOUNT = 1500
BONUS_COOLDOWN_HOURS = 5

# --- Настройка логирования ---
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# --- Базы данных имущества с фотографиями ---
HOUSES = {
    "🏘️ Квартира в хрущевке": {
        "price": 15000, 
        "sell_price": 12000, 
        "type": "house",
        "photo": "https://i.ytimg.com/vi/Qid4FM9Qi7E/maxresdefault.jpg",
        "description": "Советская классика, 40 кв.м."
    },
    "🏠 Квартира в панельном доме": {
        "price": 30000, 
        "sell_price": 24000, 
        "type": "house",
        "photo": "https://i.pinimg.com/originals/45/01/07/450107f8f2bd63f0f0f76da2ad6972a5.jpg",
        "description": "Стандартная панелька, 55 кв.м."
    },
    "🏡 Квартира в новостройке": {
        "price": 60000, 
        "sell_price": 48000, 
        "type": "house",
        "photo": "https://i.pinimg.com/originals/14/ad/b1/14adb157e938e64b749a6042984fc0cd.jpg",
        "description": "Новая планировка, 65 кв.м."
    },
    "🏘️ 2-комнатная квартира": {
        "price": 90000, 
        "sell_price": 72000, 
        "type": "house",
        "photo": "https://i.pinimg.com/originals/d1/53/b0/d153b031394ee4156f1d4179a38dfb42.jpg",
        "description": "Просторная двушка, 70 кв.м."
    },
    "🏠 3-комнатная квартира": {
        "price": 150000, 
        "sell_price": 120000, 
        "type": "house",
        "photo": "https://i.pinimg.com/originals/3e/13/5d/3e135d114aab0c481b7976f1066a1b57.jpg",
        "description": "Для большой семьи, 95 кв.м."
    },
    "🏡 Таунхаус": {
        "price": 250000, 
        "sell_price": 200000, 
        "type": "house",
        "photo": "https://i.pinimg.com/originals/84/d9/7f/84d97f7f3c617c03d02ed999d43093ac.png",
        "description": "2 этажа, свой вход, 120 кв.м."
    },
    "🏘️ Коттедж": {
        "price": 500000, 
        "sell_price": 400000, 
        "type": "house",
        "photo": "https://img.freepik.com/premium-photo/beautiful-photo-large-scale-house-usa-canada-fresh-daylight-with-beautiful-landscape-det_1000648-1222.jpg?semt=ais_hybrid&w=740",
        "description": "Загородный дом с участком, 200 кв.м."
    },
    "🏠 Загородный дом": {
        "price": 800000, 
        "sell_price": 640000, 
        "type": "house",
        "photo": "https://img.freepik.com/premium-photo/landscape-modern-design-home-inpiration-modern_494423-59138.jpg?semt=ais_hybrid",
        "description": "Просторный дом в лесу, 300 кв.м."
    },
    "🏡 Вилла на берегу моря": {
        "price": 1500000, 
        "sell_price": 1200000, 
        "type": "house",
        "photo": "https://avatars.mds.yandex.net/i?id=47d7c8d8143906eb5f7b187262d2b53c44469569-8439163-images-thumbs&n=13",
        "description": "Роскошь у моря, 400 кв.м., бассейн"
    },
    "🏘️ Пентхаус": {
        "price": 2500000, 
        "sell_price": 2000000, 
        "type": "house",
        "photo": "https://avatars.mds.yandex.net/i?id=2b1bfc60974791c887ae73ef48d62635_l-4615485-images-thumbs&n=13",
        "description": "На крыше небоскреба, 500 кв.м."
    },
    "🏠 Особняк": {
        "price": 5000000, 
        "sell_price": 4000000, 
        "type": "house",
        "photo": "https://img.freepik.com/premium-photo/grand-brick-mansion-with-stone-facade-large-entryway-sweeping-staircase_159866-34758.jpg?semt=ais_hybrid&w=740&q=80",
        "description": "Исторический особняк, 1000 кв.м."
    },
    "🏡 Замок": {
        "price": 10000000, 
        "sell_price": 8000000, 
        "type": "house",
        "photo": "https://avatars.mds.yandex.net/i?id=e7bd351db526df1ab2d5c1cf8681bbea_l-12730491-images-thumbs&n=13",
        "description": "Средневековый замок, парк, 5000 кв.м."
    },
    "🏘️ Остров с домом": {
        "price": 50000000, 
        "sell_price": 40000000, 
        "type": "house",
        "photo": "https://www.vladi-private-islands.de/fileadmin/_processed_/5/8/csm_buck_island_013_df21eb4941.jpg",
        "description": "Собственный остров в океане"
    },
    "🏠 Небоскреб": {
        "price": 100000000, 
        "sell_price": 80000000, 
        "type": "house",
        "photo": "https://img.freepik.com/free-photo/low-angle-view-turning-torso-blue-sky-sunlight-malmo-sweden_181624-9443.jpg?semt=ais_hybrid&w=740",
        "description": "Целый небоскреб в центре города"
    },
    "🏡 Дворец": {
        "price": 250000000, 
        "sell_price": 200000000, 
        "type": "house",
        "photo": "https://avatars.mds.yandex.net/i?id=e219140d1bf71f808d0fcefeede801d1_l-10768430-images-thumbs&n=13",
        "description": "Королевский дворец, 10000 кв.м."
    },
}

CARS = {
    "🚗 ВАЗ 2107": {
        "price": 5000, 
        "sell_price": 4000, 
        "type": "car",
        "photo": "https://i.pinimg.com/originals/b9/07/a8/b907a8eb4e3ddfb9785fc9c5b9be0818.jpg",
        "description": "Советская классика, 1.5 л"
    },
    "🚙 Лада Гранта": {
        "price": 10000, 
        "sell_price": 8000, 
        "type": "car",
        "photo": "https://avatars.mds.yandex.net/get-autoru-vos/5500066/d38c1463b23428c6e99d20157a29e9da/1200x900",
        "description": "Народный автомобиль, 1.6 л"
    },
    "🚗 Hyundai Solaris": {
        "price": 20000, 
        "sell_price": 16000, 
        "type": "car",
        "photo": "https://avatars.mds.yandex.net/get-autoru-vos/4544727/fbcc715297b81c71285b45693be78396/1200x900",
        "description": "Надежный седан, 1.6 л"
    },
    "🚙 Kia Rio": {
        "price": 25000, 
        "sell_price": 20000, 
        "type": "car",
        "photo": "https://avatars.mds.yandex.net/get-autoru-vos/2023570/e3735d87f7d30870c801ac8d8f0d84bf/1200x900",
        "description": "Популярный хэтчбек, 1.6 л"
    },
    "🚗 Volkswagen Polo": {
        "price": 30000, 
        "sell_price": 24000, 
        "type": "car",
        "photo": "https://avatars.mds.yandex.net/get-autoru-vos/1948679/cb97aa605dcc58451cae192fb721ae41/1200x900",
        "description": "Немецкое качество, 1.4 л"
    },
    "🚙 Toyota Camry": {
        "price": 50000, 
        "sell_price": 40000, 
        "type": "car",
        "photo": "https://i.pinimg.com/originals/03/e6/36/03e636fd65e09c87f734cbb3fcfd592b.jpg?nii=t",
        "description": "Бизнес-класс, 2.5 л"
    },
    "🚗 BMW 3 Series": {
        "price": 80000, 
        "sell_price": 64000, 
        "type": "car",
        "photo": "https://catalog.bloknot.ru/media/advert/advertphoto/b0/e7/b0e75d1c-2d93-4979-81b1-2792b11d4e8c.jpg",
        "description": "Немецкий премиум, 2.0 л турбо"
    },
    "🚙 Mercedes C-Class": {
        "price": 100000, 
        "sell_price": 80000, 
        "type": "car",
        "photo": "https://avatars.mds.yandex.net/get-autoru-vos/2101505/4c46e3b8b22cbf902fa60f34978da770/1200x900",
        "description": "Комфорт и роскошь, 2.0 л"
    },
    "🚗 Audi A6": {
        "price": 150000, 
        "sell_price": 120000, 
        "type": "car",
        "photo": "https://avatars.mds.yandex.net/i?id=b97a9bc71d714e80d294fea197e449da_l-5194696-images-thumbs&n=13",
        "description": "Исполнительный класс, 3.0 л"
    },
    "🚙 Lexus RX": {
        "price": 200000, 
        "sell_price": 160000, 
        "type": "car",
        "photo": "https://avatars.mds.yandex.net/get-autoru-vos/4887817/c2aee31acbc5e4fec9585f142f4fed5c/1200x900",
        "description": "Премиум кроссовер, 3.5 л"
    },
    "🚗 Porsche 911": {
        "price": 500000, 
        "sell_price": 400000, 
        "type": "car",
        "photo": "https://img.freepik.com/premium-photo/red-sports-car-showroom_462685-120912.jpg?semt=ais_hybrid",
        "description": "Спорткар легенда, 3.8 л"
    },
    "🚙 Tesla Model S": {
        "price": 800000, 
        "sell_price": 640000, 
        "type": "car",
        "photo": "https://avatars.mds.yandex.net/get-autoru-vos/4710094/112211a7d5383ade035591d58519cc85/1200x900",
        "description": "Электрический седан, 1000 л.с."
    },
    "🚗 Ferrari 488": {
        "price": 1500000, 
        "sell_price": 1200000, 
        "type": "car",
        "photo": "https://avatars.mds.yandex.net/get-autoru-vos/2105549/2db2c311f129f60c78178676a0c6e548/1200x900",
        "description": "Итальянский суперкар, 3.9 л V8"
    },
    "🚙 Lamborghini Huracan": {
        "price": 2500000, 
        "sell_price": 2000000, 
        "type": "car",
        "photo": "https://avatars.mds.yandex.net/get-autoru-vos/2057430/0b6fa143c25b01efa72a1c615b44c7f7/1200x900",
        "description": "Агрессивный дизайн, 5.2 л V10"
    },
    "🚗 Rolls-Royce Phantom": {
        "price": 5000000, 
        "sell_price": 4000000, 
        "type": "car",
        "photo": "https://i.ytimg.com/vi/morZwUNwdbw/maxresdefault.jpg",
        "description": "Абсолютная роскошь, 6.75 л"
    },
    "🚙 Bugatti Chiron": {
        "price": 10000000, 
        "sell_price": 8000000, 
        "type": "car",
        "photo": "https://s.yimg.com/ny/api/res/1.2/0H9yoklfarKqgie43SGs1Q--/YXBwaWQ9aGlnaGxhbmRlcjt3PTEyMDA7aD02NzU-/https://media.zenfs.com/en/motorious_297/c4edfbe0e811dbe0fa55486f65b3488a",
        "description": "Гиперкар, 1500 л.с., 8.0 л W16"
    },
    "🚗 Maybach Exelero": {
        "price": 20000000, 
        "sell_price": 16000000, 
        "type": "car",
        "photo": "https://i.ytimg.com/vi/MS_GP5nSMZU/maxresdefault.jpg",
        "description": "Эксклюзивный гиперкар"
    },
    "🚙 Koenigsegg Jesko": {
        "price": 30000000, 
        "sell_price": 24000000, 
        "type": "car",
        "photo": "https://avatars.mds.yandex.net/get-vertis-journal/4220003/1200x900n.webp_1714312538656/orig",
        "description": "Рекордсмен скорости, 1600 л.с."
    },
    "🚗 Яхта": {
        "price": 50000000, 
        "sell_price": 40000000, 
        "type": "car",
        "photo": "https://img.freepik.com/premium-photo/large-yacht-floating-night_115919-55008.jpg?semt=ais_hybrid&w=740",
        "description": "30-метровая роскошная яхта"
    },
    "🚙 Частный самолет": {
        "price": 100000000, 
        "sell_price": 80000000, 
        "type": "car",
        "photo": "https://avatars.mds.yandex.net/i?id=52b029f5eb357ab922ff7d80628a9e77_l-16404329-images-thumbs&n=13",
        "description": "Gulfstream G650"
    },
}

# --- Инициализация базы данных ---
def init_db():
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        user_id INTEGER PRIMARY KEY,
        username TEXT,
        balance REAL DEFAULT 1500,
        games_played INTEGER DEFAULT 0,
        best_score INTEGER DEFAULT 0,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        last_bonus_time TEXT
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS granny_games (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        played INTEGER DEFAULT 0,
        won INTEGER DEFAULT 0,
        FOREIGN KEY (user_id) REFERENCES users (user_id)
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS transactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        amount REAL,
        type TEXT,
        description TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users (user_id)
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS mailing_list (
        user_id INTEGER PRIMARY KEY,
        FOREIGN KEY (user_id) REFERENCES users (user_id)
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS group_mailing_list (
        chat_id INTEGER PRIMARY KEY,
        title TEXT
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS property (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        property_type TEXT,
        property_name TEXT,
        price REAL,
        purchased_at TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users (user_id)
    )
    """)

    conn.commit()
    conn.close()

# --- Функции для работы с базой данных ---
def get_user(user_id: int):
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()

    cursor.execute('SELECT * FROM users WHERE user_id = ?', (user_id,))
    user = cursor.fetchone()

    if user:
        cursor.execute('SELECT played, won FROM granny_games WHERE user_id = ?', (user_id,))
        granny_stats = cursor.fetchone()
        if not granny_stats:
            cursor.execute('INSERT INTO granny_games (user_id, played, won) VALUES (?, 0, 0)', (user_id,))
            conn.commit()
            granny_stats = (0, 0)

        user_data = {
            "user_id": user[0],
            "username": user[1],
            "balance": user[2],
            "games_played": user[3],
            "best_score": user[4],
            "created_at": user[5],
            "last_bonus_time": user[6],
            "granny_games": {
                "played": granny_stats[0],
                "won": granny_stats[1]
            }
    }
    else:
        user_data = None

    conn.close()
    return user_data

def create_user(user_id: int, username: str):
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()

    cursor.execute('INSERT INTO users (user_id, username, balance) VALUES (?, ?, ?)',
                  (user_id, username, START_BALANCE))
    cursor.execute('INSERT INTO granny_games (user_id, played, won) VALUES (?, 0, 0)', (user_id,))
    cursor.execute('INSERT INTO transactions (user_id, amount, type, description) VALUES (?, ?, ?, ?)',
                  (user_id, START_BALANCE, "deposit", "Initial balance"))
    cursor.execute('INSERT INTO mailing_list (user_id) VALUES (?)', (user_id,))

    conn.commit()
    conn.close()

def update_user_balance(user_id: int, amount: float, transaction_type: str, description: str = ""):
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()

    cursor.execute('UPDATE users SET balance = balance + ? WHERE user_id = ?', (amount, user_id))
    cursor.execute('INSERT INTO transactions (user_id, amount, type, description) VALUES (?, ?, ?, ?)',
                  (user_id, amount, transaction_type, description))

    conn.commit()
    conn.close()

def update_user_stats(user_id: int, games_played: int = 0, best_score: int = 0):
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()

    if games_played:
        cursor.execute('UPDATE users SET games_played = games_played + ? WHERE user_id = ?',
                      (games_played, user_id))
    if best_score:
        cursor.execute('UPDATE users SET best_score = ? WHERE user_id = ? AND (best_score < ? OR best_score = 0)',
                      (best_score, user_id, best_score))

    conn.commit()
    conn.close()

def update_bonus_time(user_id: int):
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    
    current_time = datetime.now().isoformat()
    cursor.execute('UPDATE users SET last_bonus_time = ? WHERE user_id = ?', (current_time, user_id))
    
    conn.commit()
    conn.close()

def can_claim_bonus(user_id: int) -> bool:
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    
    cursor.execute('SELECT last_bonus_time FROM users WHERE user_id = ?', (user_id,))
    result = cursor.fetchone()
    conn.close()
    
    if not result or not result[0]:
        return True
    
    last_bonus_time = datetime.fromisoformat(result[0])
    current_time = datetime.now()
    time_diff = current_time - last_bonus_time
    
    return time_diff.total_seconds() >= BONUS_COOLDOWN_HOURS * 3600

def get_time_until_next_bonus(user_id: int) -> str:
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    
    cursor.execute('SELECT last_bonus_time FROM users WHERE user_id = ?', (user_id,))
    result = cursor.fetchone()
    conn.close()
    
    if not result or not result[0]:
        return "0 часов 0 минут"
    
    last_bonus_time = datetime.fromisoformat(result[0])
    current_time = datetime.now()
    time_diff = current_time - last_bonus_time
    remaining_seconds = BONUS_COOLDOWN_HOURS * 3600 - time_diff.total_seconds()
    
    if remaining_seconds <= 0:
        return "0 часов 0 минут"
    
    hours = int(remaining_seconds // 3600)
    minutes = int((remaining_seconds % 3600) // 60)
    
    return f"{hours} часов {minutes} минут"

def update_granny_stats(user_id: int, won: bool = False):
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()

    if won:
        cursor.execute('UPDATE granny_games SET played = played + 1, won = won + 1 WHERE user_id = ?', (user_id,))
    else:
        cursor.execute('UPDATE granny_games SET played = played + 1 WHERE user_id = ?', (user_id,))

    conn.commit()
    conn.close()

def get_top_players(limit: int = 10):
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()

    cursor.execute("""
    SELECT user_id, username, balance
    FROM users
    ORDER BY balance DESC
    LIMIT ?
    """, (limit,))

    top_players = cursor.fetchall()
    conn.close()
    return top_players

def get_all_users():
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()

    cursor.execute("SELECT user_id FROM mailing_list")
    users = [row[0] for row in cursor.fetchall()]
    conn.close()
    return users

def get_all_groups():
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()

    cursor.execute("SELECT chat_id, title FROM group_mailing_list")
    groups = cursor.fetchall()
    conn.close()
    return groups

def add_group_to_mailing(chat_id: int, title: str = None):
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()

    try:
        cursor.execute('INSERT OR REPLACE INTO group_mailing_list (chat_id, title) VALUES (?, ?)', (chat_id, title))
        conn.commit()
    except sqlite3.Error as e:
        logger.error(f"Error adding group to mailing: {e}")

    conn.close()

def remove_group_from_mailing(chat_id: int):
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()

    cursor.execute('DELETE FROM group_mailing_list WHERE chat_id = ?', (chat_id,))
    conn.commit()
    conn.close()

def get_user_by_username(username: str):
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()

    cursor.execute('SELECT * FROM users WHERE username = ?', (username,))
    user = cursor.fetchone()
    
    if user:
        user_data = {
            "user_id": user[0],
            "username": user[1],
            "balance": user[2],
            "games_played": user[3],
            "best_score": user[4],
            "created_at": user[5],
            "last_bonus_time": user[6]
        }
    else:
        user_data = None

    conn.close()
    return user_data

# --- Функции для имущества ---
def add_property(user_id: int, property_type: str, property_name: str, price: float):
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()

    cursor.execute('INSERT INTO property (user_id, property_type, property_name, price) VALUES (?, ?, ?, ?)',
                  (user_id, property_type, property_name, price))

    conn.commit()
    conn.close()

def get_user_property(user_id: int):
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()

    cursor.execute('SELECT id, property_type, property_name, price, purchased_at FROM property WHERE user_id = ? ORDER BY price DESC', (user_id,))
    properties = cursor.fetchall()
    
    conn.close()
    
    property_list = []
    for prop in properties:
        # Получаем данные об имуществе из словарей
        prop_data = None
        if prop[2] in HOUSES:
            prop_data = HOUSES[prop[2]]
        elif prop[2] in CARS:
            prop_data = CARS[prop[2]]
        
        property_list.append({
            "id": prop[0],
            "type": prop[1],
            "name": prop[2],
            "price": prop[3],
            "purchased_at": prop[4],
            "photo": prop_data["photo"] if prop_data else "",
            "description": prop_data["description"] if prop_data else "",
            "sell_price": prop_data["sell_price"] if prop_data else prop[3] * 0.8
        })
    
    return property_list

def get_property_total_value(user_id: int):
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()

    cursor.execute('SELECT SUM(price) FROM property WHERE user_id = ?', (user_id,))
    result = cursor.fetchone()
    
    conn.close()
    
    return result[0] if result[0] else 0

def get_property_by_id(property_id: int):
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()

    cursor.execute('SELECT user_id, property_type, property_name, price FROM property WHERE id = ?', (property_id,))
    prop = cursor.fetchone()
    
    conn.close()
    
    if prop:
        # Получаем данные об имуществе из словарей
        prop_data = None
        if prop[2] in HOUSES:
            prop_data = HOUSES[prop[2]]
        elif prop[2] in CARS:
            prop_data = CARS[prop[2]]
        
        return {
            "id": property_id,
            "user_id": prop[0],
            "type": prop[1],
            "name": prop[2],
            "price": prop[3],
            "photo": prop_data["photo"] if prop_data else "",
            "description": prop_data["description"] if prop_data else "",
            "sell_price": prop_data["sell_price"] if prop_data else prop[3] * 0.8
        }
    return None

def sell_property(property_id: int):
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()

    # Получаем информацию об имуществе
    cursor.execute('SELECT user_id, property_name, price FROM property WHERE id = ?', (property_id,))
    prop = cursor.fetchone()
    
    if not prop:
        conn.close()
        return None
    
    user_id = prop[0]
    property_name = prop[1]
    purchase_price = prop[2]
    
    # Определяем цену продажи
    sell_price = None
    if property_name in HOUSES:
        sell_price = HOUSES[property_name]["sell_price"]
    elif property_name in CARS:
        sell_price = CARS[property_name]["sell_price"]
    else:
        sell_price = purchase_price * 0.8  # 80% от цены покупки
    
    # Удаляем имущество и возвращаем деньги
    cursor.execute('DELETE FROM property WHERE id = ?', (property_id,))
    cursor.execute('UPDATE users SET balance = balance + ? WHERE user_id = ?', (sell_price, user_id))
    cursor.execute('INSERT INTO transactions (user_id, amount, type, description) VALUES (?, ?, ?, ?)',
                  (user_id, sell_price, "property_sale", f"Sold {property_name}"))
    
    conn.commit()
    conn.close()
    
    return {
        "property_name": property_name,
        "sell_price": sell_price,
        "user_id": user_id
    }

# --- FSM States ---
class UserState(StatesGroup):
    menu = State()
    playing = State()
    admin_panel = State()
    admin_give = State()
    admin_take = State()
    admin_profile = State()
    admin_mailing = State()
    admin_mailing_photo = State()  # Новое состояние для рассылки с фото
    betting = State()
    granny_game = State()
    transfer = State()
    bonus = State()
    property_menu = State()
    buy_property = State()
    my_property = State()
    select_property_type = State()
    buy_house = State()
    buy_car = State()
    sell_property = State()

# --- Глобальные переменные для хранения состояния игр ---
game_states = {}

# --- Функции для Сапера ---
def create_game_field(size: int, bomb_count: int) -> list[list[str]]:
    field = [[' ' for _ in range(size)] for _ in range(size)]
    bombs_placed = 0
    while bombs_placed < bomb_count:
        x = random.randint(0, size - 1)
        y = random.randint(0, size - 1)
        if field[x][y] != 'B':
            field[x][y] = 'B'
            bombs_placed += 1
    return field

def display_field(field: list[list[str]], revealed: set, current_multiplier: float, game_over: bool = False) -> InlineKeyboardMarkup:
    size = len(field)
    keyboard = []
    info_row = [
        InlineKeyboardButton(text=f"Множитель: {current_multiplier:.2f}x", callback_data="noop"),
        InlineKeyboardButton(text="💰 Забрать выигрыш 💰", callback_data="cashout")
    ]
    keyboard.append(info_row)

    for x in range(size):
        row = []
        for y in range(size):
            if game_over and field[x][y] == 'B':
                cell = "💣"  # Показываем бомбы при завершении игры
            elif (x, y) in revealed:
                cell = " " if field[x][y] != 'B' else "💣"
            else:
                cell = '■'
            row.append(InlineKeyboardButton(text=cell, callback_data=f"saper_{x}_{y}"))  # Изменил префикс на saper_
        keyboard.append(row)
    return InlineKeyboardMarkup(inline_keyboard=keyboard)

def check_win(field: list[list[str]], revealed: set) -> bool:
    size = len(field)
    bomb_count = sum(row.count('B') for row in field)
    return len(revealed) == size * size - bomb_count

# --- Функции для Разминируй бабку ---
async def start_granny_game(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    user = get_user(user_id)
    
    # Проверяем баланс
    if user['balance'] < GRANNY_GAME_PENALTY:
        await message.reply(
            f"⛔ У вас недостаточно средств для игры!\n"
            f"💸 Для игры требуется минимум {GRANNY_GAME_PENALTY} {CURRENCY}\n"
            f"💰 Ваш баланс: {user['balance']} {CURRENCY}\n\n"
            f"🎁 Вы можете получить бонус в меню или пополнить баланс!"
        )
        await state.set_state(UserState.menu)
        return
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔴 Красный провод", callback_data="granny_red")],
        [InlineKeyboardButton(text="🔵 Синий провод", callback_data="granny_blue")],
        [InlineKeyboardButton(text="🟢 Зеленый провод", callback_data="granny_green")],
        [InlineKeyboardButton(text="🟡 Желтый провод", callback_data="granny_yellow")]
    ])

    await message.reply(
        "👵 Бабка случайно села на мину! Нужно перерезать правильный провод, чтобы разминировать её.\n"
        "Выбери провод для перерезания:",
        reply_markup=keyboard
    )
    await state.set_state(UserState.granny_game)

async def handle_granny_game(query: types.CallbackQuery, state: FSMContext):
    user_id = query.from_user.id
    wire_color = query.data.split('_')[1]
    correct_wire = random.choice(["red", "blue", "green", "yellow"])

    if wire_color == correct_wire:
        reward = GRANNY_GAME_REWARD
        update_user_balance(user_id, reward, "win", "Granny game reward")
        update_granny_stats(user_id, won=True)

        user = get_user(user_id)
        await query.answer("✅ Успех! Бабка спасена!")
        await query.message.edit_text(
            f"🎉 Ты перерезал правильный провод ({correct_wire}) и спас бабку!\n"
            f"💸 Ты получаешь {reward} {CURRENCY}!\n"
            f"💰 Твой баланс: {user['balance']} {CURRENCY}",
            reply_markup=None
        )
    else:
        update_user_balance(user_id, -GRANNY_GAME_PENALTY, "penalty", "Incorrect wire in Granny game")
        update_granny_stats(user_id)

        user = get_user(user_id)
        await query.answer("💥 Бах! Бабка взорвалась!")
        await query.message.edit_text(
            f"💣 Ты перерезал не тот провод! Бабка взорвалась!\n"
            f"Правильный провод был: {correct_wire}\n"
            f"💸 С тебя списано {GRANNY_GAME_PENALTY} {CURRENCY} за неудачную попытку.\n"
            f"💰 Твой баланс: {user['balance']} {CURRENCY}\n\n"
            f"Попробуй ещё раз, может повезёт!",
            reply_markup=None
        )

    await state.set_state(UserState.menu)

# --- Клавиатуры ---
def get_menu_keyboard(is_admin: bool = False) -> ReplyKeyboardMarkup:
    keyboard = [
        [KeyboardButton(text="🕹️ Играть в Сапер")],
        [KeyboardButton(text="👤 Профиль"), KeyboardButton(text="🏆 Топ игроков")],
        [KeyboardButton(text="👵 Разминируй бабку"), KeyboardButton(text="💸 Перевод")],
        [KeyboardButton(text="🎁 Бонус"), KeyboardButton(text="🏠 Имущество")],
    ]
    if is_admin:
        keyboard.append([KeyboardButton(text="⚙️ Админ-панель")])
    return ReplyKeyboardMarkup(keyboard=keyboard, resize_keyboard=True)

def get_admin_keyboard() -> ReplyKeyboardMarkup:
    keyboard = [
        [KeyboardButton(text="➕ Выдать Коины"), KeyboardButton(text="➖ Забрать Коины")],
        [KeyboardButton(text="👁️ Посмотреть профиль"), KeyboardButton(text="📢 Рассылка")],
        [KeyboardButton(text="📸 Рассылка с фото"), KeyboardButton(text="🔙 Назад в меню")],
    ]
    return ReplyKeyboardMarkup(keyboard=keyboard, resize_keyboard=True)

def get_property_keyboard() -> ReplyKeyboardMarkup:
    keyboard = [
        [KeyboardButton(text="🏘️ Купить имущество")],
        [KeyboardButton(text="📋 Мое имущество")],
        [KeyboardButton(text="💰 Продать имущество")],
        [KeyboardButton(text="🔙 Назад")]
    ]
    return ReplyKeyboardMarkup(keyboard=keyboard, resize_keyboard=True)

def get_property_type_keyboard() -> ReplyKeyboardMarkup:
    keyboard = [
        [KeyboardButton(text="🏠 Дом / Недвижимость")],
        [KeyboardButton(text="🚗 Автомобиль / Транспорт")],
        [KeyboardButton(text="🔙 Назад")]
    ]
    return ReplyKeyboardMarkup(keyboard=keyboard, resize_keyboard=True)

# --- Функции для создания клавиатур с имуществом ---
def get_houses_keyboard(page: int = 0) -> ReplyKeyboardMarkup:
    houses_list = list(HOUSES.items())
    houses_per_page = 5
    total_pages = (len(houses_list) + houses_per_page - 1) // houses_per_page
    
    start_idx = page * houses_per_page
    end_idx = min(start_idx + houses_per_page, len(houses_list))
    
    keyboard = []
    
    for i in range(start_idx, end_idx):
        house_name, house_data = houses_list[i]
        button_text = f"{house_name} - {house_data['price']:,} {CURRENCY}"
        keyboard.append([KeyboardButton(text=button_text)])
    
    # Кнопки навигации
    nav_buttons = []
    if page > 0:
        nav_buttons.append(KeyboardButton(text="◀️ Назад"))
    if page < total_pages - 1:
        nav_buttons.append(KeyboardButton(text="▶️ Вперед"))
    
    if nav_buttons:
        keyboard.append(nav_buttons)
    
    keyboard.append([KeyboardButton(text="🔙 Назад")])
    
    return ReplyKeyboardMarkup(keyboard=keyboard, resize_keyboard=True)

def get_cars_keyboard(page: int = 0) -> ReplyKeyboardMarkup:
    cars_list = list(CARS.items())
    cars_per_page = 5
    total_pages = (len(cars_list) + cars_per_page - 1) // cars_per_page
    
    start_idx = page * cars_per_page
    end_idx = min(start_idx + cars_per_page, len(cars_list))
    
    keyboard = []
    
    for i in range(start_idx, end_idx):
        car_name, car_data = cars_list[i]
        button_text = f"{car_name} - {car_data['price']:,} {CURRENCY}"
        keyboard.append([KeyboardButton(text=button_text)])
    
    # Кнопки навигации
    nav_buttons = []
    if page > 0:
        nav_buttons.append(KeyboardButton(text="◀️ Назад"))
    if page < total_pages - 1:
        nav_buttons.append(KeyboardButton(text="▶️ Вперед"))
    
    if nav_buttons:
        keyboard.append(nav_buttons)
    
    keyboard.append([KeyboardButton(text="🔙 Назад")])
    
    return ReplyKeyboardMarkup(keyboard=keyboard, resize_keyboard=True)

def get_sell_property_keyboard(properties, page: int = 0) -> ReplyKeyboardMarkup:
    items_per_page = 5
    total_pages = (len(properties) + items_per_page - 1) // items_per_page
    
    start_idx = page * items_per_page
    end_idx = min(start_idx + items_per_page, len(properties))
    
    keyboard = []
    
    for i in range(start_idx, end_idx):
        prop = properties[i]
        button_text = f"{prop['name']} - Куплено за: {prop['price']:,}"
        keyboard.append([KeyboardButton(text=button_text)])
    
    # Кнопки навигации
    nav_buttons = []
    if page > 0:
        nav_buttons.append(KeyboardButton(text="◀️ Назад"))
    if page < total_pages - 1:
        nav_buttons.append(KeyboardButton(text="▶️ Вперед"))
    
    if nav_buttons:
        keyboard.append(nav_buttons)
    
    keyboard.append([KeyboardButton(text="🔙 Назад")])
    
    return ReplyKeyboardMarkup(keyboard=keyboard, resize_keyboard=True)

# --- Обработчики команд ---
async def start_command(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    username = message.from_user.username or message.from_user.first_name or "Player"

    if not get_user(user_id):
        create_user(user_id, username)
        await message.reply(f"🎉 Приветствуем нового игрока! На ваш счет зачислено {START_BALANCE} {CURRENCY}!")

    if message.chat.type != "private":
        chat_title = message.chat.title or f"Группа {message.chat.id}"
        add_group_to_mailing(message.chat.id, chat_title)
        # Автоматически добавляем чат в рассылку без сообщения

    await state.set_state(UserState.menu)
    if message.chat.type == "private":
        await message.reply("👋 Добро пожаловать в BotHub Games!", reply_markup=get_menu_keyboard(user_id == ADMIN_ID))
    else:
        await message.reply("👋 Бот активирован! Используйте команды: бомбы [ставка], балик, топ")

async def menu_handler(message: types.Message, state: FSMContext):
    if message.chat.type != "private":
        return
    
    if message.text == "🕹️ Играть в Сапер":
        await message.reply("💰 Какую ставку вы хотите сделать? (Введите число)")
        await state.set_state(UserState.betting)
    elif message.text == "👤 Профиль":
        await show_profile(message, state)
    elif message.text == "🏆 Топ игроков":
        await show_top_players(message, state)
    elif message.text == "👵 Разминируй бабку":
        await start_granny_game(message, state)
    elif message.text == "💸 Перевод":
        await message.reply("💸 Введите ID пользователя или @username и сумму перевода через пробел (например: 123456789 100 или @username 100)")
        await state.set_state(UserState.transfer)
    elif message.text == "🎁 Бонус":
        await bonus_handler(message, state)
    elif message.text == "🏠 Имущество":
        await property_menu_handler(message, state)
    elif message.text == "⚙️ Админ-панель" and message.from_user.id == ADMIN_ID:
        await admin_panel(message, state)
    else:
        text = message.text.lower()
        if text.startswith("сапер"):
            try:
                bet = float(text.split()[1])
                await start_new_game(message, state, bet)
            except (IndexError, ValueError):
                await message.reply("⚠️ Неверный формат. Используйте: Сапер [ставка]")
        elif text.startswith("бабка") or text.startswith("разминируй бабку"):
            await start_granny_game(message, state)
        elif text.startswith("бонус"):
            await bonus_handler(message, state)
        elif text.startswith("имущество"):
            await property_menu_handler(message, state)
        else:
            await message.reply("🤔 Пожалуйста, выберите опцию из меню.")

# --- Обработчики для групповых сообщений ---
async def handle_group_messages(message: types.Message, state: FSMContext):
    if message.chat.type == "private":
        return
    
    text = message.text.lower().strip()
    user_id = message.from_user.id
    username = message.from_user.username or message.from_user.first_name or "Player"
    
    if not get_user(user_id):
        create_user(user_id, username)
    
    # Автоматически добавляем чат в рассылку
    if message.chat.type in ["group", "supergroup"]:
        chat_title = message.chat.title or f"Группа {message.chat.id}"
        add_group_to_mailing(message.chat.id, chat_title)
    
    # Команда "помощь" для чатов
    if text == "помощь" or text == "команды" or text == "/help":
        await show_group_help(message)
        return
    
    # Кодовые слова для вызова функций
    if text.startswith("балик"):
        await show_profile_in_group(message, state)
    
    elif text.startswith("бомбы"):
        try:
            parts = text.split()
            if len(parts) >= 2:
                bet = float(parts[1])
                await start_new_game_in_group(message, state, bet)
            else:
                await message.reply("⚠️ Используйте: бомбы [ставка]")
        except ValueError:
            await message.reply("⚠️ Ставка должна быть числом")
    
    elif text == "топ" or text.startswith("топ"):
        await show_top_players_in_group(message, state)
    
    elif text == "бабка" or text.startswith("бабка"):
        await message.reply("👵 Игра 'Разминируй бабку' доступна только в личных сообщениях с ботом!")
    
    elif text == "старт" or text == "/start":
        await start_command(message, state)
    
    elif text == "бонус" or text.startswith("бонус"):
        await message.reply("🎁 Бонус доступен только в личных сообщениях с ботом!")
    
    elif text == "имущество" or text.startswith("имущество"):
        await message.reply("🏠 Имущество доступно только в личных сообщениях с ботом!")
    
    elif text == "профиль" or text.startswith("профиль"):
        await show_profile_in_group(message, state)
    
    elif text == "перевод" or text.startswith("перевод"):
        await message.reply("💸 Перевод доступен только в личных сообщениях с ботом!")

async def show_group_help(message: types.Message):
    """Показать справку по командам в групповых чатах"""
    help_text = (
        "🤖 <b>Команды бота в чате:</b>\n\n"
        "• <b>бомбы [ставка]</b> - начать игру в Сапера\n"
        "• <b>балик</b> - показать свой профиль\n"
        "• <b>топ</b> - топ-10 игроков по балансу\n"
        "• <b>профиль</b> - тоже что и 'балик'\n"
        "• <b>помощь</b> - показать эту справку\n"
        "• <b>старт</b> - активировать бота в чате\n\n"
        "🎮 <b>Полные функции доступны в личных сообщениях с ботом:</b>\n"
        "- Игра 'Разминируй бабку'\n"
        "- Перевод монет\n"
        "- Получение бонуса\n"
        "- Покупка и продажа имущества\n"
        "- И многое другое!\n\n"
        "👉 Напишите боту в личку: @GamesBotHub_bot"
    )
    await message.reply(help_text, parse_mode="HTML")

async def start_new_game_in_group(message: types.Message, state: FSMContext, bet: float):
    user_id = message.from_user.id
    user = get_user(user_id)

    if not user:
        await message.reply("⚠️ Пожалуйста, начните с команды /start в личных сообщениях")
        return

    if bet <= 0:
        await message.reply("⛔ Ставка должна быть положительной.")
        return

    if bet > user['balance']:
        await message.reply(f"💸 Недостаточно средств. Ваш баланс: {user['balance']} {CURRENCY}")
        return

    # Списываем ставку и создаем игровую сессию
    update_user_balance(user_id, -bet, "bet", "Minesweeper game bet")

    # Создаем игровое поле и сохраняем состояние игры
    field = create_game_field(GAME_FIELD_SIZE, BOMB_COUNT)
    game_states[user_id] = {
        "field": field,
        "revealed": set(),
        "game_over": False,
        "bet": bet,
        "multiplier_index": 0
    }

    multiplier = WIN_MULTIPLIERS[game_states[user_id]["multiplier_index"]]
    
    # Создаем клавиатуру с кнопкой для перехода в ЛС
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎮 Играть в личных сообщениях", url=f"https://t.me/GamesBotHub_bot?start=game_{user_id}")],
        [InlineKeyboardButton(text="💰 Проверить баланс", callback_data=f"check_balance_{user_id}")]
    ])
    
    await message.reply(
        f"🚀 @{message.from_user.username or message.from_user.first_name} начинает игру в Сапера!\n\n"
        f"💰 Ставка: {bet} {CURRENCY}\n"
        f"📈 Текущий множитель: {multiplier:.2f}x\n"
        f"💣 Бомб на поле: {BOMB_COUNT}\n\n"
        f"⚠️ <b>Игра доступна только в личных сообщениях с ботом!</b>\n"
        f"Нажмите кнопку ниже, чтобы перейти к игре:",
        reply_markup=keyboard,
        parse_mode="HTML"
    )
    
    # Также отправляем сообщение в личку пользователю, если он есть в базе
    try:
        await bot.send_message(
            user_id,
            f"🎮 Вы начали игру в Сапера в чате!\n\n"
            f"💰 Ставка: {bet} {CURRENCY}\n"
            f"📈 Начните игру здесь, кликая на клетки:\n"
            f"Осторожно, бомбы! 💣",
            reply_markup=display_field(field, set(), multiplier)
        )
        # Устанавливаем состояние игры для пользователя
        await state.set_state(UserState.playing)
    except Exception as e:
        logger.error(f"Не удалось отправить сообщение пользователю {user_id}: {e}")
        await message.reply("⚠️ Не удалось отправить вам сообщение. Пожалуйста, начните диалог с ботом в личных сообщениях.")

async def show_profile_in_group(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    user = get_user(user_id)

    if user:
        total_property_value = get_property_total_value(user_id)
        message_text = (
            f"📊 Профиль @{message.from_user.username or message.from_user.first_name}:\n\n"
            f"💰 Баланс: {user['balance']} {CURRENCY}\n"
            f"🏠 Стоимость имущества: {total_property_value} {CURRENCY}\n"
            f"💵 Общий капитал: {user['balance'] + total_property_value} {CURRENCY}\n"
            f"🎮 Сыграно игр: {user['games_played']}\n"
            f"🏆 Лучший результат в 'Сапере': {user['best_score']}\n"
            f"👵 Игр 'Разминируй бабку': {user['granny_games']['played']} (побед: {user['granny_games']['won']})\n\n"
            f"✨ Удачи в новых играх! ✨"
        )
        await message.reply(message_text)
    else:
        await message.reply("⚠️ Произошла ошибка при получении данных профиля.")

async def show_top_players_in_group(message: types.Message, state: FSMContext):
    top_players = get_top_players(10)
    message_text = "🏆 Топ-10 игроков по балансу:\n\n"
    for i, (user_id, username, balance) in enumerate(top_players, 1):
        total_property = get_property_total_value(user_id)
        total_wealth = balance + total_property
        username_display = f"@{username}" if username else "Аноним"
        message_text += f"{i}. {username_display}: {balance:,.0f} {CURRENCY}\n"
        message_text += f"   💎 Имущество: +{total_property:,.0f} {CURRENCY}\n"
        message_text += f"   💰 Всего: {total_wealth:,.0f} {CURRENCY}\n"
    await message.reply(message_text)

# --- Обработчики для Сапера ---
async def betting_handler(message: types.Message, state: FSMContext):
    try:
        bet = float(message.text)
        user_id = message.from_user.id
        user = get_user(user_id)

        if not user:
            await message.reply("⚠️ Пожалуйста, начните с команды /start")
            return

        if bet <= 0:
            await message.reply("⛔ Ставка должна быть положительной.")
            return

        if bet > user['balance']:
            await message.reply(f"💸 Недостаточно средств. Ваш баланс: {user['balance']} {CURRENCY}")
            await state.set_state(UserState.menu)
            return

        await start_new_game(message, state, bet)

    except ValueError:
        await message.reply("⌨️ Пожалуйста, введите число.")

async def start_new_game(message: types.Message, state: FSMContext, bet: float):
    user_id = message.from_user.id
    field = create_game_field(GAME_FIELD_SIZE, BOMB_COUNT)
    game_states[user_id] = {
        "field": field,
        "revealed": set(),
        "game_over": False,
        "bet": bet,
        "multiplier_index": 0
    }

    update_user_balance(user_id, -bet, "bet", "Minesweeper game bet")

    await state.set_state(UserState.playing)
    multiplier = WIN_MULTIPLIERS[game_states[user_id]["multiplier_index"]]
    
    if message.chat.type == "private":
        reply_markup = display_field(field, game_states[user_id]["revealed"], multiplier)
        await message.reply(
            f"🚀 Начинаем игру! Ваша ставка: {bet} {CURRENCY}. Осторожно, бомбы! 💣\n"
            f"📈 Текущий множитель: {multiplier:.2f}x",
            reply_markup=reply_markup
        )
    else:
        # Для групповых чатов создаем игру и отправляем ссылку
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🎮 Играть в личных сообщениях", url=f"https://t.me/GamesBotHub_bot?start=game_{user_id}")]
        ])
        
        await message.reply(
            f"🚀 Начинаем игру! Ваша ставка: {bet} {CURRENCY}. Осторожно, бомбы! 💣\n"
            f"⚠️ Для игры перейдите в личные сообщения с ботом по кнопке ниже:",
            reply_markup=keyboard
        )
        await state.set_state(UserState.menu)

async def handle_saper_callback_query(query: types.CallbackQuery, state: FSMContext):
    try:
        user_id = query.from_user.id
        user = get_user(user_id)

        if not user:
            await query.answer("⚠️ Пожалуйста, начните с команды /start")
            return

        if user_id not in game_states or game_states[user_id]["game_over"]:
            await query.answer("Игра окончена. Начните новую игру.")
            return

        field = game_states[user_id]["field"]
        revealed = game_states[user_id]["revealed"]
        bet = game_states[user_id]["bet"]
        multiplier_index = game_states[user_id]["multiplier_index"]
        current_multiplier = WIN_MULTIPLIERS[multiplier_index]

        if query.data == "cashout":
            win_amount = bet * current_multiplier
            update_user_balance(user_id, win_amount, "win", "Minesweeper game win")
            update_user_stats(user_id, games_played=1)
            game_states[user_id]["game_over"] = True

            history_message = (
                "📜 <b>История BotHub Games:</b>\n\n"
                "BotHub Games был создан группой энтузиастов, увлеченных идеей объединения развлечений и инновационных технологий. "
                "Наша цель - предоставить игрокам захватывающий опыт и возможность испытать удачу в безопасной и честной среде. "
                "Мы постоянно развиваемся и добавляем новые игры, чтобы каждый мог найти что-то по своему вкусу. Спасибо, что вы с нами!"
            )

            await query.message.edit_text("✅ Игра окончена!", reply_markup=None)
            await query.answer("Вы забрали выигрыш!")
            
            if query.message.chat.type == "private":
                reply_markup = get_menu_keyboard(user_id == ADMIN_ID)
            else:
                reply_markup = None
                
            await query.message.answer(
                f"💰 Вы забрали {win_amount:.2f} {CURRENCY}! \n💸 Ваш баланс: {user['balance']:.2f} {CURRENCY}.\n\n" + history_message,
                parse_mode="HTML",
                reply_markup=reply_markup
            )

            await state.set_state(UserState.menu)
            return

        # Обработка клика по клетке (префикс saper_)
        if query.data.startswith("saper_"):
            x, y = map(int, query.data[6:].split('_'))

            if (x, y) in revealed:
                await query.answer("Эта клетка уже открыта.")
                return

            revealed.add((x, y))

            if field[x][y] == 'B':
                await query.answer("💥 Бум! Игра окончена.")
                game_states[user_id]["game_over"] = True
                update_user_stats(user_id, games_played=1)

                final_field_markup = display_field(field, revealed, current_multiplier, game_over=True)
                await query.message.edit_reply_markup(reply_markup=final_field_markup)

                history_message = (
                    "📜 <b>История BotHub Games:</b>\n\n"
                    "BotHub Games был создан группой энтузиастов, увлеченных идеей объединения развлечений и инновационных технологий. "
                    "Наша цель - предоставить игрокам захватывающий опыт и возможность испытать удачу в безопасной и честной среде. "
                    "Мы постоянно развиваемся и добавляем новые игры, чтобы каждый мог найти что-то по своему вкусу. Спасибо, что вы с нами!"
                )

                await state.set_state(UserState.menu)

                user = get_user(user_id)
                if user['balance'] < 0:
                    update_user_balance(user_id, -user['balance'], "adjustment", "Balance reset to zero")
                    
                    if query.message.chat.type == "private":
                        reply_markup = get_menu_keyboard(user_id == ADMIN_ID)
                    else:
                        reply_markup = None
                        
                    await query.message.answer(
                        f"💥 Вы наткнулись на бомбу! Игра окончена.\n💸 Ваш баланс: 0 {CURRENCY}. \n⚠️ Баланс обнулен.\n\n"+history_message,
                        reply_markup=reply_markup,
                        parse_mode="HTML"
                    )
                else:
                    if query.message.chat.type == "private":
                        reply_markup = get_menu_keyboard(user_id == ADMIN_ID)
                    else:
                        reply_markup = None
                        
                    await query.message.answer(
                        f"💥 Вы наткнулись на бомбу! Игра окончена.\n💸 Ваш баланс: {user['balance']} {CURRENCY}.\n\n"+history_message,
                        reply_markup=reply_markup,
                        parse_mode="HTML"
                    )
            else:
                if multiplier_index < len(WIN_MULTIPLIERS) - 1:
                    multiplier_index += 1
                    game_states[user_id]["multiplier_index"] = multiplier_index
                    await query.answer(f"✅ Клик! \n📈 Множитель увеличен до {WIN_MULTIPLIERS[multiplier_index]:.2f}x")
                else:
                    await query.answer("🔥 Клик! \n🏆 Достигнут максимальный множитель!")

                current_multiplier = WIN_MULTIPLIERS[multiplier_index]
                field_markup = display_field(field, revealed, current_multiplier)
                await query.message.edit_reply_markup(reply_markup=field_markup)

    except Exception as e:
        logger.error(f"Error in handle_saper_callback_query: {e}")
        await query.answer("Произошла ошибка. Попробуйте снова.")

# --- Обработчики для профиля и топа ---
async def show_profile(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    user = get_user(user_id)

    if user:
        time_until_bonus = get_time_until_next_bonus(user_id)
        can_get_bonus = can_claim_bonus(user_id)
        total_property_value = get_property_total_value(user_id)
        user_properties = get_user_property(user_id)
        
        bonus_info = "🎁 Бонус доступен!" if can_get_bonus else f"⏳ До следующего бонуса: {time_until_bonus}"
        
        message_text = (
            f"📊 <b>Ваш профиль:</b>\n\n"
            f"🆔 ID: <code>{user['user_id']}</code>\n"
            f"👤 Имя: @{user['username']}\n"
            f"💰 Баланс: {user['balance']:,.0f} {CURRENCY}\n"
            f"🏠 Стоимость имущества: {total_property_value:,.0f} {CURRENCY}\n"
            f"💵 Общий капитал: {user['balance'] + total_property_value:,.0f} {CURRENCY}\n"
            f"📦 Кол-во объектов: {len(user_properties)} шт.\n\n"
            f"🎮 Сыграно игр: {user['games_played']}\n"
            f"🏆 Лучший результат в 'Сапере': {user['best_score']}\n"
            f"👵 Игр 'Разминируй бабку': {user['granny_games']['played']} (побед: {user['granny_games']['won']})\n\n"
            f"{bonus_info}"
        )
        await message.reply(message_text, parse_mode="HTML")
    else:
        await message.reply("⚠️ Произошла ошибка при получении данных профиля.")

async def show_top_players(message: types.Message, state: FSMContext):
    top_players = get_top_players(10)
    message_text = "🏆 <b>Топ-10 игроков по балансу:</b>\n\n"
    for i, (user_id, username, balance) in enumerate(top_players, 1):
        total_property = get_property_total_value(user_id)
        total_wealth = balance + total_property
        message_text += f"{i}. @{username or 'Unknown'} (ID: {user_id}):\n"
        message_text += f"   💰 Баланс: {balance:,.0f} {CURRENCY}\n"
        message_text += f"   🏠 Имущество: +{total_property:,.0f} {CURRENCY}\n"
        message_text += f"   💵 Всего: {total_wealth:,.0f} {CURRENCY}\n\n"
    await message.reply(message_text, parse_mode="HTML")

# --- Обработчики для перевода ---
async def transfer_handler(message: types.Message, state: FSMContext):
    try:
        parts = message.text.split()
        if len(parts) != 2:
            raise ValueError

        target_identifier = parts[0]
        amount = float(parts[1])
        user_id = message.from_user.id
        user = get_user(user_id)

        if not user:
            await message.reply("⚠️ Пожалуйста, начните с команды /start")
            return

        if amount <= 0:
            await message.reply("⛔ Сумма перевода должна быть положительной.")
            return

        if amount > user['balance']:
            await message.reply(f"💸 Недостаточно средств. Ваш баланс: {user['balance']} {CURRENCY}")
            return

        # Определяем получателя по ID или username
        if target_identifier.startswith('@'):
            target_user = get_user_by_username(target_identifier[1:])
            if not target_user:
                await message.reply("⚠️ Пользователь с таким username не найден.")
                return
            target_id = target_user['user_id']
        else:
            target_id = int(target_identifier)
            target_user = get_user(target_id)
            if not target_user:
                await message.reply("⚠️ Пользователь с таким ID не найден.")
                return

        if target_id == user_id:
            await message.reply("⚠️ Нельзя переводить самому себе.")
            return

        fee = amount * TRANSFER_FEE
        net_amount = amount - fee

        update_user_balance(user_id, -amount, "transfer_out", f"Transfer to {target_id}")
        update_user_balance(target_id, net_amount, "transfer_in", f"Transfer from {user_id}")
        update_user_balance(ADMIN_ID, fee, "fee", f"Transfer fee from {user_id} to {target_id}")

        user = get_user(user_id)
        await message.reply(
            f"✅ Перевод успешно выполнен!\n\n"
            f"👤 Отправитель: @{user['username']} (ID: {user_id})\n"
            f"👤 Получатель: @{target_user['username']} (ID: {target_id})\n\n"
            f"💸 Переведено: {amount:,.0f} {CURRENCY}\n"
            f"💰 Комиссия ({TRANSFER_FEE*100}%): {fee:,.0f} {CURRENCY}\n"
            f"💳 Получателю зачислено: {net_amount:,.0f} {CURRENCY}\n\n"
            f"💰 Ваш баланс: {user['balance']:,.0f} {CURRENCY}"
        )
        await state.set_state(UserState.menu)

    except (ValueError, IndexError):
        await message.reply("⚠️ Неверный формат. Используйте: [ID пользователя или @username] [сумма]")
    except Exception as e:
        logger.error(f"Error in transfer_handler: {e}")
        await message.reply("⚠️ Произошла ошибка при выполнении перевода.")

# --- Обработчики для бонуса ---
async def bonus_handler(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    user = get_user(user_id)
    
    if not user:
        await message.reply("⚠️ Пожалуйста, начните с команды /start")
        return
    
    if can_claim_bonus(user_id):
        update_user_balance(user_id, BONUS_AMOUNT, "bonus", "Daily bonus")
        update_bonus_time(user_id)
        
        user = get_user(user_id)
        await message.reply(
            f"🎉 Поздравляем! Вы получили бонус {BONUS_AMOUNT:,.0f} {CURRENCY}!\n\n"
            f"💰 Ваш баланс: {user['balance']:,.0f} {CURRENCY}\n"
            f"⏳ Следующий бонус будет доступен через {BONUS_COOLDOWN_HOURS} часов\n\n"
            f"✨ Удачи в играх!"
        )
    else:
        time_until_bonus = get_time_until_next_bonus(user_id)
        await message.reply(
            f"⏳ Вы уже получали бонус недавно!\n\n"
            f"💰 Ваш текущий баланс: {user['balance']:,.0f} {CURRENCY}\n"
            f"🎁 До следующего бонуса: {time_until_bonus}\n\n"
            f"💡 Бонус можно получать каждые {BONUS_COOLDOWN_HOURS} часов"
        )
    
    await state.set_state(UserState.menu)

# --- Обработчики для имущества ---
async def property_menu_handler(message: types.Message, state: FSMContext):
    await state.set_state(UserState.property_menu)
    await message.reply(
        "🏠 <b>Меню имущества</b>\n\n"
        "Здесь вы можете покупать, продавать и просматривать свое имущество.\n"
        "Имущество - это показатель вашего статуса и успеха в игре!",
        reply_markup=get_property_keyboard(),
        parse_mode="HTML"
    )

async def buy_property_handler(message: types.Message, state: FSMContext):
    await state.set_state(UserState.select_property_type)
    await message.reply(
        "🛍️ <b>Выберите тип имущества:</b>\n\n"
        "🏠 Дома / Недвижимость - от 15,000 до 250,000,000 монет\n"
        "🚗 Автомобили / Транспорт - от 5,000 до 100,000,000 монет",
        reply_markup=get_property_type_keyboard(),
        parse_mode="HTML"
    )

async def my_property_handler(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    user = get_user(user_id)
    
    if not user:
        await message.reply("⚠️ Пожалуйста, начните с команды /start")
        return
    
    properties = get_user_property(user_id)
    total_value = get_property_total_value(user_id)
    
    if not properties:
        await message.reply(
            "📭 <b>У вас еще нет имущества</b>\n\n"
            "🏘️ Перейдите в раздел 'Купить имущество', чтобы приобрести свою первую недвижимость или транспорт!",
            parse_mode="HTML"
        )
        return
    
    # Отправляем первое сообщение с информацией
    message_text = (
        f"📋 <b>Ваше имущество:</b> {len(properties)} объектов на сумму {total_value:,.0f} {CURRENCY}\n\n"
        f"💰 <b>Общий капитал:</b> {user['balance'] + total_value:,.0f} {CURRENCY}\n\n"
        f"<i>Просматривайте ваше имущество с фотографиями и описаниями!</i>"
    )
    
    await message.reply(message_text, parse_mode="HTML")
    
    # Отправляем каждое имущество отдельным сообщением с фото
    for i, prop in enumerate(properties):
        prop_type_emoji = "🏠" if prop['type'] == 'house' else "🚗"
        
        caption = (
            f"{prop_type_emoji} <b>{prop['name']}</b>\n\n"
            f"📝 <b>Описание:</b> {prop['description']}\n"
            f"💰 <b>Стоимость покупки:</b> {prop['price']:,.0f} {CURRENCY}\n"
            f"💸 <b>Цена продажи:</b> {prop['sell_price']:,.0f} {CURRENCY}\n"
            f"📅 <b>Дата покупки:</b> {prop['purchased_at'][:10]}\n"
            f"🆔 <b>ID объекта:</b> <code>{prop['id']}</code>"
        )
        
        try:
            if prop['photo']:
                await message.answer_photo(
                    prop['photo'],
                    caption=caption,
                    parse_mode="HTML"
                )
            else:
                await message.answer(
                    caption,
                    parse_mode="HTML"
                )
        except Exception as e:
            logger.error(f"Error sending property photo: {e}")
            await message.answer(
                caption,
                parse_mode="HTML"
            )
        
        # Небольшая задержка между сообщениями
        if i < len(properties) - 1:
            await asyncio.sleep(0.5)

async def sell_property_menu_handler(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    user = get_user(user_id)
    
    if not user:
        await message.reply("⚠️ Пожалуйста, начните с команды /start")
        return
    
    properties = get_user_property(user_id)
    
    if not properties:
        await message.reply(
            "📭 <b>У вас нет имущества для продажи</b>\n\n"
            "🏘️ Сначала приобретите имущество в разделе 'Купить имущество'!",
            parse_mode="HTML"
        )
        await state.set_state(UserState.property_menu)
        return
    
    await state.set_state(UserState.sell_property)
    await state.update_data(sell_page=0, sell_properties=properties)
    
    await message.reply(
        f"💰 <b>Продажа имущества</b>\n\n"
        f"У вас {len(properties)} объектов на продажу.\n"
        f"Выберите имущество для продажи (вы получите 80% от стоимости покупки):",
        reply_markup=get_sell_property_keyboard(properties, 0),
        parse_mode="HTML"
    )

async def select_property_type_handler(message: types.Message, state: FSMContext):
    if message.text == "🏠 Дом / Недвижимость":
        await state.set_state(UserState.buy_house)
        await state.update_data(house_page=0)
        await message.reply(
            "🏠 <b>Выберите недвижимость для покупки:</b>\n\n"
            "Имущество - это показатель вашего статуса в игре!\n"
            "Чем дороже объект, тем выше престиж.\n\n"
            "<i>Используйте кнопки навигации для просмотра всех вариантов.</i>",
            reply_markup=get_houses_keyboard(0),
            parse_mode="HTML"
        )
    elif message.text == "🚗 Автомобиль / Транспорт":
        await state.set_state(UserState.buy_car)
        await state.update_data(car_page=0)
        await message.reply(
            "🚗 <b>Выберите транспорт для покупки:</b>\n\n"
            "От классического ВАЗа до частного самолета!\n"
            "Покажите всем, что вы настоящий победитель!\n\n"
            "<i>Используйте кнопки навигации для просмотра всех вариантов.</i>",
            reply_markup=get_cars_keyboard(0),
            parse_mode="HTML"
        )
    elif message.text == "🔙 Назад":
        await state.set_state(UserState.property_menu)
        await message.reply("🏠 <b>Меню имущества</b>", reply_markup=get_property_keyboard(), parse_mode="HTML")
    else:
        await message.reply("Пожалуйста, выберите опцию из меню.")

async def buy_house_handler(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    user = get_user(user_id)
    
    if not user:
        await message.reply("⚠️ Пожалуйста, начните с команды /start")
        return
    
    data = await state.get_data()
    current_page = data.get('house_page', 0)
    
    # Проверяем навигацию
    if message.text == "◀️ Назад":
        if current_page > 0:
            current_page -= 1
            await state.update_data(house_page=current_page)
            await message.reply(
                f"🏠 <b>Страница {current_page + 1}</b>",
                reply_markup=get_houses_keyboard(current_page),
                parse_mode="HTML"
            )
        return
    elif message.text == "▶️ Вперед":
        current_page += 1
        await state.update_data(house_page=current_page)
        await message.reply(
            f"🏠 <b>Страница {current_page + 1}</b>",
            reply_markup=get_houses_keyboard(current_page),
            parse_mode="HTML"
        )
        return
    elif message.text == "🔙 Назад":
        await state.set_state(UserState.select_property_type)
        await message.reply("🛍️ <b>Выберите тип имущества:</b>", 
                          reply_markup=get_property_type_keyboard(),
                          parse_mode="HTML")
        return
    
    # Ищем выбранный дом
    house_found = None
    for house_name, house_data in HOUSES.items():
        if message.text.startswith(house_name):
            house_found = (house_name, house_data)
            break
    
    if not house_found:
        await message.reply("⚠️ Пожалуйста, выберите дом из списка.")
        return
    
    house_name, house_data = house_found
    price = house_data["price"]
    
    # Отправляем фото и информацию о доме
    caption = (
        f"🏠 <b>{house_name}</b>\n\n"
        f"📝 <b>Описание:</b> {house_data['description']}\n"
        f"💰 <b>Стоимость:</b> {price:,} {CURRENCY}\n"
        f"💸 <b>Цена продажи:</b> {house_data['sell_price']:,} {CURRENCY}\n\n"
        f"<i>Хотите купить эту недвижимость?</i>"
    )
    
    # Создаем клавиатуру с кнопками подтверждения
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Купить", callback_data=f"buy_house_{house_name}")],
        [InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_purchase")]
    ])
    
    try:
        if house_data['photo']:
            await message.answer_photo(
                house_data['photo'],
                caption=caption,
                parse_mode="HTML",
                reply_markup=keyboard
            )
        else:
            await message.reply(
                caption,
                parse_mode="HTML",
                reply_markup=keyboard
            )
    except Exception as e:
        logger.error(f"Error sending house photo: {e}")
        await message.reply(
            caption,
            parse_mode="HTML",
            reply_markup=keyboard
        )

async def buy_car_handler(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    user = get_user(user_id)
    
    if not user:
        await message.reply("⚠️ Пожалуйста, начните с команды /start")
        return
    
    data = await state.get_data()
    current_page = data.get('car_page', 0)
    
    # Проверяем навигацию
    if message.text == "◀️ Назад":
        if current_page > 0:
            current_page -= 1
            await state.update_data(car_page=current_page)
            await message.reply(
                f"🚗 <b>Страница {current_page + 1}</b>",
                reply_markup=get_cars_keyboard(current_page),
                parse_mode="HTML"
            )
        return
    elif message.text == "▶️ Вперед":
        current_page += 1
        await state.update_data(car_page=current_page)
        await message.reply(
            f"🚗 <b>Страница {current_page + 1}</b>",
            reply_markup=get_cars_keyboard(current_page),
            parse_mode="HTML"
        )
        return
    elif message.text == "🔙 Назад":
        await state.set_state(UserState.select_property_type)
        await message.reply("🛍️ <b>Выберите тип имущества:</b>", 
                          reply_markup=get_property_type_keyboard(),
                          parse_mode="HTML")
        return
    
    # Ищем выбранную машину
    car_found = None
    for car_name, car_data in CARS.items():
        if message.text.startswith(car_name):
            car_found = (car_name, car_data)
            break
    
    if not car_found:
        await message.reply("⚠️ Пожалуйста, выберите транспорт из списка.")
        return
    
    car_name, car_data = car_found
    price = car_data["price"]
    
    # Отправляем фото и информацию о машине
    caption = (
        f"🚗 <b>{car_name}</b>\n\n"
        f"📝 <b>Описание:</b> {car_data['description']}\n"
        f"💰 <b>Стоимость:</b> {price:,} {CURRENCY}\n"
        f"💸 <b>Цена продажи:</b> {car_data['sell_price']:,} {CURRENCY}\n\n"
        f"<i>Хотите купить этот транспорт?</i>"
    )
    
    # Создаем клавиатуру с кнопками подтверждения
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Купить", callback_data=f"buy_car_{car_name}")],
        [InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_purchase")]
    ])
    
    try:
        if car_data['photo']:
            await message.answer_photo(
                car_data['photo'],
                caption=caption,
                parse_mode="HTML",
                reply_markup=keyboard
            )
        else:
            await message.reply(
                caption,
                parse_mode="HTML",
                reply_markup=keyboard
            )
    except Exception as e:
        logger.error(f"Error sending car photo: {e}")
        await message.reply(
            caption,
            parse_mode="HTML",
            reply_markup=keyboard
        )

async def sell_property_handler(message: types.Message, state: FSMContext):
    user_id = message.from_user.id
    user = get_user(user_id)
    
    if not user:
        await message.reply("⚠️ Пожалуйста, начните с команды /start")
        return
    
    data = await state.get_data()
    properties = data.get('sell_properties', [])
    current_page = data.get('sell_page', 0)
    
    # Проверяем навигацию
    if message.text == "◀️ Назад":
        if current_page > 0:
            current_page -= 1
            await state.update_data(sell_page=current_page)
            await message.reply(
                f"💰 <b>Страница {current_page + 1}</b>",
                reply_markup=get_sell_property_keyboard(properties, current_page),
                parse_mode="HTML"
            )
        return
    elif message.text == "▶️ Вперед":
        current_page += 1
        await state.update_data(sell_page=current_page)
        await message.reply(
            f"💰 <b>Страница {current_page + 1}</b>",
            reply_markup=get_sell_property_keyboard(properties, current_page),
            parse_mode="HTML"
        )
        return
    elif message.text == "🔙 Назад":
        await state.set_state(UserState.property_menu)
        await message.reply("🏠 <b>Меню имущества</b>", reply_markup=get_property_keyboard(), parse_mode="HTML")
        return
    
    # Ищем выбранное имущество для продажи
    prop_found = None
    for prop in properties:
        if message.text.startswith(prop['name']):
            prop_found = prop
            break
    
    if not prop_found:
        await message.reply("⚠️ Пожалуйста, выберите имущество из списка.")
        return
    
    # Отправляем фото и информацию об имуществе для продажи
    prop_type_emoji = "🏠" if prop_found['type'] == 'house' else "🚗"
    sell_price = prop_found['sell_price']
    
    caption = (
        f"{prop_type_emoji} <b>{prop_found['name']}</b>\n\n"
        f"📝 <b>Описание:</b> {prop_found['description']}\n"
        f"💰 <b>Куплено за:</b> {prop_found['price']:,} {CURRENCY}\n"
        f"💸 <b>Цена продажи:</b> {sell_price:,} {CURRENCY}\n"
        f"📉 <b>Потери при продаже:</b> {prop_found['price'] - sell_price:,} {CURRENCY}\n\n"
        f"<i>Хотите продать это имущество за {sell_price:,} {CURRENCY}?</i>"
    )
    
    # Создаем клавиатуру с кнопками подтверждения
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Продать", callback_data=f"sell_property_{prop_found['id']}")],
        [InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_sale")]
    ])
    
    try:
        if prop_found['photo']:
            await message.answer_photo(
                prop_found['photo'],
                caption=caption,
                parse_mode="HTML",
                reply_markup=keyboard
            )
        else:
            await message.reply(
                caption,
                parse_mode="HTML",
                reply_markup=keyboard
            )
    except Exception as e:
        logger.error(f"Error sending property photo for sale: {e}")
        await message.reply(
            caption,
            parse_mode="HTML",
            reply_markup=keyboard
        )

async def property_back_handler(message: types.Message, state: FSMContext):
    if message.text == "🔙 Назад":
        await state.set_state(UserState.menu)
        await message.reply("🔙 Возвращаемся в главное меню...", 
                          reply_markup=get_menu_keyboard(message.from_user.id == ADMIN_ID))

# --- Обработчики для покупки/продажи имущества через callback ---
async def handle_property_callback(query: types.CallbackQuery, state: FSMContext):
    user_id = query.from_user.id
    user = get_user(user_id)
    
    if not user:
        await query.answer("⚠️ Пожалуйста, начните с команды /start")
        return
    
    try:
        if query.data.startswith("buy_house_"):
            house_name = query.data[10:]  # Убираем "buy_house_"
            
            if house_name not in HOUSES:
                await query.answer("❌ Ошибка: имущество не найдено")
                return
            
            house_data = HOUSES[house_name]
            price = house_data["price"]
            
            if user['balance'] < price:
                await query.answer("⛔ Недостаточно средств!")
                await query.message.edit_caption(
                    caption=query.message.caption + f"\n\n❌ <b>Недостаточно средств!</b>\n💸 Нужно: {price:,} {CURRENCY}\n💰 У вас: {user['balance']:,} {CURRENCY}",
                    parse_mode="HTML"
                )
                return
            
            # Покупаем дом
            update_user_balance(user_id, -price, "property_purchase", f"Purchased {house_name}")
            add_property(user_id, "house", house_name, price)
            
            user = get_user(user_id)
            await query.answer("✅ Поздравляем с покупкой!")
            await query.message.edit_caption(
                caption=query.message.caption + f"\n\n🎉 <b>Покупка успешно завершена!</b>\n💰 Ваш баланс: {user['balance']:,} {CURRENCY}",
                parse_mode="HTML",
                reply_markup=None
            )
            
        elif query.data.startswith("buy_car_"):
            car_name = query.data[8:]  # Убираем "buy_car_"
            
            if car_name not in CARS:
                await query.answer("❌ Ошибка: транспорт не найден")
                return
            
            car_data = CARS[car_name]
            price = car_data["price"]
            
            if user['balance'] < price:
                await query.answer("⛔ Недостаточно средств!")
                await query.message.edit_caption(
                    caption=query.message.caption + f"\n\n❌ <b>Недостаточно средств!</b>\n💸 Нужно: {price:,} {CURRENCY}\n💰 У вас: {user['balance']:,} {CURRENCY}",
                    parse_mode="HTML"
                )
                return
            
            # Покупаем машину
            update_user_balance(user_id, -price, "property_purchase", f"Purchased {car_name}")
            add_property(user_id, "car", car_name, price)
            
            user = get_user(user_id)
            await query.answer("✅ Поздравляем с покупкой!")
            await query.message.edit_caption(
                caption=query.message.caption + f"\n\n🎉 <b>Покупка успешно завершена!</b>\n💰 Ваш баланс: {user['balance']:,} {CURRENCY}",
                parse_mode="HTML",
                reply_markup=None
            )
            
        elif query.data.startswith("sell_property_"):
            property_id = int(query.data[14:])  # Убираем "sell_property_"
            
            # Продаем имущество
            result = sell_property(property_id)
            
            if not result:
                await query.answer("❌ Ошибка при продаже имущества")
                return
            
            user = get_user(user_id)
            await query.answer("✅ Имущество продано!")
            await query.message.edit_caption(
                caption=query.message.caption + f"\n\n💰 <b>Продажа завершена!</b>\n💸 Вы получили: {result['sell_price']:,} {CURRENCY}\n💰 Ваш баланс: {user['balance']:,} {CURRENCY}",
                parse_mode="HTML",
                reply_markup=None
            )
            
        elif query.data == "cancel_purchase":
            await query.answer("❌ Покупка отменена")
            await query.message.delete()
            
        elif query.data == "cancel_sale":
            await query.answer("❌ Продажа отменена")
            await query.message.delete()
            
    except Exception as e:
        logger.error(f"Error in handle_property_callback: {e}")
        await query.answer("❌ Произошла ошибка. Попробуйте снова.")

# --- Админ-панель ---
async def admin_panel(message: types.Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        await message.reply("⛔ У вас нет прав доступа к админ-панели.")
        return

    await state.set_state(UserState.admin_panel)
    await message.reply("⚙️ Добро пожаловать в админ-панель!", reply_markup=get_admin_keyboard())

async def admin_give_handler(message: types.Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        await message.reply("⛔ У вас нет прав доступа к админ-панели.")
        return

    try:
        parts = message.text.split()
        if len(parts) != 2:
            raise ValueError

        target_identifier = parts[0]
        amount = float(parts[1])
        
        # Определяем пользователя по ID или username
        if target_identifier.startswith('@'):
            target_user = get_user_by_username(target_identifier[1:])
            if not target_user:
                await message.reply("⚠️ Пользователь с таким username не найден.")
                return
            target_id = target_user['user_id']
        else:
            target_id = int(target_identifier)
            target_user = get_user(target_id)
            if not target_user:
                await message.reply("⚠️ Пользователь с таким ID не найден.")
                return

        update_user_balance(target_id, amount, "admin_give", f"Admin gift from {ADMIN_ID}")
        target_user = get_user(target_id)
        await message.reply(f"✅ Пользователю @{target_user['username']} (ID: {target_id}) выдано {amount:,.0f} {CURRENCY}.")
        await state.set_state(UserState.admin_panel)

    except (ValueError, IndexError):
        await message.reply("⚠️ Неверный формат. Используйте: [ID пользователя или @username] [сумма]")

async def admin_take_handler(message: types.Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        await message.reply("⛔ У вас нет прав доступа к админ-панели.")
        return

    try:
        parts = message.text.split()
        if len(parts) != 2:
            raise ValueError

        target_identifier = parts[0]
        amount = float(parts[1])
        
        # Определяем пользователя по ID или username
        if target_identifier.startswith('@'):
            target_user = get_user_by_username(target_identifier[1:])
            if not target_user:
                await message.reply("⚠️ Пользователь с таким username не найден.")
                return
            target_id = target_user['user_id']
        else:
            target_id = int(target_identifier)
            target_user = get_user(target_id)
            if not target_user:
                await message.reply("⚠️ Пользователь с таким ID не найден.")
                return

        update_user_balance(target_id, -amount, "admin_take", f"Admin penalty from {ADMIN_ID}")
        target_user = get_user(target_id)
        await message.reply(f"✅ У пользователя @{target_user['username']} (ID: {target_id}) списано {amount:,.0f} {CURRENCY}.")
        await state.set_state(UserState.admin_panel)

    except (ValueError, IndexError):
        await message.reply("⚠️ Неверный формат. Используйте: [ID пользователя или @username] [сумма]")

async def admin_profile_handler(message: types.Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        await message.reply("⛔ У вас нет прав доступа к админ-панели.")
        return

    try:
        target_identifier = message.text
        
        # Определяем пользователя по ID или username
        if target_identifier.startswith('@'):
            target_user = get_user_by_username(target_identifier[1:])
            if not target_user:
                await message.reply("⚠️ Пользователь с таким username не найден.")
                return
            target_id = target_user['user_id']
        else:
            target_id = int(target_identifier)
            target_user = get_user(target_id)
            if not target_user:
                await message.reply("⚠️ Пользователь с таким ID не найден.")
                return

        cursor = sqlite3.connect(DATABASE_NAME).cursor()
        cursor.execute('SELECT played, won FROM granny_games WHERE user_id = ?', (target_id,))
        granny_stats = cursor.fetchone()
        if not granny_stats:
            granny_stats = (0, 0)

        time_until_bonus = get_time_until_next_bonus(target_id)
        properties = get_user_property(target_id)
        total_property_value = get_property_total_value(target_id)
        
        message_text = (
            f"📊 <b>Профиль пользователя @{target_user['username']}:</b>\n\n"
            f"🆔 ID: <code>{target_user['user_id']}</code>\n"
            f"💰 Баланс: {target_user['balance']:,.0f} {CURRENCY}\n"
            f"🏠 Стоимость имущества: {total_property_value:,.0f} {CURRENCY}\n"
            f"💵 Общий капитал: {target_user['balance'] + total_property_value:,.0f} {CURRENCY}\n"
            f"🎮 Сыграно игр: {target_user['games_played']}\n"
            f"🏆 Лучший результат в 'Сапере': {target_user['best_score']}\n"
            f"👵 Игр 'Разминируй бабку': {granny_stats[0]} (побед: {granny_stats[1]})\n"
            f"📅 Дата регистрации: {target_user['created_at']}\n"
            f"🎁 До следующего бонуса: {time_until_bonus}\n"
            f"⏰ Последний бонус: {target_user['last_bonus_time'] or 'Никогда'}"
        )
        
        if properties:
            message_text += f"\n\n🏠 <b>Имущество ({len(properties)} шт.):</b>"
            for prop in properties[:5]:  # Показываем первые 5
                message_text += f"\n• {prop['name']} - {prop['price']:,} {CURRENCY}"
            if len(properties) > 5:
                message_text += f"\n• ... и еще {len(properties) - 5} объектов"
        
        await message.reply(message_text, parse_mode="HTML")
        await state.set_state(UserState.admin_panel)

    except ValueError:
        await message.reply("⚠️ Пожалуйста, введите ID пользователя или @username.")

# --- Новая рассылка без заголовка и с фото ---
async def admin_mailing_handler(message: types.Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        await message.reply("⛔ У вас нет прав доступа к админ-панели.")
        return

    await state.set_state(UserState.admin_mailing)
    await message.reply(
        "📢 <b>Отправьте текст для рассылки:</b>\n\n"
        "• Сообщение будет отправлено как есть, без заголовка 'Рассылка от администратора'\n"
        "• Отправляется во все чаты, где есть бот\n"
        "• Пользователи получат сообщение без заголовка\n\n"
        "<i>Просто отправьте текст сообщения:</i>",
        parse_mode="HTML"
    )

async def admin_mailing_photo_handler(message: types.Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        await message.reply("⛔ У вас нет прав доступа к админ-панели.")
        return

    await state.set_state(UserState.admin_mailing_photo)
    await message.reply(
        "📸 <b>Отправьте фото с подписью для рассылки:</b>\n\n"
        "• Отправьте фото с подписью (текстом под фото)\n"
        "• Сообщение будет отправлено во все чаты\n"
        "• Без заголовка 'Рассылка от администратора'\n\n"
        "<i>Просто отправьте фото с подписью:</i>",
        parse_mode="HTML"
    )

async def handle_mailing_text(message: types.Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        return
    
    mailing_text = message.text
    groups = get_all_groups()

    success_count = 0
    failed_count = 0

    # Отправляем в группы
    for chat_id, title in groups:
        try:
            await bot.send_message(chat_id, mailing_text)
            success_count += 1
        except Exception as e:
            logger.error(f"Failed to send message to group {chat_id} ({title}): {e}")
            failed_count += 1

    await message.reply(
        f"📢 <b>Рассылка завершена!</b>\n\n"
        f"✅ Успешно отправлено: {success_count} чатов\n"
        f"❌ Не удалось отправить: {failed_count} чатов",
        parse_mode="HTML"
    )
    await state.set_state(UserState.admin_panel)

async def handle_mailing_photo(message: types.Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        return
    
    # Проверяем, есть ли фото в сообщении
    if not message.photo:
        await message.reply("⚠️ Пожалуйста, отправьте фото с подписью.")
        return
    
    caption = message.caption or ""
    groups = get_all_groups()

    success_count = 0
    failed_count = 0

    # Отправляем фото с подписью в группы
    for chat_id, title in groups:
        try:
            await bot.send_photo(
                chat_id=chat_id,
                photo=message.photo[-1].file_id,  # Берем самую большую версию фото
                caption=caption
            )
            success_count += 1
        except Exception as e:
            logger.error(f"Failed to send photo to group {chat_id} ({title}): {e}")
            failed_count += 1

    await message.reply(
        f"📸 <b>Рассылка с фото завершена!</b>\n\n"
        f"✅ Успешно отправлено: {success_count} чатов\n"
        f"❌ Не удалось отправить: {failed_count} чатов",
        parse_mode="HTML"
    )
    await state.set_state(UserState.admin_panel)

async def admin_back_handler(message: types.Message, state: FSMContext):
    await state.set_state(UserState.menu)
    await message.reply("🔙 Возвращаемся в главное меню...", reply_markup=get_menu_keyboard(True))

# --- Обработчики для админ-панели ---
async def admin_menu_handler(message: types.Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        await message.reply("⛔ У вас нет прав доступа к админ-панели.")
        return

    if message.text == "➕ Выдать Коины":
        await message.reply("💸 Введите ID пользователя или @username и сумму для выдачи через пробел (например: 123456789 100 или @username 100)")
        await state.set_state(UserState.admin_give)
    elif message.text == "➖ Забрать Коины":
        await message.reply("💸 Введите ID пользователя или @username и сумму для списания через пробел (например: 123456789 100 или @username 100)")
        await state.set_state(UserState.admin_take)
    elif message.text == "👁️ Посмотреть профиль":
        await message.reply("👤 Введите ID пользователя или @username для просмотра профиля:")
        await state.set_state(UserState.admin_profile)
    elif message.text == "📢 Рассылка":
        await admin_mailing_handler(message, state)
    elif message.text == "📸 Рассылка с фото":
        await admin_mailing_photo_handler(message, state)
    elif message.text == "🔙 Назад в меню":
        await admin_back_handler(message, state)
    else:
        await message.reply("🤔 Пожалуйста, выберите опцию из меню админ-панели.")

# --- Основная функция ---
async def main():
    global bot, dp
    
    # Инициализация базы данных
    init_db()
    
    # Создание бота и диспетчера
    bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode="HTML"))
    dp = Dispatcher(storage=MemoryStorage())

    # Регистрация обработчиков сообщений
    dp.message.register(start_command, CommandStart())
    dp.message.register(handle_group_messages, F.chat.type.in_(["group", "supergroup"]))
    dp.message.register(menu_handler, UserState.menu)
    dp.message.register(betting_handler, UserState.betting)
    dp.message.register(transfer_handler, UserState.transfer)
    dp.message.register(admin_menu_handler, UserState.admin_panel)
    dp.message.register(admin_give_handler, UserState.admin_give)
    dp.message.register(admin_take_handler, UserState.admin_take)
    dp.message.register(admin_profile_handler, UserState.admin_profile)
    dp.message.register(handle_mailing_text, UserState.admin_mailing)
    dp.message.register(handle_mailing_photo, UserState.admin_mailing_photo, F.photo)
    
    # Обработчики для имущества
    dp.message.register(buy_property_handler, UserState.property_menu, F.text == "🏘️ Купить имущество")
    dp.message.register(my_property_handler, UserState.property_menu, F.text == "📋 Мое имущество")
    dp.message.register(sell_property_menu_handler, UserState.property_menu, F.text == "💰 Продать имущество")
    dp.message.register(property_back_handler, UserState.property_menu, F.text == "🔙 Назад")
    
    dp.message.register(select_property_type_handler, UserState.select_property_type)
    dp.message.register(buy_house_handler, UserState.buy_house)
    dp.message.register(buy_car_handler, UserState.buy_car)
    dp.message.register(sell_property_handler, UserState.sell_property)
    
    # Регистрация callback-обработчиков с правильными фильтрами
    # Обработчик для Сапера
    dp.callback_query.register(handle_saper_callback_query, 
                               lambda query: query.data.startswith("saper_") or 
                                            query.data == "cashout" or 
                                            query.data == "noop")
    
    # Обработчик для бабки
    dp.callback_query.register(handle_granny_game, 
                               lambda query: query.data.startswith("granny_"))
    
    # Обработчик для имущества
    dp.callback_query.register(handle_property_callback, 
                               lambda query: query.data.startswith("buy_house_") or 
                                            query.data.startswith("buy_car_") or 
                                            query.data.startswith("sell_property_") or 
                                            query.data in ["cancel_purchase", "cancel_sale"])
    
    # Обработчик для проверки баланса в чате
    dp.callback_query.register(
        lambda query: query.data.startswith("check_balance_"),
        F.data.startswith("check_balance_")
    )
    
    async def handle_check_balance(query: types.CallbackQuery):
        try:
            user_id = int(query.data.split("_")[2])
            user = get_user(user_id)
            if user:
                await query.answer(f"💰 Ваш баланс: {user['balance']} {CURRENCY}", show_alert=True)
            else:
                await query.answer("❌ Пользователь не найден", show_alert=True)
        except:
            await query.answer("❌ Ошибка при проверке баланса", show_alert=True)

    dp.callback_query.register(handle_check_balance)

    # Установка команд бота
    await bot.set_my_commands([
        BotCommand(command="start", description="Запустить бота"),
        BotCommand(command="profile", description="Показать профиль"),
        BotCommand(command="top", description="Топ игроков"),
        BotCommand(command="bonus", description="Получить бонус"),
        BotCommand(command="property", description="Мое имущество"),
        BotCommand(command="help", description="Помощь")
    ])

    logger.info("Бот запущен!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())