from telethon import TelegramClient, events
import nest_asyncio
import asyncio
import os
import json
import random
import sqlite3
import sys
import re

nest_asyncio.apply()

# API ID و Hash رسمی تلگرام
api_id = 2040
api_hash = "b18441a1ff607e10a989891a5462e627"

session_name = "winston_session"
enemies_file = "enemies.json"

# لود دشمن‌ها
if os.path.exists(enemies_file):
    with open(enemies_file, "r") as f:
        enemies = set(json.load(f))
else:
    enemies = set()

# لیست جواب‌ها به دشمنان
enemy_responses = [
    "کیر تو کس ننت",
    "خاله خارکصه",
    "خاله کص خار",
    "ننت از افق کوروش بیشتر مشتری داره",
    "ننه زیبا",
    "ننه صورتی",
    "انقد ننت سکسیه شورتش رو انداختم رو آنتن سوپر پخش کرد",
    "کیر تو خاندانت"
]

# فهرست کلمات فحش
bad_words = [
    "مادر", "کصننت", "کص ننت", "مادر جنده", "بی ناموص", "کص ننه", "سیک"
]

client = TelegramClient(session_name, api_id, api_hash)

def save_enemies():
    with open(enemies_file, "w") as f:
        json.dump(list(enemies), f)

def extract_user_id(replied_msg):
    if replied_msg.sender_id:
        return replied_msg.sender_id
    elif replied_msg.from_id and hasattr(replied_msg.from_id, "user_id"):
        return replied_msg.from_id.user_id
    elif replied_msg.fwd_from and replied_msg.fwd_from.from_id:
        if hasattr(replied_msg.fwd_from.from_id, "user_id"):
            return replied_msg.fwd_from.from_id.user_id
    return None

# اضافه کردن دشمن
@client.on(events.NewMessage(pattern="(?i)^this is$", outgoing=True))
async def add_enemy(event):
    if event.is_reply:
        replied_msg = await event.get_reply_message()
        user_id = extract_user_id(replied_msg)
        if user_id:
            enemies.add(user_id)
            save_enemies()
            await event.respond("✅ به لیست دشمنان اضافه شد")
        else:
            await event.respond("⚠ نتونستم آی‌دی کاربر رو پیدا کنم")
    else:
        await event.respond("⚠ روی پیام طرف ریپلای کن")

# حذف دشمن
@client.on(events.NewMessage(pattern="(?i)^this is not$", outgoing=True))
async def remove_enemy(event):
    if event.is_reply:
        replied_msg = await event.get_reply_message()
        user_id = extract_user_id(replied_msg)
        if user_id and user_id in enemies:
            enemies.remove(user_id)
            save_enemies()
            await event.respond("❌ از لیست دشمنان حذف شد")
        else:
            await event.respond("⚠ کاربر در لیست نبود یا آی‌دی پیدا نشد")
    else:
        await event.respond("⚠ روی پیام طرف ریپلای کن")

# جواب به دشمنان
@client.on(events.NewMessage(incoming=True))
async def reply_enemy(event):
    if event.sender_id in enemies:
        await event.reply(random.choice(enemy_responses))

# جواب به فحش بعد از کلمه وینستون
@client.on(events.NewMessage(incoming=True))
async def reply_to_badwords(event):
    text = event.raw_text.lower()
    if "وینستون" in text:
        for bad in bad_words:
            if bad in text:
                await event.reply(random.choice(enemy_responses))
                break

# ذخیره عکس/فیلم در گالری با دستور up
@client.on(events.NewMessage(pattern="(?i)^up$", outgoing=True))
async def download_media(event):
    if event.is_reply:
        replied_msg = await event.get_reply_message()
        if replied_msg.media:
            gallery_path = "/storage/emulated/0/DCIM/Camera"
            os.makedirs(gallery_path, exist_ok=True)
            path = await replied_msg.download_media(file=gallery_path)

            # رفرش گالری
            os.system(f'am broadcast -a android.intent.action.MEDIA_SCANNER_SCAN_FILE -d "file://{path}"')

            # نوتیفیکیشن سیستمی (نیاز به termux-api)
            os.system(f'termux-notification --title "دانلود کامل شد" --content "📥 {os.path.basename(path)} در گالری ذخیره شد"')

            await event.respond(f"📥 ذخیره شد: {os.path.basename(path)}")
        else:
            await event.respond("⚠ پیامی که ریپلای کردی مدیا نداره")
    else:
        await event.respond("⚠ روی عکس یا ویدیو ریپلای کن و up رو بفرست")

# اسپم با الگوی متن-تعداد-
@client.on(events.NewMessage(outgoing=True))
async def spam_message(event):
    text = event.raw_text
    match = re.match(r"(.+)-(\d+)-$", text)
    if match:
        msg_to_send = match.group(1)
        count = int(match.group(2))
        if count > 0:
            for _ in range(count):
                await event.respond(msg_to_send)
            await event.delete()

async def main():
    try:
        print("📱 ورود به اکانت تلگرام...")
        await client.start(
            phone=lambda: input("📞 شماره تلفن با کد کشور: "),
            password=lambda: input("🔑 رمز عبور دو مرحله‌ای (در صورت فعال بودن): ")
        )
        print("✅ ربات فعال شد. منتظر پیام‌ها هستم...")
        await client.run_until_disconnected()
    except sqlite3.OperationalError as e:
        if "database is locked" in str(e).lower():
            print("⚠ مشکل قفل دیتابیس! حذف فایل سشن و بستن برنامه...")
            try:
                await client.disconnect()
            except:
                pass
            if os.path.exists(f"{session_name}.session"):
                os.remove(f"{session_name}.session")
            print("🔄 لطفا برنامه را دوباره اجرا کنید.")
            sys.exit()
        else:
            raise e

if __name__ == "__main__":
    asyncio.run(main())
