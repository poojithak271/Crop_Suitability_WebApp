CROP SUITABILITY PREDICTION - WEB APPLICATION
==============================================

WHAT IS INCLUDED
- main.py: FastAPI backend, model inference, registration/login, history, admin summary
- templates/: farmer-facing pages
- static/: JavaScript and responsive CSS
- crop_model.pkl: your uploaded Random Forest model
- requirements.txt: pinned Python dependencies

IMPORTANT MODEL NOTE
The uploaded pickle was trained with scikit-learn 1.9.1. Keep that version the same when loading it. Pickle/joblib model files should only be loaded when you trust their source. The app does not retrain or modify your model.

STEP 1 - INSTALL SOFTWARE
1. Install Python 3.12 or 3.13 (64-bit) from https://www.python.org/downloads/.
2. During installation, select "Add Python to PATH".
3. Install MySQL Community Server and MySQL Workbench from https://dev.mysql.com/downloads/.
4. Restart VS Code after installing Python.

STEP 2 - OPEN PROJECT
1. Extract this ZIP to a simple folder such as C:\Crop_Suitability_WebApp.
2. Open VS Code -> File -> Open Folder -> choose that folder.
3. Confirm crop_model.pkl is beside main.py.

STEP 3 - CREATE DATABASE IN MYSQL WORKBENCH
1. Open MySQL Workbench and connect to your local MySQL server.
2. Open a new SQL tab and run:

   CREATE DATABASE crop_suitability;

3. The app creates its users and predictions tables automatically the first time it connects.
4. Keep your MySQL root password ready. Do not put it in public GitHub files.

STEP 4 - CREATE A PYTHON ENVIRONMENT (NO ACTIVATION REQUIRED)
In VS Code Terminal -> New Terminal, run these one at a time:

   py --version
   py -3.13 -m venv .venv
   .venv\Scripts\python.exe -m pip install --upgrade pip
   .venv\Scripts\python.exe -m pip install -r requirements.txt

If `py -3.13` is unavailable, install Python 3.13 first. If you have Python 3.12 instead, use `py -3.12` in the venv creation command. Do not use Python 3.15 for this project unless all pinned packages explicitly support it.

STEP 5 - SET DATABASE PASSWORD
In the VS Code terminal, set the database connection for this terminal window. Replace YOUR_PASSWORD with your actual MySQL password. If your password contains characters such as @, #, /, or :, URL-encode those characters or create a dedicated MySQL user with a simple strong password.

PowerShell:
   $env:DATABASE_URL="mysql+pymysql://root:YOUR_PASSWORD@127.0.0.1:3306/crop_suitability"
   $env:SESSION_SECRET="a-long-random-private-value-change-this"

Command Prompt (cmd):
   set DATABASE_URL=mysql+pymysql://root:YOUR_PASSWORD@127.0.0.1:3306/crop_suitability
   set SESSION_SECRET=a-long-random-private-value-change-this

Optional first admin account (set before first run):
PowerShell:
   $env:ADMIN_NAME="Project Admin"
   $env:ADMIN_PHONE="9999999999"
   $env:ADMIN_PASSWORD="Use-A-Strong-Unique-Password"

Command Prompt:
   set ADMIN_NAME=Project Admin
   set ADMIN_PHONE=9999999999
   set ADMIN_PASSWORD=Use-A-Strong-Unique-Password

The admin is created only if that phone number is not already registered. Do not share admin credentials. For a real public deployment, use private environment variables in the hosting dashboard, a strong SESSION_SECRET, HTTPS and a managed MySQL database.

STEP 6 - START THE WEBSITE
Run:
   .venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload

Open:
   http://127.0.0.1:8000

API documentation:
   http://127.0.0.1:8000/docs

Health check:
   http://127.0.0.1:8000/health

STEP 7 - TEST
1. Select Get started and register a farmer account.
2. Sign in and enter the seven soil/weather values.
3. Select Find suitable crop. The model prediction is saved in MySQL.
4. Sign out. Sign in using the admin phone/password to open /admin.
5. Check prediction history in the farmer dashboard.

WINDOWS SECURITY / COMMAND TROUBLESHOOTING
- Do NOT turn off Windows Defender, SmartScreen, firewall, or antivirus.
- If PowerShell says scripts are disabled, do not run Activate.ps1. This guide calls the venv's python.exe directly, so activation is unnecessary.
- If Windows asks whether Python may communicate on a network, allow Private networks only for local development if you trust the network. The server is bound to 127.0.0.1 and is not exposed to your LAN.
- If a command is blocked, read the exact Windows Security notification and ask your administrator/teacher before changing a protection setting. Do not bypass an organization-managed policy.
- If port 8000 is busy, use --port 8001 and open http://127.0.0.1:8001.
- If `py` is not recognized, reinstall Python and enable the Python Launcher, or use the full path to python.exe.
- If the page opens but login/prediction reports a database error, confirm the MySQL server is running, the database exists, and DATABASE_URL contains the correct password.
- If you see a scikit-learn version warning or model loading error, check that `python -c "import sklearn; print(sklearn.__version__)"` prints 1.9.1 inside this project's .venv.
- If pip installation fails, copy the full error message. Do not randomly install newer versions or remove packages.

PUBLIC DEPLOYMENT
Your existing Render URL serves the model API and Swagger docs; it is not yet this full web app. This project runs locally first. To make the full application public, deploy this project as a new Render Web Service and connect it to a managed MySQL database. Add DATABASE_URL, SESSION_SECRET, ADMIN_NAME, ADMIN_PHONE, ADMIN_PASSWORD and COOKIE_HTTPS=true as private environment variables. Ensure crop_model.pkl is included in the deployment. Do not put database passwords in source code or GitHub. Your old API URL can remain available separately; this new app currently loads the same uploaded model locally.

MODEL / FARMING LIMITATIONS
The result is a classifier label learned from the supplied crop dataset. The displayed confidence, when available, is the model's class probability and is not a verified probability of farm success or yield. The current model predicts one crop; it does not forecast profit, guarantee harvest, fetch live weather, or replace local agronomic advice. Inputs are checked for broad valid ranges, but those checks do not prove the readings are agronomically correct.
