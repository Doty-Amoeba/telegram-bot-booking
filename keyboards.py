from aiogram.types import ReplyKeyboardMarkup, KeyboardButton

main_menu = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="📅 Записаться"), KeyboardButton(text="ℹ️ О нас")],
        [KeyboardButton(text="📞 Контакты")]
    ],
    resize_keyboard=True
)

# Клавиатура для возврата в меню
def get_back_menu():
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="↩️ В меню")]],
        resize_keyboard=True
    )