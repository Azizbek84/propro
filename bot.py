import os
import sys
import asyncio
import random
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))
LIBS_DIR = BASE_DIR / 'libs'
if LIBS_DIR.exists() and str(LIBS_DIR) not in sys.path:
    sys.path.insert(0, str(LIBS_DIR))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'kinobot_site.settings')

import django
django.setup()

from django.utils import timezone
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, types, F
from aiogram.client.default import DefaultBotProperties
from aiogram.filters import CommandStart, Command
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.enums import ParseMode
from aiogram.utils.formatting import Bold, Italic, Code, Text, Underline, Strikethrough

from kinobot.models import Kino, TelegramUser, YordamSorov, Reklama

load_dotenv()

BOT_TOKEN = os.getenv('BOT_TOKEN', '')
ADMIN_PASSWORD = os.getenv('ADMIN_PASSWORD', 'root')
ADMIN_CHAT_IDS_STR = os.getenv('ADMIN_CHAT_IDS', '')

ADMIN_CHAT_IDS = set()
if ADMIN_CHAT_IDS_STR:
    for cid in ADMIN_CHAT_IDS_STR.split(','):
        cid = cid.strip()
        if cid.isdigit():
            ADMIN_CHAT_IDS.add(int(cid))

if not BOT_TOKEN:
    print("XATO: .env faylida BOT_TOKEN o'rnatilmagan!")
    print("BotFather dan token oling va .env fayliga yozing.")
    sys.exit(1)

bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
storage = MemoryStorage()
dp = Dispatcher(storage=storage)

authenticated_admins = set()

GREETING_STICKERS = [
    "CAACAgIAAxkBAAEFOZ9nAAG_0f4rXbV2vY2R3ZQV7Yd5VwAC6gADMNSDPw0Gp0qBqP_aHgQ",
    "CAACAgIAAxkBAAEFOaNnAAG_0f5AAL97wQqKqT-YXx7d9ZgAAuwGAAIzqAgqAAAAZ1L97s38OB4E",
    "CAACAgIAAxkBAAEFOaVnAAG_0f7vZ3Rr3TqXz9xP5dX1k9gAAsIFAAI84iAqAAAAZ1L9z7Y2sR4E",
]
HELP_STICKERS = [
    "CAACAgIAAxkBAAEFOahnAAG_0gE0q4vV2vC7YqK3G1f0ZwAC0AADMNSDPxoQH45p0o2gHgQ",
]
SUCCESS_STICKERS = [
    "CAACAgIAAxkBAAEFOaNnAAG_0f5AAL97wQqKqT-YXx7d9ZgAAuwGAAIzqAgqAAAAZ1L97s38OB4E",
]
SEARCH_STICKERS = [
    "CAACAgIAAxkBAAEFOahnAAG_0gE0q4vV2vC7YqK3G1f0ZwAC0AADMNSDPxoQH45p0o2gHgQ",
]
ADMIN_STICKERS = [
    "CAACAgIAAxkBAAEFOaVnAAG_0f7vZ3Rr3TqXz9xP5dX1k9gAAsIFAAI84iAqAAAAZ1L9z7Y2sR4E",
]
ERROR_STICKERS = [
    "CAACAgIAAxkBAAEFOZ9nAAG_0f4rXbV2vY2R3ZQV7Yd5VwAC6gADMNSDPw0Gp0qBqP_aHgQ",
]

LINE = "━━━━━━━━━━━━━━━━━━━━━━━"
RAINBOW_LINE = "🔴🟠🟡🟢🔵🟣"


def rainbow_header(title: str) -> str:
    return f"{RAINBOW_LINE}\n<b>{title}</b>\n{RAINBOW_LINE}"


async def send_random_sticker(chat_id, stickers):
    if not stickers:
        return
    sticker = random.choice(stickers)
    try:
        await bot.send_sticker(chat_id=chat_id, sticker=sticker)
    except Exception:
        pass


class FormHelp(StatesGroup):
    waiting_for_help_text = State()


class FormAdminAuth(StatesGroup):
    waiting_for_password = State()


class FormAddMovie(StatesGroup):
    waiting_for_code = State()
    waiting_for_name = State()
    waiting_for_details = State()


class FormSearch(StatesGroup):
    waiting_for_code = State()


