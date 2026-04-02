import telebot
from telebot import types
from request import gpt_request
from config import *
from difflib import SequenceMatcher
import json
import pickle
import os
import random
import re
import pymorphy2
from mathgenerator import mathgen
from config import main_menu, lessons, question_menu

def load_user_data():
    if os.path.exists('user_data.pkl'):
        with open('user_data.pkl', 'rb') as f:
            return pickle.load(f)
    return {}

def save_user_data(data): #выгрузка данных в файл
    with open('user_data.pkl', 'wb') as f:
        pickle.dump(data, f)

def is_user_registered(user_id): #проверка, что пользователь зарегистрирован
    user_data = load_user_data()
    if str(user_id) in list(user_data.keys()):
        return True
    else:
        return False

# Инициализация бота
bot = telebot.TeleBot(open('api.txt').read().strip())
user_progres = {}
math_levels = [[1,2],[3,4],[5,6]]

# Пути к файлам
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
KNOWLEDGE_PATH = os.path.join(SCRIPT_DIR, 'knowledge_base.json')

# Главное меню
#main_menu = {
    #'main_ai': 'Главный по исследованиям ИИ',
    #'schedule': 'Расписание',
    #'rating': 'Ваш рейтинг',
    #'signup': 'Записаться на занятие',
    #'notify': 'Уведоми меня за час до занятия',
    #'photo': 'Фото',
    #'tasks': 'Д.ополнительные З.адачки',
    #'faq': 'F.A.Q.',
    #'info': 'Информация о кружке',
    #'gigachat': 'Поболтать с GigaChat',
    #'quiz':'Игра в математику'
#}

# Меню вопросов
#question_menu = {
    #'about': 'О кружке',
    #'admission': 'Поступление',
    #'cafe': 'Столовая с пирожками',
    #'back': 'Назад в главное меню'
#}

# FAQ данные
faq_responses = {
    "О кружке": [
        "Что изучают в кружке?",
        "Кто ведёт занятия?",
        "Для детей какого возраста подходит кружок?",
    ],
    "Поступление": [
        "Как записаться?",
        "Есть ли вступительные испытания?",
        "Сколько стоит?",
        "Есть ли пробные занятия?"
    ],
    "Столовая с пирожками": [
        "Где находится столовая?",
        "Какие пирожки есть?",
        "Есть ли булочки?",
    ]
}


def giga(message):
    """Обработчик чата с GigaChat"""
    bot.send_message(message.chat.id, gpt_request(message.text))


def show_menu(message):
    """Показывает главное меню"""
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add(*main_menu.values())
    bot.send_message(message.chat.id, "Выберите действие:", reply_markup=markup)


def show_questions(message):
    """Показывает меню вопросов"""
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add(*question_menu.values())
    bot.send_message(message.chat.id, "Выберите категорию вопросов:", reply_markup=markup)

def math_game(message):
    if message.text == 'Меню': math_menu_handler(message); return
    user_id = message.from_user.id; user_progres[user_id] = [0, 0, '']
    try:
        level = load_user_data().get(str(user_id), {}).get('level_math', 0)
        problem, answer = mathgen.genById(random.choice(math_levels[level]))
        readable_problem = latex_to_text(problem); clean_answer = str(answer).replace('$', '')
        corr = random.randint(0, 3); markup = types.InlineKeyboardMarkup()
        for i in range(4):
            _, fake = mathgen.genById(random.choice(math_levels[level]))
            text = clean_answer if i == corr else str(fake).replace('$', '')
            markup.add(types.InlineKeyboardButton(text=text, callback_data=f'math_{i}_{corr}_{problem.replace(" ", "_")}'))
        msg = bot.send_message(message.chat.id, f"Решите пример:\n\n{readable_problem}", reply_markup=markup)
        user_progres[user_id][2] = msg.message_id
    except Exception as e: print(f"Ошибка: {e}"); bot.send_message(message.chat.id, "Ошибка генерации задачи"); show_menu(message)

def lesson_selection(message):
    if message.text == 'Меню':
        show_menu(message)
        return
    lesson = message.text #считываем урок, который пользователь выбрал
    lesson_folder = lessons [lesson] #считываем путь к конкретной папке
    try:
        send_materials(message,lesson_folder) #считываем урок
        bot.send_message(message.chat.id, f'Файлы урока {lesson} успешно отправлены')
    except BaseException:
        bot.send_message(message.chat.id, 'Ошибка при отправке файлов')
    show_menu(message)

