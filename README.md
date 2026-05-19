# Smart Expense Tracker

A simple expense tracker built with Python Flask, SQLite, and Bootstrap.

## Features
- Login and registration system
- Add daily expenses with categories
- Monthly total and category summary
- Bar chart showing monthly spending trend
- Simple next-month spending prediction using recent averages

## Tech Stack
- Frontend: HTML, CSS, Bootstrap, JavaScript
- Backend: Python Flask
- Database: SQLite

## Setup
1. Create a Python virtual environment:
   ```bash
   python -m venv venv
   ```
2. Activate the environment:
   - Windows:
     ```powershell
     .\venv\Scripts\Activate.ps1
     ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Run the app:
   ```bash
   python app.py
   ```
5. Open your browser at `http://127.0.0.1:5000`

## Notes
- The database file `expenses.db` is created automatically on first run.
- Update `app.secret_key` in `app.py` before deploying.
- To switch to MySQL, update the database connection and schema initialization logic.
