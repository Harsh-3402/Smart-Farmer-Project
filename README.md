# AI-Based Smart Farmer Assistance System

Flask + MySQL + scikit-learn. **Not** an e-commerce site: no shop, cart, payments or delivery.
Interface languages: **English and Marathi** (switch button in the header). Chatbot also answers in Hindi.

## What is real AI and what is demo?

| Module | What runs | Status |
|---|---|---|
| 1. Crop Disease Detection | MobileNetV2 transfer learning (`ai/train_disease.py`) | **Real model, but only after you train it** (needs a dataset + TensorFlow). Until then the page runs in **DEMO MODE** (a simple colour check, flagged on screen and in history). It is not a diagnosis. Results below 70% confidence are marked "uncertain". |
| 2. Market Price Prediction | scikit-learn Ridge regression, trained live on the price history in MySQL | **Real ML model.** The data is **synthetic SAMPLE data** created by `database/init_db.py` (badge: SAMPLE DATA). To use real prices, load real mandi data into `market_prices` with `is_sample = 0`. |
| 3. Demand Prediction | scikit-learn LinearRegression trained on the numbers the farmer enters | **Real ML on the farmer's own data.** The season multiplier is a hand-written assumption table. Location is stored but does not change the result. |
| 4. AI Farmer Assistant | Built-in keyword guide (en/mr/hi) | **Rule-based, not ML.** If you set `ANTHROPIC_API_KEY` and `pip install anthropic`, answers come from a real language model instead. The chat bubble shows which one answered. Safety warnings are added for fertilizer/pesticide topics. |
| 5. Profit Calculator | Arithmetic | Plain formulas (no ML). Break-even price = total cost / production. |

## Setup in VS Code (step by step)

1. Install **Python 3.10+** and **MySQL Server**; install the VS Code *Python* extension.
2. Open this folder in VS Code (`File > Open Folder`), then open a terminal (`Ctrl+``).
3. Create and activate a virtual environment:
   - Windows: `python -m venv venv` then `venv\Scripts\activate`
   - Mac/Linux: `python3 -m venv venv` then `source venv/bin/activate`
4. `pip install -r requirements.txt`
5. Copy `.env.example` to `.env` and put your MySQL password in `DB_PASSWORD`.
6. Create the database, tables and sample data: `python -m database.init_db`
7. Start the app: `python app.py`, then open http://127.0.0.1:5000
8. Log in: demo farmer `demo@farmer.local` / `Demo@1234`, admin `admin@farmer.local` / `Admin@123` (change these before real use).

### Check without MySQL
`python -m tests.test_app_render` runs every page against a fake in-memory database.

### Train the real disease model (optional)
1. `pip install tensorflow`
2. Download a labelled leaf dataset (e.g. PlantVillage) with one folder per class, named like `Tomato___Early_blight`.
3. `python -m ai.train_disease --data path/to/dataset --epochs 5`
4. Restart the app. The DEMO MODE banner disappears once `models/disease_model.keras` exists. Add advice text for new classes in `ai/disease_info.py`.

## Language switch
`i18n.py` holds every text as `(English, Marathi)`. The header button calls `/set-language/<en|mr>`, which stores the choice in the session and in the farmer's profile, so all text changes on the next page load (including chart labels and flash messages). To translate a new screen, add keys to `i18n.py` and use `{{ _('key') }}` in templates.

## Structure
```
app.py            Flask routes only
config.py         settings from .env
i18n.py           English / Marathi text
database/         schema.sql, db.py (MySQL helper), init_db.py (tables + sample data)
ai/               disease_model, price_model, demand_model, chatbot, profit_calc, disease_info, train_disease
models/           trained disease model goes here
templates/ static/ uploads/
tests/            offline smoke test
```
Security: passwords hashed (Werkzeug), CSRF token on every POST, parameterised SQL, upload type/size checks, uploads served only to their owner or admin.

## Limits
AI output is guidance, not professional advice. Confirm disease diagnosis and pesticide/fertilizer doses with an agriculture officer or your local KVK.
