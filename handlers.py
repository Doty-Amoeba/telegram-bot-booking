from aiogram import Router, F
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.filters import Command

from states import OrderState
from db import add_order, get_orders, get_order_by_id, close_order
from config import BOT_TOKEN, ADMIN_ID
from keyboards import main_menu, get_back_menu

import re
from datetime import datetime

router = Router()

# Валидация телефона
def is_valid_phone(phone: str) -> bool:
    return re.fullmatch(r"[+]?[0-9]{10,15}", phone.replace(" ", "").replace("-", "").replace("(", "").replace(")", ""))

# Приветствие
@router.message(Command("start"))
async def start(msg: Message):
    await msg.answer(
        "👋 Добро пожаловать в <b>BeautyStudio</b>!\n\n"
        "Мы поможем вам записаться на приём в пару касаний.\n"
        "Выберите нужное действие:",
        reply_markup=main_menu,
        parse_mode="HTML"
    )

# О нас
@router.message(F.text == "ℹ️ О нас")
async def about(msg: Message):
    await msg.answer(
        "✨ <b>BeautyStudio</b> — это современный салон красоты\n"
        "в центре города.\n\n"
        "У нас вы найдёте:\n"
        "• Парикмахерские услуги\n"
        "• Маникюр и педикюр\n"
        "• Косметологию и массаж\n\n"
        "Работаем ежедневно с 10:00 до 21:00",
        reply_markup=get_back_menu(),
        parse_mode="HTML"
    )

# Контакты
@router.message(F.text == "📞 Контакты")
async def contacts(msg: Message):
    await msg.answer(
        "📍 <b>Адрес:</b> ул. Ленина, 15, Москва\n"
        "📞 <b>Телефон:</b> +7 (495) 123-45-67\n"
        "🕒 <b>Режим работы:</b> Пн–Вс 10:00–21:00\n"
        "📧 <b>Email:</b> info@beautystudio.ru\n\n"
        "📲 Напишите нам в любое время — ответим быстро!",
        reply_markup=get_back_menu(),
        parse_mode="HTML"
    )

# Возврат в меню
@router.message(F.text == "↩️ В меню")
async def back_to_menu(msg: Message):
    await msg.answer("🏠 Вы в главном меню:", reply_markup=main_menu)

# Записаться
@router.message(F.text == "📅 Записаться")
async def start_order(msg: Message, state: FSMContext):
    await msg.answer("👋 Приятно познакомиться! Как к вам обращаться?", reply_markup=get_back_menu())
    await state.set_state(OrderState.name)

@router.message(OrderState.name)
async def get_name(msg: Message, state: FSMContext):
    if len(msg.text.strip()) < 2:
        await msg.answer("❌ Имя должно быть не менее 2 символов.")
        return
    await state.update_data(name=msg.text)
    await msg.answer("📞 Напишите ваш номер телефона.", reply_markup=get_back_menu())
    await state.set_state(OrderState.phone)

@router.message(OrderState.phone)
async def get_phone(msg: Message, state: FSMContext):
    if not is_valid_phone(msg.text):
        await msg.answer("❌ Неверный формат телефона. Пример: +7 999 123-45-67")
        return
    await state.update_data(phone=msg.text)
    await msg.answer("💼 Какая услуга вас интересует? Напишите, пожалуйста.", reply_markup=get_back_menu())
    await state.set_state(OrderState.service)

@router.message(OrderState.service)
async def finish_order(msg: Message, state: FSMContext, bot):
    data = await state.get_data()

    add_order(
        user_id=msg.from_user.id,
        name=data["name"],
        phone=data["phone"],
        service=msg.text
    )

    # Сообщение админу
    text = (
        "🔔 <b>Новая заявка!</b>\n\n"
        f"👤 <b>Имя:</b> {data['name']}\n"
        f"📞 <b>Телефон:</b> {data['phone']}\n"
        f"💼 <b>Услуга:</b> {msg.text}\n"
        f"🆔 <b>ID клиента:</b> {msg.from_user.id}\n"
        f"🕒 <b>Время:</b> {datetime.now().strftime('%H:%M %d.%m.%Y')}"
    )

    await bot.send_message(ADMIN_ID, text, parse_mode="HTML")

    # Ответ пользователю
    await msg.answer(
        f"✅ Спасибо, <b>{data['name']}</b>!\n\n"
        "Мы получили вашу заявку и свяжемся с вами в ближайшее время.\n\n"
        "📞 Уже сейчас можете задать вопрос администратору.",
        reply_markup=main_menu,
        parse_mode="HTML"
    )

    await state.clear()