class FormDeleteMovie(StatesGroup):
    waiting_for_code = State()


class FormAd(StatesGroup):
    waiting_for_text = State()


def get_or_create_user(message: types.Message) -> TelegramUser:
    user_id = message.from_user.id
    username = message.from_user.username
    first_name = message.from_user.first_name
    last_name = message.from_user.last_name
    user, created = TelegramUser.objects.get_or_create(
        user_id=user_id,
        defaults={
            'username': username,
            'first_name': first_name,
            'last_name': last_name,
        }
    )
    if not created:
        changed = False
        if username and user.username != username:
            user.username = username
            changed = True
        if first_name and user.first_name != first_name:
            user.first_name = first_name
            changed = True
        if last_name and user.last_name != last_name:
            user.last_name = last_name
            changed = True
        user.last_active = timezone.now()
        if changed:
            user.save()
        else:
            user.save(update_fields=['last_active'])
    return user


async def notify_admins_about_help(sorov: YordamSorov):
    text = (
        f"📨 {rainbow_header('YANGI YORDAM SO\u2018ROVI')}\n\n"
        f"👤 <b>Foydalanuvchi:</b> {sorov.user.first_name or 'Noma\u2018lum'} "
        f"{sorov.user.last_name or ''}\n"
        f"🆔 <b>ID:</b> <code>{sorov.user.user_id}</code>\n"
    )
    if sorov.user.username:
        text += f"📛 <b>Username:</b> @{sorov.user.username}\n"
    text += (
        f"⏰ <b>Sana:</b> {sorov.created_at.strftime('%d.%m.%Y %H:%M')}\n\n"
        f"💬 <b>Xabar:</b>\n<i>{sorov.xabar}</i>\n\n"
        f"{LINE}\n🟢 Javob berish uchun foydalanuvchiga yozing!"
    )
    for cid in ADMIN_CHAT_IDS:
        try:
            await bot.send_message(chat_id=cid, text=text)
        except Exception as e:
            print(f"Admin {cid} ga xabar yuborishda xatolik: {e}")


@dp.message(CommandStart())
async def cmd_start(message: types.Message):
    user = get_or_create_user(message)
    is_new = user.joined_at == user.last_active

    await send_random_sticker(message.chat.id, GREETING_STICKERS)
    await asyncio.sleep(0.1)

    emoji = "🎉" if is_new else "👋"
    text = (
        f"{rainbow_header(f'{emoji} ASSALOMU ALAYKUM!')}\n\n"
        f"🤗 <b>Hurmatli,</b> <u>{message.from_user.first_name or 'do‘stim'}</u>!\n\n"
        f"🎬 <b>Kino</b> botimizga <span class=\"tg-spoiler\">xush kelibsiz</span>! "
        f"Bu yerdan siz har qanday kinoni kodlari orqali tezda topishingiz mumkin.\n\n"
        f"{LINE}\n\n"
        f"📌 <b>Mavjud buyruqlar:</b>\n\n"
        f"🏠 /start — Botni qayta ishga tushirish\n"
        f"🔎 /search — Kino qidirish (kodi yoki nomi)\n"
        f"🆔 /myID — Telegram ID raqamingiz\n"
        f"💡 /help — Admin bilan bog‘lanish\n\n"
        f"{LINE}\n\n"
        f"💎 <i>Masalan:</i> <b>3</b> deb yozsangiz, 3-kodli kino darhol chiqadi!\n\n"
        f"🎞 Omad tilaymiz! 🍿"
    )
    await message.answer(text)


@dp.message(Command('myID'))
async def cmd_myid(message: types.Message):
    get_or_create_user(message)
    await send_random_sticker(message.chat.id, SUCCESS_STICKERS)
    text = (
        f"{rainbow_header('🆔 SIZNING ID RAQAMINGIZ')}\n\n"
        f"👤 Sizning Telegram ID:\n\n"
        f"🔢 <code>{message.from_user.id}</code>\n\n"
        f"{LINE}\n"
        f"💡 Bu raqamni adminlarga yuborishingiz mumkin!"
    )
    await message.answer(text)


