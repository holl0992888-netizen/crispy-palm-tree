import os
import asyncio
import logging
from dotenv import load_dotenv
from google import genai
from pyrogram import Client, filters
from pyrogram.types import Message

# Налаштування логів для контролю реклами
logging.basicConfig(level=logging.INFO, format="%(asctime)s - [%(levelname)s] - %(message)s")

load_dotenv()

# СПИСОК КАНАЛІВ-ДОНОРІВ: де бот буде ловити пости та писати коментарі.
# Сюди вписані великі українські ігрові та ІТ канали. Можна міняти.
TARGET_CHANNELS = ["itc_ua", "playua", "gamedev_dou", "rozetka_games", "OLDboiUA"]

# Ініціалізація безкоштовного ШІ Gemini
gemini_client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

# Ініціалізація Рекламного Юзер-бота
app = Client(
    name="commentator_session",
    api_id=int(os.getenv("API_ID", 0)),
    api_hash=os.getenv("API_HASH", "")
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
       самі клікали на твій профіль (а в профілі у нас стоїть посилання на канал "Ігри Цін").
    4. Мова: природна, розмовна українська мова без русизмів.
    """
    try:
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

    # Чекаємо 20 секунд, щоб коментар виглядав природно, а не як миттєвий спам робота
    await asyncio.sleep(20)

    # Генеруємо коментар через Gemini
    comment = generate_sh_comment(post_text)
    if not comment:
        return

    try:
        # Юзер-бот автоматично пише коментар під постом
        await client.send_message(
            chat_id=message.chat.id,
            text=comment,
            reply_to_message_id=message.id
        )
        logging.info(f"✅ ШІ-коментар успішно залишено під постом у {message.chat.username}!")
    except Exception as e:
        logging.error(f"❌ Не вдалося відправити коментар: {e}")

if __name__ == "__main__":
    logging.info("🚀 Запуск автономного ШІ-Коментатора...")
    app.run()
