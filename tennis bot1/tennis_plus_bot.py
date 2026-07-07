"""
Tennis Plus Club — Telegram Booking Bot
========================================
Requires: pip install aiogram
Set your BOT_TOKEN = "8743302744:AAHfwZE8jy-bn9C9kckwyQPXDkCCFcx6uVc" from @BotFather before running.

Commands:
  /start       — Главное меню
  /mybookings  — Мои бронирования
  /help        — Помощь
"""

import asyncio
import logging
from datetime import datetime, timedelta
from aiogram import Bot, Dispatcher, F, Router
from aiogram.types import (
    Message, CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup
)
from aiogram.filters import CommandStart
from aiogram.enums import ParseMode

# ═══════════════════════════════════════════
# CONFIGURATION
# ═══════════════════════════════════════════

BOT_TOKEN = "8743302744:AAHfwZE8jy-bn9C9kckwyQPXDkCCFcx6uVc"  # <-- Вставь токен от @BotFather

CONTACT_PHONE = "+998900130140"
INSTAGRAM = "https://www.instagram.com/tennis_plus_clubuz"
TG_GROUP = "https://t.me/+Mj8bp_2O9FsyYzhi"
TG_INFO = "https://t.me/tennisplusss"

# Филиалы
BRANCHES = {
    "mgu": {
        "name": "🏛 МГУ",
        "full_name": "Филиал в МГУ",
        "courts": 3,
        "surface": "Грунт",
        "type": "Открытые корты",
        "facilities": "🚿 Раздевалка и душ\n🎾 Ракетки в аренду\n🥤 Вендинговый аппарат",
        "racket_price": "25 000 сум"
    },
    "ajou": {
        "name": "🎓 AJOU",
        "full_name": "Филиал в AJOU University",
        "courts": 2,
        "surface": "Хард",
        "type": "Крытые корты",
        "facilities": "🚿 Раздевалка и душ\n🎾 Ракетки в аренду\n💧 Кулер с водой",
        "racket_price": "25 000 сум"
    }
}

# Тренеры
COACHES = ["Хасан", "Акмаль", "Алидиёр", "Ражабой", "Ринат", "Бахтиёр"]

# Цены
PRICES = {
    "group_adult": "1 200 000 сум/мес",
    "group_kids": "800 000 сум/мес",
    "individual": "400 000 сум (включая аренду корта на 1 час)"
}

# Временные слоты (с 7:00 до 22:00)
TIME_SLOTS = [f"{h:02d}:00" for h in range(7, 22)]

# Хранилище бронирований (в продакшене замени на базу данных)
bookings = {}
# Хранилище выбранного филиала пользователем
user_branch_selection = {}

# ═══════════════════════════════════════════
# BOT SETUP
# ═══════════════════════════════════════════

logging.basicConfig(level=logging.INFO)
router = Router()


# ═══════════════════════════════════════════
# KEYBOARDS
# ═══════════════════════════════════════════

def main_menu_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎾 Забронировать корт", callback_data="book_start")],
        [InlineKeyboardButton(text="📍 Наши филиалы", callback_data="branches")],
        [InlineKeyboardButton(text="👨‍🏫 Тренировки", callback_data="training")],
        [InlineKeyboardButton(text="👤 Наши тренеры", callback_data="coaches")],
        [InlineKeyboardButton(text="💰 Цены", callback_data="prices")],
        [InlineKeyboardButton(text="📞 Контакты", callback_data="contacts")],
    ])


def branches_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🏛 МГУ — 3 корта, грунт", callback_data="branch_mgu")],
        [InlineKeyboardButton(text="🎓 AJOU — 2 корта, хард", callback_data="branch_ajou")],
        [InlineKeyboardButton(text="◀️ Назад", callback_data="main_menu")],
    ])


def branch_select_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🏛 МГУ", callback_data="select_mgu")],
        [InlineKeyboardButton(text="🎓 AJOU", callback_data="select_ajou")],
        [InlineKeyboardButton(text="◀️ Назад", callback_data="main_menu")],
    ])


