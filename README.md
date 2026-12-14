# FEEDBACK BOT

Maktab o'quvchilari va hamjamiyati uchun **Telegram murojaat (muammo, kamchilik, shikoyat) qabul qilish** boti.

Bot ro'yxatdan o'tgan foydalanuvchilardan murojaatlarni qabul qiladi, ularni bazaga saqlaydi va faqat vakolatli administratorlarga yuboradi. Foydalanuvchilar boshqa foydalanuvchilarning ma'lumotlarini yoki murojaatlarini ko'ra olmaydi.

---

## 1. Asosiy imkoniyatlar

- Majburiy ro'yxatdan o'tish va maxfiylik siyosatiga rozilik.
- Telefon raqamni Telegram `request_contact` orqali ulash va **kontakt egasini tekshirish** (boshqa hisobning kontaktini qabul qilmaydi).
- **Aynan 3 ta kategoriya**: 🚨 Muammo, 🔎 Kamchilik, 📢 Shikoyat.
- FSM asosidagi murojaat yuborish: matn, rasm yoki hujjat + ko'rib chiqish + tasdiqlash.
- Har bir murojaatga unikal raqam: `FB-000001`, `FB-000002`, …
- "Mening murojaatlarim" — faqat o'z murojaatlari (raqam, kategoriya, sana, holat).
- To'liq admin panel: statistika, barcha/yangi/ko'rib chiqilayotgan/ko'rib chiqilgan murojaatlar, foydalanuvchilar, qidiruv, CSV hisobot.
- Admin murojaatni ko'rib chiqilgan deb belgilay oladi; **admindan foydalanuvchiga javob berish yo'q**.
- Rate limiting (anti-spam), xatolarni ushlash, strukturali logging.
- Docker va Alembic migratsiyalari.

---

## 2. Texnologiyalar

| Qatlam | Texnologiya |
|---|---|
| Til | Python 3.12+ |
| Bot | Aiogram 3.x |
| DB | PostgreSQL 16/17 + asyncpg |
| ORM | SQLAlchemy 2.x (async) |
| Migratsiya | Alembic |
| Sozlamalar | Pydantic Settings + python-dotenv |
| Testlar | Pytest + pytest-asyncio + aiosqlite |
| Sifat | Ruff |
| Deploy | Docker, Docker Compose |

---

## 3. Loyiha tuzilishi

```
feedback_bot/
├── app/
│   ├── main.py                 # kirish nuqtasi (polling)
│   ├── config.py               # .env sozlamalari
│   ├── handlers/               # start, registration, feedback, history, admin, user_menu
│   ├── keyboards/              # user, admin, registration
│   ├── states/                 # registration, feedback, admin
│   ├── database/               # models, session, repositories
│   ├── services/               # registration, feedback, admin, notification, export
│   ├── middlewares/            # database, registration, throttling
│   └── utils/                  # validators, security, logger, timefmt
├── migrations/                 # Alembic
├── scripts/                    # init_db.sql, smoke_test.py
├── tests/                      # pytest
├── .env.example
├── alembic.ini
├── requirements.txt
├── requirements-dev.txt
├── Dockerfile
├── docker-compose.yml
└── run.ps1                     # Windows uchun tez ishga tushirish
```

---

## 4. O'rnatish (Windows)

### 4.1. Python

