import json
import os
import random
import re
import sqlite3
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta
from flask import (
    Flask,
    flash,
    redirect,
    render_template,
    request,
    send_from_directory,
    session,
)
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename
from db import EBOOKS_DIR, create_sample_ebook, get_connection, init_db, slugify_filename

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "apnikitaab-dev-secret")
app.permanent_session_lifetime = timedelta(days=7)
init_db()

UPI_MERCHANT_ID = os.environ.get("APNIKITAAB_UPI_ID", "apnikitaab@upi")

CATEGORIES = [
    "All",
    "Free E-Books",
    "UPSC & UPPSC",
    "SSC & Railway",
    "Current Affairs",
    "MCA & B.Tech",
    "Spiritual & Mythology",
    "Novels",
    "Story Books",
    "Kids",
    "Magazines",
    "BA & MA",
    "B.Sc",
    "LLB & Law",
    "MBA",
]

ENGLISH_NEWSPAPERS = [
    {
        "slug": "the-hindu",
        "name": "The Hindu",
        "lang": "English",
        "tagline": "National News, Editorials & UPSC Policy Analysis",
        "rss_query": "site:thehindu.com",
        "hl": "en-IN",
        "ceid": "IN:en",
        "site_url": "https://www.thehindu.com/",
    },
    {
        "slug": "indian-express",
        "name": "The Indian Express",
        "lang": "English",
        "tagline": "Explained Series, Polity & Investigative Journalism",
        "rss_query": "site:indianexpress.com",
        "hl": "en-IN",
        "ceid": "IN:en",
        "site_url": "https://indianexpress.com/",
    },
    {
        "slug": "times-of-india",
        "name": "The Times of India",
        "lang": "English",
        "tagline": "Breaking India Headlines, Cities & Business",
        "rss_query": "site:timesofindia.indiatimes.com",
        "hl": "en-IN",
        "ceid": "IN:en",
        "site_url": "https://timesofindia.indiatimes.com/",
    },
    {
        "slug": "hindustan-times",
        "name": "Hindustan Times",
        "lang": "English",
        "tagline": "National Affairs, Education & Career Updates",
        "rss_query": "site:hindustantimes.com",
        "hl": "en-IN",
        "ceid": "IN:en",
        "site_url": "https://www.hindustantimes.com/",
    },
]

HINDI_NEWSPAPERS = [
    {
        "slug": "dainik-jagran",
        "name": "दैनिक जागरण (Dainik Jagran)",
        "lang": "Hindi",
        "tagline": "राष्ट्रीय समाचार, उत्तर प्रदेश, बिहार व करियर अपडेट्स",
        "rss_query": "site:jagran.com",
        "hl": "hi",
        "ceid": "IN:hi",
        "site_url": "https://www.jagran.com/",
    },
    {
        "slug": "amar-ujala",
        "name": "अमर उजाला (Amar Ujala)",
        "lang": "Hindi",
        "tagline": "ताज़ा खबरें, सरकारी नौकरी व शिक्षा समाचार",
        "rss_query": "site:amarujala.com",
        "hl": "hi",
        "ceid": "IN:hi",
        "site_url": "https://www.amarujala.com/",
    },
    {
        "slug": "dainik-bhaskar",
        "name": "दैनिक भास्कर (Dainik Bhaskar)",
        "lang": "Hindi",
        "tagline": "देश-दुनिया, व्यापार व प्रमुख राष्ट्रीय समाचार",
        "rss_query": "site:bhaskar.com",
        "hl": "hi",
        "ceid": "IN:hi",
        "site_url": "https://www.bhaskar.com/",
    },
    {
        "slug": "navbharat-times",
        "name": "नवभारत टाइम्स (Navbharat Times)",
        "lang": "Hindi",
        "tagline": "ताज़ा राष्ट्रीय समाचार, तकनीक और अर्थव्यवस्था",
        "rss_query": "site:navbharattimes.indiatimes.com",
        "hl": "hi",
        "ceid": "IN:hi",
        "site_url": "https://navbharattimes.indiatimes.com/",
    },
]

