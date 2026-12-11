import telebot
from telebot import types
import sqlite3
import json
import random
import time
import threading

# ==============================
# BOT SOZLAMALARI
# ==============================

import os
TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = 6562133334  # Bu yerga o'z Telegram ID raqamingizni yozing

bot = telebot.TeleBot(TOKEN)

TEST_VAQTI = 20 * 60
SAVOLLAR_SONI = 50
BALL = 2

DB_NAME = "test_baza.db"


# ==============================
# MA'LUMOTLAR BAZASI
# ==============================

def connect_db():
    return sqlite3.connect(DB_NAME)


def init_db():
    conn = connect_db()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS students (
            uid INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            group_no TEXT NOT NULL,
            phone TEXT UNIQUE NOT NULL
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS results (
            uid INTEGER PRIMARY KEY,
            score INTEGER DEFAULT 0,
            correct INTEGER DEFAULT 0,
            wrong INTEGER DEFAULT 0,
            status TEXT DEFAULT 'Test topshirmagan'
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS admins (
            uid INTEGER PRIMARY KEY,
            added_by INTEGER
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS test_sessions (
            uid INTEGER PRIMARY KEY,
            question_order TEXT,
            current_index INTEGER DEFAULT 0,
            started_at REAL,
            answers TEXT DEFAULT '[]',
            status TEXT DEFAULT 'active'
        )
    """)

    conn.commit()
    conn.close()


init_db()


# ==============================
# ADMIN TEKSHIRISH
# ==============================

def is_main_admin(uid):
    return uid == ADMIN_ID


def is_admin(uid):
    if is_main_admin(uid):
        return True

    conn = connect_db()
    cur = conn.cursor()

    cur.execute(
        "SELECT uid FROM admins WHERE uid = ?",
        (uid,)
    )

    result = cur.fetchone()
    conn.close()

    return result is not None


# ==============================
# TALABANI TEKSHIRISH
# ==============================

def get_student(uid):
    conn = connect_db()
    cur = conn.cursor()

    cur.execute(
        "SELECT * FROM students WHERE uid = ?",
        (uid,)
    )

    student = cur.fetchone()
    conn.close()

    return student


# ==============================
# TEST NATIJASINI OLISH
# ==============================

def get_result(uid):
    conn = connect_db()
    cur = conn.cursor()

    cur.execute(
        "SELECT * FROM results WHERE uid = ?",
        (uid,)
    )

    result = cur.fetchone()
    conn.close()

    return result


print("1-qism tayyor!")
# ==============================
# 2-QISM: 50 TA TEST SAVOLLARI
# ==============================

questions = [

    # 5 TA OSON SAVOL

    {
        "q": "1. 2 + 3 * 4 ning qiymatini toping.",
        "a": ["14", "20", "24", "10"],
        "c": 0
    },
    {
        "q": "2. f(x)=x^2 funksiyaning hosilasini toping.",
        "a": ["x", "2x", "x^3", "2"],
        "c": 1
    },
    {
        "q": "3. Integral: ∫ 2x dx ni hisoblang.",
        "a": ["x + C", "2x + C", "x^2 + C", "2x^2 + C"],
        "c": 2
    },
    {
        "q": "4. 2x = 10 tenglamani yeching.",
        "a": ["2", "4", "5", "10"],
        "c": 2
    },
    {
        "q": "5. sin(90°) qiymatini toping.",
        "a": ["0", "1", "-1", "0.5"],
        "c": 1
    },

    # 10 TA O'RTACHA SAVOL

    {
        "q": "6. lim(x→0) sin(x)/x qiymati nechaga teng?",
        "a": ["0", "1", "Cheksiz", "-1"],
        "c": 1
    },
    {
        "q": "7. y = 3x^2 - 4x funksiyaning hosilasini toping.",
        "a": ["6x - 4", "3x - 4", "6x", "3x^2 - 4"],
        "c": 0
    },
    {
        "q": "8. ∫(3x^2 + 2)dx ni hisoblang.",
        "a": ["x^3 + 2x + C", "6x + C", "3x^3 + 2x + C", "x^2 + 2x + C"],
        "c": 0
    },
    {
        "q": "9. Determinant |2 1; 5 3| qiymatini toping.",
        "a": ["1", "6", "11", "-1"],
        "c": 0
    },
    {
        "q": "10. log2(8) qiymati nechaga teng?",
        "a": ["2", "3", "4", "8"],
        "c": 1
    },
    {
        "q": "11. y = e^x funksiyaning hosilasi nima?",
        "a": ["x*e^x", "e^x", "1/e^x", "ln(x)"],
        "c": 1
    },
    {
        "q": "12. x^2 - 5x + 6 = 0 tenglamaning ildizlarini toping.",
        "a": ["1 va 6", "2 va 3", "-2 va -3", "0 va 6"],
        "c": 1
    },
    {
        "q": "13. A matritsaning diagonal elementlari 2 va 5 bo'lsa, diagonal matritsaning xos qiymatlari qanday?",
        "a": ["2 va 5", "7 va 10", "1 va 3", "0 va 5"],
        "c": 0
    },
    {
        "q": "14. cos(0) qiymatini toping.",
        "a": ["0", "1", "-1", "0.5"],
        "c": 1
    },
    {
        "q": "15. y = ln(x) funksiyaning hosilasini toping.",
        "a": ["x", "1/x", "ln(x)", "e^x"],
        "c": 1
    },

    # 35 TA MURAKKAB SAVOL

    {
        "q": "16. y = x^3 * sin(x) funksiyaning hosilasini toping.",
        "a": [
            "3x^2 sin(x) + x^3 cos(x)",
            "3x^2 cos(x)",
            "x^3 sin(x)",
            "3x sin(x) + cos(x)"
        ],
        "c": 0
    },
    {
        "q": "17. lim(x→0) (1-cos(x))/x^2 qiymatini toping.",
        "a": ["0", "1", "1/2", "2"],
        "c": 2
    },
    {
        "q": "18. ∫ x*e^x dx integralni hisoblang.",
        "a": [
            "e^x(x-1)+C",
            "xe^x+C",
            "e^x(x+1)+C",
            "x^2e^x+C"
        ],
        "c": 0
    },
    {
        "q": "19. y = x^2 + 4x + 1 funksiyaning minimum nuqtasini toping.",
        "a": ["x=-2", "x=2", "x=-4", "x=0"],
        "c": 0
    },
    {
        "q": "20. Matritsaning rangi nimani bildiradi?",
        "a": [
            "Nol elementlar sonini",
            "Chiziqli erkli satrlar yoki ustunlarning maksimal sonini",
            "Determinant qiymatini",
            "Diagonal elementlar yig'indisini"
        ],
        "c": 1
    },
    {
        "q": "21. 3x3 birlik matritsaning determinanti nechaga teng?",
        "a": ["0", "1", "3", "-1"],
        "c": 1
    },
    {
        "q": "22. y = arctan(x) funksiyaning hosilasini toping.",
        "a": ["1/(1+x^2)", "1/sqrt(1-x^2)", "1/x", "1+x^2"],
        "c": 0
    },
    {
        "q": "23. ∫ dx/(1+x^2) integralni hisoblang.",
        "a": ["ln|x|+C", "arctan(x)+C", "e^x+C", "sin(x)+C"],
        "c": 1
    },
    {
        "q": "24. y'' = 0 differensial tenglamaning umumiy yechimi qanday?",
        "a": ["y=C1x+C2", "y=C1e^x", "y=C1x^2", "y=C1sin(x)"],
        "c": 0
    },
    {
        "q": "25. Agar det(A)=5 bo'lsa, 3x3 o'lchamli 2A matritsaning determinanti nechaga teng?",
        "a": ["10", "20", "40", "80"],
        "c": 2
    },
    {
        "q": "26. ln(1+x) funksiyaning Makloren qatoridagi x^3 hadi qanday?",
        "a": ["x^3/3", "-x^3/3", "x^3/6", "-x^3/6"],
        "c": 1
    },
    {
        "q": "27. ∫ e^x sin(x) dx ni toping.",
        "a": [
            "e^x(sin(x)-cos(x))/2+C",
            "e^x(sin(x)+cos(x))/2+C",
            "e^x sin(x)+C",
            "e^x cos(x)+C"
        ],
        "c": 0
    },
    {
        "q": "28. x^2 + y^2 = 1 tenglama qanday geometrik shaklni bildiradi?",
        "a": ["Ellips", "Parabola", "Markazi (0,0) bo'lgan birlik aylana", "Giperbola"],
        "c": 2
    },
    {
        "q": "29. f(x,y)=x^2+y^2 funksiyaning (1,1) nuqtadagi gradientini toping.",
        "a": ["(1,1)", "(2,2)", "(2,1)", "(0,0)"],
        "c": 1
    },
    {
        "q": "30. u=x+y, v=x-y almashtirishning Yakobian determinanti nechaga teng?",
        "a": ["0", "1", "-2", "2"],
        "c": 2
    },
    {
        "q": "31. ∫(1/x)dx integralning natijasi nima?",
        "a": ["x+C", "ln|x|+C", "1/x^2+C", "e^x+C"],
        "c": 1
    },
    {
        "q": "32. Agar A matritsa 2x2 bo'lib, det(A) ≠ 0 bo'lsa, nima to'g'ri?",
        "a": [
            "Teskari matritsa mavjud",
            "Matritsa nol matritsa",
            "Rangi nol",
            "Ustunlari bog'liq"
        ],
        "c": 0
    },
    {
        "q": "33. y = x^2 funksiyaning [0,2] oraliqdagi aniq integrali nechaga teng?",
        "a": ["4/3", "2", "8/3", "4"],
        "c": 2
    },
    {
        "q": "34. Bir jinsli chiziqli differensial tenglama deganda nima tushuniladi?",
        "a": [
            "Erkin hadi nol bo'lgan tenglama",
            "Faqat algebraik tenglama",
            "Faqat ikkinchi tartibli tenglama",
            "Trigonometrik tenglama"
        ],
        "c": 0
    },
    {
        "q": "35. f(x)=x^4 funksiyaning to'rtinchi hosilasi nechaga teng?",
        "a": ["24", "12x", "24x", "4"],
        "c": 0
    },
    {
        "q": "36. ∫∫(x+y) dxdy integralni [0,1]x[0,1] sohada hisoblang.",
        "a": ["0", "1", "2", "1/2"],
        "c": 1
    },
    {
        "q": "37. y = e^(2x) funksiyaning hosilasini toping.",
        "a": ["e^(2x)", "2e^(2x)", "2xe^(2x)", "e^x"],
        "c": 1
    },
    {
        "q": "38. Agar matritsaning determinanti nol bo'lsa, u qanday matritsa?",
        "a": [
            "Xos matritsa",
            "Birlik matritsa",
            "Diagonal matritsa",
            "Ortogonal matritsa"
        ],
        "c": 0
    },
    {
        "q": "39. lim(x→∞) (3x^2+1)/(x^2-2) qiymatini toping.",
        "a": ["0", "1", "2", "3"],
        "c": 3
    },
    {
        "q": "40. y = sin(3x) funksiyaning hosilasi nima?",
        "a": ["cos(3x)", "3cos(3x)", "3sin(3x)", "-3cos(3x)"],
        "c": 1
    },
    {
        "q": "41. ∫ cos(2x) dx ni hisoblang.",
        "a": ["sin(2x)+C", "2sin(2x)+C", "sin(2x)/2+C", "-sin(2x)/2+C"],
        "c": 2
    },
    {
        "q": "42. Ikki vektor perpendikulyar bo'lishi uchun qanday shart bajarilishi kerak?",
        "a": [
            "Skalyar ko'paytma nol bo'lishi",
            "Uzunliklari teng bo'lishi",
            "Koordinatalari teng bo'lishi",
            "Yig'indisi nol bo'lishi"
        ],
        "c": 0
    },
    {
        "q": "43. y = x^2 funksiyaning x=3 nuqtadagi urinma chizig'i qiyaligi nechaga teng?",
        "a": ["3", "6", "9", "12"],
        "c": 1
    },
    {
        "q": "44. ∫ x^2 ln(x) dx integralni hisoblang.",
        "a": [
            "(x^3/3)ln(x)-x^3/9+C",
            "x^3 ln(x)+C",
            "x^2/ln(x)+C",
            "ln(x)/3+C"
        ],
        "c": 0
    },
    {
        "q": "45. y'' + y = 0 differensial tenglamaning umumiy yechimini toping.",
        "a": [
            "C1cos(x)+C2sin(x)",
            "C1e^x+C2e^-x",
            "C1x+C2",
            "C1cosh(x)+C2sinh(x)"
        ],
        "c": 0
    },
    {
        "q": "46. f(x,y)=x^2+y^2 funksiyaning (1,1) nuqtadagi (3/5,4/5) yo'nalish bo'yicha hosilasini toping.",
        "a": ["2", "14/5", "4", "5"],
        "c": 1
    },
    {
        "q": "47. Agar A matritsaning xos qiymatlari 2 va 3 bo'lsa, uning izi nechaga teng?",
        "a": ["5", "6", "1", "0"],
        "c": 0
    },
    {
        "q": "48. ∫ dx/sqrt(1-x^2) integralni hisoblang.",
        "a": ["arcsin(x)+C", "arctan(x)+C", "ln|x|+C", "cos(x)+C"],
        "c": 0
    },
    {
        "q": "49. y = x^3 - 3x funksiyaning kritik nuqtalarini toping.",
        "a": [
            "x=0 va x=1",
            "x=-1 va x=1",
            "x=-3 va x=3",
            "x=1 va x=3"
        ],
        "c": 1
    },
    {
        "q": "50. ∫_0^1 3x^2 dx integral qiymatini toping.",
        "a": ["0", "1", "2", "3"],
        "c": 1
    }

]


# SAVOLLAR SONINI TEKSHIRISH

if len(questions) != 50:
    raise ValueError("Savollar soni 50 ta emas!")

print("2-qism tayyor! 50 ta savol yuklandi.")
# =====================================
# 3-QISM: RO'YXATDAN O'TISH VA TEST
# =====================================

# TALABA RO'YXATDAN O'TISHI

def show_menu(chat_id):
    markup = types.ReplyKeyboardMarkup(
        resize_keyboard=True
    )

    markup.add(
        types.KeyboardButton("📝 Testni boshlash / davom ettirish")
    )

    bot.send_message(
        chat_id,
        "Asosiy menyu:",
        reply_markup=markup
    )


@bot.message_handler(commands=["start"])
def start(message):
    uid = message.from_user.id

    if is_admin(uid):
        markup = types.ReplyKeyboardMarkup(
            resize_keyboard=True
        )
        markup.add("⚙️ Admin panel")

        if get_student(uid):
            markup.add("📝 Testni boshlash / davom ettirish")

        bot.send_message(
            uid,
            "Xush kelibsiz! Admin menyusi.",
            reply_markup=markup
        )
        return

    student = get_student(uid)

    if student:
        bot.send_message(
            uid,
            "Siz avval ro'yxatdan o'tgansiz."
        )
        show_menu(uid)
        return

    bot.send_message(
        uid,
        "Assalomu alaykum!\n"
        "Ro'yxatdan o'tish uchun ism va familiyangizni kiriting."
    )

    bot.register_next_step_handler(
        message,
        register_name
    )


def register_name(message):
    if message.text is None:
        bot.send_message(
            message.chat.id,
            "Iltimos, ism va familiyangizni matn ko'rinishida kiriting."
        )
        bot.register_next_step_handler(
            message,
            register_name
        )
        return

    name = message.text.strip()

    if len(name) < 5:
        bot.send_message(
            message.chat.id,
            "Ism va familiyangizni to'liq kiriting."
        )
        bot.register_next_step_handler(
            message,
            register_name
        )
        return

    bot.send_message(
        message.chat.id,
        "Guruh raqamingizni kiriting:"
    )

    bot.register_next_step_handler(
        message,
        register_group,
        name
    )


def register_group(message, name):
    if message.text is None:
        bot.send_message(
            message.chat.id,
            "Guruh raqamini matn ko'rinishida kiriting."
        )
        bot.register_next_step_handler(
            message,
            register_group,
            name
        )
        return

    group_no = message.text.strip()

    if not group_no:
        bot.send_message(
            message.chat.id,
            "Guruh raqamini qayta kiriting."
        )
        bot.register_next_step_handler(
            message,
            register_group,
            name
        )
        return

    markup = types.ReplyKeyboardMarkup(
        resize_keyboard=True,
        one_time_keyboard=True
    )

    contact_button = types.KeyboardButton(
        "📱 Telefon raqamni yuborish",
        request_contact=True
    )

    markup.add(contact_button)

    bot.send_message(
        message.chat.id,
        "Ro'yxatdan o'tishni yakunlash uchun "
        "o'z telefon raqamingizni yuboring.",
        reply_markup=markup
    )

    bot.register_next_step_handler(
        message,
        register_phone,
        name,
        group_no
    )


def register_phone(message, name, group_no):
    uid = message.from_user.id

    if not message.contact:
        bot.send_message(
            message.chat.id,
            "Telefon raqamni tugma orqali yuboring."
        )
        bot.register_next_step_handler(
            message,
            register_phone,
            name,
            group_no
        )
        return

    if message.contact.user_id != uid:
        bot.send_message(
            message.chat.id,
            "Iltimos, faqat o'zingizning telefon raqamingizni yuboring."
        )
        bot.register_next_step_handler(
            message,
            register_phone,
            name,
            group_no
        )
        return

    phone = message.contact.phone_number

    conn = connect_db()
    cur = conn.cursor()

    cur.execute(
        "SELECT uid FROM students WHERE phone = ?",
        (phone,)
    )

    exists = cur.fetchone()

    if exists:
        conn.close()
        bot.send_message(
            message.chat.id,
            "Bu telefon raqam bilan avval ro'yxatdan o'tilgan."
        )
        return

    cur.execute(
        """
        INSERT INTO students (uid, name, group_no, phone)
        VALUES (?, ?, ?, ?)
        """,
        (uid, name, group_no, phone)
    )

    cur.execute(
        """
        INSERT OR IGNORE INTO results (uid)
        VALUES (?)
        """,
        (uid,)
    )

    conn.commit()
    conn.close()

    bot.send_message(
        message.chat.id,
        "Ro'yxatdan o'tish muvaffaqiyatli yakunlandi!"
    )

    show_menu(uid)


# =====================================
# TESTNI BOSHLASH
# =====================================

def start_test(uid, chat_id):
    student = get_student(uid)

    if not student:
        bot.send_message(
            chat_id,
            "Avval ro'yxatdan o'tishingiz kerak. /start buyrug'ini yuboring."
        )
        return

    conn = connect_db()
    cur = conn.cursor()

    cur.execute(
        "SELECT question_order, current_index, started_at, answers, status "
        "FROM test_sessions WHERE uid = ?",
        (uid,)
    )

    session = cur.fetchone()

    if session and session[4] == "completed":
        conn.close()
        bot.send_message(
            chat_id,
            "Siz testni avval topshirgansiz. Qayta topshirish mumkin emas."
        )
        return

    if session and session[4] == "active":
        conn.close()
        send_question(uid, chat_id)
        return

    question_order = []

    for i, question in enumerate(questions):
        option_order = list(range(4))
        random.shuffle(option_order)

        question_order.append({
            "question_id": i,
            "options": option_order
        })

    random.shuffle(question_order)

    started_at = time.time()

    cur.execute(
        """
        INSERT OR REPLACE INTO test_sessions
        (uid, question_order, current_index, started_at, answers, status)
        VALUES (?, ?, 0, ?, '[]', 'active')
        """,
        (
            uid,
            json.dumps(question_order),
            started_at
        )
    )

    conn.commit()
    conn.close()

    bot.send_message(
        chat_id,
        "Test boshlandi!\n"
        "Sizga 20 daqiqa vaqt beriladi.\n"
        "Jami 50 ta savol, har biri 2 balldan."
    )

    send_question(uid, chat_id)


# =====================================
# SAVOLNI YUBORISH
# =====================================

def send_question(uid, chat_id):
    conn = connect_db()
    cur = conn.cursor()

    cur.execute(
        """
        SELECT question_order, current_index, started_at,
               answers, status
        FROM test_sessions
        WHERE uid = ?
        """,
        (uid,)
    )

    session = cur.fetchone()
    conn.close()

    if not session or session[4] != "active":
        return

    question_order = json.loads(session[0])
    current_index = session[1]
    started_at = session[2]
    answers = json.loads(session[3])

    if time.time() - started_at >= TEST_VAQTI:
        finish_test(uid, chat_id)
        return

    if current_index >= len(question_order):
        finish_test(uid, chat_id)
        return

    item = question_order[current_index]
    question = questions[item["question_id"]]

    markup = types.InlineKeyboardMarkup()

    for display_index, original_index in enumerate(item["options"]):
        answer_text = question["a"][original_index]

        markup.add(
            types.InlineKeyboardButton(
                f"{chr(65 + display_index)}. {answer_text}",
                callback_data=f"a:{current_index}:{display_index}"
            )
        )

    remaining = max(
        0,
        TEST_VAQTI - int(time.time() - started_at)
    )

    minutes = remaining // 60
    seconds = remaining % 60

    text = (
        f"Savol {current_index + 1}/{SAVOLLAR_SONI}\n"
        f"Qolgan vaqt: {minutes:02d}:{seconds:02d}\n\n"
        f"{question['q']}"
    )

    bot.send_message(
        chat_id,
        text,
        reply_markup=markup
    )


# =====================================
# JAVOBNI QABUL QILISH
# =====================================

@bot.callback_query_handler(
    func=lambda call: call.data.startswith("a:")
)
def answer_question(call):
    uid = call.from_user.id

    parts = call.data.split(":")

    if len(parts) != 3:
        bot.answer_callback_query(
            call.id,
            "Noto'g'ri javob."
        )
        return

    question_index = int(parts[1])
    display_index = int(parts[2])

    conn = connect_db()
    cur = conn.cursor()

    cur.execute(
        """
        SELECT question_order, current_index, started_at,
               answers, status
        FROM test_sessions
        WHERE uid = ?
        """,
        (uid,)
    )

    session = cur.fetchone()

    if not session or session[4] != "active":
        conn.close()
        bot.answer_callback_query(
            call.id,
            "Test faol emas."
        )
        return

    if question_index != session[1]:
        conn.close()
        bot.answer_callback_query(
            call.id,
            "Bu savolga javob berilgan yoki eskirgan."
        )
        return

    if time.time() - session[2] >= TEST_VAQTI:
        conn.close()
        bot.answer_callback_query(
            call.id,
            "Test vaqti tugadi."
        )
        finish_test(uid, call.message.chat.id)
        return

    question_order = json.loads(session[0])
    answers = json.loads(session[3])

    if display_index not in range(4):
        conn.close()
        bot.answer_callback_query(
            call.id,
            "Javob varianti noto'g'ri."
        )
        return

    item = question_order[question_index]
    question = questions[item["question_id"]]

    original_index = item["options"][display_index]
    correct = original_index == question["c"]

    answers.append({
        "question_index": question_index,
        "selected": original_index,
        "correct": correct
    })

    cur.execute(
        """
        UPDATE test_sessions
        SET current_index = current_index + 1,
            answers = ?
        WHERE uid = ? AND current_index = ?
          AND status = 'active'
        """,
        (
            json.dumps(answers),
            uid,
            question_index
        )
    )

    if cur.rowcount != 1:
        conn.close()
        bot.answer_callback_query(
            call.id,
            "Javob oldin qabul qilingan."
        )
        return

    conn.commit()
    conn.close()

    bot.answer_callback_query(
        call.id,
        "Javob qabul qilindi."
    )

    try:
        bot.delete_message(
            call.message.chat.id,
            call.message.message_id
        )
    except Exception:
        pass

    send_question(
        uid,
        call.message.chat.id
    )


# =====================================
# TESTNI YAKUNLASH
# =====================================

def finish_test(uid, chat_id):
    conn = connect_db()
    cur = conn.cursor()

    cur.execute(
        """
        SELECT answers, status
        FROM test_sessions
        WHERE uid = ?
        """,
        (uid,)
    )

    session = cur.fetchone()

    if not session or session[1] != "active":
        conn.close()
        return

    answers = json.loads(session[0])

    correct = sum(
        1 for answer in answers
        if answer["correct"]
    )

    score = correct * BALL
    wrong = SAVOLLAR_SONI - correct

    cur.execute(
        """
        UPDATE test_sessions
        SET status = 'completed'
        WHERE uid = ?
        """,
        (uid,)
    )

    cur.execute(
        """
        INSERT OR REPLACE INTO results
        (uid, score, correct, wrong, status)
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            uid,
            score,
            correct,
            wrong,
            "Test yakunlangan"
        )
    )

    conn.commit()
    conn.close()

    bot.send_message(
        chat_id,
        "TEST YAKUNLANDI!\n\n"
        f"Jami savollar: {SAVOLLAR_SONI}\n"
        f"To'g'ri javoblar: {correct}\n"
        f"Xato yoki javobsiz: {wrong}\n"
        f"Umumiy ball: {score}/100"
    )


# =====================================
# TEST TUGMASI
# =====================================

@bot.message_handler(
    func=lambda message: message.text ==
    "📝 Testni boshlash / davom ettirish"
)
def test_button(message):
    start_test(
        message.from_user.id,
        message.chat.id
    )


print("3-qism tayyor!")
# =====================================
# 4-QISM: ADMIN PANELI VA REYTING
# =====================================

# ADMIN PANELI

def admin_menu(chat_id):
    markup = types.ReplyKeyboardMarkup(
        resize_keyboard=True
    )

    markup.add("👥 Talabalar ro'yxati")
    markup.add("📊 Guruhlar reytingi")
    markup.add("📋 Natijalar")

    if is_main_admin(chat_id):
        markup.add("➕ Admin qo'shish")
        markup.add("➖ Adminni o'chirish")

    markup.add("🏠 Bosh menyu")

    bot.send_message(
        chat_id,
        "ADMIN PANELI",
        reply_markup=markup
    )


@bot.message_handler(
    func=lambda message: message.text == "⚙️ Admin panel"
)
def admin_panel(message):
    uid = message.from_user.id

    if not is_admin(uid):
        return

    admin_menu(message.chat.id)


# =====================================
# ADMIN TUGMALARI
# =====================================

@bot.message_handler(
    func=lambda message: message.text == "👥 Talabalar ro'yxati"
)
def students_list(message):
    uid = message.from_user.id

    if not is_admin(uid):
        return

    conn = connect_db()
    cur = conn.cursor()

    cur.execute(
        """
        SELECT name, group_no, phone
        FROM students
        ORDER BY group_no, name
        """
    )

    students = cur.fetchall()
    conn.close()

    if not students:
        bot.send_message(
            message.chat.id,
            "Hozircha talabalar ro'yxatdan o'tmagan."
        )
        return

    text = "TALABALAR RO'YXATI\n\n"

    for i, student in enumerate(students, 1):
        text += (
            f"{i}. {student[0]}\n"
            f"Guruh: {student[1]}\n"
            f"Telefon: {student[2]}\n\n"
        )

        if len(text) > 3500:
            bot.send_message(
                message.chat.id,
                text
            )
            text = ""

    if text:
        bot.send_message(
            message.chat.id,
            text
        )


# =====================================
# NATIJALAR
# =====================================

@bot.message_handler(
    func=lambda message: message.text == "📋 Natijalar"
)
def show_results(message):
    if not is_admin(message.from_user.id):
        return

    conn = connect_db()
    cur = conn.cursor()

    cur.execute(
        """
        SELECT students.name,
               students.group_no,
               results.score,
               results.correct,
               results.wrong,
               results.status
        FROM students
        LEFT JOIN results
        ON students.uid = results.uid
        ORDER BY students.group_no, results.score DESC
        """
    )

    rows = cur.fetchall()
    conn.close()

    if not rows:
        bot.send_message(
            message.chat.id,
            "Natijalar mavjud emas."
        )
        return

    text = "TALABALAR NATIJALARI\n\n"

    for row in rows:
        name, group_no, score, correct, wrong, status = row

        text += (
            f"Talaba: {name}\n"
            f"Guruh: {group_no}\n"
            f"Ball: {score or 0}/100\n"
            f"To'g'ri: {correct or 0}\n"
            f"Xato yoki javobsiz: {wrong or 0}\n"
            f"Holati: {status or 'Test topshirmagan'}\n\n"
        )

        if len(text) > 3500:
            bot.send_message(
                message.chat.id,
                text
            )
            text = ""

    if text:
        bot.send_message(
            message.chat.id,
            text
        )


# =====================================
# GURUHLAR REYTINGI
# =====================================

@bot.message_handler(
    func=lambda message: message.text == "📊 Guruhlar reytingi"
)
def group_ranking(message):
    if not is_admin(message.from_user.id):
        return

    conn = connect_db()
    cur = conn.cursor()

    cur.execute(
        "SELECT DISTINCT group_no FROM students ORDER BY group_no"
    )

    groups = cur.fetchall()
    conn.close()

    if not groups:
        bot.send_message(
            message.chat.id,
            "Guruhlar mavjud emas."
        )
        return

    for group in groups:
        group_no = group[0]

        conn = connect_db()
        cur = conn.cursor()

        cur.execute(
            """
            SELECT students.name,
                   results.score,
                   results.correct,
                   results.wrong
            FROM students
            JOIN results
            ON students.uid = results.uid
            JOIN test_sessions
            ON students.uid = test_sessions.uid
            WHERE students.group_no = ?
              AND test_sessions.status = 'completed'
            ORDER BY results.score DESC, results.correct DESC
            """,
            (group_no,)
        )

        rows = cur.fetchall()
        conn.close()

        text = f"🏆 {group_no} GURUHI REYTINGI\n\n"

        if not rows:
            text += "Hozircha testni tugatgan talaba yo'q."
        else:
            previous_score = None
            rank = 0

            medals = ["🥇", "🥈", "🥉"]

            for position, row in enumerate(rows, 1):
                name, score, correct, wrong = row

                if score != previous_score:
                    rank = position
                    previous_score = score

                if rank == 1:
                    medal = "🥇"
                elif rank == 2:
                    medal = "🥈"
                elif rank == 3:
                    medal = "🥉"
                else:
                    medal = f"{rank}-"

                text += (
                    f"{medal} {name}\n"
                    f"Ball: {score}/100\n"
                    f"To'g'ri: {correct}\n"
                    f"Xato/javobsiz: {wrong}\n\n"
                )

        bot.send_message(
            message.chat.id,
            text
        )


# =====================================
# YORDAMCHI ADMIN QO'SHISH
# =====================================

@bot.message_handler(
    func=lambda message: message.text == "➕ Admin qo'shish"
)
def add_admin_start(message):
    if not is_main_admin(message.from_user.id):
        return

    bot.send_message(
        message.chat.id,
        "Yordamchi adminning Telegram ID raqamini yuboring:"
    )

    bot.register_next_step_handler(
        message,
        add_admin_finish
    )


def add_admin_finish(message):
    if not is_main_admin(message.from_user.id):
        return

    try:
        new_admin = int(message.text.strip())
    except (ValueError, AttributeError):
        bot.send_message(
            message.chat.id,
            "ID raqami faqat sonlardan iborat bo'lishi kerak."
        )
        return

    if new_admin == ADMIN_ID:
        bot.send_message(
            message.chat.id,
            "Siz allaqachon asosiy adminsiz."
        )
        return

    conn = connect_db()
    cur = conn.cursor()

    cur.execute(
        """
        INSERT OR IGNORE INTO admins (uid, added_by)
        VALUES (?, ?)
        """,
        (new_admin, ADMIN_ID)
    )

    conn.commit()
    conn.close()

    bot.send_message(
        message.chat.id,
        "Yordamchi admin qo'shildi."
    )


# =====================================
# YORDAMCHI ADMINNI O'CHIRISH
# =====================================

@bot.message_handler(
    func=lambda message: message.text == "➖ Adminni o'chirish"
)
def remove_admin_start(message):
    if not is_main_admin(message.from_user.id):
        return

    bot.send_message(
        message.chat.id,
        "O'chiriladigan adminning Telegram ID raqamini yuboring:"
    )

    bot.register_next_step_handler(
        message,
        remove_admin_finish
    )


def remove_admin_finish(message):
    if not is_main_admin(message.from_user.id):
        return

    try:
        admin_uid = int(message.text.strip())
    except (ValueError, AttributeError):
        bot.send_message(
            message.chat.id,
            "ID raqamini to'g'ri kiriting."
        )
        return

    conn = connect_db()
    cur = conn.cursor()

    cur.execute(
        "DELETE FROM admins WHERE uid = ?",
        (admin_uid,)
    )

    deleted = cur.rowcount

    conn.commit()
    conn.close()

    if deleted:
        bot.send_message(
            message.chat.id,
            "Yordamchi admin o'chirildi."
        )
    else:
        bot.send_message(
            message.chat.id,
            "Bunday yordamchi admin topilmadi."
        )


# =====================================
# BOSH MENYU
# =====================================

@bot.message_handler(
    func=lambda message: message.text == "🏠 Bosh menyu"
)
def back_home(message):
    uid = message.from_user.id

    if is_admin(uid):
        markup = types.ReplyKeyboardMarkup(
            resize_keyboard=True
        )
        markup.add("⚙️ Admin panel")

        if get_student(uid):
            markup.add("📝 Testni boshlash / davom ettirish")

        bot.send_message(
            message.chat.id,
            "Bosh menyu:",
            reply_markup=markup
        )
    elif get_student(uid):
        show_menu(message.chat.id)
    else:
        bot.send_message(
            message.chat.id,
            "Ro'yxatdan o'tish uchun /start yuboring."
        )


# =====================================
# TEST VAQTINI NAZORAT QILISH
# =====================================

def check_test_time():
    while True:
        try:
            conn = connect_db()
            cur = conn.cursor()

            cur.execute(
                """
                SELECT uid
                FROM test_sessions
                WHERE status = 'active'
                  AND started_at <= ?
                """,
                (time.time() - TEST_VAQTI,)
            )

            expired = cur.fetchall()
            conn.close()

            for row in expired:
                uid = row[0]

                try:
                    finish_test(uid, uid)
                except Exception as error:
                    print("Test yakunlash xatosi:", error)

        except Exception as error:
            print("Vaqt tekshirish xatosi:", error)

        time.sleep(5)


# =====================================
# BOTNI ISHGA TUSHIRISH
# =====================================

threading.Thread(
    target=check_test_time,
    daemon=True
).start()

print("Bot ishga tushmoqda...")

bot.infinity_polling(
    skip_pending=True,
    timeout=30,
    long_polling_timeout=30)
