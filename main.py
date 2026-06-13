import os
import asyncio
import logging
from dotenv import load_dotenv
from google import genai
from pyrogram import Client, filters
from pyrogram.types import Message

# Налаштування логів для повного контролю просування
logging.basicConfig(
    level=logging.INFO, 
    format="%(asctime)s - [%(levelname)s] - %(message)s"
)

load_dotenv()

# СПИСОК КАНАЛІВ-ДОНОРІВ: де бот ловить пости та пише коментарі.
TARGET_CHANNELS = ["itc_ua", "playua", "gamedev_dou", "rozetka_games", "OLDboiUA"]

# Ініціалізація безкоштовного ШІ Gemini
gemini_client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

# Завантажуємо згенеровану текстову сесію з налаштувань хостингу
session_str = os.getenv("SESSION_STRING")

if not session_str:
    logging.error("❌ КРИТИЧНА ПОМИЛКА: SESSION_STRING не знайдено у змінних на Railway!")

# Ініціалізація Рекламного Юзер-бота через текстову сесію (без створення файлів)
app = Client(
    name="commentator_session",
    api_id=int(os.getenv("API_ID", 0)),
    api_hash=os.getenv("API_HASH", ""),
    session_string=session_str
)

def generate_sh_comment(post_text: str) -> str:
    """
    Gemini 2.5 Flash миттєво генерує експертний або дотепний ігровий коментар.
    """
    prompt = f"""
    Ти — залучений геймер, підписник ігрового каналу. Напиши короткий, цікавий та дотепний коментар 
    українською мовою до цього нового поста: "{post_text}".
    
    Критерії коментаря:
    1. Він має бути строго по темі поста (ігри, залізо, новини).
    2. Довжина: максимум 1-2 коротких речення.
    3. НЕ пиши прямого спаму на кшталт "підпишіться на мій канал". Пиши так цікаво, щоб люди 
       самі клікали на твій профіль (а в профілі у нас стоїть посилання на канал "Ігри Цін" @hhh_play).
    4. Мова: природна, розмовна українська мова без русизмів.
    """
    try:
        # Чітка і стабільна робота з моделлю gemini-2.5-flash
        response = gemini_client.models.generate_content(
            model='gemini-2.5-flash',
            contents=prompt,
        )
        return response.text.strip()
    except Exception as e:
        logging.error(f"❌ Збій Gemini API: {e}")
        return ""

@app.on_message(filters.chat(TARGET_CHANNELS))
async def new_post_listener(client: Client, message: Message):
    """
    Стежимо за виходом нових постів у геймерських каналах.
    """
    post_text = message.text or message.caption or ""
    if not post_text:
        return
        
    logging.info(f"📣 Вийшов новий пост у каналі: {message.chat.username}. Готуємо ШІ-коментар...")

    # Чекаємо 20 секунд для природності, щоб коментар не виглядав як миттєвий спам робота
    await asyncio.sleep(20)

    # Генеруємо коментар через Gemini 2.5 Flash
    comment = generate_sh_comment(post_text)
    if not comment:
        return

    try:
        # Юзер-бот автоматично пише коментар під постом через офіційний метод відповіді
        await client.send_message(
            chat_id=message.chat.id,
            text=comment,
            reply_to_message_id=message.id
        )
        logging.info(f"✅ ШІ-коментар успішно залишено під постом у {message.chat.username}!")
    except Exception as e:
        logging.error(f"❌ Не вдалося відправити коментар: {e}")

async def start_application():
    """
    Правильний асинхронний запуск клієнта Telegram без конфліктів петлі подій.
    """
    logging.info("🤖 Авторизація та запуск клієнта Telegram...")
    async with app:
        logging.info("🕵️ ШІ-Коментатор успішно підключився до мережі! Слухаємо канали...")
        # Тримаємо додаток активним у фоні
        while True:
            await asyncio.sleep(3600)

if __name__ == "__main__":
    logging.info("🚀 Запуск безкоштовного автономного ШІ-Коментатора на Railway...")
    try:
        # Запуск через чистий асинхронний цикл Python
        asyncio.run(start_application())
    except (KeyboardInterrupt, SystemExit):
        logging.info("🛑 Роботу ШІ-Коментатора зупинено.")
