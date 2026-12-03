import os, threading, random, time
from flask import Flask
import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton, InlineQueryResultArticle, InputTextMessageContent
import yt_dlp

TOKEN = '9213737086:AAHclnfuFW4SHYjy-nK2fwZSIwJnudzLtIs'
DEV_ID = 8010377478

bot = telebot.TeleBot(TOKEN)
app = Flask(__name__)

whispers = {}
whisper_logs = []
bot_active = True
anti_link = True
users_list = set()
custom_replies = {"السلام عليكم": "وعليكم السلام ورحمة الله وبركاته 🌹", "بوت": "نعم، أنا هنا! أرسل رابطاً للتحميل أو اكتب (العاب).", "هلا": "أهلاً وسهلاً بك يا غالي ✨"}

@app.route('/')
def home(): return "Bot is running!"

def run_web(): app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))

@bot.message_handler(commands=['panel', 'المطور'], func=lambda m: m.from_user.id == DEV_ID)
def dev_panel(message):
    markup = InlineKeyboardMarkup(row_width=2)
    s_txt = "إيقاف البوت 🔴" if bot_active else "تشغيل البوت 🟢"
    l_txt = "حماية الروابط: مفعلة 🛡️" if anti_link else "حماية الروابط: معطلة ⚠️"
    markup.add(InlineKeyboardButton(s_txt, callback_data="dev_toggle"), InlineKeyboardButton(l_txt, callback_data="dev_antilink"), InlineKeyboardButton("إضافة رد ➕", callback_data="dev_add_reply"), InlineKeyboardButton("حذف رد 🗑️", callback_data="dev_del_reply"), InlineKeyboardButton("سجل الهمسات 👁️", callback_data="dev_whispers"), InlineKeyboardButton("إحصائيات 📊", callback_data="dev_stats"), InlineKeyboardButton("إذاعة للكل 📢", callback_data="dev_broadcast"))
    bot.reply_to(message, "🛠 **لوحة تحكم المطور الشاملة:**", reply_markup=markup, parse_mode="Markdown")

@bot.callback_query_handler(func=lambda call: call.data.startswith("dev_"))
def dev_callbacks(call):
    global bot_active, anti_link
    if call.from_user.id != DEV_ID: return
    if call.data == "dev_toggle":
        bot_active = not bot_active
        bot.answer_callback_query(call.id, "تم التحديث")
        bot.edit_message_text(f"حالة البوت: **{'مُفعّل ✅' if bot_active else 'مُتوقف ⛔'}**", call.message.chat.id, call.message.message_id, parse_mode="Markdown")
    elif call.data == "dev_antilink":
        anti_link = not anti_link
        bot.answer_callback_query(call.id, "تم التحديث")
        bot.edit_message_text(f"حماية الروابط: **{'مُفعّلة 🛡️' if anti_link else 'مُعطّلة ⚠️'}**", call.message.chat.id, call.message.message_id, parse_mode="Markdown")
    elif call.data == "dev_add_reply":
        msg = bot.send_message(DEV_ID, "أرسل الكلمة التي تريد أن يرد عليها البوت:")
        bot.register_next_step_handler(msg, step_add_trigger)
    elif call.data == "dev_del_reply":
        if not custom_replies: bot.answer_callback_query(call.id, "لا توجد ردود.", show_alert=True); return
        msg = bot.send_message(DEV_ID, "أرسل الكلمة التي تريد حذفها:\n" + "\n".join(custom_replies.keys()))
        bot.register_next_step_handler(msg, step_del_reply)
    elif call.data == "dev_whispers":
        if not whisper_logs: bot.answer_callback_query(call.id, "لا توجد همسات.", show_alert=True)
        else: bot.send_message(DEV_ID, "🕵️‍♂️ **آخر الهمسات:**\n\n" + "\n---\n".join(whisper_logs[-10:]), parse_mode="Markdown"); bot.answer_callback_query(call.id)
    elif call.data == "dev_stats":
        bot.answer_callback_query(call.id, f"المستخدمين: {len(users_list)} | الهمسات: {len(whisper_logs)}", show_alert=True)
    elif call.data == "dev_broadcast":
        msg = bot.send_message(DEV_ID, "أرسل رسالة الإذاعة الآن:")
        bot.register_next_step_handler(msg, process_broadcast)

def step_add_trigger(m):
    t = m.text.strip().lower()
    msg = bot.send_message(DEV_ID, f"أرسل الرد لكلمة ({t}):")
    bot.register_next_step_handler(msg, lambda x: (custom_replies.update({t: x.text}), bot.reply_to(x, "✅ تم الحفظ!")))

def step_del_reply(m):
    t = m.text.strip().lower()
    if t in custom_replies: del custom_replies[t]; bot.reply_to(m, "🗑️ تم الحذف!")
    else: bot.reply_to(m, "❌ غير موجودة.")

def process_broadcast(m):
    c = 0
    for u in users_list:
        try: bot.send_message(u, f"📢 **إذاعة المطور:**\n\n{m.text}", parse_mode="Markdown"); c += 1
        except: pass
    bot.reply_to(m, f"✅ تم الإرسال إلى {c} مستخدم.")