def date_kb(branch_key: str):
    """Генерирует кнопки с датами на 7 дней вперёд"""
    buttons = []
    today = datetime.now()
    days_ru = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]

    for i in range(7):
        date = today + timedelta(days=i)
        day_name = days_ru[date.weekday()]
        label = f"{day_name}, {date.strftime('%d.%m')}"
        if i == 0:
            label = f"Сегодня, {date.strftime('%d.%m')}"
        elif i == 1:
            label = f"Завтра, {date.strftime('%d.%m')}"
        buttons.append([InlineKeyboardButton(
            text=label,
            callback_data=f"date_{branch_key}_{date.strftime('%Y-%m-%d')}"
        )])

    buttons.append([InlineKeyboardButton(text="◀️ Назад", callback_data="book_start")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def time_kb(branch_key: str, date: str):
    """Генерирует кнопки со временем, отмечая занятые слоты"""
    buttons = []
    row = []

    for slot in TIME_SLOTS:
        # Проверяем, занят ли хотя бы один корт в это время
        branch_data = BRANCHES[branch_key]
        all_taken = True
        for court_num in range(1, branch_data["courts"] + 1):
            booking_key = f"{branch_key}_{date}_{slot}_court{court_num}"
            if booking_key not in bookings:
                all_taken = False
                break

        if all_taken:
            text = f"❌ {slot}"
            callback = "slot_taken"
        else:
            text = f"✅ {slot}"
            callback = f"time_{branch_key}_{date}_{slot}"

        row.append(InlineKeyboardButton(text=text, callback_data=callback))

        if len(row) == 3:
            buttons.append(row)
            row = []

    if row:
        buttons.append(row)

    buttons.append([InlineKeyboardButton(text="◀️ Назад", callback_data=f"select_{branch_key}")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def court_kb(branch_key: str, date: str, time: str):
    """Выбор корта"""
    branch_data = BRANCHES[branch_key]
    buttons = []

    for court_num in range(1, branch_data["courts"] + 1):
        booking_key = f"{branch_key}_{date}_{time}_court{court_num}"
        if booking_key in bookings:
            text = f"❌ Корт {court_num} (занят)"
            callback = "court_taken"
        else:
            text = f"🎾 Корт {court_num}"
            callback = f"court_{branch_key}_{date}_{time}_{court_num}"
        buttons.append([InlineKeyboardButton(text=text, callback_data=callback)])

    buttons.append([InlineKeyboardButton(
        text="◀️ Назад",
        callback_data=f"date_{branch_key}_{date}"
    )])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def confirm_kb(branch_key: str, date: str, time: str, court: str):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(
            text="✅ Подтвердить бронь",
            callback_data=f"confirm_{branch_key}_{date}_{time}_{court}"
        )],
        [InlineKeyboardButton(text="❌ Отменить", callback_data="main_menu")],
    ])


def coaches_kb():
    buttons = []
    for coach in COACHES:
        buttons.append([InlineKeyboardButton(
            text=f"👤 {coach}",
            callback_data=f"coach_{coach}"
        )])
    buttons.append([InlineKeyboardButton(text="◀️ Назад", callback_data="main_menu")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def back_kb(callback: str = "main_menu"):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="◀️ В главное меню", callback_data=callback)]
    ])


# ═══════════════════════════════════════════
# HANDLERS
# ═══════════════════════════════════════════

@router.message(CommandStart())
async def cmd_start(message: Message):
    welcome = (
        "🎾 <b>TENNIS PLUS CLUB</b>\n"
        "━━━━━━━━━━━━━━━━━━━━━\n\n"
        "Добро пожаловать в премиальный\n"
        "теннисный клуб в самом сердце Ташкента!\n\n"
        "🏆 5 профессиональных кортов\n"
        "📍 2 удобные локации в центре города\n"
        "👨‍🏫 6 опытных тренеров\n"
        "⏰ Работаем ежедневно 7:00 — 22:00\n\n"
        "━━━━━━━━━━━━━━━━━━━━━\n"
        "Выберите действие:"
    )
    await message.answer(welcome, reply_markup=main_menu_kb(), parse_mode=ParseMode.HTML)


