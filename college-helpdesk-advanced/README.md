# College Helpdesk Chatbot

A full-stack student support chatbot built with Python, Flask, SQLite, HTML, CSS and JavaScript.

## Features
- FAQ chatbot for admissions, courses, fees, exams, scholarships, library and contact topics.
- Keyword-based FAQ matching from a SQLite database.
- Chat interactions stored in SQLite.
- Contact-support form stores student questions.
- Admin login and dashboard to add, enable/disable and delete FAQs.
- Responsive interface for desktop and mobile.
- Input validation and password hashing for admin credentials.

> This is an educational rule-based chatbot, not a generative AI/LLM system. The included college answers are placeholders. Replace them with verified information before real use.

## Requirements
- Python 3.10 or newer
- pip
- A web browser

## Run locally (Windows)
1. Extract the project ZIP.
2. Open the extracted folder in VS Code.
3. Open Terminal in VS Code.
4. Create a virtual environment:
   ```bash
   py -m venv .venv
   ```
5. Activate it:
   ```powershell
   .venv\Scripts\Activate.ps1
   ```
   If PowerShell blocks activation, use Command Prompt:
   ```bat
   .venv\Scripts\activate.bat
   ```
6. Install dependencies:
   ```bash
   python -m pip install -r requirements.txt
   ```
7. Start the app:
   ```bash
   python app.py
   ```
8. Open `http://127.0.0.1:5000` in your browser.

The database and sample FAQs are created automatically on first run.

## Local demo admin login
- Username: `admin`
- Password: `ChangeMe123!`

Change these credentials before deployment. The initial admin account is created only when the database has no admin user. For a real deployment, configure `ADMIN_USERNAME` and `ADMIN_PASSWORD` as environment variables before the first database initialization, and use a strong unique password.

## Customize college data
1. Sign in at `/admin/login`.
2. Add FAQs with a category, question, answer and comma-separated keywords.
3. Disable outdated FAQs or delete incorrect entries.
4. Replace all sample answers in the database with official college information.

## Database tables
- `faqs`: approved question and answer content.
- `chats`: user questions and chatbot replies.
- `support_requests`: questions sent to college support.
- `admins`: admin usernames and password hashes.

The SQLite database is created under `instance/` and is excluded from Git.

## Publish on GitHub
1. Create a repository named `college-helpdesk-chatbot`.
2. Keep it private until you have checked that no personal data, database files or secrets are included.
3. Upload the source files and folders (not `.venv`, `instance/*.db`, or `.env`).
4. Add a meaningful repository description and this README.
5. Commit your changes.

### Important: GitHub Pages limitation
GitHub Pages hosts static HTML/CSS/JavaScript only. It cannot run this Flask/Python backend or SQLite database. For a working online chatbot, deploy the Flask app to a Python-capable hosting service and use GitHub as the source repository. Choose a host that supports persistent storage if you want SQLite data to survive restarts; otherwise use a managed database. Configure `SECRET_KEY`, `ADMIN_USERNAME` and `ADMIN_PASSWORD` as hosting environment variables. Never commit secrets.

## Testing checklist
- [ ] Home page loads at `http://127.0.0.1:5000`.
- [ ] Ask a known FAQ, e.g. "How can I apply for admission?"
- [ ] Ask an unknown question and confirm the fallback reply appears.
- [ ] Submit an empty message and confirm it is rejected.
- [ ] Test a message longer than 500 characters.
- [ ] Submit a valid contact-support request.
- [ ] Try an invalid email address.
- [ ] Log in to `/admin/login`.
- [ ] Add a new FAQ and ask the chatbot its question.
- [ ] Disable the FAQ and verify it is no longer matched.
- [ ] Delete a test FAQ.
- [ ] Check the layout on a narrow/mobile screen.
- [ ] Confirm `instance/*.db`, `.env` and `.venv/` are not committed.

## Security and responsible-use rules
- Do not collect passwords, payment card details, government ID numbers or sensitive student records in chat.
- Use only verified college information and show an official contact route for uncertain answers.
- Use HTTPS and a strong secret key in production.
- Change the demo admin password before deployment.
- Do not expose the admin dashboard publicly without stronger production protections such as CSRF protection, rate limiting, secure session settings and access controls.
- Use a production WSGI server (not Flask's development server) when deploying.
- Back up the database and restrict access to support requests, which may contain personal information.