REGIONAL_REGIONS = [
    {
        "key": "marathi",
        "label": "Maharashtra — Marathi (मराठी)",
        "papers": [
            {
                "slug": "lokmat-marathi",
                "name": "लोकमत (Lokmat)",
                "lang": "Marathi",
                "tagline": "महाराष्ट्रातील ताज्या घडामोडी व बातम्या",
                "rss_query": "Maharashtra",
                "hl": "mr",
                "ceid": "IN:mr",
                "site_url": "https://www.lokmat.com/",
            },
            {
                "slug": "maharashtra-times",
                "name": "महाराष्ट्र टाइम्स (Maharashtra Times)",
                "lang": "Marathi",
                "tagline": "मुंबई, पुणे व राज्यस्तरीय मराठी वृत्तपत्र",
                "rss_query": "site:maharashtratimes.com",
                "hl": "mr",
                "ceid": "IN:mr",
                "site_url": "https://maharashtratimes.com/",
            },
        ],
    },
    {
        "key": "bengali",
        "label": "West Bengal — Bengali (বাংলা)",
        "papers": [
            {
                "slug": "anandabazar",
                "name": "আনন্দবাজার পত্রিকা (Anandabazar)",
                "lang": "Bengali",
                "tagline": "পশ্চিমবঙ্গ, কলকাতা ও জাতীয় সংবাদ",
                "rss_query": "West Bengal Kolkata",
                "hl": "bn",
                "ceid": "IN:bn",
                "site_url": "https://www.anandabazar.com/",
            },
            {
                "slug": "sangbad-pratidin",
                "name": "সংবাদ প্রতিদিন (Sangbad Pratidin)",
                "lang": "Bengali",
                "tagline": "বাংলা সংবাদ, শিক্ষা ও খেলাধুলা",
                "rss_query": "Kolkata",
                "hl": "bn",
                "ceid": "IN:bn",
                "site_url": "https://www.sangbadpratidin.in/",
            },
        ],
    },
    {
        "key": "tamil",
        "label": "Tamil Nadu — Tamil (தமிழ்)",
        "papers": [
            {
                "slug": "dinamani-tamil",
                "name": "தினமணி (Dinamani)",
                "lang": "Tamil",
                "tagline": "தமிழ்நாடு, இந்தியா மற்றும் கல்விச் செய்திகள்",
                "rss_query": "Tamil Nadu Chennai",
                "hl": "ta",
                "ceid": "IN:ta",
                "site_url": "https://www.dinamani.com/",
            },
            {
                "slug": "dinamalar-tamil",
                "name": "தினமலர் (Dinamalar)",
                "lang": "Tamil",
                "tagline": "உடனுக்குடன் தமிழ் செய்திகள் மற்றும் வேலைவாய்ப்பு",
                "rss_query": "Chennai",
                "hl": "ta",
                "ceid": "IN:ta",
                "site_url": "https://www.dinamalar.com/",
            },
        ],
    },
    {
        "key": "telugu",
        "label": "Andhra & Telangana — Telugu (తెలుగు)",
        "papers": [
            {
                "slug": "eenadu-telugu",
                "name": "ఈనాడు (Eenadu)",
                "lang": "Telugu",
                "tagline": "ఆంధ్రప్రదేశ్, తెలంగాణ & జాతీయ వార్తలు",
                "rss_query": "Telangana Andhra Hyderabad",
                "hl": "te",
                "ceid": "IN:te",
                "site_url": "https://www.eenadu.net/",
            },
            {
                "slug": "sakshi-telugu",
                "name": "సాక్షి (Sakshi)",
                "lang": "Telugu",
                "tagline": "తాజా తెలుగు వార్తలు & విద్యా సమాచారం",
                "rss_query": "Hyderabad",
                "hl": "te",
                "ceid": "IN:te",
                "site_url": "https://www.sakshi.com/",
            },
        ],
    },
    {
        "key": "gujarati",
        "label": "Gujarat — Gujarati (ગુજરાતી)",
        "papers": [
            {
                "slug": "gujarat-samachar",
                "name": "ગુજરાત સમાચાર (Gujarat Samachar)",
                "lang": "Gujarati",
                "tagline": "ગુજરાત, ભારત અને વ્યાપાર સમાચાર",
                "rss_query": "Gujarat Ahmedabad",
                "hl": "gu",
                "ceid": "IN:gu",
                "site_url": "https://www.gujaratsamachar.com/",
            },
            {
                "slug": "divya-bhaskar",
                "name": "દિવ્ય ભાસ્કર (Divya Bhaskar)",
                "lang": "Gujarati",
                "tagline": "તાજા ગુજરાતી સમાચાર અને કરિયર અપડેટ્સ",
                "rss_query": "Ahmedabad Surat",
                "hl": "gu",
                "ceid": "IN:gu",
                "site_url": "https://www.divyabhaskar.co.in/",
            },
        ],
    },
    {
        "key": "punjabi",
        "label": "Punjab — Punjabi (ਪੰਜਾਬੀ)",
        "papers": [
            {
                "slug": "ajit-punjabi",
                "name": "ਅਜੀਤ (Ajit)",
                "lang": "Punjabi",
                "tagline": "ਪੰਜਾਬ, ਦੇਸ਼ ਅਤੇ ਖੇਤੀਬਾੜੀ ਖ਼ਬਰਾਂ",
                "rss_query": "Punjab Chandigarh",
                "hl": "pa",
                "ceid": "IN:pa",
                "site_url": "https://www.ajitjalandhar.com/",
            },
            {
                "slug": "jagbani-punjabi",
                "name": "ਜਗਬਾਣੀ (Jagbani)",
                "lang": "Punjabi",
                "tagline": "ਤਾਜ਼ਾ ਪੰਜਾਬੀ ਖ਼ਬਰਾਂ ਅਤੇ ਨੌਕਰੀਆਂ",
                "rss_query": "Punjab",
                "hl": "pa",
                "ceid": "IN:pa",
                "site_url": "https://jagbani.punjabkesari.in/",
            },
        ],
    },
]