1. [python.org](https://www.python.org/downloads/) yoki `winget install Python.Python.3.12` orqali Python 3.12+ o'rnating.
2. Tekshirish:

```powershell
python --version
```

### 4.2. Virtual muhit va bog'liqliklar

```powershell
cd feedback_bot
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements-dev.txt
```

### 4.3. PostgreSQL

Mahalliy Windows uchun:

```powershell
winget install PostgreSQL.PostgreSQL.17
```

So'ng ilova foydalanuvchisi va bazasini yarating:

```powershell
$env:PGPASSWORD='postgres'
& 'C:\Program Files\PostgreSQL\17\bin\psql.exe' -U postgres -h localhost -f scripts\init_db.sql
```

> `scripts/init_db.sql` `feedback_user` rolini va `feedback_bot` bazasini yaratadi (parol: `feedback_pass`). Production'da parolni albatta o'zgartiring.

---

## 5. Telegram bot yaratish (BotFather)

1. Telegram'da [@BotFather](https://t.me/BotFather) ga yozing.
2. `/newbot` buyrug'ini yuboring.
3. Bot nomi va username kiriting (username `bot` bilan tugashi kerak).
4. BotFather bergan **token**ni saqlang, masalan: `123456789:AA...`.

---

## 6. Sozlamalar (.env)

Namuna faylni ko'chiring:

```powershell
Copy-Item .env.example .env
```

`.env` faylini tahrirlang:

```env
BOT_TOKEN=123456789:AAxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
DATABASE_URL=postgresql+asyncpg://feedback_user:feedback_pass@localhost:5432/feedback_bot
ADMIN_IDS=123456789
REDIS_URL=
LOG_LEVEL=INFO
POLICY_VERSION=1.0
ENVIRONMENT=development
```

- `BOT_TOKEN` — BotFather'dan olingan token.
- `ADMIN_IDS` — adminlarning Telegram ID raqamlari, vergul bilan (masalan `123456789,987654321`).
- O'z Telegram ID'ingizni bilish uchun botga `/id` buyrug'ini yuboring.

`.env` fayl hech qachon Git'ga qo'shilmaydi (`.gitignore`da).

---

## 7. Migratsiyalar

```powershell
$env:PYTHONPATH=(Get-Location).Path
python -m alembic upgrade head
```

Yangi model o'zgarishlaridan keyin:

```powershell
python -m alembic revision --autogenerate -m "izoh"
python -m alembic upgrade head
```

---

## 8. Lokal ishga tushirish

```powershell
$env:PYTHONPATH=(Get-Location).Path
python -m alembic upgrade head
python -m app.main
```

Yoki Windows uchun:

```powershell
.\run.ps1
```

Bot ishga tushgach Telegram'da `/start` yuboring. Admin bo'lsangiz `/admin` orqali panelga kiring.

---

## 9. Docker orqali ishga tushirish

```powershell
Copy-Item .env.example .env
# .env ichiga BOT_TOKEN va ADMIN_IDS ni yozing
docker compose up -d --build
```

- `db` — PostgreSQL konteyneri (ma'lumotlar `pgdata` volume'da saqlanadi).
- `bot` — bot konteyneri; ishga tushishda `alembic upgrade head` bajariladi.

Loglar:

```powershell
docker compose logs -f bot
```

---

## 10. Testlar

```powershell
$env:PYTHONPATH=(Get-Location).Path
python -m pytest -q
```

Testlar SQLite (xotira ichida) yordamida ishlaydi — tez va PostgreSQL talab qilmaydi. Joriy holatda **25 ta test** mavjud va o'tadi.

Kod sifatini tekshirish:

```powershell
ruff check app tests
```

---

## 11. VPS'ga joylashtirish (production)

1. Serverda Docker va Docker Compose o'rnating.
2. Loyihani serverga ko'chiring.
3. `.env` faylini yarating (`BOT_TOKEN`, `ADMIN_IDS`, kuchli DB paroli).
4. Ishga tushiring:

```bash
docker compose up -d --build
```

5. `restart: unless-stopped` tufayli bot kutilmagan to'xtashdan keyin avtomatik qayta ishga tushadi.

### Zaxira nusxa (backup)

```bash
docker compose exec db pg_dump -U feedback_user feedback_bot > backup_$(date +%F).sql
```

Tiklash:

```bash
cat backup_YYYY-MM-DD.sql | docker compose exec -T db psql -U feedback_user -d feedback_bot
```

### Loglar va monitoring

```bash
docker compose logs -f --tail=200 bot
```

`LOG_LEVEL=INFO` (yoki `DEBUG`) orqali log batafsilligini boshqaring. Telefon raqamlari va maxfiy murojaat matnlari logga yozilmaydi.

---

## 12. Xavfsizlik va maxfiylik

- Admin huquqi har bir buyruq va callback'da `ADMIN_IDS` orqali tekshiriladi.
- Foydalanuvchi faqat o'z murojaatlarini ko'radi; callback ma'lumotlarini o'zgartirib boshqaning murojaatiga kirish mumkin emas (har bir admin amali qayta tekshiriladi).
- Telefon raqami faqat `request_contact` orqali qabul qilinadi va kontakt `user_id` egasi tekshiriladi.
- SQLAlchemy parametrlangan so'rovlari (SQL injection'ga qarshi).
- `.env` maxfiy saqlanadi, repoga qo'shilmaydi.
- Bot favqulodda (emergency) xizmat emas — foydalanuvchilarga bu haqda ogohlantirish beriladi.

---

## 13. Muammolarni bartaraf etish

### `ImportError: DLL load failed ... An Application Control policy has blocked this file`

Ba'zi qattiq cheklangan Windows qurilmalarida (App Control / Smart App Control) SQLAlchemy'ning tezlashtiruvchi `.pyd` fayllari bloklanadi. SQLAlchemy'da sof Python muqobillari bor. Bloklangan `.pyd` fayllarni `.pyd.blocked` ga o'zgartirish kifoya:

```powershell
Get-ChildItem .venv\Lib\site-packages\sqlalchemy -Filter *.pyd -Recurse | ForEach-Object {
    Rename-Item -Path $_.FullName -NewName ($_.Name + '.blocked')
}
```

Yoki `scripts\fix_windows_extensions.ps1` skriptini ishga tushiring. Bu faqat ishlash tezligiga ozgina ta'sir qiladi, funksiyalar to'liq ishlaydi.

### `BOT_TOKEN bo'sh`

`.env` faylga `BOT_TOKEN` qiymatini kiriting.

### `connection refused ... 5432`

PostgreSQL xizmati ishlab turganini tekshiring:

```powershell
Get-Service postgresql*
```

### Bot javob bermayapti

- `ADMIN_IDS` to'g'ri kiritilganini tekshiring (`/id` orqali).
- Loglarni ko'ring: `python -m app.main`.
- Telegram'da botga `/start` yuboring.

---

## 14. Qabul mezonlari (qisqacha)

- [x] Bot ishga tushadi (`python -m app.main`).
- [x] `/start` ishlaydi, ro'yxatdan o'tish majburiy.
- [x] Telegram kontakt egasi tekshiriladi.
- [x] Rozilik bazaga saqlanadi.
- [x] Aynan 3 ta kategoriya.
- [x] Murojaat, ilova va unikal `FB-XXXXXX` raqam ishlaydi.
- [x] Foydalanuvchi faqat o'z murojaatlarini ko'radi.
- [x] Admin avtorizatsiyasi, statistika, qidiruv, CSV eksport ishlaydi.
- [x] Admindan foydalanuvchiga javob yo'q.
- [x] Alembic migratsiyalari ishlaydi.
- [x] Avtomatik testlar o'tadi.
