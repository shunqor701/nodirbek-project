# AI kodida aniqlangan xatolar va zaifliklar

## 1. Fayllarni tozalash muddati noto‘g‘ri edi

Dastlab cleanup skriptida 30 kunlik tozalash ishlatilgan, holbuki loyiha talabida 3 kun belgilanadi. Skriptni 30 kundan 3 kunga o‘zgartirildi.

## 2. PDF faylni almashtirish yo‘q edi

Talaba chop boshlanganidan oldin faylni almashtira olishi shart edi. `PATCH /api/student/orders/<id>/file` endpointi qo‘shildi; yangi faylning betlar soni tekshiriladi, eski fayl o‘chiriladi va narx qayta hisoblanadi.

## 3. Rangli buyurtma printerga biriktirilmas edi

Operator holatni chop etilmoqda qilganda printer tekshiruvi yo‘q edi. Printer modeli qo‘shildi va buyurtma rangiga mos faol printer avtomatik biriktiriladi. Mos printer bo‘lmasa holat o‘zgarmaydi.
