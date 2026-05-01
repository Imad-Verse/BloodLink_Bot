# BloodLink Bot (وصال الدم) 🩸🤖

<div align="center">
  <img src="Gemini_Generated_Image_qho0otqho0otqho0.png" width="200" alt="BloodLink Logo">
  <p>
    <a href="https://python.org"><img src="https://img.shields.io/badge/Python-3.9+-blue.svg" alt="Python Version"></a>
    <a href="https://core.telegram.org/bots"><img src="https://img.shields.io/badge/Telegram-Bot%20API-blue.svg" alt="Telegram Bot API"></a>
    <a href="https://groq.com"><img src="https://img.shields.io/badge/AI-Groq%20Llama%203-orange.svg" alt="AI Powered"></a>
    <img src="https://img.shields.io/badge/Region-Algeria-green.svg" alt="Region">
  </p>
</div>

---

### [English](#english-version) | [العربية](#النسخة-العربية)

---

## النسخة العربية

**BloodLink (وصال الدم)** هو بوت تلغرام متطور مدعوم بالذكاء الاصطناعي، مصمم لتسهيل عملية التبرع بالدم في الجزائر. يربط البوت المتبرعين بطالبي الدم بكفاءة، ويدير توفر المتبرعين، ويقدم نصائح صحية عبر مساعد ذكي.

### المميزات ✨

*   **مطابقة ذكية:** تصفية المتبرعين حسب فصيلة الدم، الولاية، الدائرة، والبلدية.
*   **نداء استغاثة (SOS):** إرسال طلبات عاجلة لجميع المتبرعين المتوافقين في المنطقة المحيطة.
*   **موقع مباشر:** يمكن لطالبي الدم مشاركة موقع المستشفى عبر تكامل خرائط جوجل.
*   **إدارة التوفر:** فترات راحة تلقائية (Auto-Wakeup) وفحوصات دورية للحالة.
*   **الخصوصية أولاً:** يمكن للمتبرعين إخفاء ملفاتهم الشخصية واستلام التنبيهات فقط.
*   **مساعد صحي ذكي:** متكامل مع Llama 3 (Groq) للإجابة على الأسئلة الطبية.
*   **عمليات متقدمة:** نسخ احتياطي تلقائي، بث عبر القنوات، وسجلات تفصيلية.
*   **متعدد اللغات:** يدعم العربية، الإنجليزية، والفرنسية.

### التنصيب 🛠️

1.  **تحميل المشروع:**
    ```bash
    git clone https://github.com/yourusername/bloodlink-bot.git
    cd bloodlink-bot
    ```
2.  **تثبيت المكتبات:**
    ```bash
    pip install -r requirements.txt
    ```
3.  **إعداد ملف البيئة:**
    قم بإنشاء ملف باسم `.env` في المجلد الرئيسي:
    ```env
    BOT_TOKEN=your_telegram_bot_token
    ADMIN_ID=123456789
    GROQ_API_KEY=your_groq_api_key
    CHANNEL_ID=@your_channel_id
    ```
4.  **تشغيل البوت:**
    ```bash
    python main.py
    ```

---

## English Version

**BloodLink** is an advanced AI-powered Telegram bot designed to facilitate blood donation in Algeria. It connects donors with seekers efficiently, manages donor availability, and provides health advice via an AI assistant.

### Features ✨

*   **Smart Matching:** Filters donors by Blood Type, State, Daira, and City.
*   **Urgent SOS:** Broadcasts urgent requests to all nearby compatible donors.
*   **Live Location:** Seekers can share hospital locations via Google Maps integration.
*   **Availability Management:** Automated rest periods (Auto-Wakeup) and status checks.
*   **Privacy First:** Donors can hide their profiles and receive notifications only.
*   **AI Health Assistant:** Integrated with Llama 3 (Groq) for medical Q&A.
*   **Operations:** Auto-backups, channel broadcasting, and detailed logging.
*   **Multi-language:** Supports Arabic, English, and French.

### Installation 🛠️

1.  **Clone the repository:**
    ```bash
    git clone https://github.com/yourusername/bloodlink-bot.git
    cd bloodlink-bot
    ```
2.  **Install dependencies:**
    ```bash
    pip install -r requirements.txt
    ```
3.  **Configure Environment:**
    Create a `.env` file in the root directory:
    ```env
    BOT_TOKEN=your_telegram_bot_token
    ADMIN_ID=123456789
    GROQ_API_KEY=your_groq_api_key
    CHANNEL_ID=@your_channel_id
    ```
4.  **Run the Bot:**
    ```bash
    python main.py
    ```

---

## Project Structure 📂

*   `main.py`: Entry point and conversation handler routing.
*   `handlers/`: Contains logic for different bot flows (Registration, Search, Urgent, AI, etc.).
*   `utils/`: Helper modules (Database, Scheduler, Keyboards, States, AI Service).
*   `locales/`: JSON files for translations (ar, en, fr).
*   `data/`: Static data (Cities, Centers).

## Deployment 🚀

To keep the bot running 24/7, it is recommended to use:
*   **Systemd Service** (Linux)
*   **Docker** (Containerization)

## Credits ❤️

Developed for humanitarian purposes.
_"And whoever saves one - it is as if he had saved mankind entirely."_
