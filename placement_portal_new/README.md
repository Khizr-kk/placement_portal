# Placement Portal

A full-stack college placement management system built with:

- **Backend**: Flask (Python)
- **Database**: SQLite via Flask-SQLAlchemy
- **Auth**: Flask-Login with PBKDF2 password hashing (Python built-in `hashlib`)
- **Frontend**: HTML + CSS (custom dark theme) + Bootstrap 5
- **No JavaScript** (except Bootstrap's bundle for dropdowns/modals)
- **No Werkzeug direct imports** — password hashing uses Python's `hashlib.pbkdf2_hmac`

## Setup

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Visit http://localhost:5000

## Default Admin

- Email: `admin@placement.edu`
- Password: `admin123`

## Roles

| Role    | Access |
|---------|--------|
| Admin   | Approve companies & drives, manage students |
| Company | Post drives, review applicants, update statuses |
| Student | Browse drives, apply, track applications |

## Project Structure

```
placement_portal/
├── app.py                  # App factory
├── models.py               # DB models + password utils (no Werkzeug)
├── requirements.txt
├── routes/
│   ├── auth.py
│   ├── admin.py
│   ├── company.py
│   └── student.py
├── static/
│   └── css/style.css       # Dark theme
└── templates/
    ├── base.html
    ├── base_sidebar.html
    ├── login.html
    ├── index.html
    ├── register_student.html
    ├── register_company.html
    ├── admin/
    ├── company/
    └── student/
```