@bot.inline_handler(lambda q: len(q.query) > 0)
def inline_whisper(iq):
    parts = iq.query.split(' ', 1)
    if len(parts) < 2: return
    target, secret = parts[0].replace('@', '').lower(), parts[1]
    wid = str(random.randint(10000, 99999))
    whispers[wid] = {'sender_id': iq.from_user.id, 'target': target, 'text': secret}
    log = f"من: {iq.from_user.first_name} (`{iq.from_user.id}`)\nإلى: @{target}\nالهمسة: {secret}"
    whisper_logs.append(log)
    try: bot.send_message(DEV_ID, f"👁️ **همسة جديدة:**\n{log}", parse_mode="Markdown")
    except: pass
    mk = InlineKeyboardMarkup().add(InlineKeyboardButton("اقرأ الهمسة 🔒", callback_data=f"read_w_{wid}"))
    bot.answer_inline_query(iq.id, [InlineQueryResultArticle(id=wid, title=f"همسة سرية إلى @{target}", description="اضغط للإرسال", input_message_content=InputTextMessageContent(f"🤫 همسة سرية موجهة إلى **@{target}**"), reply_markup=mk)], cache_time=1)

@bot.callback_query_handler(func=lambda c: c.data.startswith("read_w_"))
def read_whisper(call):
    w = whispers.get(call.data.split("_")[2])
    if not w: bot.answer_callback_query(call.id, "همسة قديمة.", show_alert=True); return
    if (call.from_user.username or "").lower() == w['target'] or str(call.from_user.id) == w['target'] or call.from_user.id in [w['sender_id'], DEV_ID]:
        bot.answer_callback_query(call.id, f"الهمسة: {w['text']}", show_alert=True)
    else: bot.answer_callback_query(call.id, "🚫 ليست لك!", show_alert=True)

@bot.message_handler(func=lambda m: bot_active and m.text in ["العاب", "ألعاب", "كت", "تويت", "حزورة", "حظي"])
def games_handler(m):
    if m.text in ["العاب", "ألعاب"]: bot.reply_to(m, "🎮 اكتب: `كت` أو `حزورة` أو `حظي`", parse_mode="Markdown")
    elif m.text in ["كت", "تويت"]: bot.reply_to(m, "🎲 " + random.choice(["ما هو أكثر شيء ندمت عليه؟", "لو ربحت مليون دولار ماذا ستشتري؟", "ما هو الموقف المحرج الذي لا تنساه؟"]))
    elif m.text == "حزورة": bot.reply_to(m, "🧩 " + random.choice(["شيء يكتب ولا يقرأ؟ (القلم)", "كلما أخذت منه كبر؟ (الحفرة)", "له أسنان ولا يعض؟ (المشط)"]))
    elif m.text == "حظي": bot.reply_to(m, f"🍀 نسبة حظك اليوم: **{random.randint(1, 100)}%**", parse_mode="Markdown")

@bot.message_handler(content_types=['new_chat_members'])
def welcome(m):
    if bot_active:
        for u in m.new_chat_members: bot.reply_to(m, f"أهلاً بك يا {u.first_name} في مجموعتنا 🌹")

@bot.message_handler(func=lambda m: bot_active and m.reply_to_message and m.text in ["حظر", "كتم", "الغاء الكتم"])
def mod(m):
    if bot.get_chat_member(m.chat.id, m.from_user.id).status not in ['administrator', 'creator'] and m.from_user.id != DEV_ID: return
    tid, tname = m.reply_to_message.from_user.id, m.reply_to_message.from_user.first_name
    try:
        if m.text == "حظر": bot.ban_chat_member(m.chat.id, tid); bot.reply_to(m, f"🔨 تم حظر {tname}")
        elif m.text == "كتم": bot.restrict_chat_member(m.chat.id, tid, can_send_messages=False); bot.reply_to(m, f"🔇 تم كتم {tname}")
        elif m.text == "الغاء الكتم": bot.restrict_chat_member(m.chat.id, tid, can_send_messages=True); bot.reply_to(m, f"🔊 تم إلغاء كتم {tname}")
    except: bot.reply_to(m, "❌ ارفع البوت مشرفاً أولاً.")

@bot.message_handler(func=lambda m: bot_active and m.text and ("http://" in m.text or "https://" in m.text or "t.me/" in m.text))
def links_dl(m):
    url = m.text.strip()
    if m.chat.type in ['group', 'supergroup'] and anti_link:
        if bot.get_chat_member(m.chat.id, m.from_user.id).status not in ['administrator', 'creator'] and m.from_user.id != DEV_ID:
            try: bot.delete_message(m.chat.id, m.message_id); bot.send_message(m.chat.id, f"🚫 يمنع نشر الروابط يا {m.from_user.first_name}!")
            except: pass
            return
    if any(d in url.lower() for d in ["youtube.com", "youtu.be", "tiktok.com", "instagram.com", "twitter.com", "x.com"]):
        w = bot.reply_to(m, "⏳ جاري التحميل...")
        try:
            with yt_dlp.YoutubeDL({'format': 'best[ext=mp4][filesize<45M]/best[ext=mp4]', 'outtmpl': 'v_%(id)s.%(ext)s', 'quiet': True}) as ydl:
                fn = ydl.prepare_filename(ydl.extract_info(url, download=True))
            with open(fn, 'rb') as v: bot.send_video(m.chat.id, v, caption="✅ تم التحميل")
            bot.delete_message(m.chat.id, w.message_id); os.remove(fn)
        except: bot.edit_message_text("❌ فشل التحميل.", m.chat.id, w.message_id)

@bot.message_handler(func=lambda m: bot_active)
def auto_reply(m):
    users_list.add(m.from_user.id)
    txt = m.text.strip().lower() if m.text else ""
    if txt == "/start": bot.reply_to(m, "أهلاً بك! أرسل رابط فيديو للتحميل، أو اكتب `العاب`، أو استخدم الهمسة بالإنلاين.", parse_mode="Markdown")
    elif txt in custom_replies: bot.reply_to(m, custom_replies[txt])

if __name__ == '__main__':
    threading.Thread(target=run_web, daemon=True).start()
    time.sleep(2)
    bot.remove_webhook()
    bot.infinity_polling()
