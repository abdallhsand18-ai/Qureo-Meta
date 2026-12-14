QUREO META - IMAGE ASSETS

The bot supports either of these repository layouts:

1) Recommended: keep these image files in the repository root beside bot.py:
   welcome.jpg
   grade.jpg
   courses.jpg
   username.jpg
   password.jpg
   completion.jpg
   brand_sheet.jpg

   On startup, bot.py copies available images into assets/ automatically.

2) Optional: upload qureo_assets.zip to the repository root. The ZIP should
   contain the image files under assets/ (for example assets/welcome.jpg).
   The bot extracts the ZIP at startup.

Image mapping:
welcome.jpg      - /start welcome banner
grade.jpg        - school/grade selection
courses.jpg      - course selection
username.jpg     - username entry
password.jpg     - password entry
completion.jpg   - reserved; only use after a real lesson/course completion
brand_sheet.jpg  - logo/style reference sheet

All existing Telegram callback_data values and inline buttons are preserved.
