import asyncio
import aiosqlite
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from groq import Groq

# 🔑 ВСТАВЬ СЮДА НОВЫЕ КЛЮЧИ
BOT_TOKEN = "8763108644:AAGyZUPMgH5xO-_z5t3NUQZimVXLr--9_S4"
GROQ_API_KEY = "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"

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
client = Groq(api_key=GROQ_API_KEY)

DB_NAME = "bot.db"
ADMIN_ID = 6804877465


# 🧠 БАЗА
async def init_db():
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            user_id INTEGER,
            role TEXT,
            content TEXT
        )
        """)
        await db.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY
        )
        """)
        await db.commit()


# 💾 СОХРАНЕНИЕ
async def save_message(user_id, role, content):
    if not content or not str(content).strip():
        return

    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute(
            "INSERT INTO messages VALUES (?, ?, ?)",
            (user_id, role, content)
        )
        await db.execute(
            "INSERT OR IGNORE INTO users VALUES (?)",
            (user_id,)
        )
        await db.commit()


# 📖 ИСТОРИЯ
async def get_history(user_id, limit=8):
    async with aiosqlite.connect(DB_NAME) as db:
        cursor = await db.execute(
            "SELECT role, content FROM messages WHERE user_id=? ORDER BY rowid DESC LIMIT ?",
            (user_id, limit)
        )
        rows = await cursor.fetchall()

    return [
        {"role": r[0], "content": r[1]}
        for r in reversed(rows)
        if r and r[1] and str(r[1]).strip()
    ]


# 👋 START
@dp.message(Command("start"))
async def start(message: types.Message):
    await message.answer(
        "👋 Привет!\n\n"
        "Я твой AI помощник Aivo 🤖\n\n"
        "💬 Просто напиши свой вопрос"
    )


# 📊 STATS (ТОЛЬКО АДМИН)
@dp.message(Command("stats"))
async def stats(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        return await message.answer("⛔ Нет доступа")

    async with aiosqlite.connect(DB_NAME) as db:
        cursor = await db.execute("SELECT COUNT(*) FROM users")
        count = await cursor.fetchone()

    await message.answer(f"👥 Пользователей: {count[0]}")


# 🤖 ЧАТ
@dp.message()
async def chat(message: types.Message):
    user_id = message.from_user.id
    text = message.text

    if not text or text.startswith("/"):
        return

    try:
        await save_message(user_id, "user", text)
        history = await get_history(user_id)

        system_prompt = """
Ты умный AI помощник "Aivo".

ВАЖНО:
- Твоё имя строго Aivo
- Никогда не называй себя Groq или ChatGPT
- Отвечай просто и понятно
- Сначала коротко, потом объяснение
- Если не уверен — скажи честно "не уверен"
"""

        # 🧠 МОДЕЛЬ
        model_name = "llama-3.3-70b-versatile"

        response = client.chat.completions.create(
            model=model_name,
            messages=[
                {"role": "system", "content": system_prompt},
                *history
            ],
            temperature=0.5,
            max_tokens=600
        )

        answer = response.choices[0].message.content.strip()

        await save_message(user_id, "assistant", answer)
        await message.answer(answer)

    except Exception as e:
        await message.answer(f"⚠️ Ошибка:\n{e}")


# 🚀 ЗАПУСК
async def main():
    await init_db()
    print("🚀 Aivo BOT STARTED")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())