@router.callback_query(F.data == "main_menu")
async def show_main_menu(callback: CallbackQuery):
    text = (
        "🎾 <b>TENNIS PLUS CLUB</b>\n"
        "━━━━━━━━━━━━━━━━━━━━━\n\n"
        "Выберите действие:"
    )
    await callback.message.edit_text(text, reply_markup=main_menu_kb(), parse_mode=ParseMode.HTML)
    await callback.answer()


# ───── ФИЛИАЛЫ ─────

@router.callback_query(F.data == "branches")
async def show_branches(callback: CallbackQuery):
    text = (
        "📍 <b>НАШИ ФИЛИАЛЫ</b>\n"
        "━━━━━━━━━━━━━━━━━━━━━\n\n"
        "Мы расположены в самом сердце города.\n"
        "Удобная локация — до нас легко добраться!\n\n"
        "Выберите филиал для подробной информации:"
    )
    await callback.message.edit_text(text, reply_markup=branches_kb(), parse_mode=ParseMode.HTML)
    await callback.answer()


@router.callback_query(F.data.startswith("branch_"))
async def show_branch_info(callback: CallbackQuery):
    branch_key = callback.data.replace("branch_", "")
    branch = BRANCHES[branch_key]

    text = (
        f"📍 <b>{branch['full_name'].upper()}</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"🎾 Кортов: <b>{branch['courts']}</b>\n"
        f"🏟 Тип: <b>{branch['type']}</b>\n"
        f"🟤 Покрытие: <b>{branch['surface']}</b>\n\n"
        f"<b>Удобства:</b>\n{branch['facilities']}\n\n"
        f"💰 Аренда ракетки: <b>{branch['racket_price']}</b>\n\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"📍 Удобная локация в центре Ташкента"
    )

    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎾 Забронировать здесь", callback_data=f"select_{branch_key}")],
        [InlineKeyboardButton(text="◀️ Назад", callback_data="branches")],
    ])

    await callback.message.edit_text(text, reply_markup=kb, parse_mode=ParseMode.HTML)
    await callback.answer()


# ───── БРОНИРОВАНИЕ ─────

@router.callback_query(F.data == "book_start")
async def book_start(callback: CallbackQuery):
    text = (
        "🎾 <b>БРОНИРОВАНИЕ КОРТА</b>\n"
        "━━━━━━━━━━━━━━━━━━━━━\n\n"
        "Выберите филиал:"
    )
    await callback.message.edit_text(text, reply_markup=branch_select_kb(), parse_mode=ParseMode.HTML)
    await callback.answer()


@router.callback_query(F.data.startswith("select_"))
async def select_date(callback: CallbackQuery):
    branch_key = callback.data.replace("select_", "")
    branch = BRANCHES[branch_key]

    # Сохраняем выбор филиала
    user_branch_selection[callback.from_user.id] = branch_key

    text = (
        f"📅 <b>ВЫБЕРИТЕ ДАТУ</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"Филиал: <b>{branch['name']}</b>\n"
        f"Покрытие: {branch['surface']} | Кортов: {branch['courts']}\n\n"
        f"Выберите удобную дату:"
    )
    await callback.message.edit_text(
        text, reply_markup=date_kb(branch_key), parse_mode=ParseMode.HTML
    )
    await callback.answer()


@router.callback_query(F.data.startswith("date_"))
async def select_time(callback: CallbackQuery):
    # Format: date_BRANCH_YYYY-MM-DD
    parts = callback.data[5:]  # remove "date_"
    branch_key = parts[:parts.index("_2")]  # mgu or ajou
    date = parts[len(branch_key) + 1:]  # YYYY-MM-DD

    date_formatted = datetime.strptime(date, "%Y-%m-%d").strftime("%d.%m.%Y")
    branch = BRANCHES[branch_key]

    text = (
        f"⏰ <b>ВЫБЕРИТЕ ВРЕМЯ</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"📍 {branch['name']} | 📅 {date_formatted}\n\n"
        f"✅ — свободно | ❌ — все корты заняты"
    )
    await callback.message.edit_text(
        text, reply_markup=time_kb(branch_key, date), parse_mode=ParseMode.HTML
    )
    await callback.answer()


