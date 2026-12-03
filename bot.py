import os
import threading
import random
import time
from flask import Flask
import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton, InlineQueryResultArticle, InputTextMessageContent
import yt_dlp

TOKEN = '9213737086:AAHclnfuFW4SHYjy-nK2fwZSIwJnudzLtIs'
DEV_ID = 8010377478

bot = telebot.TeleBot(TOKEN)
app = Flask(__name__)

whispers = {}
pending_whispers = {}
whisper_logs = []
bot_active = True
anti_link = True
users_list = set()
custom_replies = {
    "السلام عليكم": "وعليكم السلام ورحمة الله وبركاته 🌹",
    "بوت": "عيون البوت! اكتب (الاوامر) لمعرفة كل ما أستطيع فعله ✨",
    "هلا": "أهلاً وسهلاً بك يا غالي 🤍",
    "صباح الخير": "صباح النور والسرور ☀️",
    "مساء الخير": "مساء الورد والياسمين 🌸"
}

@app.route('/')
def home():
    return "Bot is running!"

def run_web():
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)

@bot.message_handler(func=lambda m: m.text and m.text.strip() in ["ايدي", "id", "/id"])
def get_my_id(m):
    bot.reply_to(m, f"🆔 رقم حسابك (ID) هو:\n`{m.from_user.id}`", parse_mode="Markdown")

@bot.message_handler(func=lambda m: m.from_user.id == DEV_ID and m.text and m.text.strip() in ["/panel", "المطور", "لوحة المطور"])
def dev_panel(message):
    markup = InlineKeyboardMarkup(row_width=2)
    s_txt = "إيقاف البوت 🔴" if bot_active else "تشغيل البوت 🟢"
    l_txt = "حماية الروابط: مفعلة 🛡️" if anti_link else "حماية الروابط: معطلة ⚠️"
    markup.add(
        InlineKeyboardButton(s_txt, callback_data="dev_toggle"),
        InlineKeyboardButton(l_txt, callback_data="dev_antilink"),
        InlineKeyboardButton("إضافة رد تلقائي ➕", callback_data="dev_add_reply"),
        InlineKeyboardButton("حذف رد تلقائي 🗑️", callback_data="dev_del_reply"),
        InlineKeyboardButton("سجل الهمسات 👁️", callback_data="dev_whispers"),
        InlineKeyboardButton("إحصائيات البوت 📊", callback_data="dev_stats"),
        InlineKeyboardButton("إذاعة للكل 📢", callback_data="dev_broadcast")
    )
    bot.reply_to(message, "🛠 **لوحة تحكم المطور الكاملة:**", reply_markup=markup, parse_mode="Markdown")

@bot.callback_query_handler(func=lambda call: call.data.startswith("dev_"))
def dev_callbacks(call):
    global bot_active, anti_link
    if call.from_user.id != DEV_ID:
        return
    if call.data == "dev_toggle":
        bot_active = not bot_active
        bot.answer_callback_query(call.id, "تم التحديث")
        state = "مُفعّل ✅" if bot_active else "مُتوقف ⛔"
        bot.edit_message_text(f"حالة البوت الآن: **{state}**", call.message.chat.id, call.message.message_id, parse_mode="Markdown")
    elif call.data == "dev_antilink":
        anti_link = not anti_link
        bot.answer_callback_query(call.id, "تم التحديث")
        state = "مُفعّلة 🛡️" if anti_link else "مُعطّلة ⚠️"
        bot.edit_message_text(f"حماية الروابط: **{state}**", call.message.chat.id, call.message.message_id, parse_mode="Markdown")
    elif call.data == "dev_add_reply":
        msg = bot.send_message(DEV_ID, "أرسل الكلمة التي تريد أن يرد عليها البوت:")
        bot.register_next_step_handler(msg, step_add_trigger)
    elif call.data == "dev_del_reply":
        if not custom_replies:
            bot.answer_callback_query(call.id, "لا توجد ردود.", show_alert=True)
            return
        msg = bot.send_message(DEV_ID, "أرسل الكلمة التي تريد حذفها:\n" + "\n".join(custom_replies.keys()))
        bot.register_next_step_handler(msg, step_del_reply)
    elif call.data == "dev_whispers":
        if not whisper_logs:
            bot.answer_callback_query(call.id, "لا توجد همسات مسجلة.", show_alert=True)
        else:
            bot.send_message(DEV_ID, "🕵️‍♂️ **آخر الهمسات:**\n\n" + "\n---\n".join(whisper_logs[-10:]), parse_mode="Markdown")
            bot.answer_callback_query(call.id)
    elif call.data == "dev_stats":
        bot.answer_callback_query(call.id, f"المستخدمين: {len(users_list)} | الهمسات: {len(whisper_logs)}", show_alert=True)
    elif call.data == "dev_broadcast":
        msg = bot.send_message(DEV_ID, "أرسل رسالة الإذاعة الآن:")
        bot.register_next_step_handler(msg, process_broadcast)

