# bot.py
import telebot
from telebot import types
import logging
from config import TOKEN, START_MESSAGE, HELP_MESSAGE
from logic import db

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Создание экземпляра бота
bot = telebot.TeleBot(TOKEN)

# Эмодзи для категорий
CATEGORY_EMOJI = {
    'Python': '🐍',
    'SQLite3': '💾',
    'TelegramAPI': '🤖'
}

def format_results(results, search_type="command"):
    """Форматирует результаты поиска для отправки"""
    if not results:
        return None
    
    message = ""
    current_category = None
    
    for row in results:
        # Проверяем формат данных (может быть кортеж из 3 или 2 элементов)
        if len(row) == 3:
            category, command, description = row
        else:
            # Если нет категории, используем "Общее"
            category = "Общее"
            command, description = row
        
        # Добавляем заголовок категории если сменилась
        if category != current_category:
            current_category = category
            emoji = CATEGORY_EMOJI.get(category, '📌')
            message += f"\n{emoji} *{category}*\n"
        
        if search_type == "command":
            message += f"  • `{command}` — {description}\n"
        else:
            message += f"  • {description}\n    → `{command}`\n"
        
        # Ограничиваем длину сообщения
        if len(message) > 3500:
            message += "\n... и другие результаты (слишком много)"
            break
    
    return message

# Обработчик команды /start
@bot.message_handler(commands=['start'])
def start_message(message):
    """Обработчик команды /start"""
    total = db.get_total_commands()
    
    welcome_msg = START_MESSAGE + f"\n\n📊 В базе данных: {total} команд"
    
    # Создаем клавиатуру
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    btn1 = types.KeyboardButton("📋 Категории")
    btn2 = types.KeyboardButton("🎲 Случайная команда")
    btn3 = types.KeyboardButton("📊 Статистика")
    btn4 = types.KeyboardButton("❓ Помощь")
    markup.add(btn1, btn2, btn3, btn4)
    
    bot.send_message(
        message.chat.id, 
        welcome_msg,
        parse_mode='Markdown',
        reply_markup=markup
    )

# Обработчик команды /help
@bot.message_handler(commands=['help'])
def help_message(message):
    """Обработчик команды /help"""
    bot.send_message(
        message.chat.id, 
        HELP_MESSAGE,
        parse_mode='Markdown'
    )

# Обработчик команды /stats
@bot.message_handler(commands=['stats'])
def stats_message(message):
    """Показывает статистику базы данных"""
    total = db.get_total_commands()
    categories = db.get_all_categories()
    
    msg = f"📊 *Статистика базы данных*\n\n"
    msg += f"Всего команд: *{total}*\n\n"
    msg += "*По категориям:*\n"
    
    for category in categories:
        emoji = CATEGORY_EMOJI.get(category, '📌')
        commands = db.get_commands_by_category(category)
        msg += f"{emoji} {category}: {len(commands)} команд\n"
    
    bot.send_message(message.chat.id, msg, parse_mode='Markdown')

# Обработчик команды /categories
@bot.message_handler(commands=['categories'])
def categories_message(message):
    """Показывает все доступные категории"""
    categories_list = db.get_all_categories()
    
    if not categories_list:
        bot.send_message(message.chat.id, "❌ В базе данных нет категорий")
        return
    
    # Создаем inline клавиатуру
    markup = types.InlineKeyboardMarkup(row_width=1)
    
    for category in categories_list:
        emoji = CATEGORY_EMOJI.get(category, '📌')
        button = types.InlineKeyboardButton(
            f"{emoji} {category}",
            callback_data=f"cat_{category}"
        )
        markup.add(button)
    
    # Добавляем кнопку "Все команды"
    all_button = types.InlineKeyboardButton(
        "📋 Показать все категории",
        callback_data="all_commands"
    )
    markup.add(all_button)
    
    bot.send_message(
        message.chat.id,
        "Выберите категорию:",
        reply_markup=markup
    )

# Обработчик команды /random
@bot.message_handler(commands=['random'])
def random_message(message):
    """Показывает случайную команду"""
    result = db.get_random_command()
    if result:
        if len(result) == 3:
            category, command, description = result
            emoji = CATEGORY_EMOJI.get(category, '📌')
            msg = f"{emoji} *{category}*\n\n"
        else:
            command, description = result
            msg = "🎲 *Случайная команда*\n\n"
        
        msg += f"`{command}`\n\n"
        msg += f"📝 {description}"
        
        bot.send_message(message.chat.id, msg, parse_mode='Markdown')
    else:
        bot.send_message(message.chat.id, "❌ База данных пуста")

# Обработчик текстовых кнопок (ReplyKeyboard)
@bot.message_handler(func=lambda message: message.text in ["📋 Категории", "🎲 Случайная команда", "📊 Статистика", "❓ Помощь"])
def handle_reply_buttons(message):
    """Обработчик нажатий на reply кнопки"""
    if message.text == "📋 Категории":
        categories_message(message)
    elif message.text == "🎲 Случайная команда":
        random_message(message)
    elif message.text == "📊 Статистика":
        stats_message(message)
    elif message.text == "❓ Помощь":
        help_message(message)