ALL_PAPERS_MAP = {p["slug"]: p for p in ENGLISH_NEWSPAPERS + HINDI_NEWSPAPERS}
for reg in REGIONAL_REGIONS:
    for p in reg["papers"]:
        ALL_PAPERS_MAP[p["slug"]] = p


def fetch_news_headlines(paper, limit=10):
    try:
        url = (
            "https://news.google.com/rss/search?q="
            + urllib.parse.quote(paper["rss_query"])
            + f"&hl={urllib.parse.quote(paper['hl'])}&gl=IN&ceid={urllib.parse.quote(paper['ceid'])}"
        )
        req = urllib.request.Request(url, headers={"User-Agent": "ApniKitaab/1.0"})
        with urllib.request.urlopen(req, timeout=5) as resp:
            xml_data = resp.read()
        root = ET.fromstring(xml_data)
        items = []
        for item in root.findall("./channel/item")[:limit]:
            title = (item.findtext("title") or "").strip()
            link = (item.findtext("link") or "").strip()
            pub_date = (item.findtext("pubDate") or "").strip()
            source_el = item.find("source")
            source = source_el.text.strip() if source_el is not None and source_el.text else paper["name"]
            if title:
                items.append({
                    "title": title,
                    "link": link,
                    "pub_date": pub_date[:16],
                    "source": source,
                })
        if items:
            return items
    except Exception:
        pass

    return [
        {
            "title": f"Visit {paper['name']} official e-paper or live portal for today's headlines",
            "link": paper["site_url"],
            "pub_date": datetime.now().strftime("%a, %d %b %Y"),
            "source": paper["name"],
        }
    ]


def compute_cart_totals(cart_books, promo_code=""):
    subtotal = sum(b["price"] for b in cart_books)
    code = (promo_code or "").strip().upper()
    discount_rate = 0.0
    applied_promo = ""
    if code == "READ10":
        discount_rate = 0.10
        applied_promo = "READ10"
    elif code == "STUDENT20":
        discount_rate = 0.20
        applied_promo = "STUDENT20"

    discount = round(subtotal * discount_rate, 2)
    taxable = round(subtotal - discount, 2)
    gst = round(taxable * 0.05, 2)
    total = round(taxable + gst, 2)
    return {
        "subtotal": subtotal,
        "discount": discount,
        "gst": gst,
        "total": total,
        "applied_promo": applied_promo,
    }


