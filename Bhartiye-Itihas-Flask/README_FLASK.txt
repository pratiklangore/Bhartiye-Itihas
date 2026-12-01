BHARTIYE ITIHAS - Flask (Python) version
=========================================
This is the same website converted from PHP to Python Flask.
HTML, CSS, JavaScript, animations, SVG art and uploaded images are unchanged.
It uses the SAME MySQL database as before (bhartiye_itihas_v2), so all your
stories, characters, places, quiz questions and user logins keep working.

Run it
------
1. Start MySQL in XAMPP (Apache is no longer needed).
2. Install Python packages (once):
       pip install -r requirements.txt
3. Start the site:
       python app.py
4. Open http://127.0.0.1:5000/   (admin panel: http://127.0.0.1:5000/admin/)

If the database does not exist yet (fresh computer)
---------------------------------------------------
       python init_db.py --admin you@example.com YourPassword "Your Name"
That creates the tables and an admin login. Then add content from Admin.

Optional settings (environment variables): DB_HOST, DB_NAME, DB_USER, DB_PASS.
Default is root / empty password / 127.0.0.1, same as XAMPP.

Files
-----
app.py       all pages (routes)         helpers.py   helper functions + SVG art
db.py        database layer             config.py    database settings
init_db.py   one-time setup              templates/   HTML pages (Jinja2)
assets/      CSS + JS (unchanged)       uploads/     uploaded images (unchanged)
