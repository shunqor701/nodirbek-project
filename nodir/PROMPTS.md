# Prompt jurnali

| Sana va bosqich | AI’ga berilgan so‘rov | Natija | Qanday o‘zgartirildi |
|---|---|---|---|
| 30.11.2026 — talablar tahlili | Loyiha bo‘yicha talablarni qavslar va ro‘llar bo‘yicha tahlil qilm | Mavzu va rollar aniqlandi | Print navbati mavzusiga moslashtirildi |
| 30.11.2026 — ma’lumotlar modeli | Kamida 5 ta bog‘liq jadvalga ega SQLAlchemy modellari tuz | User, Order, UploadedFile, PrintParameter, Payment modellari yaratildi | Qo‘shimcha PriceSetting va status tarixi qo‘shildi |
| 30.11.2026 — autentifikatsiya | Flask-Login va xeshlangan parol bilan login/registratsiya qilm | Kirish va ro‘yxatdan o‘tish ishladi | Takrorlanuvchi login va email tekshirildi |
| 30.11.2026 — rol cheklovi | Har bir rol faqat o‘z sahifasiga kiradigan dekorator yoz | Role_required qo‘shildi | API va HTML route ikkalasiga tatbiq etildi |
| 30.11.2026 — PDF tahlili | pypdf orqali betlar sonini aniqlash va PDF tekshirish | PDF betlari avtomatik o‘qildi | Faylning haqiqiy %PDF- sarlavhasi ham tekshirildi |
| 30.11.2026 — narx hisoblash | Bet, nusxa, rang, tomonlama, muqova va shoshilinch ustamani hisoblaydigan funksiya yoz | Narx algoritmi ishladi | Decimal bilan aniqlik va validatsiya qo‘shildi |
| 30.11.2026 — buyurtma yaratish | Talaba buyurtma va faylni saqlaydigan endpoint yarat | Yangi buyurtma API ishladi | Olish kodi hash holatda saqlandi |
| 30.11.2026 — navbat | Operator buyurtmalarni urgens va sanaga qarab tartiblash | Navbat tartibi ishladi | Shoshilinch buyurtmalar yuqoriga chiqdi |
| 30.11.2026 — holat jarayoni | Holatlar oralig‘ini backendda cheklash | Printing/ready o‘tishlari qo‘shildi | Noto‘g‘ri holat o‘zgartirish 409 bilan qaytariladi |
| 30.11.2026 — topshirish | 6 raqamli olish kodini bir marta tekshirish | Bir martalik tasdiqlash ishladi | Kod ochiq matnda saqlanmasligi va to‘liq quyilmasligi tekshirildi |
| 30.11.2026 — egasi hisobot | Kunlik buyurtma, betlar soni va tushum statistikasi | Owner dashboard’iga statistika qo‘shildi | Birinchi 50 buyurtma bilan umumiy statistikani ajratish |
| 30.11.2026 — printerlar | Rangli va oq-qora printerga biriktirish logikasini yoz | Printer modeli va role CRUD qo‘shildi | Printer bo‘lmasa status o‘zgarmaydi |
| 30.11.2026 — fayl almashish | Chop boshlangunga qadar talaba PDFni almashtirish endpointini yoz | Fayl, betlar soni va narx yangilanadi | Eski fayl diskdan o‘chirilib, eski narx yangilanadi |
| 30.11.2026 — tozalash | 3 kundan keyin fayllarni o‘chirish skriptini tuz | cleanup_files.py 3 kun chegarasi bilan ishladi | 30 kunlik xato chegarasi 3 kun qildi |
| 30.11.2026 — testlar | pytest bilan autentifikatsiya, narx va operator oqimlarini tekshir | Kamida 5 ta test bo‘ldi | API va eski Flask oqimlari alohida tekshirildi |
