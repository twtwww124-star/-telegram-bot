import os, threading, time
from flask import Flask
import telebot

TOKEN = '9271506987:AAEsm5l6RMamSDyaOM93nAWV6fWiK1bJsRs'
app = Flask(__name__)

@app.route('/')
def home():
    return "OK"

def run_web():
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))

threading.Thread(target=run_web, daemon=True).start()
time.sleep(2)

try:
    bot = telebot.TeleBot(TOKEN)
    @bot.message_handler(func=lambda m: True)
    def echo(m):
        bot.reply_to(m, "البوت يعمل بنجاح!")
    print("BOT_STARTED_SUCCESSFULLY")
    bot.infinity_polling()
except Exception as e:
    print("ERROR_FOUND:", e)
    while True:
        time.sleep(10)