@router.callback_query(F.data == "slot_taken")
async def slot_taken(callback: CallbackQuery):
    await callback.answer("❌ Все корты в это время заняты!", show_alert=True)


@router.callback_query(F.data == "court_taken")
async def court_taken(callback: CallbackQuery):
    await callback.answer("❌ Этот корт уже занят!", show_alert=True)


@router.callback_query(F.data.startswith("time_"))
async def select_court(callback: CallbackQuery):
    # Format: time_BRANCH_DATE_TIME
    data = callback.data[5:]  # remove "time_"
    parts = data.split("_")
    branch_key = parts[0]
    date = parts[1]
    time = parts[2]

    branch = BRANCHES[branch_key]
    date_formatted = datetime.strptime(date, "%Y-%m-%d").strftime("%d.%m.%Y")

    text = (
        f"🎾 <b>ВЫБЕРИТЕ КОРТ</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"📍 {branch['name']} | 📅 {date_formatted} | ⏰ {time}\n"
        f"Покрытие: {branch['surface']}\n\n"
        f"Выберите свободный корт:"
    )
    await callback.message.edit_text(
        text, reply_markup=court_kb(branch_key, date, time), parse_mode=ParseMode.HTML
    )
    await callback.answer()


@router.callback_query(F.data.startswith("court_"))
async def confirm_booking(callback: CallbackQuery):
    # Format: court_BRANCH_DATE_TIME_COURTNUM
    data = callback.data[6:]  # remove "court_"
    parts = data.split("_")
    branch_key = parts[0]
    date = parts[1]
    time = parts[2]
    court_num = parts[3]

    branch = BRANCHES[branch_key]
    date_formatted = datetime.strptime(date, "%Y-%m-%d").strftime("%d.%m.%Y")

    text = (
        f"📋 <b>ПОДТВЕРЖДЕНИЕ БРОНИ</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"📍 Филиал: <b>{branch['name']}</b>\n"
        f"📅 Дата: <b>{date_formatted}</b>\n"
        f"⏰ Время: <b>{time}</b>\n"
        f"🎾 Корт: <b>№{court_num}</b>\n"
        f"🏟 Покрытие: <b>{branch['surface']}</b>\n\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"Подтвердите бронирование:"
    )
    await callback.message.edit_text(
        text,
        reply_markup=confirm_kb(branch_key, date, time, court_num),
        parse_mode=ParseMode.HTML
    )
    await callback.answer()


@router.callback_query(F.data.startswith("confirm_"))
async def booking_confirmed(callback: CallbackQuery):
    # Format: confirm_BRANCH_DATE_TIME_COURTNUM
    data = callback.data[8:]  # remove "confirm_"
    parts = data.split("_")
    branch_key = parts[0]
    date = parts[1]
    time = parts[2]
    court_num = parts[3]

    # Сохраняем бронь
    booking_key = f"{branch_key}_{date}_{time}_court{court_num}"
    bookings[booking_key] = {
        "user_id": callback.from_user.id,
        "username": callback.from_user.full_name,
        "branch": branch_key,
        "date": date,
        "time": time,
        "court": court_num,
        "created_at": datetime.now().isoformat()
    }

    branch = BRANCHES[branch_key]
    date_formatted = datetime.strptime(date, "%Y-%m-%d").strftime("%d.%m.%Y")

    text = (
        f"✅ <b>БРОНЬ ПОДТВЕРЖДЕНА!</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"🎉 Отлично, {callback.from_user.first_name}!\n"
        f"Ваш корт забронирован.\n\n"
        f"📍 {branch['name']}\n"
        f"📅 {date_formatted}\n"
        f"⏰ {time}\n"
        f"🎾 Корт №{court_num}\n\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"💡 Приходите за 10 минут до начала.\n"
        f"Не забудьте спортивную форму!\n\n"
        f"📞 По вопросам: {CONTACT_PHONE}"
    )
    await callback.message.edit_text(text, reply_markup=back_kb(), parse_mode=ParseMode.HTML)
    await callback.answer("✅ Забронировано!", show_alert=True)


