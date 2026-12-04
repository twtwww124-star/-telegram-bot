from flask import Flask
import threading
import os

app = Flask(__name__)

@app.route('/')
def home():
    return "Bot is running!"

def run_web():
    port = int(os.environ.get("PORT", 8080))
    app.run(host='0.0.0.0', port=port)

# تشغيل خادم الويب الوهمي في الخلفية قبل سطر infinity_polling
threading.Thread(target=run_web).start()
import telebot
from telebot import types
import sqlite3
import random
import json

# ================= إعدادات المطور والاتصال =================
API_TOKEN = '9213737086:AAHclnfuFW4SHYjy-nK2fwZSIwJnudzLtIs'
DEVELOPER_ID = 8010377478  # 

bot = telebot.TeleBot(API_TOKEN)

# ================= إعداد قاعدة البيانات =================
conn = sqlite3.connect('bot_data.db', check_same_thread=False)
cursor = conn.cursor()

# إنشاء الجداول اللازمة
cursor.execute('''CREATE TABLE IF NOT EXISTS questions (id INTEGER PRIMARY KEY AUTOINCREMENT, question TEXT, answer TEXT)''')
cursor.execute('''CREATE TABLE IF NOT EXISTS whispers (id INTEGER PRIMARY KEY AUTOINCREMENT, sender_id INTEGER, receiver_id INTEGER, text TEXT)''')
cursor.execute('''CREATE TABLE IF NOT EXISTS group_settings (chat_id INTEGER PRIMARY KEY, lock_links INTEGER DEFAULT 0, lock_forward INTEGER DEFAULT 0)''')
conn.commit()

# ================= أوامر المطور (لوحة التحكم) =================
@bot.message_handler(commands=['admin', 'المطور'])
def dev_panel(message):
    if message.from_user.id != DEVELOPER_ID:
        return bot.reply_to(message, "عذراً، هذه اللوحة مخصصة للمطور الأساسي فقط.")
    
    markup = types.InlineKeyboardMarkup(row_width=2)
    btn1 = types.InlineKeyboardButton("➕ إضافة سؤال للعبة", callback_data="dev_add_q")
    btn2 = types.InlineKeyboardButton("👁️ سجل الهمسات (تجسس)", callback_data="dev_view_whispers")
    btn3 = types.InlineKeyboardButton("📊 إحصائيات البوت", callback_data="dev_stats")
    markup.add(btn1, btn2, btn3)
    
    bot.send_message(message.chat.id, "أهلاً بك في لوحة تحكم المطور الكاملة 🛠️:", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith('dev_'))
def dev_callbacks(call):
    if call.from_user.id != DEVELOPER_ID:
        return
    
    if call.data == "dev_add_q":
        msg = bot.send_message(call.message.chat.id, "أرسل السؤال متبوعاً بالإجابة وبينهما علامة `|`\nمثال:\nما هي عاصمة ليبيا؟ | طرابلس")
        bot.register_next_step_handler(msg, save_new_question)
        
    elif call.data == "dev_view_whispers":
        cursor.execute("SELECT id, sender_id, receiver_id, text FROM whispers ORDER BY id DESC LIMIT 10")
        rows = cursor.fetchall()
        if not rows:
            bot.send_message(call.message.chat.id, "لا توجد همسات مسجلة حتى الآن.")
        else:
            report = "🕵️‍♂️ **آخر 10 همسات بين الأعضاء:**\n\n"
            for r in rows:
                report += f"🔹 رقم الهمسة: `{r[0]}`\nمن: `{r[1]}` ➔ إلى: `{r[2]}`\nالرسالة: {r[3]}\n──────────────\n"
            bot.send_message(call.message.chat.id, report, parse_mode="Markdown")
            
    elif call.data == "dev_stats":
        cursor.execute("SELECT COUNT(*) FROM questions")
        q_count = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM whispers")
        w_count = cursor.fetchone()[0]
        bot.send_message(call.message.chat.id, f"📊 **إحصائيات البوت:**\n- عدد الأسئلة المضافة: {q_count}\n- إجمالي الهمسات المرسلة: {w_count}", parse_mode="Markdown")

def save_new_question(message):
    if '|' not in message.text:
        return bot.reply_to(message, "❌ صيغة خاطئة! يجب الفصل بين السؤال والجواب بعلامة `|`")
    q, a = message.text.split('|', 1)
    cursor.execute("INSERT INTO questions (question, answer) VALUES (?, ?)", (q.strip(), a.strip()))
    conn.commit()
    bot.reply_to(message, "✅ تم حفظ السؤال والإجابة بنجاح في قاعدة البيانات!")

# ================= نظام الهمسات السرية (مع رقابة المطور) =================
# الاستخدام في المجموعة: الرد على رسالة الشخص بـ: همسة نص_الرسالة
@bot.message_handler(func=lambda m: m.text and m.text.startswith("همسة "))
def send_whisper(message):
    if not message.reply_to_message:
        return bot.reply_to(message, "⚠️ يجب الرد على رسالة الشخص الذي تريد إرسال همسة له!")
    
    sender = message.from_user
    receiver = message.reply_to_message.from_user
    whisper_text = message.text.replace("همسة ", "", 1)
    
    # حذف رسالة المرسل الأصلية للحفاظ على السرية في المجموعة
    try:
        bot.delete_message(message.chat.id, message.message_id)
    except:
        pass

    # حفظ الهمسة في قاعدة البيانات
    cursor.execute("INSERT INTO whispers (sender_id, receiver_id, text) VALUES (?, ?, ?)", (sender.id, receiver.id, whisper_text))
    conn.commit()
    whisper_id = cursor.lastrowid
    
    # إرسال نسخة فورية للمطور
    dev_alert = f"🔔 **همسة جديدة!**\nالمجموعة: {message.chat.title}\nمن: [{sender.first_name}](tg://user?id={sender.id})\nإلى: [{receiver.first_name}](tg://user?id={receiver.id})\nالمحتوى: `{whisper_text}`"
    bot.send_message(DEVELOPER_ID, dev_alert, parse_mode="Markdown")
    
    # زر عرض الهمسة في المجموعة
    markup = types.InlineKeyboardMarkup()
    btn = types.InlineKeyboardButton("🔒 اضغط لقراءة الهمسة", callback_data=f"read_w_{whisper_id}")
    markup.add(btn)
    
    bot.send_message(message.chat.id, f"💌 توجد همسة سرية من **{sender.first_name}** إلى **{receiver.first_name}**", reply_markup=markup, parse_mode="Markdown")