@dp.message(Command('search'))
async def cmd_search(message: types.Message, state: FSMContext):
    get_or_create_user(message)
    args = message.text.split(maxsplit=1)
    if len(args) > 1:
        query = args[1].strip()
        await do_search(message, query)
        return
    await send_random_sticker(message.chat.id, SEARCH_STICKERS)
    await state.set_state(FormSearch.waiting_for_code)
    text = (
        f"{rainbow_header('🔍 KINO QIDIRISH')}\n\n"
        f"👇 Iltimos, quyidagilardan birini kiriting:\n\n"
        f"🔢 <b>Kino kodi</b> — masalan: <code>3</code>\n"
        f"📝 <b>Kino nomi</b> — masalan: <b>Matritsa</b>\n\n"
        f"{LINE}\n"
        f"💎 Darxolat! Natijalar darhol chiqadi ⚡"
    )
    await message.answer(text)


@dp.message(FormSearch.waiting_for_code)
async def process_search(message: types.Message, state: FSMContext):
    await state.clear()
    await do_search(message, message.text.strip())


async def do_search(message: types.Message, query: str):
    results = []
    if query.isdigit():
        results = list(Kino.objects.filter(kod=int(query)))
    if not results:
        results = list(Kino.objects.filter(nomi__icontains=query))[:20]

    if not results:
        await send_random_sticker(message.chat.id, ERROR_STICKERS)
        text = (
            f"{rainbow_header('❌ HECH NARSA TOPILMADI')}\n\n"
            f"🗂 <b>So'rov:</b> <i>\"{query}\"</i>\n\n"
            f"😔 Afsuski, bu so'rov bo'yicha kino topilmadi.\n"
            f"✅ Ehtimol, noto'g'ri kod yoki nom kiritdingiz.\n\n"
            f"{LINE}\n"
            f"💡 Yana bir bor urinib ko'ring yoki /search ni bosing!"
        )
        await message.answer(text)
        return

    await send_random_sticker(message.chat.id, SEARCH_STICKERS)
    await asyncio.sleep(0.1)

    if len(results) > 1:
        header = (
            f"{rainbow_header(f'✅ {len(results)} TA KINO TOPILDI')}\n\n"
            f"🔎 <b>So'rov:</b> <i>\"{query}\"</i>\n\n"
            f"{LINE}\n"
        )
        await message.answer(header)
        await asyncio.sleep(0.15)

    for idx, kino in enumerate(results, 1):
        caption = f"🎬 {rainbow_header(f'{kino.kod}. {kino.nomi}')}\n\n"
        if kino.janr:
            caption += f"🎭 <b>Janr:</b> <i>{kino.janr}</i>\n"
        if kino.yil:
            caption += f"📅 <b>Yil:</b> <code>{kino.yil}</code>\n"
        if kino.davomiylik:
            caption += f"⏱ <b>Davomiylik:</b> <i>{kino.davomiylik}</i>\n"
        if kino.til:
            caption += f"🌐 <b>Til:</b> <u>{kino.til}</u>\n"
        if kino.tavsif:
            caption += f"\n📝 <b>Tavsif:</b>\n{kino.tavsif}\n"
        if kino.kino_url:
            caption += f"\n🚀 <a href=\"{kino.kino_url}\">👉 TOMOSHA QILISH / YUKLAB OLISH 👈</a>\n\n"
        caption += f"\n{LINE}\n💎 Kino kodi: <b>#{kino.kod}</b> 🍿"

        if kino.rasm_url:
            try:
                await bot.send_photo(
                    chat_id=message.chat.id,
                    photo=kino.rasm_url,
                    caption=caption,
                )
            except Exception:
                await message.answer(caption, disable_web_page_preview=False)
        else:
            await message.answer(caption, disable_web_page_preview=False)
        await asyncio.sleep(0.2)


@dp.message(Command('help'))
async def cmd_help(message: types.Message, state: FSMContext):
    get_or_create_user(message)
    await send_random_sticker(message.chat.id, HELP_STICKERS)
    await state.set_state(FormHelp.waiting_for_help_text)
    text = (
        f"{rainbow_header('💡 YORDAM XIZMATI')}\n\n"
        f"🤝 <b>Assalomu alaykum!</b> Biz har doim siz bilan!\n\n"
        f"📝 Quyidagilarga yordam bera olamiz:\n"
        f"✅ Kino topishda yordam\n"
        f"✅ Xatoliklarni bartaraf etish\n"
        f"✅ Yangi kino qo'shish so'rovi\n"
        f"✅ Taklif va shikoyatlar\n\n"
        f"{LINE}\n\n"
        f"✍️ Iltimos, muammoingizni <b>to'liq</b> va <b>aniq</b> yozing.\n"
        f"⏱ Sizning xabaringiz <u>darhol administratorlarga</u> yuboriladi!\n\n"
        f"💎 Tez orada javob olasiz! 😊"
    )
    await message.answer(text)