def load_reader_data(book):
    """Return ('pdf', None), ('text', full_text), or ('html', body_html) for the built-in reader."""
    file_name = book["file_name"]
    file_path = os.path.join(EBOOKS_DIR, file_name)

    if file_name.lower().endswith(".pdf") and os.path.exists(file_path):
        return "pdf", None

    if file_name.lower().endswith(".txt") and os.path.exists(file_path):
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            return "text", f.read()

    # For Project Gutenberg public-domain classics, fetch & cache real full-book text
    free_url = book["free_url"] or ""
    match = re.search(r"gutenberg\.org/ebooks/(\d+)", free_url)
    if match:
        gid = match.group(1)
        cache_path = os.path.join(EBOOKS_DIR, f"pg_{gid}.txt")
        if not os.path.exists(cache_path):
            try:
                txt_url = f"https://www.gutenberg.org/cache/epub/{gid}/pg{gid}.txt"
                req = urllib.request.Request(txt_url, headers={"User-Agent": "ApniKitaab/1.0"})
                with urllib.request.urlopen(req, timeout=6) as resp:
                    raw = resp.read().decode("utf-8", errors="ignore")
                start_m = re.search(r"\*\*\* START OF (?:THE|THIS) PROJECT GUTENBERG EBOOK.*?\*\*\*", raw)
                end_m = re.search(r"\*\*\* END OF (?:THE|THIS) PROJECT GUTENBERG EBOOK.*?\*\*\*", raw)
                cleaned = raw[start_m.end():end_m.start()] if (start_m and end_m) else raw
                with open(cache_path, "w", encoding="utf-8") as cf:
                    cf.write(cleaned.strip())
            except Exception:
                pass

        if os.path.exists(cache_path):
            with open(cache_path, "r", encoding="utf-8", errors="ignore") as cf:
                return "text", cf.read()

    create_sample_ebook(file_name, book["title"], book["author"], book["category"], book["description"])
    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
        html_raw = f.read()
    body_match = re.search(r"<body[^>]*>(.*)</body>", html_raw, re.DOTALL | re.IGNORECASE)
    return "html", body_match.group(1) if body_match else html_raw


@app.route("/")
def home():
    active_category = request.args.get("category", "All")
    query = request.args.get("q", "").strip()
    show_all = request.args.get("show_all") == "1"
    active_section = request.args.get("section", "all").strip().lower()

    if active_section not in ("all", "catalog", "kids", "magazines", "newspapers", "about"):
        active_section = "all"

    # When filtering by category/search or clicking View All, focus cleanly on Catalog
    if active_section == "all" and (active_category != "All" or query or show_all):
        active_section = "catalog"

    conn = get_connection()
    sql = "SELECT * FROM books WHERE 1=1"
    params = []

    if active_category == "Free E-Books":
        sql += " AND price = 0"
    elif active_category != "All":
        sql += " AND category = ?"
        params.append(active_category)

    if query:
        sql += " AND (LOWER(title) LIKE ? OR LOWER(author) LIKE ? OR LOWER(category) LIKE ?)"
        like_q = f"%{query.lower()}%"
        params.extend([like_q, like_q, like_q])

    all_matching = conn.execute(sql, params).fetchall()
    has_more = (active_category == "All" and not query and not show_all and len(all_matching) > 16)
    books = all_matching[:16] if has_more else all_matching

    kids_books = conn.execute("SELECT * FROM books WHERE category = 'Kids'").fetchall()
    magazine_books = conn.execute("SELECT * FROM books WHERE category = 'Magazines'").fetchall()
    total_books = conn.execute("SELECT COUNT(*) FROM books").fetchone()[0]
    free_books = conn.execute("SELECT COUNT(*) FROM books WHERE price = 0").fetchone()[0]
    conn.close()

    return render_template(
        "index.html",
        books=books,
        total_matching=len(all_matching),
        has_more=has_more,
        kids_books=kids_books,
        magazine_books=magazine_books,
        english_papers=ENGLISH_NEWSPAPERS,
        hindi_papers=HINDI_NEWSPAPERS,
        regional_regions=REGIONAL_REGIONS,
        today_date=datetime.now().strftime("%A, %d %B %Y"),
        stats={
            "total_books": total_books,
            "free_books": free_books,
            "categories_count": len(CATEGORIES) - 2,
        },
        categories=CATEGORIES,
        active_category=active_category,
        active_section=active_section,
        query=query,
    )


@app.route("/newspaper/<slug>")
def read_newspaper(slug):
    paper = ALL_PAPERS_MAP.get(slug)
    if not paper:
        flash("Newspaper edition not found.")
        return redirect("/#newspapers")

    headlines = fetch_news_headlines(paper)
    return render_template(
        "newspaper.html",
        paper=paper,
        headlines=headlines,
        today_date=datetime.now().strftime("%A, %d %B %Y"),
    )


@app.route("/free-download/<int:book_id>")
def free_download(book_id):
    conn = get_connection()
    book = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
    conn.close()

    if not book or book["price"] != 0:
        flash("Please purchase this book before downloading.")
        return redirect("/")

    create_sample_ebook(book["file_name"], book["title"], book["author"], book["category"], book["description"])
    return send_from_directory(EBOOKS_DIR, book["file_name"], as_attachment=True)