def step_add_trigger(m):
    t = m.text.strip().lower()
    msg = bot.send_message(DEV_ID, f"أرسل الرد لكلمة ({t}):")
    bot.register_next_step_handler(msg, lambda x: save_rep(x, t))

def save_rep(x, t):
    custom_replies[t] = x.text
    bot.reply_to(x, "✅ تم حفظ الرد بنجاح!")

def step_del_reply(m):
    t = m.text.strip().lower()
    if t in custom_replies:
        del custom_replies[t]
        bot.reply_to(m, "🗑️ تم حذف الرد!")
    else:
        bot.reply_to(m, "❌ هذه الكلمة غير موجودة.")

def process_broadcast(m):
    c = 0
    for u in users_list:
        try:
            bot.send_message(u, f"📢 **إذاعة من المطور:**\n\n{m.text}", parse_mode="Markdown")
            c += 1
        except:
            pass
    bot.reply_to(m, f"✅ تم الإرسال إلى {c} مستخدم.")

@bot.message_handler(func=lambda m: bot_active and m.reply_to_message and m.text and m.text.strip() in ["همسة", "همسه"])
def reply_whisper_start(m):
    if m.chat.type == 'private':
        return
    sender_id = m.from_user.id
    target_user = m.reply_to_message.from_user
    if target_user.is_bot or target_user.id == sender_id:
        bot.reply_to(m, "⚠️ لا يمكنك إرسال همسة لنفسك أو لبوت!")
        return
    pending_whispers[sender_id] = {
        'chat_id': m.chat.id,
        'target_id': target_user.id,
        'target_name': target_user.first_name,
        'sender_name': m.from_user.first_name
    }
    bot_username = bot.get_me().username
    mk = InlineKeyboardMarkup()
    mk.add(InlineKeyboardButton("اكتب همستك هنا ✍️", url=f"https://t.me{bot_username}?start=whisper"))
    bot.reply_to(m, f"🤫 يا {m.from_user.first_name}، اضغط على الزر بالأسفل لكتابة همستك السرية إلى **{target_user.first_name}**:", reply_markup=mk, parse_mode="Markdown")

@bot.inline_handler(lambda q: len(q.query) > 0)
def inline_whisper(iq):
    parts = iq.query.split(' ', 1)
    if len(parts) < 2:
        return
    target = parts[0].replace('@', '').lower()
    secret = parts[1]
    wid = str(random.randint(10000, 99999))
    whispers[wid] = {'sender_id': iq.from_user.id, 'target': target, 'text': secret}
    log = f"من: {iq.from_user.first_name} (`{iq.from_user.id}`)\nإلى: @{target}\nالهمسة: {secret}"
    whisper_logs.append(log)
    try:
        bot.send_message(DEV_ID, f"👁️ **همسة جديدة:**\n{log}", parse_mode="Markdown")
    except:
        pass
    mk = InlineKeyboardMarkup()
    mk.add(InlineKeyboardButton("اقرأ الهمسة 🔒", callback_data=f"read_w_{wid}"))
    res = InlineQueryResultArticle(
        id=wid,
        title=f"همسة سرية إلى @{target}",
        description="اضغط للإرسال",
        input_message_content=InputTextMessageContent(f"🤫 همسة سرية موجهة إلى **@{target}**"),
        reply_markup=mk
    )
    bot.answer_inline_query(iq.id, [res], cache_time=1)