@dp.message(FormHelp.waiting_for_help_text)
async def process_help(message: types.Message, state: FSMContext):
    await state.clear()
    user = get_or_create_user(message)
    sorov = YordamSorov.objects.create(user=user, xabar=message.text or 'Matn keltirilmagan')
    await notify_admins_about_help(sorov)
    await send_random_sticker(message.chat.id, SUCCESS_STICKERS)
    text = (
        f"{rainbow_header('✅ QABUL QILINDI!')}\n\n"
        f"🙏 <b>Rahmat!</b> So'rovingiz muvaffaqiyatli yuborildi.\n\n"
        f"📋 <b>Sizning xabaringiz:</b>\n<i>{message.text}</i>\n\n"
        f"{LINE}\n"
        f"⏰ Tez orada <u>adminlarimiz</u> siz bilan bog'lanadi!\n\n"
        f"🌟 Omad tilaymiz!"
    )
    await message.answer(text)


@dp.message(Command('admin'))
async def cmd_admin(message: types.Message, state: FSMContext):
    get_or_create_user(message)
    if message.from_user.id in authenticated_admins:
        await send_random_sticker(message.chat.id, ADMIN_STICKERS)
        await show_admin_menu(message)
        return
    await state.set_state(FormAdminAuth.waiting_for_password)
    text = (
        f"{rainbow_header('🔐 ADMIN KIRISH')}\n\n"
        f"🛡 <b>Maxsus panel uchun parolni kiriting:</b>\n\n"
        f"💡 Eslatma: Parolni to'g'ri kiritganingizga ishonch hosil qiling.\n\n"
        f"{LINE}\n"
        f"⚠️ <i>Bu panel faqat javobgar shaxslar uchun!</i>"
    )
    await message.answer(text)


@dp.message(FormAdminAuth.waiting_for_password)
async def process_admin_auth(message: types.Message, state: FSMContext):
    await state.clear()
    if message.text == ADMIN_PASSWORD:
        authenticated_admins.add(message.from_user.id)
        ADMIN_CHAT_IDS.add(message.from_user.id)
        await send_random_sticker(message.chat.id, SUCCESS_STICKERS)
        success = (
            f"{rainbow_header('✅ MUVAFFAQIYATLI KIRDINGIZ!')}\n\n"
            f"🎉 <b>Tabriklaymiz,</b> <u>{message.from_user.first_name}</u>!\n\n"
            f"🛡 Endi siz admin imtiyozlariga egasiz.\n\n"
            f"{LINE}\n"
            f"⬇️ Quyida barcha buyruqlar ko'rsatilgan:\n"
        )
        await message.answer(success)
        await asyncio.sleep(0.2)
        await show_admin_menu(message)
    else:
        await send_random_sticker(message.chat.id, ERROR_STICKERS)
        text = (
            f"{rainbow_header('❌ PAROL XATO!')}\n\n"
            f"🚫 Kirish rad etildi.\n\n"
            f"💡 Eslatma: Parolni qayta tekshirib ko'ring.\n\n"
            f"{LINE}\n"
            f"⚠️ <i>Ushbu panelga kirish huquqi yo'q bo'lsa, adminga murojaat qiling!</i>"
        )
        await message.answer(text)


async def show_admin_menu(message: types.Message):
    text = (
        f"👑 {rainbow_header('ADMIN PANEL')}\n\n"
        f"📋 <b>Barcha buyruqlar:</b>\n\n"
        f"📈 /stats — 📊 <b>Umumiy statistika</b>\n"
        f"👥 /users — 🧑‍🤝‍🧑 <b>Foydalanuvchilar</b> (oxirgi 50)\n"
        f"➕ /addmovie — 🎬 <b>Yangi kino qo'shish</b>\n"
        f"🗑 /delmovie — ❌ <b>Kino o'chirish</b>\n"
        f"📢 /ad — 📣 <b>Reklama yuborish</b> (barchaga)\n"
        f"❓ /helplist — 📨 <b>Yordam so'rovlari</b>\n"
        f"🚪 /logout — 🔒 <b>Chiqish</b>\n\n"
        f"{LINE}\n"
        f"💎 <i>Qulay interfeys uchun /dashboard sahifasidan ham foydalanishingiz mumkin!</i>"
    )
    await message.answer(text)


