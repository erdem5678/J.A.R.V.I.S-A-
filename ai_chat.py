import threading  # Backend'i arka planda çalıştırmak için thread kullanıyoruz
from fastapi import FastAPI  # Web framework, API endpointleri oluşturmak için
from pydantic import BaseModel  # JSON veri doğrulama ve modelleme
import google.generativeai as genai  # Google Gemini AI SDK
import uvicorn  # FastAPI sunucusunu çalıştırmak için ASGI server
import requests  # Terminalden backend'e HTTP istekleri göndermek için
import time  # Gecikme ve animasyon için
import sys  # Terminal çıktısını kontrol etmek için
import speech_recognition as sr  # Sesli komutları tanımak için
import pyttsx3  # AI’nin konuşması için text-to-speech motoru
import atexit  # Program kapanırken motoru güvenle durdurmak için

# ===== Terminal renk sınıfı =====
class Colors:
    USER = "\033[94m"      # Mavi - Kullanıcı mesajları
    AI = "\033[92m"        # Yeşil - AI yanıtları
    THINKING = "\033[93m"  # Sarı - AI düşünürken
    ERROR = "\033[91m"     # Kırmızı - Hatalar
    RESET = "\033[0m"      # Normal renge dön

# ===== Google API ayarı =====
API_KEY = "KEY"  # Kendi Google API anahtarını buraya yapıştır
genai.configure(api_key=API_KEY)  # SDK'yı API anahtarı ile yapılandır

# ===== Gemini AI Modeli =====
model = genai.GenerativeModel("gemini-2.5-flash")  # Kullanılacak AI modeli

# ===== FastAPI Backend =====
app = FastAPI()  # FastAPI uygulaması oluştur

# ===== Konuşma geçmişi =====
conversation_history = []  # AI ve kullanıcı mesajlarını saklayacak liste

# ===== JSON veri modeli =====
class Prompt(BaseModel):
    text: str  # Kullanıcının yazdığı mesaj

# ===== /chat endpoint =====
@app.post("/chat")
def chat(prompt: Prompt):
    try:
        # Kullanıcı mesajını geçmişe ekle
        conversation_history.append(f"User: {prompt.text}")

        # AI’ye prompt oluştururken geçmişi de ekle
        full_prompt = ""
        for msg in conversation_history:
            full_prompt += msg + "\n"
        full_prompt += "AI:"  # AI cevabının başlangıcı

        # AI yanıtı üret
        response = model.generate_content(
            full_prompt,  # Geçmiş + yeni mesaj
            generation_config={"temperature": 0.9}  # Yaratıcılık seviyesi
        )

        ai_reply = response.text.strip()  # AI cevabı
        conversation_history.append(f"AI: {ai_reply}")  # Geçmişe ekle

        return {"reply": ai_reply}  # JSON olarak geri gönder

    except Exception as e:
        # Hata durumunda döndür
        return {"reply": f"AI Hata: {str(e)}"}

# ===== Backend’i arka planda başlat =====
def start_server():
    uvicorn.run(app, host="127.0.0.1", port=8001, log_level="error")  # Sessiz mod

threading.Thread(target=start_server, daemon=True).start()  # Thread başlat

# ===== Açılış animasyonu =====
def opening_animation(text, delay=0.05):
    for c in text:  # Karakter karakter yaz
        sys.stdout.write(c)
        sys.stdout.flush()
        time.sleep(delay)
    print()  # Yeni satır ekle

# ===== Sesli Konuşma Motoru =====
engine = pyttsx3.init()  # Konuşma motorunu başlat
engine.setProperty("rate", 175)  # Konuşma hızı
engine.setProperty("volume", 1)  # Ses seviyesi 0–1

# ===== Motoru güvenle kapatma fonksiyonu =====
def close_engine():
    global engine
    try:
        if engine is not None:
            engine.stop()  # Konuşmayı durdur
            engine = None  # Motoru serbest bırak
    except:
        pass  # Hataları yoksay

atexit.register(close_engine)
atexit.register(lambda: engine.stop())

# ===== SESLİ KOMUT FONKSİYONU =====
def listen_voice():
    r = sr.Recognizer()
    with sr.Microphone() as source:
        print(Colors.USER + "\nDinliyorum..." + Colors.RESET)
        audio = r.listen(source)
    try:
        text = r.recognize_google(audio, language="tr-TR")
        print(Colors.USER + f"Sen (Sesli): {text}" + Colors.RESET)
        return text
    except:
        print(Colors.ERROR + "Ses anlaşılmadı." + Colors.RESET)
        return None

# ===== Terminal Chat Başlangıcı =====
print("Sunucu başlatılıyor...")
time.sleep(2)

print(f"\n=== TERMINAL JARVIS CHAT ===")
opening_animation(f"{Colors.AI}J.A.R.V.I.S: Sistem aktif. Yardıma hazırım.{Colors.RESET}", 0.06)

engine.say("Jarvis online. Ready to assist sir.")
engine.runAndWait()

print("\nKomutlar:")
print(" - Yaz ve ENTER: Normal mesaj")
print(" - s + ENTER: Sesli komut")
print(" - exit: Çıkış\n")

url = "http://127.0.0.1:8001/chat"

# ===== ANA CHAT DÖNGÜSÜ =====
while True:
    try:
        message = input(f"{Colors.USER}Sen: {Colors.RESET}")

        if message.lower() in ["exit"]:
            print("Kapatılıyor...")
            engine.say("Shutting down sir.")
            engine.runAndWait()
            engine.stop()
            break

        if message.lower() == "s":  # Sesli komut tetikleme
            voice_text = listen_voice()
            if not voice_text:
                continue
            message = voice_text

        # ===== J.A.R.V.I.S özel tetikleme =====
        if message.upper() == "J.A.R.V.I.S":
            special_reply = "Hoş geldiniz sir. Size yardımcı olmaktan mutluluk duyarım. Nasıl bir konuda yardımcı olabilirim?"
            print(f"{Colors.AI}\nAI: {special_reply}{Colors.RESET}\n")
            engine.say(special_reply)
            engine.runAndWait()
            continue

        data = {"text": message}
        print(f"{Colors.THINKING}AI düşünüyor...{Colors.RESET}", end="\r")

        response = requests.post(url, json=data, timeout=30)

        if response.status_code == 200:
            reply = response.json().get("reply")
            formatted = "\n".join(line.strip() for line in reply.split("\n") if line.strip())
            print(f"{Colors.AI}\nAI: {formatted}{Colors.RESET}\n")

            engine.say(formatted)
            engine.runAndWait()
        else:
            print(f"{Colors.ERROR}Sunucu hata kodu: {response.status_code}{Colors.RESET}")

    except requests.exceptions.Timeout:
        print(f"{Colors.ERROR}Sunucu yanıt vermedi (timeout).{Colors.RESET}")

    except Exception as e:
        print(f"{Colors.ERROR}Hata: {e}{Colors.RESET}")