@bot.callback_query_handler(func=lambda c: c.data.startswith("read_w_"))
def read_whisper(call):
    w = whispers.get(call.data.split("_")[2])
    if not w:
        bot.answer_callback_query(call.id, "عذراً، هذه الهمسة قديمة.", show_alert=True)
        return
    u_name = (call.from_user.username or "").lower()
    u_id = str(call.from_user.id)
    if u_name == str(w['target']) or u_id == str(w['target']) or call.from_user.id in [w['sender_id'], DEV_ID]:
        bot.answer_callback_query(call.id, f"الهمسة: {w['text']}", show_alert=True)
    else:
        bot.answer_callback_query(call.id, "🚫 هذه الهمسة ليست موجهة لك!", show_alert=True)

@bot.message_handler(func=lambda m: bot_active and m.text and m.text.strip() in ["العاب", "ألعاب", "كت", "تويت", "حزورة", "حظي", "نسبة الحب", "لو خيروك"])
def games_handler(m):
    txt = m.text.strip()
    if txt in ["العاب", "ألعاب"]:
        bot.reply_to(m, "🎮 **قائمة الألعاب:**\n- `كت` أو `تويت`\n- `حزورة`\n- `لو خيروك`\n- `حظي`\n- `نسبة الحب`", parse_mode="Markdown")
    elif txt in ["كت", "تويت"]:
        qs = ["ما هو أكثر شيء ندمت عليه في حياتك؟", "لو ربحت مليون دولار الآن، ما هو أول شيء ستشتريه؟", "ما هي الصفة التي تكرهها في نفسك؟", "من هو الشخص الذي لا تستطيع رفض طلب له؟"]
        bot.reply_to(m, "🎲 **سؤال كت تويت:**\n" + random.choice(qs), parse_mode="Markdown")
    elif txt == "حزورة":
        rs = ["شيء يكتب ولا يقرأ؟ (الجواب: القلم)", "كلما أخذت منه كبر؟ (الجواب: الحفرة)", "له أسنان ولا يعض؟ (الجواب: المشط)", "يمشي بلا رجلين ويبكي بلا عينين؟ (الجواب: السحاب)"]
        bot.reply_to(m, "🧩 **حزورة:**\n" + random.choice(rs), parse_mode="Markdown")
    elif txt == "لو خيروك":
        ly = ["لو خيروك بين السفر حول العالم مجاناً أو الحصول على بيت أحلامك؟", "لو خيروك بين العيش بدون هاتف لمدة سنة أو بدون أصدقاء لمدة شهر؟"]
        bot.reply_to(m, "⚖️ **لو خيروك:**\n" + random.choice(ly), parse_mode="Markdown")
    elif txt in ["حظي", "نسبة الحب"]:
        bot.reply_to(m, f"🍀 نسبة **{txt}** لـ {m.from_user.first_name} اليوم هي: **{random.randint(1, 100)}%**", parse_mode="Markdown")

@bot.message_handler(content_types=['new_chat_members'])
def welcome(m):
    if bot_active:
        for u in m.new_chat_members:
            bot.reply_to(m, f"أهلاً بك يا {u.first_name} في مجموعتنا! نورتنا 🌹")

@bot.message_handler(func=lambda m: bot_active and m.reply_to_message and m.text and m.text.strip() in ["حظر", "طرد", "كتم", "الغاء الكتم", "مسح"])
def mod(m):
    if m.chat.type == 'private':
        return
    if bot.get_chat_member(m.chat.id, m.from_user.id).status not in ['administrator', 'creator'] and m.from_user.id != DEV_ID:
        bot.reply_to(m, "⚠️ هذا الأمر للمشرفين فقط!")
        return
    tid = m.reply_to_message.from_user.id
    tname = m.reply_to_message.from_user.first_name
    cmd = m.text.strip()
    try:
        if cmd in ["حظر", "طرد"]:
            bot.ban_chat_member(m.chat.id, tid)
            bot.reply_to(m, f"🔨 تم حظر العضو {tname}.")
                elif cmd == "الغاء الكتم": bot.restrict_chat_member(m.chat.id, tid, can_send_messages=True); bot.reply_to(m, f"🔊 تم إلغاء الكتم عن {tname}.")
        elif cmd == "مسح": bot.delete_message(m.chat.id, m.reply_to_message.message_id); bot.delete_message(m.chat.id, m.message_id)

    
   