def is_admin(user_id: int) -> bool:
    return user_id in authenticated_admins


@dp.message(Command('stats'))
async def cmd_stats(message: types.Message):
    if not is_admin(message.from_user.id):
        await send_random_sticker(message.chat.id, ERROR_STICKERS)
        await message.answer(rainbow_header("🚫 RAD ETILDI") + "\n\nBu buyruq faqat <b>adminlar</b> uchun!")
        return
    total_users = TelegramUser.objects.count()
    total_kinolar = Kino.objects.count()
    total_sorov = YordamSorov.objects.count()
    javob_berilmagan = YordamSorov.objects.filter(javob_berildi=False).count()
    total_reklama = Reklama.objects.count()
    today_users = TelegramUser.objects.filter(joined_at__date=timezone.now().date()).count()

    await send_random_sticker(message.chat.id, ADMIN_STICKERS)
    text = (
        f"📊 {rainbow_header('UMUMIY STATISTIKA')}\n\n"
        f"👥 <b>Jami foydalanuvchilar:</b>      <code>{total_users}</code>\n"
        f"🆕 <b>Bugun yangi qo'shilganlar:</b>  <code>{today_users}</code>\n"
        f"🎬 <b>Jami kinolar:</b>              <code>{total_kinolar}</code>\n"
        f"❓ <b>Jami so'rovlar:</b>            <code>{total_sorov}</code>\n"
        f"⚠️ <b>Javob berilmagan:</b>          <code>{javob_berilmagan}</code>\n"
        f"📢 <b>Jami reklamalar:</b>           <code>{total_reklama}</code>\n\n"
        f"{LINE}\n"
        f"💡 <i>Ma'lumotlar darhol yangilanadi ⚡</i>"
    )
    await message.answer(text)


@dp.message(Command('users'))
async def cmd_users(message: types.Message):
    if not is_admin(message.from_user.id):
        await send_random_sticker(message.chat.id, ERROR_STICKERS)
        await message.answer(rainbow_header("🚫 RAD ETILDI") + "\n\nBu buyruq faqat <b>adminlar</b> uchun!")
        return
    users = list(TelegramUser.objects.order_by('-joined_at')[:50])
    if not users:
        await message.answer(rainbow_header("📋 FOYDALANUVCHILAR") + "\n\n🗂 Hozircha foydalanuvchi yo'q.")
        return
    text = f"👥 {rainbow_header(f'OXIRGI {len(users)} TA FOYDALANUVCHI')}\n\n"
    for i, u in enumerate(users, 1):
        name = []
        if u.first_name:
            name.append(u.first_name)
        if u.last_name:
            name.append(u.last_name)
        name_str = " ".join(name) if name else "Noma'lum"
        uname = f" (@{u.username})" if u.username else ""
        date_str = u.joined_at.strftime('%d.%m')
        text += f"📌 {i}. <code>{u.user_id}</code> — {name_str}{uname}\n      📅 {date_str}\n"
    text += f"\n{LINE}\n💎 Jami: {len(users)} ta foydalanuvchi"
    await message.answer(text)