# Обработчик callback запросов (для inline кнопок)
@bot.callback_query_handler(func=lambda call: True)
def callback_query(call):
    """Обработчик нажатий на inline кнопки"""
    if call.data.startswith("cat_"):
        category = call.data[4:]
        commands = db.get_commands_by_category(category)
        
        if commands:
            emoji = CATEGORY_EMOJI.get(category, '📌')
            msg = f"{emoji} *{category}*\n\n"
            
            for cmd, desc in commands[:15]:  # Показываем первые 15 команд
                msg += f"• `{cmd}`\n  _{desc[:100]}_\n\n"
            
            if len(commands) > 15:
                msg += f"\n... и еще {len(commands) - 15} команд"
            
            # Добавляем кнопку "Показать все"
            markup = types.InlineKeyboardMarkup()
            show_all = types.InlineKeyboardButton(
                "📋 Показать все команды",
                callback_data=f"all_{category}"
            )
            markup.add(show_all)
            
            bot.edit_message_text(
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                text=msg,
                parse_mode='Markdown',
                reply_markup=markup
            )
        else:
            bot.edit_message_text(
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                text=f"❌ В категории {category} нет команд"
            )
    
    elif call.data.startswith("all_"):
        category = call.data[4:]
        commands = db.get_commands_by_category(category)
        
        if commands:
            emoji = CATEGORY_EMOJI.get(category, '📌')
            msg = f"{emoji} *{category}* (все команды)\n\n"
            
            for i, (cmd, desc) in enumerate(commands, 1):
                msg += f"{i}. `{cmd}`\n"
            
            bot.edit_message_text(
                chat_id=call.message.chat.id,
                message_id=call.message.message_id,
                text=msg,
                parse_mode='Markdown'
            )
    
    elif call.data == "all_commands":
        # Показать все категории
        categories_list = db.get_all_categories()
        msg = "📋 *Все доступные категории:*\n\n"
        
        for category in categories_list:
            emoji = CATEGORY_EMOJI.get(category, '📌')
            count = len(db.get_commands_by_category(category))
            msg += f"{emoji} {category} — {count} команд\n"
        
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text=msg,
            parse_mode='Markdown'
        )

# Обработчик текстовых сообщений (поиск)
@bot.message_handler(func=lambda message: True)
def handle_text(message):
    """Обработчик текстовых сообщений - поиск команд"""
    text = message.text.strip()
    
    # Сначала ищем точное совпадение с командой
    exact_results = db.search_by_command(text)
    
    if exact_results:
        # Проверяем, есть ли точное совпадение
        exact_match = None
        for result in exact_results:
            if len(result) == 3 and result[1].lower() == text.lower():
                exact_match = result
                break
            elif len(result) == 2 and result[0].lower() == text.lower():
                exact_match = result
                break
        
        if exact_match:
            if len(exact_match) == 3:
                category, command, description = exact_match
                emoji = CATEGORY_EMOJI.get(category, '📌')
                msg = f"{emoji} *{category}*\n\n"
                msg += f"`{command}`\n\n"
                msg += f"📝 {description}"
            else:
                command, description = exact_match
                msg = f"`{command}`\n\n📝 {description}"
            
            bot.send_message(message.chat.id, msg, parse_mode='Markdown')
            return
    
    # Если нет точного совпадения, ищем по команде
    results_by_command = db.search_by_command(text)
    
    if results_by_command:
        formatted = format_results(results_by_command, "command")
        if formatted:
            msg = f"🔍 *Результаты поиска по команде* `{text}`:\n"
            msg += formatted
            bot.send_message(message.chat.id, msg, parse_mode='Markdown')
            return
    
    # Если не нашли как команду, ищем по описанию
    results_by_description = db.search_by_description(text)
    
    if results_by_description:
        formatted = format_results(results_by_description, "description")
        if formatted:
            msg = f"🔍 *Результаты поиска по описанию*:\n"
            msg += formatted
            bot.send_message(message.chat.id, msg, parse_mode='Markdown')
        else:
            bot.send_message(message.chat.id, "❌ Ничего не найдено")
    else:
        # Если ничего не нашли
        markup = types.InlineKeyboardMarkup(row_width=2)
        btn1 = types.InlineKeyboardButton("📋 Категории", callback_data="all_commands")
        btn2 = types.InlineKeyboardButton("🎲 Случайная команда", callback_data="random_placeholder")
        markup.add(btn1, btn2)
        
        bot.send_message(
            message.chat.id,
            "❌ Ничего не найдено. Попробуйте другой запрос или выберите действие:",
            reply_markup=markup
        )

# Запуск бота
if __name__ == '__main__':
    # Проверяем подключение к БД при запуске
    status, info = db.check_database_structure()
    total = db.get_total_commands()
    
    print(f"✅ Подключение к БД: {info}")
    print(f"📊 Всего команд: {total}")
    print("🚀 Запуск бота...")
    
    # Запуск бота
    bot.infinity_polling()