def send_materials(message, folder_path):
    for filename in os.listdir(folder_path):
        file_path = os.path.join(folder_path, filename)
        if filename.endswith('.txt'):
            with open(file_path, 'r', encoding='utf-8') as file:
                bot.send_message(message.from_user.id, f"Текст урока {file.read()}")
        elif filename.endswith(('.jpg', '.jpeg', '.png')):
            with open(file_path, 'rb') as photo:
                bot.send_photo(message.from_user.id, photo)
        elif filename.endswith(('.mp4', '.mov')):
            with open(file_path, 'rb') as video:
                bot.send_photo(message.from_user.id, video)
        elif filename.endswith(('.pdf')):
            with open(file_path, 'rb') as pdf:
                bot.send_photo(message.from_user.id, pdf, caption='Учебный файл')
        elif filename.endswith('.mp3'):
            with open(file_path, 'rb') as audio:
                bot.send_document(message.from_user.id, audio, caption='Аудио файл')


@bot.message_handler(commands=['start'])
def send_welcome(message):
    """Обработчик команды /start"""
    bot.reply_to(message, "Привет! Добро пожаловать в кружок ИИ")
    if is_user_registered(message.from_user.id):
        bot.send_message(message.chat.id, 'Зарегистрирован')
        show_menu(message)
    else:
        bot.send_message(message.chat.id, 'Не зарегистрирован')
        Register_menu(message)

@bot.message_handler(commands=['register'])
def Register_menu(message):
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    btn_phone = types.KeyboardButton('Отправить номер телефона', request_contact=True)
    markup.add(btn_phone)
    bot.send_message(message.chat.id, 'Просьба пройти регистрацию.\n\n'
                     '1.Нажмите на кнопку, чтобы отправить номер телефона\n'
                     '2.Затем введите ФИО', reply_markup=markup)

@bot.message_handler(content_types=['contact'])
def handle_contact(message):
    user_id = str(message.from_user.id) #Получение id пользователя
    phone = message.contact.phone_number #получаем номер тел. из сообщения, кот отправили
    user_data = load_user_data() #загружаем инфо о пользователях, кот уже есть
    if user_id not in user_data: #проверяем, что пользователя с таким id нет
        user_data[user_id] = {} #если его нет, то добавляем в список пользователей
    user_data[user_id]['phone'] = phone #по id пользователя добавляем номер телф
    user_data[user_id]['level_math'] = 0 #уровень в математике
    user_data[user_id]['score_math'] = 0 #счет в математике (рейтинг)
    user_data[user_id]['level'] = 0  # уровень урока, который пройден
    save_user_data(user_data) # сохраняем в файл полученную инф-ю
    bot.send_message(message.chat.id, 'Вы зарегистрированы')
    show_menu(message)
#    msg = bot.send_message(message.chat.id, "Теперь введите ваше ФИО:")
#    bot.register_next_step_handler(msg, process_name_step)

def load_knowledge_base(file_path):
    """Загружает базу знаний из JSON файла"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            knowledge = {}
            for category in data.get('knowledge_base', {}):
                for item in data['knowledge_base'][category]:
                    normalized_question = item['question'].strip().lower()
                    knowledge[normalized_question] = item['answer']
            return knowledge
    except FileNotFoundError:
        print(f"Ошибка: Файл базы знаний {file_path} не найден")
        return {}
    except json.JSONDecodeError:
        print(f"Ошибка: Некорректный формат JSON в файле {file_path}")
        return {}


def get_answer_from_knowledge(question, knowledge_base):
    """Получает ответ из базы знаний"""
    normalized_question = question.strip().lower()
    return knowledge_base.get(normalized_question)


def create_main_markup():
    """Создает клавиатуру главного меню"""
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add(*[types.KeyboardButton(text) for text in main_menu.values()])
    return markup


def create_faq_markup():
    """Создает клавиатуру FAQ"""
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    buttons = ['О кружке', 'Поступление', 'Столовая с пирожками', 'Назад в главное меню']
    markup.add(*[types.KeyboardButton(btn) for btn in buttons])
    return markup


def create_days_markup():
    """Создает клавиатуру выбора дней"""
    markup = types.ReplyKeyboardMarkup(row_width=2, resize_keyboard=True)
    buttons = ['Понедельник 16:00', 'Пятница 16:00', 'Назад']
    markup.add(*[types.KeyboardButton(btn) for btn in buttons])
    return markup


def create_notify_markup():
    """Создает клавиатуру уведомлений"""
    markup = types.ReplyKeyboardMarkup(row_width=1, resize_keyboard=True)
    buttons = ['🔔 Включить уведомления', '🔕 Выключить уведомления', 'Назад']
    markup.add(*[types.KeyboardButton(btn) for btn in buttons])
    return markup


def create_submenu_markup(topic):
    """Создает подменю для FAQ"""
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    buttons = faq_responses.get(topic, []) + ['Назад в главное меню']
    markup.add(*[types.KeyboardButton(btn) for btn in buttons])
    return markup


def confirm_signup(message, day, time):
    """Подтверждение записи на занятие"""
    response = f"""🎉 Ты записан на занятие в {day} в {time} в кружок ИИ к Марук Михайловне.