# --- АДМИНКА ---

# Генерация клавиатуры с заявками
def get_orders_keyboard():
    orders = get_orders()
    if not orders:
        return None
    
    buttons = []
    for order in orders:
        status = "🆕" if order[5] == 'новая' else "✅"
        btn = InlineKeyboardButton(
            text=f"{status} №{order[0]} — {order[4]}",
            callback_data=f"order_{order[0]}"
        )
        buttons.append([btn])
    
    return InlineKeyboardMarkup(inline_keyboard=buttons)

# Клавиатура с действиями
def get_action_keyboard(order_id: int):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Одобрить", callback_data=f"approve_{order_id}")],
        [InlineKeyboardButton(text="❌ Отклонить", callback_data=f"reject_{order_id}")]
    ])

# Админ-меню
@router.message(F.text == "/admin")
async def admin_panel(msg: Message):
    if msg.from_user.id != ADMIN_ID:
        await msg.answer("У вас нет доступа к админке.")
        return

    kb = get_orders_keyboard()
    if not kb:
        await msg.answer("Заявок пока нет.")
        return

    await msg.answer(
        "🔔 <b>Выберите заявку:</b>",
        reply_markup=kb,
        parse_mode="HTML"
    )

# Обработка выбора заявки
@router.callback_query(F.data.startswith("order_"))
async def select_order(callback_query: dict):
    order_id = int(callback_query.data.split('_')[1])
    order = get_order_by_id(order_id)

    if not order:
        await callback_query.message.edit_text("❌ Заявка не найдена.")
        return

    text = (
        f"📋 <b>Заявка №{order[0]}</b>\n\n"
        f"👤 <b>Имя:</b> {order[2]}\n"
        f"📞 <b>Телефон:</b> {order[3]}\n"
        f"💼 <b>Услуга:</b> {order[4]}\n\n"
        f"🎯 <b>Статус:</b> {order[5]}")

    await callback_query.message.edit_text(
        text,
        reply_markup=get_action_keyboard(order_id),
        parse_mode="HTML"
    )

# Одобрение
@router.callback_query(F.data.startswith("approve_"))
async def approve_order(callback_query: dict):
    order_id = int(callback_query.data.split('_')[1])
    order = get_order_by_id(order_id)

    if not order:
        await callback_query.message.edit_text("❌ Заявка не найдена.")
        return

    close_order(order_id, 'успешно')

    # Клиенту
    try:
        await callback_query.bot.send_message(
            order[1],
            "✅ <b>Ваша заявка одобрена!</b>\n\n"
            "Ожидайте, мастер скоро вам напишет.\n"
            "Готовится к встрече с вами! 💇‍♀️✨",
            parse_mode="HTML"
        )
    except:
        pass

    await callback_query.message.edit_text(
        f"✅ Заявка №{order_id} одобрена.\n"
        "📩 Клиенту отправлено уведомление.",
        parse_mode="HTML"
    )

# Отклонение
@router.callback_query(F.data.startswith("reject_"))
async def reject_order(callback_query: dict):
    order_id = int(callback_query.data.split('_')[1])
    order = get_order_by_id(order_id)

    if not order:
        await callback_query.message.edit_text("❌ Заявка не найдена.")
        return

    close_order(order_id, 'отказ')

    # Клиенту
    try:
        await callback_query.bot.send_message(
            order[1],
            "❌ <b>К сожалению, ваша заявка отклонена.</b>\n\n"
            "Мы не сможем вас принять в ближайшее время.\n"
            "Пожалуйста, попробуйте записаться позже.",
            parse_mode="HTML"
        )
    except:
        pass

    await callback_query.message.edit_text(
        f"❌ Заявка №{order_id} отклонена.\n"
        "📩 Клиенту отправлено уведомление.",
        parse_mode="HTML"
    )