import io
import os
import asyncio
import threading
import requests
from http.server import HTTPServer, BaseHTTPRequestHandler
from PIL import Image
from rembg import remove
from telegram import Update
from telegram.ext import ApplicationBuilder, ContextTypes, MessageHandler, filters

# --- CONFIGURATION ---
TOKEN = "7984517990:AAFnHLJa_xV3-B9mgE5uSBffDxc1vQPQzKY"

# --- DUMMY WEB SERVER (To satisfy Render) ---
class HealthCheckHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"Bot is alive!")

def start_web_server():
    # Render sets the PORT env variable. We must listen on it.
    port = int(os.environ.get("PORT", 8080))
    server = HTTPServer(("0.0.0.0", port), HealthCheckHandler)
    print(f"🌍 Dummy Web Server started on port {port}")
    server.serve_forever()

# --- BOT LOGIC ---
def process_image(text):
    prompt = f"photorealistic image of {text}, funny meme style, expressive face, detailed, isolated on white background"
    url = f"https://image.pollinations.ai/prompt/{prompt}?width=1024&height=1024&nologo=true&model=flux"
    
    response = requests.get(url)
    response.raise_for_status()
    
    # Process image
    img = remove(Image.open(io.BytesIO(response.content)))
    img.thumbnail((512, 512))
    
    bio = io.BytesIO()
    img.save(bio, format="WebP", lossless=True)
    bio.seek(0)
    return bio

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message or not update.message.text: return
    status = await update.message.reply_text("Processing...")
    try:
        sticker = await asyncio.to_thread(process_image, update.message.text)
        await status.delete()
        await update.message.reply_sticker(sticker=sticker)
    except Exception as e:
        print(f"Error: {e}")
        await status.edit_text("An error occurred.")

if __name__ == '__main__':
    # 1. Start the dummy web server in a background thread
    threading.Thread(target=start_web_server, daemon=True).start()
    
    # 2. Start the Telegram Bot
    print("✅ Bot is starting...")
    app = ApplicationBuilder().token(TOKEN).build()
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    app.run_polling()