Приходи, будет интересно!"""
    bot.send_message(message.chat.id, response, reply_markup=create_notify_markup())
    try:
        with open('Это домашнее задание.pdf', 'rb') as doc:
            bot.send_document(message.chat.id, doc, caption='Файл ДЗ.pdf')
    except Exception as e:
        pass


def normalize_text(text):
    """Нормализует текст для сравнения"""
    text = text.lower()
    text = re.sub(r'[^\w\s]', '', text)
    text = re.sub(r'\s+', ' ', text).strip()
    return text


def find_best_match(question, knowledge_base):
    """Находит наиболее похожий вопрос в базе знаний"""
    normalized_question = normalize_text(question)
    best_match = None
    best_ratio = 0

    for stored_question in knowledge_base:
        current_ratio = SequenceMatcher(
            None,
            normalized_question,
            normalize_text(stored_question)
        ).ratio()

        if current_ratio > best_ratio:
            best_ratio = current_ratio
            best_match = stored_question

    return knowledge_base[best_match] if best_ratio > 0.7 else None


# Загрузка базы знаний
KNOWLEDGE_BASE = load_knowledge_base(KNOWLEDGE_PATH)

@bot.message_handler(func=lambda message: message.text == 'Меню' and message.from_user.id in user_progres)
def math_menu_handler(message):
    show_menu(message)
    if message.from_user.id in user_progres: del user_progres[message.from_user.id]

@bot.message_handler(content_types=['photo'])
def handle_photo(message):
    """Обработчик фотографий"""
    file_id = message.photo[-1].file_id
    file_info = bot.get_file(file_id)
    downloaded_file = bot.download_file(file_info.file_path)
    with open('last_photo.jpg', 'wb') as new_file:
        new_file.write(downloaded_file)
    bot.reply_to(message, 'Фото сохранено!')


@bot.message_handler(func=lambda message: True)
def handle_buttons(message):
    """Главный обработчик всех сообщений"""
    text = message.text

    # 1. Проверка базы знаний
    answer = get_answer_from_knowledge(text, KNOWLEDGE_BASE)
    if answer:
        bot.reply_to(message, answer)
        return

    # 2. Обработка специальных команд
    if text == 'Расписание':
        bot.reply_to(message, 'Пн 16:00 - 17:30\nПт 16:00 - 17:30.')
        try:
            with open('расписание_занятий.jpg', 'rb') as ph:
                bot.send_photo(message.chat.id, ph, 'Расписание')
        except Exception as e:
            bot.send_photo(message.chat.id, 'https://ibb.co/mfNncnL')
        return

    elif text == 'Ваш рейтинг':
        rating_text = """<b>По итогам июля</b>
<b>Агата Галкина</b> - 1 место,
<b>Виктор Сергеевич</b> - 2 место,
<b>Петр Маленький</b> - 3 место"""
        bot.reply_to(message, rating_text, parse_mode='HTML')
        return

    elif text == 'Записаться на занятие':
        bot.send_message(message.chat.id, 'Выбери день:', reply_markup=create_days_markup())
        return

    elif text in ['Понедельник 16:00', 'Пятница 16:00']:
        day, time = text.split()
        confirm_signup(message, day, time)
        return

    elif text in ['🔔 Включить уведомления', '🔕 Выключить уведомления']:
        action = "включены" if "🔔" in text else "отключены"
        bot.send_message(
            message.chat.id,
            f"Уведомления {action}!",
            reply_markup=create_notify_markup()
        )
        return

    elif text == 'Информация о кружке':
        description = """🔮 <b>Кружок "Исследователи ИИ"</b> 🔮

Где математика встречается с волшебством, а алгоритмы оживают! 

Наш кружок — это:
• 🧙‍♀️ Творческая лаборатория для будущих повелителей нейросетей
• 🎲 Игровая площадка, где линейная алгебра превращается в квесты
• 💡 Пространство, где школьники создают ИИ для мемов и игр

Как проходят занятия:
1. В понедельник мы разбираем теорию через сказки
2. В пятницу — практика: пишем нейросети
3. Между занятиями — обсуждения в нашем чате

