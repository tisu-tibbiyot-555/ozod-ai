# OZOD AI — o‘zbekcha foydalanish yo‘riqnomasi

## Windows
1. Python 3.11 yoki undan yangi versiyasini rasmiy python.org saytidan o‘rnating; python buyrug‘i PATH orqali ishlashi kerak.
2. ZIP paketni alohida papkaga arxivdan chiqaring.
3. Ixtiyoriy: Word, PDF, PowerPoint va Excel eksporti kerak bo‘lsa, `install-documents.cmd` faylini ishga tushiring. Bu internet orqali Python kutubxonalarini yuklaydi.
4. `start-dashboard.cmd` faylini ishga tushiring. Mahalliy virtual muhit yaratiladi.
5. Brauzerda `http://127.0.0.1:8765/` manzilini oching. To‘xtatish uchun terminalda Ctrl+C bosing.

Windows skriptlari tayyorlangan, ammo Windows tizimida sinovdan o‘tkazilmagan. Agar muammo chiqsa, Python bilan qo‘lda `python web_dashboard.py` buyrug‘ini ishlating.

## Linux/macOS
`sh start-dashboard.sh` orqali mahalliy panelni oching. Hujjat kutubxonalari uchun `sh install-documents.sh` buyrug‘idan foydalaning. macOS sinovi qolgan.

## Terminal buyruqlari
```
python cli.py --version
python cli.py doctor
python cli.py plan "Klinik tadqiqot va DOI manba"
python cli.py doi "10.1234/example"
python cli.py memory list
python -m unittest discover -s tests -v
```
Virtual muhitdan foydalanganda mos Python interpreteri bilan buyruq bering (`.venv\Scripts\python.exe` yoki `.venv/bin/python`). Barcha testlarni bajarish uchun hujjat kutubxonalari kerak.

## Muhim cheklovlar
- Rejalashtiruvchi mustaqil AI agentlarini ishga tushirmaydi. Internetga chiqmasdan vazifani tasniflaydi.
- PubMed va Crossref so‘rovlari internet talab qiladi. DOI formati haqiqiy nashrni tasdiqlamaydi.
- Pulli AI API so‘rovlari faqat CLI orqali alohida rozilik bilan yuboriladi. Obuna va API to‘lovi bir xil emas. Xarajatlar taxminiy.
- Telegram uchun token va egasining raqamli ID qiymati mahalliy muhitda belgilanadi; tokenni hech kimga yubormang.
- SQLite ma’lumotlari shifrlanmagan. Mahalliy panelni internetga ochmang; haqiqiy bemor ma’lumotlarini ishlatmang.
- Mahsulot klinik qaror tizimi emas. Ilmiy manba va AI javoblarini mustaqil tekshiring.
- Paket mahalliy reliz nomzodi; real tashqi API, GitHub CI va Windows/macOS sinovlari qolgan.
