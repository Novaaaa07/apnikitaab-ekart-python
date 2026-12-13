# ApniKitaab (E-Kart) — Python Digital Bookstore & Newsstand

**ApniKitaab (E-Kart)** is a full-stack Python (Flask + SQLite) digital bookstore, e-book reader, and multi-language Indian newsstand built for competitive exam aspirants, university scholars (MCA, B.Tech, BA/MA, B.Sc, LLB, MBA), general fiction/spiritual readers, and kids.

---

## Features

- **120+ Curated Books & 47 Free Open Editions:** Organized across 13 categories including UPSC & UPPSC, SSC & Railway, Current Affairs, MCA & B.Tech, Spiritual & Mythology, Novels, Story Books, Kids, Magazines, BA & MA, B.Sc, LLB & Law, and MBA.
- **Email & Mobile Auth (7-Day Session):** Register or sign in via either Email or 10-digit Mobile number, with duplicate account checks against existing records and persistent 7-day sessions.
- **Billing, Promo Codes & UPI QR Verification:** Cart checkout (`READ10`, `STUDENT20`), 5% GST calculation, dynamic UPI payment QR code, UTR reference verification, and printable A4 PDF invoices (`/invoice/<invoice_no>`).
- **Full-Text Reader & File Uploads (`/upload`):** Embedded reader supporting uploaded `.pdf`, `.txt`, and `.html` files as well as cached Project Gutenberg open-edition full texts (`/read/<id>`), plus protected downloads (`/download/<id>`).
- **Indian Newspapers in 8 Languages (`/newspaper/<slug>`):** Live headlines via RSS across English (The Hindu, Indian Express, Times of India, Hindustan Times), Hindi (Dainik Jagran, Amar Ujala, Dainik Bhaskar, Navbharat Times), and 6 regional languages (Marathi, Bengali, Tamil, Telugu, Gujarati, Punjabi).
- **Live Open Library Discovery (`/discover`):** Search Open Library and import books directly into the catalog (`/import-book`).
- **Isolated Section Views & Responsive UI:** Navbar filters (`?section=all|catalog|kids|magazines|newspapers|about`) and responsive layouts tuned for desktop, laptop, tablet, iPhone, and Android viewports.

---

## Tech Stack

- **Backend:** Python, Flask, SQLite (`apnikitaab.db`)
- **Frontend:** HTML5 (Jinja2), CSS3, Vanilla JavaScript
- **Integrations:** Open Library Search/Covers API, Project Gutenberg cache, Google News RSS feeds

---

## Run Locally

```bash
pip install flask
python app.py
```

Open `http://127.0.0.1:5000` locally (or `http://<your-lan-ip>:5000` on devices on the same Wi-Fi network).

---

## Future Scope

1. **Multi-Bank Payment Gateway Integration (Live Deployment):** Replace the simulated UPI QR + UTR verification flow with a dedicated production payment interface supporting multiple Indian banks (NetBanking, Razorpay/Cashfree, UPI Intent, and Debit/Credit Cards) once deployed live.
2. **Handwritten Notes & Full Licensed PDF Library:** Expand the `/upload` workflow and catalog storage to host handwritten study notes and complete licensed PDF textbooks so verified buyers immediately unlock full-book content and notes inside `/my-books` after checkout.