@dp.message(Command('addmovie'))
async def cmd_addmovie(message: types.Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        await send_random_sticker(message.chat.id, ERROR_STICKERS)
        await message.answer(rainbow_header("🚫 RAD ETILDI") + "\n\nBu buyruq faqat <b>adminlar</b> uchun!")
        return
    await state.set_state(FormAddMovie.waiting_for_code)
    await send_random_sticker(message.chat.id, ADMIN_STICKERS)
    text = (
        f"➕ {rainbow_header('YANGI KINO QO\'SHISH')}\n\n"
        f"👉 <b>QADAM 1/3:</b> Kino kodini kiriting\n\n"
        f"💡 Masalan: <code>3</code>\n\n"
        f"{LINE}\n"
        f"⚠️ <i>Kod raqam va noyob bo'lishi shart!</i>"
    )
    await message.answer(text)


@dp.message(FormAddMovie.waiting_for_code)
async def addmovie_code(message: types.Message, state: FSMContext):
    code = message.text.strip()
    if not code.isdigit():
        await send_random_sticker(message.chat.id, ERROR_STICKERS)
        await message.answer(
            f"{rainbow_header('❌ XATO')}\n\n"
            f"🔢 Kod <b>faqat raqam</b> bo'lishi kerak!\n\nQayta kiriting ⬇️"
        )
        return
    if Kino.objects.filter(kod=int(code)).exists():
        await send_random_sticker(message.chat.id, ERROR_STICKERS)
        await message.answer(
            f"{rainbow_header('❌ ALLAQACHON MAVJUD')}\n\n"
            f"🔢 <b>{code}</b> kodli kino avvaldan bor!\n\nBoshqa kod kiriting ⬇️"
        )
        return
    await state.update_data(kod=int(code))
    await state.set_state(FormAddMovie.waiting_for_name)
    await send_random_sticker(message.chat.id, SUCCESS_STICKERS)
    text = (
        f"✅ Kino kodi: <code>{code}</code> saqlandi!\n\n"
        f"👉 <b>QADAM 2/3:</b> Kino nomini kiriting\n\n"
        f"💡 Masalan: <b>Matritsa</b>"
    )
    await message.answer(text)


@dp.message(FormAddMovie.waiting_for_name)
async def addmovie_name(message: types.Message, state: FSMContext):
    await state.update_data(nomi=message.text.strip())
    await state.set_state(FormAddMovie.waiting_for_details)
    await send_random_sticker(message.chat.id, SUCCESS_STICKERS)
    text = (
        f"✅ Kino nomi: <b>{message.text.strip()}</b> saqlandi!\n\n"
        f"👉 <b>QADAM 3/3:</b> Qo'shimcha ma'lumotlarni quyidagi formatda kiriting\n\n"
        f"📋 <b>Format (istaganini yozing):</b>\n"
        f"Janr: Fantastika\n"
        f"Yil: 1999\n"
        f"Davomiylik: 2 soat 16 daqiqa\n"
        f"Til: O'zbek\n"
        f"Tavsif: Kino haqida qisqacha\n"
        f"Rasm: https://rasm-url.jpg\n"
        f"Link: https://kino-url.com\n\n"
        f"{LINE}\n"
        f"🏁 <b>Tugallash uchun:</b> /done ni yuboring!"
    )
    await message.answer(text)


@dp.message(FormAddMovie.waiting_for_details, Command('done'))
async def addmovie_done(message: types.Message, state: FSMContext):
    data = await state.get_data()
    try:
        kino = Kino(
            kod=data.get('kod'),
            nomi=data.get('nomi'),
            janr=data.get('janr'),
            yil=data.get('yil'),
            davomiylik=data.get('davomiylik'),
            til=data.get('til'),
            tavsif=data.get('tavsif'),
            rasm_url=data.get('rasm_url'),
            kino_url=data.get('kino_url'),
        )
        kino.save()
        await state.clear()
        await send_random_sticker(message.chat.id, SUCCESS_STICKERS)
        text = (
            f"🎉 {rainbow_header('KINO MUVAFFAQIYATLI QO\'SHILDI!')}\n\n"
            f"🔢 <b>Kod:</b> <code>{kino.kod}</code>\n"
            f"🎬 <b>Nomi:</b> <u>{kino.nomi}</u>\n"
        )
        if kino.janr:
            text += f"🎭 <b>Janr:</b> {kino.janr}\n"
        if kino.yil:
            text += f"📅 <b>Yil:</b> {kino.yil}\n"
        if kino.til:
            text += f"🌐 <b>Til:</b> {kino.til}\n"
        text += f"\n{LINE}\n💎 Endi /search {kino.kod} deb qidirishingiz mumkin!"
        await message.answer(text)
    except Exception as e:
        await send_random_sticker(message.chat.id, ERROR_STICKERS)
        await message.answer(f"{rainbow_header('❌ XATOLIK YUZ BERDI')}\n\n<code>{e}</code>")
        await state.clear()


@dp.message(FormAddMovie.waiting_for_details)
async def addmovie_details(message: types.Message, state: FSMContext):
    text = message.text
    if text.startswith('/'):
        return
    data = await state.get_data()
    lines = text.split('\n')
    count = 0
    for line in lines:
        line = line.strip()
        if not line or ':' not in line:
            continue
        key, _, val = line.partition(':')
        key = key.strip().lower()
        val = val.strip()
        if key in ('janr', 'genre'):
            data['janr'] = val
            count += 1
        elif key in ('yil', 'year'):
            if val.isdigit():
                data['yil'] = int(val)
                count += 1
        elif key in ('davomiylik', 'davomiy', 'duration'):
            data['davomiylik'] = val
            count += 1
        elif key in ('til', 'language', 'lang'):
            data['til'] = val
            count += 1
        elif key in ('tavsif', 'description', 'desc', 'about'):
            data['tavsif'] = val
            count += 1
        elif key in ('rasm', 'rasm_url', 'photo', 'image', 'picture'):
            data['rasm_url'] = val
            count += 1
        elif key in ('link', 'url', 'kino_url', 'href'):
            data['kino_url'] = val
            count += 1
    await state.set_data(data)
    await message.answer(f"✅ <b>{count} ta</b> ma'lumot qabul qilindi!\n\nYana qo'shishingiz yoki /done ni yuborishingiz mumkin.")


@dp.message(Command('delmovie'))
async def cmd_delmovie(message: types.Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        await send_random_sticker(message.chat.id, ERROR_STICKERS)
        await message.answer(rainbow_header("🚫 RAD ETILDI") + "\n\nBu buyruq faqat <b>adminlar</b> uchun!")
        return
    await state.set_state(FormDeleteMovie.waiting_for_code)
    text = (
        f"🗑 {rainbow_header('KINO O\'CHIRISH')}\n\n"
        f"👇 O'chirilishi kerak bo'lgan <b>kino kodini</b> kiriting:\n\n"
        f"{LINE}\n"
        f"⚠️ <i>Bu amalni bekor qilib bo'lmaydi!</i>"
    )
    await message.answer(text)


@dp.message(FormDeleteMovie.waiting_for_code)
async def delmovie_process(message: types.Message, state: FSMContext):
    await state.clear()
    code = message.text.strip()
    if not code.isdigit():
        await send_random_sticker(message.chat.id, ERROR_STICKERS)
        await message.answer(f"{rainbow_header('❌ XATO')}\n\nKod <b>faqat raqam</b> bo'lishi kerak!")
        return
    try:
        kino = Kino.objects.get(kod=int(code))
        kino.delete()
        await send_random_sticker(message.chat.id, SUCCESS_STICKERS)
        text = (
            f"✅ {rainbow_header('O\'CHIRILDI!')}\n\n"
            f"🔢 Kod: <code>{code}</code>\n"
            f"🎬 Nomi: <b>{kino.nomi}</b>\n\n"
            f"{LINE}\n"
            f"🗑 Kino muvaffaqiyatli o'chirildi!"
        )
        await message.answer(text)
    except Kino.DoesNotExist:
        await send_random_sticker(message.chat.id, ERROR_STICKERS)
        await message.answer(f"{rainbow_header('❌ TOPILMADI')}\n\n🔢 <b>{code}</b> kodli kino topilmadi.")


@dp.message(Command('ad'))
async def cmd_ad(message: types.Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        await send_random_sticker(message.chat.id, ERROR_STICKERS)
        await message.answer(rainbow_header("🚫 RAD ETILDI") + "\n\nBu buyruq faqat <b>adminlar</b> uchun!")
        return
    await state.set_state(FormAd.waiting_for_text)
    text = (
        f"📢 {rainbow_header('REKLAMA YUBORISH')}\n\n"
        f"👇 Reklama matnini kiriting (rasm ham yuborishingiz mumkin):\n\n"
        f"{LINE}\n"
        f"👥 Xabar <b>barcha</b> foydalanuvchilarga yuboriladi!"
    )
    await message.answer(text)


@dp.message(FormAd.waiting_for_text)
async def ad_process(message: types.Message, state: FSMContext):
    await state.clear()
    users = list(TelegramUser.objects.values_list('user_id', flat=True))
    text = message.text or message.caption or ''
    photo = None
    if message.photo:
        photo = message.photo[-1].file_id

    Reklama.objects.create(matn=text, rasm_url='')

    sent = 0
    failed = 0
    status_msg = await message.answer(f"⏳ <b>Yuborilmoqda...</b>\n\nJami: <code>{len(users)}</code> ta user")
    for uid in users:
        try:
            if photo:
                await bot.send_photo(chat_id=uid, photo=photo, caption=text)
            else:
                await bot.send_message(chat_id=uid, text=text)
            sent += 1
            await asyncio.sleep(0.05)
            if sent % 50 == 0:
                try:
                    await status_msg.edit_text(
                        f"⏳ <b>Yuborilmoqda...</b>\n\n✅ {sent}/{len(users)} ta yuborildi"
                    )
                except Exception:
                    pass
        except Exception:
            failed += 1

    await send_random_sticker(message.chat.id, SUCCESS_STICKERS)
    final_text = (
        f"📢 {rainbow_header('REKLAMA YUBORILDI!')}\n\n"
        f"✅ <b>Yuborildi:</b>    <code>{sent}</code>\n"
        f"❌ <b>Xato yuz berdi:</b> <code>{failed}</code>\n"
        f"👥 <b>Jami:</b>         <code>{len(users)}</code>\n\n"
        f"{LINE}\n🎉 Reklama muvaffaqiyatli tarqatildi!"
    )
    try:
        await status_msg.edit_text(final_text)
    except Exception:
        await message.answer(final_text)


@dp.message(Command('helplist'))
async def cmd_helplist(message: types.Message):
    if not is_admin(message.from_user.id):
        await send_random_sticker(message.chat.id, ERROR_STICKERS)
        await message.answer(rainbow_header("🚫 RAD ETILDI") + "\n\nBu buyruq faqat <b>adminlar</b> uchun!")
        return
    sorovlar = list(YordamSorov.objects.filter(javob_berildi=False).order_by('-created_at')[:30])
    if not sorovlar:
        await send_random_sticker(message.chat.id, SUCCESS_STICKERS)
        await message.answer(
            f"{rainbow_header('✅ YO\'Q')}\n\n"
            f"🎉 Hozircha <b>javob berilmagan so'rov yo'q!</b>\n\n"
            f"{LINE}\n"
            f"💎 Siz hamma narsani o'z vaqtida bajargansiz!"
        )
        return
    text = f"❓ {rainbow_header(f'JAVOB BERILMAGAN SO\'ROVLAR ({len(sorovlar)} ta)')}\n\n"
    for s in sorovlar:
        name = s.user.first_name or str(s.user.user_id)
        text += (
            f"📌 <b>#{s.id}</b> | 📅 {s.created_at.strftime('%d.%m %H:%M')}\n"
            f"👤 {name} (ID: <code>{s.user.user_id}</code>)\n"
            f"💬 <i>{s.xabar[:120]}{'...' if len(s.xabar) > 120 else ''}</i>\n\n"
        )
    text += f"{LINE}\n💡 Web paneldan ham /yordam-sorovlari/ sahifasida ko'ring!"
    await message.answer(text)


@dp.message(Command('logout'))
async def cmd_logout(message: types.Message):
    authenticated_admins.discard(message.from_user.id)
    await send_random_sticker(message.chat.id, SUCCESS_STICKERS)
    await message.answer(
        f"{rainbow_header('🚪 CHIQISH')}\n\n"
        f"🔒 Admin paneldan muvaffaqiyatli chiqdingiz!\n\n"
        f"{LINE}\n"
        f"👋 Xayr, {message.from_user.first_name}!"
    )


@dp.message()
async def echo_handler(message: types.Message, state: FSMContext):
    current_state = await state.get_state()
    if current_state:
        return
    text = message.text or ''
    if text and text.strip().isdigit():
        get_or_create_user(message)
        await do_search(message, text.strip())


async def main():
    print("=" * 50)
    print("🤖  KINO BOT — Ishga tushmoqda...")
    print("=" * 50)
    try:
        bot_info = await bot.get_me()
        print(f"✅  Bot ulandi: @{bot_info.username}")
        print(f"🆔  ID: {bot_info.id}")
    except Exception as e:
        print(f"❌  Token xatosi: {e}")
        return
    print("=" * 50)
    print("🚀  Polling boshlandi...  (CTRL+C to'xtatish)")
    print("=" * 50)
    await dp.start_polling(bot)


if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n🛑  Bot to'xtatildi.")