@app.route("/discover")
def discover():
    query = request.args.get("q", "UPSC civil services").strip()
    target_category = request.args.get("category", "UPSC & UPPSC")
    online_books = []

    if query:
        try:
            url = (
                "https://openlibrary.org/search.json?q="
                + urllib.parse.quote(query)
                + "&limit=16&fields=key,title,author_name,publisher,first_publish_year,cover_i,ia"
            )
            req = urllib.request.Request(url, headers={"User-Agent": "ApniKitaab/1.0"})
            with urllib.request.urlopen(req, timeout=8) as resp:
                data = json.loads(resp.read().decode("utf-8"))

            for doc in data.get("docs", []):
                if not doc.get("title"):
                    continue
                cover_i = doc.get("cover_i")
                ia_list = doc.get("ia") or []
                free_url = f"https://archive.org/details/{ia_list[0]}" if ia_list else ""
                online_books.append({
                    "title": doc["title"],
                    "author": (doc.get("author_name") or ["Various Authors"])[0],
                    "publisher": (doc.get("publisher") or ["Open Library"])[0],
                    "year": doc.get("first_publish_year") or "",
                    "cover_url": f"https://covers.openlibrary.org/b/id/{cover_i}-L.jpg" if cover_i else "",
                    "free_url": free_url,
                    "category": target_category,
                })
        except Exception as err:
            flash(f"Could not fetch online books right now: {err}")

    return render_template(
        "discover.html",
        online_books=online_books,
        categories=[c for c in CATEGORIES if c not in ("All", "Free E-Books")],
        query=query,
        target_category=target_category,
    )


@app.route("/import-book", methods=["POST"])
def import_book():
    title = request.form.get("title", "").strip()
    author = request.form.get("author", "Unknown Author").strip()
    category = request.form.get("category", "UPSC & UPPSC").strip()
    cover_url = request.form.get("cover_url", "").strip()
    free_url = request.form.get("free_url", "").strip()
    price = 0 if free_url else int(request.form.get("price", 299) or 299)
    description = f"{title} by {author} — curated reference edition for {category} readers."

    if not title:
        flash("Book title is required.")
        return redirect("/discover")

    conn = get_connection()
    exists = conn.execute("SELECT id FROM books WHERE LOWER(title) = ?", (title.lower(),)).fetchone()
    if exists:
        conn.close()
        flash(f'"{title}" is already in the ApniKitaab store!')
        return redirect(f"/?category={urllib.parse.quote(category)}")

    file_name = slugify_filename(title)
    conn.execute(
        """
        INSERT INTO books (title, author, category, price, description, cover_color, cover_url, free_url, file_name)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (title, author, category, price, description, "linear-gradient(135deg, #5b4636, #2f241c)", cover_url, free_url, file_name),
    )
    conn.commit()
    conn.close()

    create_sample_ebook(file_name, title, author, category, description)
    flash(f'Added "{title}" to {category}!')
    return redirect(f"/?category={urllib.parse.quote(category)}")


# ---------- Upload Your Own Real PDF / TXT / HTML Book ----------
@app.route("/upload", methods=["GET", "POST"])
def upload_book():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        author = request.form.get("author", "").strip()
        category = request.form.get("category", "MCA & B.Tech").strip()
        price = int(request.form.get("price", 0) or 0)
        description = request.form.get("description", "").strip() or f"{title} by {author}"
        cover_url = request.form.get("cover_url", "").strip()
        uploaded = request.files.get("ebook_file")

        if not title or not author or not uploaded or not uploaded.filename:
            flash("Please provide title, author, and select a PDF, TXT, or HTML file.")
            return redirect("/upload")

        ext = os.path.splitext(uploaded.filename)[1].lower()
        if ext not in (".pdf", ".txt", ".html"):
            flash("Allowed file formats: .pdf, .txt, or .html")
            return redirect("/upload")

        safe_name = f"{int(datetime.now().timestamp())}_{secure_filename(uploaded.filename)}"
        uploaded.save(os.path.join(EBOOKS_DIR, safe_name))

        conn = get_connection()
        conn.execute(
            """
            INSERT INTO books (title, author, category, price, description, cover_color, cover_url, free_url, file_name)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (title, author, category, price, description, "linear-gradient(135deg, #5b4636, #2f241c)", cover_url, "", safe_name),
        )
        conn.commit()
        conn.close()

        flash(f'Uploaded full book "{title}" ({ext.upper()}) into {category}!')
        return redirect(f"/?category={urllib.parse.quote(category)}")

    return render_template(
        "upload.html",
        categories=[c for c in CATEGORIES if c not in ("All", "Free E-Books")],
    )