# ───── ТРЕНИРОВКИ ─────

@router.callback_query(F.data == "training")
async def show_training(callback: CallbackQuery):
    text = (
        "👨‍🏫 <b>ТРЕНИРОВКИ</b>\n"
        "━━━━━━━━━━━━━━━━━━━━━\n\n"
        "<b>Групповые тренировки:</b>\n\n"
        f"👤 Взрослые: <b>{PRICES['group_adult']}</b>\n"
        f"👶 Дети: <b>{PRICES['group_kids']}</b>\n\n"
        "━━━━━━━━━━━━━━━━━━━━━\n\n"
        "<b>Индивидуальные тренировки:</b>\n\n"
        f"💰 Стоимость: <b>{PRICES['individual']}</b>\n\n"
        "В стоимость входит:\n"
        "• Персональная тренировка с тренером\n"
        "• Аренда корта на 1 час\n\n"
        "━━━━━━━━━━━━━━━━━━━━━\n"
        "📌 Выберите тренера для записи:"
    )

    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="👤 Выбрать тренера", callback_data="coaches")],
        [InlineKeyboardButton(text="◀️ Назад", callback_data="main_menu")],
    ])

    await callback.message.edit_text(text, reply_markup=kb, parse_mode=ParseMode.HTML)
    await callback.answer()


# ───── ТРЕНЕРЫ ─────

@router.callback_query(F.data == "coaches")
async def show_coaches(callback: CallbackQuery):
    text = (
        "👨‍🏫 <b>НАШИ ТРЕНЕРЫ</b>\n"
        "━━━━━━━━━━━━━━━━━━━━━\n\n"
        "6 профессиональных тренеров\n"
        "с многолетним опытом.\n\n"
        f"💰 Индивидуальная тренировка:\n"
        f"<b>{PRICES['individual']}</b>\n\n"
        "Выберите тренера:"
    )
    await callback.message.edit_text(text, reply_markup=coaches_kb(), parse_mode=ParseMode.HTML)
    await callback.answer()


@router.callback_query(F.data.startswith("coach_"))
async def show_coach(callback: CallbackQuery):
    coach_name = callback.data.replace("coach_", "")

    text = (
        f"👤 <b>Тренер {coach_name}</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"🎾 Индивидуальные тренировки\n"
        f"💰 Стоимость: <b>{PRICES['individual']}</b>\n\n"
        f"В стоимость входит:\n"
        f"• 1 час персональной тренировки\n"
        f"• Аренда корта\n\n"
        f"━━━━━━━━━━━━━━━━━━━━━\n"
        f"📞 Для записи свяжитесь с нами:\n"
        f"<b>{CONTACT_PHONE}</b>"
    )

    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📞 Позвонить", url=f"tel:{CONTACT_PHONE}")],
        [InlineKeyboardButton(text="💬 Написать в Telegram", url=TG_INFO)],
        [InlineKeyboardButton(text="◀️ Назад", callback_data="coaches")],
    ])

    await callback.message.edit_text(text, reply_markup=kb, parse_mode=ParseMode.HTML)
    await callback.answer()


# ───── ЦЕНЫ ─────

@router.callback_query(F.data == "prices")
async def show_prices(callback: CallbackQuery):
    text = (
        "💰 <b>ПРАЙС-ЛИСТ</b>\n"
        "━━━━━━━━━━━━━━━━━━━━━\n\n"
        "<b>🏸 Аренда ракетки:</b>\n"
        "25 000 сум\n\n"
        "━━━━━━━━━━━━━━━━━━━━━\n\n"
        "<b>👨‍🏫 Групповые тренировки:</b>\n\n"
        f"👤 Взрослые: <b>{PRICES['group_adult']}</b>\n"
        f"👶 Дети: <b>{PRICES['group_kids']}</b>\n\n"
        "━━━━━━━━━━━━━━━━━━━━━\n\n"
        "<b>🎯 Индивидуальные тренировки:</b>\n\n"
        f"💰 <b>{PRICES['individual']}</b>\n\n"
        "━━━━━━━━━━━━━━━━━━━━━\n"
        f"📞 Подробности: {CONTACT_PHONE}"
    )
    await callback.message.edit_text(text, reply_markup=back_kb(), parse_mode=ParseMode.HTML)
    await callback.answer()