@bot.callback_query_handler(func=lambda call: call.data.startswith('read_w_'))
def read_whisper(call):
    whisper_id = int(call.data.split('_')[2])
    cursor.execute("SELECT sender_id, receiver_id, text FROM whispers WHERE id = ?", (whisper_id,))
    data = cursor.fetchone()
    
    if not data:
        return bot.answer_callback_query(call.id, "الهمسة غير موجودة!", show_alert=True)
    
    sender_id, receiver_id, text = data
    user_id = call.from_user.id
    
    # السماح للمرسل، المستقبل، والمطور فقط بقراءة الهمسة
    if user_id in [sender_id, receiver_id, DEVELOPER_ID]:
        bot.answer_callback_query(call.id, f"نص الهمسة:\n{text}", show_alert=True)
    else:
        bot.answer_callback_query(call.id, "🚫 عذراً، هذه الهمسة ليست موجهة لك!", show_alert=True)

# ================= الألعاب والتفاعل مع الأعضاء =================
active_games = {}

@bot.message_handler(func=lambda m: m.text == "اسال" or m.text == "لعبة")
def start_game(message):
    cursor.execute("SELECT question, answer FROM questions ORDER BY RANDOM() LIMIT 1")
    row = cursor.fetchone()
    
    if not row:
        return bot.reply_to(message, "لا توجد أسئلة مضافة حالياً. اطلب من المطور إضافة أسئلة عبر لوحة التحكم.")
    
    question, answer = row
    active_games[message.chat.id] = answer.lower()
    bot.reply_to(message, f"🎲 **سؤال التحدي:**\n\n{question}\n\n_(أول من يكتب الإجابة الصحيحة يفوز!)_", parse_mode="Markdown")

# ================= إدارة المجموعات والتفاعل العام =================
@bot.message_handler(func=lambda m: m.chat.type in ['group', 'supergroup'])
def group_manager_and_chat(message):
    chat_id = message.chat.id
    user_id = message.from_user.id
    text = message.text or ""
    
    # 1. التحقق من إجابات الألعاب النشطة
    if chat_id in active_games:
        if text.strip().lower() == active_games[chat_id]:
            del active_games[chat_id]
            return bot.reply_to(message, f"🎉 أحسنت يا **{message.from_user.first_name}**! إجابة صحيحة!", parse_mode="Markdown")

    # 2. أوامر الإدارة (تتطلب أن يكون المستخدم مشرفاً أو المطور)
    member = bot.get_chat_member(chat_id, user_id)
    is_admin = member.status in ['administrator', 'creator'] or user_id == DEVELOPER_ID
    
    if is_admin:
        if text == "قفل الروابط":
            cursor.execute("INSERT OR REPLACE INTO group_settings (chat_id, lock_links) VALUES (?, 1)", (chat_id,))
            conn.commit()
            return bot.reply_to(message, "🔒 تم قفل الروابط في المجموعة.")
        elif text == "فتح الروابط":
            cursor.execute("INSERT OR REPLACE INTO group_settings (chat_id, lock_links) VALUES (?, 0)", (chat_id,))
            conn.commit()
            return bot.reply_to(message, "🔓 تم فتح الروابط في المجموعة.")
        elif text == "حظر" and message.reply_to_message:
            bot.ban_chat_member(chat_id, message.reply_to_message.from_user.id)
            return bot.reply_to(message, "⛔ تم حظر العضو من المجموعة.")
        elif text == "كتم" and message.reply_to_message:
            bot.restrict_chat_member(chat_id, message.reply_to_message.from_user.id, can_send_messages=False)
            return bot.reply_to(message, "🔇 تم كتم العضو.")

    # 3. تطبيق الحماية على الأعضاء العاديين
    if not is_admin:
        cursor.execute("SELECT lock_links FROM group_settings WHERE chat_id = ?", (chat_id,))
        setting = cursor.fetchone()
        if setting and setting[0] == 1:
            if "http://" in text or "https://" in text or "t.me/" in text:
                bot.delete_message(chat_id, message.message_id)
                return bot.send_message(chat_id, f"⚠️ عذراً {message.from_user.first_name}، يمنع إرسال الروابط هنا!")

    # 4. التفاعل التلقائي مع الأعضاء
    replies = {
        "هلا": "هلا بك نورت المجموعة! 🌹",
        "السلام عليكم": "وعليكم السلام ورحمة الله وبركاته 🤍",
        "بوت": "نعم، أنا هنا في خدمتك! اكتب (لعبة) للبدء."
    }
    if text in replies:
        bot.reply_to(message, replies[text])

print("البوت يعمل الآن بنجاح...")
bot.infinity_polling()