# ---------- Persistent Authentication (7-Day Session | Email & Mobile) ----------
@app.route("/login", methods=["GET", "POST"])
def login():
    active_mode = request.args.get("mode", "choose")

    if request.method == "POST":
        login_method = request.form.get("login_method", "email")
        password = request.form.get("password", "")
        conn = get_connection()

        if login_method == "mobile":
            phone = request.form.get("phone", "").strip()
            active_mode = "mobile_login"
            if not re.fullmatch(r"\d{10}", phone):
                conn.close()
                flash("Please enter a valid 10-digit mobile number.")
                return render_template("login.html", active_mode=active_mode)
            user = conn.execute("SELECT * FROM users WHERE phone = ?", (phone,)).fetchone()
        else:
            email = request.form.get("email", "").strip().lower()
            active_mode = "email_login"
            user = conn.execute("SELECT * FROM users WHERE LOWER(email) = ?", (email,)).fetchone()

        conn.close()

        if user and check_password_hash(user["password_hash"], password):
            session.permanent = True
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            session["user_email"] = user["email"] or ""
            session["user_phone"] = user["phone"] or ""
            flash(f"Welcome back, {user['name']}! (Session active for 7 days)")
            return redirect("/")

        flash("No matching account or wrong password. Check your details or Create Account.")

    return render_template("login.html", active_mode=active_mode)


@app.route("/register", methods=["POST"])
def register():
    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip().lower()
    phone = request.form.get("phone", "").strip()
    password = request.form.get("password", "")

    if not name or len(password) < 4:
        flash("Please enter your full name and a password (minimum 4 characters).")
        return render_template("login.html", active_mode="register")

    if not email and not phone:
        flash("Please provide an Email ID or a 10-digit Mobile Number (or both).")
        return render_template("login.html", active_mode="register")

    if phone and not re.fullmatch(r"\d{10}", phone):
        flash("Mobile number must be exactly 10 digits.")
        return render_template("login.html", active_mode="register")

    conn = get_connection()
    try:
        if email:
            existing_email = conn.execute(
                "SELECT id FROM users WHERE LOWER(email) = ?", (email,)
            ).fetchone()
            if existing_email:
                flash(f"'{email}' is already registered! Please sign in via Existing Customer Login.")
                return render_template("login.html", active_mode="email_login")

        if phone:
            existing_phone = conn.execute(
                "SELECT id FROM users WHERE phone = ?", (phone,)
            ).fetchone()
            if existing_phone:
                flash(f"Mobile '{phone}' is already registered! Please sign in via Existing Customer Login.")
                return render_template("login.html", active_mode="mobile_login")

        cur = conn.execute(
            "INSERT INTO users (name, email, password_hash, phone) VALUES (?, ?, ?, ?)",
            (name, email if email else None, generate_password_hash(password), phone),
        )
        conn.commit()
        session.permanent = True
        session["user_id"] = cur.lastrowid
        session["user_name"] = name
        session["user_email"] = email
        session["user_phone"] = phone
        flash(f"Account created & saved, {name}! Session stays active for 7 days.")
        return redirect("/")
    except sqlite3.IntegrityError:
        flash("This Email or Mobile Number is already registered! Please sign in.")
        return render_template("login.html", active_mode="email_login")
    finally:
        conn.close()


@app.route("/logout")
def logout():
    session.pop("user_id", None)
    session.pop("user_name", None)
    session.pop("user_email", None)
    session.pop("user_phone", None)
    flash("Logged out successfully.")
    return redirect("/")


# ---------- Shopping Cart, Billing & UPI Verification ----------
@app.route("/cart")
def view_cart():
    cart_ids = session.get("cart", [])
    cart_books = []
    total = 0

    if cart_ids:
        conn = get_connection()
        placeholders = ",".join("?" for _ in cart_ids)
        cart_books = conn.execute(
            f"SELECT * FROM books WHERE id IN ({placeholders})", cart_ids
        ).fetchall()
        conn.close()
        total = sum(b["price"] for b in cart_books)

    return render_template("cart.html", books=cart_books, total=total)