# ───── КОНТАКТЫ ─────

@router.callback_query(F.data == "contacts")
async def show_contacts(callback: CallbackQuery):
    text = (
        "📞 <b>КОНТАКТЫ</b>\n"
        "━━━━━━━━━━━━━━━━━━━━━\n\n"
        f"📱 Телефон: <b>{CONTACT_PHONE}</b>\n\n"
        "━━━━━━━━━━━━━━━━━━━━━\n\n"
        "<b>🌐 Мы в сети:</b>\n\n"
        "📸 Instagram: @tennis_plus_clubuz\n"
        "💬 Telegram группа\n"
        "📢 Telegram канал\n\n"
        "━━━━━━━━━━━━━━━━━━━━━\n\n"
        "📍 <b>ЛОКАЦИИ:</b>\n\n"
        "🏛 МГУ — 3 грунтовых корта\n"
        "🎓 AJOU University — 2 крытых корта (хард)\n\n"
        "🏙 Удобная локация в самом сердце города!"
    )

    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📸 Instagram", url=INSTAGRAM)],
        [InlineKeyboardButton(text="💬 Telegram группа", url=TG_GROUP)],
        [InlineKeyboardButton(text="📢 Подробная информация", url=TG_INFO)],
        [InlineKeyboardButton(text="◀️ Назад", callback_data="main_menu")],
    ])

    await callback.message.edit_text(text, reply_markup=kb, parse_mode=ParseMode.HTML)
    await callback.answer()


# ───── МОИ БРОНИ ─────

@router.message(F.text == "/mybookings")
async def my_bookings(message: Message):
    user_bookings = [
        b for b in bookings.values() if b["user_id"] == message.from_user.id
    ]

    if not user_bookings:
        text = (
            "📋 <b>МОИ БРОНИ</b>\n"
            "━━━━━━━━━━━━━━━━━━━━━\n\n"
            "У вас пока нет активных бронирований.\n\n"
            "Нажмите кнопку ниже, чтобы забронировать корт!"
        )
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🎾 Забронировать", callback_data="book_start")]
        ])
    else:
        bookings_text = ""
        for b in sorted(user_bookings, key=lambda x: x["date"]):
            branch = BRANCHES[b["branch"]]
            date_formatted = datetime.strptime(b["date"], "%Y-%m-%d").strftime("%d.%m.%Y")
            bookings_text += (
                f"\n📍 {branch['name']} | 📅 {date_formatted}\n"
                f"⏰ {b['time']} | 🎾 Корт №{b['court']}\n"
            )

        text = (
            f"📋 <b>МОИ БРОНИ</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━━\n"
            f"{bookings_text}\n"
            f"━━━━━━━━━━━━━━━━━━━━━"
        )
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🎾 Новая бронь", callback_data="book_start")],
        ])

    await message.answer(text, reply_markup=kb, parse_mode=ParseMode.HTML)


# ───── HELP ─────

@router.message(F.text == "/help")
async def cmd_help(message: Message):
    text = (
        "ℹ️ <b>ПОМОЩЬ</b>\n"
        "━━━━━━━━━━━━━━━━━━━━━\n\n"
        "<b>Команды:</b>\n"
        "/start — Главное меню\n"
        "/mybookings — Мои бронирования\n"
        "/help — Помощь\n\n"
        f"📞 Поддержка: {CONTACT_PHONE}\n"
        f"💬 Telegram: @tennisplusss"
    )
    await message.answer(text, parse_mode=ParseMode.HTML)


# ═══════════════════════════════════════════
# ЗАПУСК БОТА
# ═══════════════════════════════════════════

async def main():
    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher()
    dp.include_router(router)

    print("🎾 Tennis Plus Bot запущен!")
    print("━━━━━━━━━━━━━━━━━━━━━━━━━━")

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