Особенности:
- Обучение через реальные проекты
- Индивидуальный подход к каждому
- Уютная атмосфера творчества"""
        bot.reply_to(message, description, parse_mode='HTML')
        return

    elif text == 'Главный по исследованиям ИИ':
        description = """Марук Михайловна - в прошлом учитель математики, которая однажды загорелась искусственным интеллектом и теперь ведёт кружок для школьников.
        Всё началось с онлайн-курсов, а теперь её ученики пишут нейросети для мемов и игр.
        Объясняет сложные алгоритмы так просто, будто рассказывает сказку — например, сравнивает градиентный спуск с поиском пути в тёмном лесу.
        В свободное время печёт имбирные пряники в форме тензорных графов и развозит детей на тренировки (футбол, балет и кружок робототехники — вот её настоящий distributed computing).
        Марук занимается танцами, ведь нейронные связи необходимо обновлять.
        Дети уверены, что у неё есть магический кристалл с предсказаниями, но на самом деле это просто хорошо обученная модель."""
        bot.reply_to(message, description)
        try:
            with open('Это домашнее задание.pdf', 'rb') as doc:
                bot.send_document(message.chat.id, doc, caption='Файл ДЗ.pdf')
        except Exception as e:
            pass
        return

    elif text == 'Уведоми меня за час до занятия':
        bot.send_message(
            message.chat.id,
            "🔔 Выберите действие:",
            reply_markup=create_notify_markup()
        )
        return

    elif text in ['О кружке', 'Поступление', 'Столовая с пирожками']:
        bot.send_message(
            message.chat.id,
            f"Выберите конкретный вопрос по теме '{text}':",
            reply_markup=create_submenu_markup(text)
        )
        return

    elif text == "Что изучают в кружке?":
        bot.reply_to(message,
                     "В нашем кружке изучают:\n- Основы Python\n- Машинное обучение\n- Нейросети\n- Обработку данных\n- Создание ИИ-проектов")
        return

    elif text == "Кто ведёт занятия?":
        bot.reply_to(message, "Занятия ведёт Марук Михайловна - опытный преподаватель с 10-летним стажем работы с ИИ.")
        return

    elif text == "Для детей какого возраста подходит кружок?":
        bot.reply_to(message, "Кружок рассчитан на школьников 12-17 лет. Группы формируются по уровню подготовки.")
        return

    elif text == "Как записаться?":
        bot.reply_to(message,
                     "Записаться можно:\n1. Через нашего бота\n2. По телефону +7 (000) 000 00 00\n ")
        return

    elif text == "Есть ли вступительные испытания?":
        bot.reply_to(message,
                     "Да, мы проводим небольшое тестирование для определения уровня подготовки. Но не волнуйтесь - это не экзамен!")
        return

    elif text == "Сколько стоит?":
        bot.reply_to(message, "Стоимость занятий:\n- 3000 руб./мес (групповые)\n- 5000 руб./мес (индивидуальные)")
        return

    elif text == "Есть ли пробные занятия?":
        bot.reply_to(message, "Пробные занятия проходят без оплаты, приходи на любое.")
        return

    elif text == "Где находится столовая?":
        bot.reply_to(message, "Столовая находится на первом этаже, рядом с актовым залом. Ищите аромат свежей выпечки!")
        return

    elif text == "Какие пирожки есть?":
        bot.reply_to(message,
                     "У нас всегда в ассортименте:\n- С вишней\n- С мясом\n- С капустой\n- С картошкой\nА по пятницам - секретные пирожки с начинкой-сюрпризом!")
        return

    elif text == "Есть ли булочки?":
        bot.reply_to(message,
                     "Конечно! Каждый день свежие:\n- Сдобные булочки\n- Плюшки с корицей\n- Ватрушки с творогом\nИ главный хит - булочки 'Волхв ИИ' с яблоком и корицей!")
        return

    #elif text == 'F.A.Q.':
    #    response = "Выберите категорию вопросов:"
    #   bot.send_message(message.chat.id, response, reply_markup=create_faq_markup())
    #   return

    elif text == 'Фото':
        try:
            with open('last_photo.jpg', 'rb') as img:
                bot.send_photo(message.chat.id, img, 'Ваше последнее фото')
        except FileNotFoundError:
            bot.reply_to(message, "Фото отсутствует, отправьте новое фото.")
        return

    elif text == 'Поболтать с GigaChat':
        msg = bot.reply_to(message, "Задай вопрос")
        bot.register_next_step_handler(msg, giga)

    elif message.text == 'F.A.Q.':
        bot.reply_to(message, "Выберите категорию вопросов")
        show_questions(message)


    elif text == 'Игра в математику':
        markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
        markup.add("Меню", "Начать!")  # Оставляем обе кнопки как было
        msg = bot.send_message(
            message.chat.id,
            "Добро пожаловать в математический квиз!\nНажмите 'Начать!' для старта.",
            reply_markup=markup
        )
        bot.register_next_step_handler(msg, math_game)
    elif text == "Начать обучение":
        user_data = load_user_data()
        user_id = str(message.from_user.id)
        level = user_data[user_id]['level_math']
        markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
        markup.add('Меню')
        available_lessons = list(lessons.keys())[0:level + 1]
        for lesson in available_lessons:
            markup.add(types.KeyboardButton(lesson))
        msg = bot.send_message(message.chat.id, 'Выберите урок для изучения', reply_markup=markup)
        bot.register_next_step_handler(msg, lesson_selection)
        return

    elif text.lower() == 'привет':
        bot.reply_to(message, "Привет!")
        return
     # Оставляем register_next_step_handler для обработки кнопки "Начать!"
        bot.register_next_step_handler(msg, math_game)
        return
    elif text == 'Д.ополнительные З.адачки':
        additional_tasks = """
           📚 <b>Дополнительные задачки:</b>
           1. <b>Задача на логику:</b>
              "Если 5 нейросетей обрабатывают 5 мемов за 5 минут, сколько времени понадобится 100 нейросетям для обработки 100 мемов?"
           2. <b>Математический вызов:</b>
              "Напиши функцию на Python, которая вычисляет факториал числа, используя рекурсию."
           3. <b>Практическое задание:</b>
              "Создай простого Telegram-бота, который отвечает случайными цитатами из 'Гарри Поттера'."
           Хочешь получить ответы или подсказки? Просто спроси! 😊
           """
        bot.send_message(message.chat.id, additional_tasks, parse_mode='HTML')
        try:
            with open('Д.ополнительные З.адачки.pdf', 'rb') as file:
                bot.send_document(message.chat.id, file, caption="📄 Полный сборник Д.ополнительных З.адачек")
        except Exception as e:
            print(f"Ошибка при отправке файла: {e}")
            bot.send_message(message.chat.id, "Файл с задачками временно недоступен, но скоро появится!")
        return

    elif text.lower() == 'привет':
        bot.reply_to(message, "Привет!")
        return
    elif text in ['Назад', 'Назад в главное меню']:
        show_menu(message)
        return
    # Если сообщение не распознано
    bot.reply_to(message, "Извини, не понял команду. Попробуй выбрать одну из кнопок меню.")


@bot.callback_query_handler(func=lambda call: call.data.startswith('math_'))
def math_answer(call):
    try:
        _, answ, corr, problem = call.data.split('_', 3)
        user_id = str(call.from_user.id)
        user_data = load_user_data()
        bot.edit_message_text(chat_id=call.message.chat.id, message_id=call.message.message_id, text=f'Пример {problem.replace("_", " ")}, ваш ответ №{answ}', reply_markup=None)
        if corr==answ:
            user_data[user_id]['score_math']+= 1
            if user_data[user_id]['score_math']>= 5:
                if user_data[user_id]['level_math']<2:
                    user_data[user_id]['level_math']+= 1
                user_data[user_id]['score_math']=0
            save_user_data(user_data)
            bot.answer_callback_query(call.id, "✅ Правильно!")
        else:
            bot.answer_callback_query(call.id, "❌ Неправильно!")
        msg = bot.send_message(call.message.chat.id, f"Продолжить? Ваши очки - {user_data[user_id]['score_math']}\nВаш уровень - {user_data[user_id]['level_math']}", reply_markup=types.ReplyKeyboardMarkup(resize_keyboard=True).add("Да", "Меню"))
        bot.register_next_step_handler(msg, math_game)
    except Exception as e:
        print(f"Ошибка: {e}")
        bot.answer_callback_query(call.id, "⚠️ Ошибка обработки")
        show_menu(call.message)

def latex_to_text(latex_str):
    """Простое преобразование LaTeX в читаемый текст"""
    replacements = {
        '\\cdot': '×',
        '\\times': '×',
        '\\div': '÷',
        '\\frac': '/',
        '\\sqrt': '√',
        '^': '^',  # Степень останется как есть
        '$': '',  # Удаляем доллары
        '{': '',
        '}': '',
        '\\left': '',
        '\\right': ''
    }

    for pattern, replacement in replacements.items():
        latex_str = latex_str.replace(pattern, replacement)

    return latex_str.strip()

if __name__ == '__main__':
    print("Бот запущен...")
    bot.polling(none_stop=True)