@app.route("/cart/add/<int:book_id>", methods=["POST"])
def add_to_cart(book_id):
    cart = session.get("cart", [])
    if book_id in cart:
        flash("Book is already in your cart.")
    else:
        cart.append(book_id)
        session["cart"] = cart
        session.modified = True
        flash("Added book to cart!")
    return redirect(request.referrer or "/")


@app.route("/cart/remove/<int:book_id>", methods=["POST"])
def remove_from_cart(book_id):
    cart = session.get("cart", [])
    session["cart"] = [bid for bid in cart if bid != book_id]
    session.modified = True
    flash("Removed book from cart.")
    return redirect("/cart")


@app.route("/billing", methods=["GET", "POST"])
def billing():
    if "user_id" not in session:
        flash("Please sign in or create an account before billing & payment.")
        return redirect("/login")

    cart_ids = session.get("cart", [])
    if not cart_ids:
        flash("Your cart is empty.")
        return redirect("/")

    conn = get_connection()
    placeholders = ",".join("?" for _ in cart_ids)
    cart_books = conn.execute(
        f"SELECT * FROM books WHERE id IN ({placeholders})", cart_ids
    ).fetchall()
    user_row = conn.execute("SELECT name, email, phone, state FROM users WHERE id = ?", (session["user_id"],)).fetchone()
    conn.close()

    if not cart_books:
        flash("Your cart is empty.")
        return redirect("/")

    promo_input = request.form.get("promo_code", "") if request.method == "POST" else request.args.get("promo", "")
    totals = compute_cart_totals(cart_books, promo_input)
    if request.method == "POST" and promo_input.strip() and not totals["applied_promo"]:
        flash(f"Unknown promo code '{promo_input.strip()}'. Try READ10 or STUDENT20.")

    order_ref = f"AK{datetime.now().strftime('%m%d%H%M')}"
    upi_uri = (
        f"upi://pay?pa={urllib.parse.quote(UPI_MERCHANT_ID)}"
        f"&pn={urllib.parse.quote('ApniKitaab E-Kart')}"
        f"&am={totals['total']:.2f}"
        f"&cu=INR"
        f"&tn={urllib.parse.quote('Order ' + order_ref)}"
    )
    qr_url = "https://api.qrserver.com/v1/create-qr-code/?size=210x210&data=" + urllib.parse.quote(upi_uri)

    return render_template(
        "billing.html",
        books=cart_books,
        totals=totals,
        upi_id=UPI_MERCHANT_ID,
        upi_uri=upi_uri,
        qr_url=qr_url,
        billing_name=(user_row["name"] if user_row else session.get("user_name", "")),
        billing_email=(user_row["email"] if user_row else session.get("user_email", "")),
        billing_phone=(user_row["phone"] if user_row else ""),
        billing_state=(user_row["state"] if user_row else ""),
    )


