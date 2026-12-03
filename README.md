# MAC to M3U Android

ئەم پڕۆژەیە وەشانی Android ـی بەرنامەی گۆڕینی MAC بۆ M3U ـە.

## دروستکردنی APK بە GitHub Actions

1. هەموو ناوەڕۆکی ئەم ZIP ـە باربکە بۆ سەرەوەی Repository ـەکەت.
2. پێویستە `main.py` و `buildozer.spec` لە root بن و فولدەری `.github/workflows/android.yml` هەبێت.
3. لە GitHub بچۆ بۆ Actions.
4. Workflow ـی **Build Android APK** هەڵبژێرە و Run workflow بکە.
5. کاتێک تەواو بوو، لە خانەی Artifacts، `MAC-to-M3U-APK` دابەزێنە و ZIP ـەکە بکەرەوە؛ APK ـەکەی تێدایە.

## تێبینی
- بەرنامەکە تەنها بۆ پۆرتاڵ و MAC ـێک بەکاربهێنە کە مۆڵەتی دەستگەیشتنت پێی هەیە.
- فایلە M3U ـەکە لە ناو داتای تایبەتی ئەپەکە پاشەکەوت دەکرێت. لەم وەشانەدا هەناردەکردنی فایل بۆ Download ـی مۆبایل هێشتا زیاد نەکراوە.
- ئەمە Debug APK ـە؛ بۆ بڵاوکردنەوەی گشتی پێویستی بە signing/release build هەیە.
