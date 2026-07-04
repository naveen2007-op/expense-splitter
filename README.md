# 💸 Expense Splitter

A lightweight Splitwise-style web app to track shared expenses among roommates, hostel groups, or trips — and settle debts with the **minimum number of transactions**.

## Features

- Add/remove people in a group
- Log expenses with description, amount, payer, and who it's split among
- Auto-calculates each person's running balance (owed / owes)
- **Smart settle-up algorithm**: instead of naive "everyone pays everyone," it greedily matches the largest creditor with the largest debtor to minimize the total number of payments needed to clear all debts
- Full expense history log
- Clean, dark-themed responsive UI

## Tech Stack

- **Backend:** Python, Flask
- **Database:** SQLite
- **Frontend:** Vanilla HTML, CSS, JavaScript (no frameworks — kept lightweight)

## How the Settle-Up Algorithm Works

Instead of settling every pairwise debt individually, the app:
1. Calculates net balance per person (total paid − total owed)
2. Splits people into creditors (positive balance) and debtors (negative balance)
3. Greedily matches the largest debtor with the largest creditor, repeating until everyone is at zero

This minimizes the number of transactions needed — e.g. if A owes B ₹100 and B owes C ₹100, the app tells A to pay C directly instead of routing money through B.

## Setup & Run Locally

```bash
# Clone the repo
git clone https://github.com/<your-username>/expense-splitter.git
cd expense-splitter

# Install dependencies
pip install -r requirements.txt

# Run the app
python app.py
```

Then open `http://localhost:5000` in your browser.

## Project Structure

```
expense-splitter/
├── app.py                 # Flask backend + API routes + settle-up logic
├── requirements.txt
├── templates/
│   └── index.html
├── static/
│   ├── style.css
│   └── script.js
└── README.md
```

## API Endpoints

| Method | Endpoint              | Description                        |
|--------|------------------------|-------------------------------------|
| GET    | `/api/people`          | List all people                     |
| POST   | `/api/people`          | Add a person                        |
| DELETE | `/api/people/<id>`     | Remove a person                     |
| GET    | `/api/expenses`        | List all expenses                   |
| POST   | `/api/expenses`        | Add an expense                      |
| DELETE | `/api/expenses/<id>`   | Delete an expense                   |
| GET    | `/api/balances`        | Get each person's net balance       |
| GET    | `/api/settle`          | Get minimal settle-up transactions  |

## Possible Future Improvements

- User authentication (multi-group support)
- Unequal split ratios (not just equal split)
- Export summary as PDF
- Deploy live demo (Render/Railway)

## License

MIT — free to use and modify.