@app.route("/verify-payment", methods=["POST"])
def verify_payment():
    if "user_id" not in session:
        flash("Please sign in first.")
        return redirect("/login")

    cart_ids = session.get("cart", [])
    if not cart_ids:
        flash("Your cart is empty.")
        return redirect("/")

    billing_name = request.form.get("billing_name", "").strip()
    billing_email = request.form.get("billing_email", "").strip()
    billing_phone = request.form.get("billing_phone", "").strip()
    billing_state = request.form.get("billing_state", "").strip()
    promo_code = request.form.get("promo_code", "").strip()
    utr_number = request.form.get("utr_number", "").strip().upper()

    if not billing_name or not billing_email or not re.fullmatch(r"\d{10}", billing_phone) or not billing_state:
        flash("Please fill complete billing details and a valid 10-digit mobile number.")
        return redirect("/billing")

    if not re.fullmatch(r"[A-Z0-9]{8,22}", utr_number):
        flash("Payment verification failed: Enter a valid 8-22 character UPI Reference / 12-digit UTR ID.")
        return redirect("/billing")

    conn = get_connection()
    placeholders = ",".join("?" for _ in cart_ids)
    cart_books = conn.execute(
        f"SELECT * FROM books WHERE id IN ({placeholders})", cart_ids
    ).fetchall()

    if not cart_books:
        conn.close()
        flash("No valid books in cart.")
        return redirect("/")

    user_id = session["user_id"]
    # Remember customer's phone & state safely if not claimed by another user
    phone_taken = conn.execute(
        "SELECT id FROM users WHERE phone = ? AND id != ?", (billing_phone, user_id)
    ).fetchone()
    if phone_taken:
        conn.execute("UPDATE users SET state = ? WHERE id = ?", (billing_state, user_id))
    else:
        conn.execute("UPDATE users SET phone = ?, state = ? WHERE id = ?", (billing_phone, billing_state, user_id))

    totals = compute_cart_totals(cart_books, promo_code)
    invoice_no = f"AK-{datetime.now().strftime('%Y%m%d')}-{random.randint(1000, 9999)}"

    for book in cart_books:
        already_owned = conn.execute(
            "SELECT id FROM orders WHERE user_id = ? AND book_id = ?", (user_id, book["id"])
        ).fetchone()
        if not already_owned:
            conn.execute(
                """
                INSERT INTO orders (
                    user_id, book_id, invoice_no, billing_name, billing_email, billing_phone,
                    billing_state, subtotal, discount, gst, amount, utr_number, payment_method, payment_status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'UPI', 'PAID')
                """,
                (
                    user_id, book["id"], invoice_no, billing_name, billing_email, billing_phone,
                    billing_state, totals["subtotal"], totals["discount"], totals["gst"],
                    totals["total"], utr_number,
                ),
            )

    conn.commit()
    conn.close()

    session["cart"] = []
    session.modified = True
    flash(f"Payment Verified (UTR: {utr_number})! Invoice {invoice_no} generated and books unlocked.")
    return redirect(f"/invoice/{invoice_no}")


@app.route("/invoice/<invoice_no>")
def view_invoice(invoice_no):
    if "user_id" not in session:
        flash("Sign in to view your invoice.")
        return redirect("/login")

    conn = get_connection()
    rows = conn.execute(
        """
        SELECT o.*, b.title, b.author, b.category, b.price AS book_price
        FROM orders o
        JOIN books b ON o.book_id = b.id
        WHERE o.invoice_no = ? AND o.user_id = ?
        """,
        (invoice_no, session["user_id"]),
    ).fetchall()
    conn.close()

    if not rows:
        flash("Invoice not found.")
        return redirect("/my-books")

    return render_template("invoice.html", invoice=rows[0], items=rows)


# ---------- My Purchased Library & Full Book Reader / Download ----------
@app.route("/my-books")
def my_books():
    if "user_id" not in session:
        flash("Sign in to view your purchased books.")
        return redirect("/login")

    conn = get_connection()
    purchased = conn.execute(
        """
        SELECT b.*, o.purchased_at, o.invoice_no, o.utr_number, o.payment_status
        FROM orders o
        JOIN books b ON o.book_id = b.id
        WHERE o.user_id = ?
        ORDER BY o.purchased_at DESC
        """,
        (session["user_id"],),
    ).fetchall()
    conn.close()

    return render_template("my_books.html", books=purchased)


def user_can_access(book):
    if not book:
        return False
    if book["price"] == 0:
        return True
    if "user_id" not in session:
        return False

    conn = get_connection()
    owned = conn.execute(
        "SELECT id FROM orders WHERE user_id = ? AND book_id = ? AND payment_status = 'PAID'",
        (session["user_id"], book["id"]),
    ).fetchone()
    conn.close()
    return owned is not None


@app.route("/raw-file/<int:book_id>")
def serve_raw_file(book_id):
    conn = get_connection()
    book = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
    conn.close()

    if not user_can_access(book):
        flash("Please complete billing & UPI payment to read this book.")
        return redirect("/")

    return send_from_directory(EBOOKS_DIR, book["file_name"], as_attachment=False)


@app.route("/read/<int:book_id>")
def read_book(book_id):
    conn = get_connection()
    book = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
    conn.close()

    if not user_can_access(book):
        flash("Please complete billing & UPI payment to read this book.")
        return redirect("/")

    mode, content = load_reader_data(book)
    return render_template("reader.html", book=book, mode=mode, content=content)


@app.route("/download/<int:book_id>")
def download_book(book_id):
    conn = get_connection()
    book = conn.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
    conn.close()

    if not user_can_access(book):
        flash("Please complete billing & UPI payment to download this book.")
        return redirect("/")

    create_sample_ebook(book["file_name"], book["title"], book["author"], book["category"], book["description"])
    return send_from_directory(EBOOKS_DIR, book["file_name"], as_attachment=True)


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
