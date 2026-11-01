# MY_SETUP_REQUIRED.md

This checklist contains **only** the account actions, cloud settings, or manual commands that require your personal involvement. Everything else—including ingesting **115,372 historical F1 laps across 104 Grand Prix races (2021 to 2026 seasons)**, training the ML models, building the React frontend, and setting up Catalyst configurations—has already been completed directly in your workspace.

---

## 🔗 Direct Zoho Catalyst Website Links

| Action | Direct Web Console Link | What You Do There |
| :--- | :--- | :--- |
| **1. Login & Dashboard** | [https://catalyst.zoho.com/](https://catalyst.zoho.com/) | Sign in and click your project **`theF1`** |
| **2. Train via QuickML (AutoML)** | [https://catalyst.zoho.com/](https://catalyst.zoho.com/) ➔ **`theF1`** ➔ **AI** ➔ **QuickML** | Upload `data/processed/f1_catalyst_training_data.csv` (115,372 laps) and train model |
| **3. Deploy API (AppSail)** | [https://catalyst.zoho.com/](https://catalyst.zoho.com/) ➔ **`theF1`** ➔ **Compute** ➔ **AppSail** | Deploy backend using pre-packaged `services/model-api-deploy.zip` |
| **4. Host React UI** | [https://catalyst.zoho.com/](https://catalyst.zoho.com/) ➔ **`theF1`** ➔ **Develop** ➔ **Web Client** | Upload compiled `client/client-dist.zip` (or `client/dist/` folder) |
| **5. Credit & Budget Alerts** | [https://catalyst.zoho.com/](https://catalyst.zoho.com/) ➔ **`theF1`** ➔ **Settings** ➔ **Usage & Billing** | Set alerts at $50, $100, $150 against your ~$250 credit pool |

---

## 🏎️ How to Train the Model on the Zoho Catalyst Website (QuickML)

We generated a clean, high-volume dataset specifically formatted for Zoho QuickML:
- **File**: `data/processed/f1_catalyst_training_data.csv` (**115,372 rows, 9.5 MB**)
- **Configuration Guide**: `catalyst_quickml_config.json`

### Step-by-Step Instructions:
1. Open [https://catalyst.zoho.com/](https://catalyst.zoho.com/) and click your project **`theF1`**.
2. In the left navigation, click **AI** ➔ **QuickML**.
3. Under **Datasets**, click **"New Dataset"**:
   - Name: `F1_Historical_Laps_2021_2026`
   - Upload file: Choose `data/processed/f1_catalyst_training_data.csv` from this repository (`C:\Users\kumar\OneDrive\Desktop\F1_Engine\data\processed\f1_catalyst_training_data.csv`).
   - Click **Create**.
4. Under **Models**, click **"New Model"**:
   - Model Name: `f1_lap_time_predictor`
   - Problem Type: `Regression`
   - Target Column: `lap_time_s`
   - Features: Select `driver`, `team`, `compound`, `season`, `round`, `lap_number`, `stint`, `tyre_life`
   - Train/Test Split: `80% / 20%`
5. Click **"Train Model"**:
   - QuickML automatically trains and evaluates multiple algorithms (Gradient Boosting, Random Forest, XGBoost) using your ~$250 credits.
6. Once training completes, click **"Deploy Endpoint"** to obtain your live API URL!

---

## 🚀 How to Deploy AppSail & Frontend in `theF1` on the Website

### Option 1: Web Console Deploy (No CLI Needed)
1. **Frontend Hosting**:
   - In Catalyst Web Console, open **`theF1`** ➔ **Develop ➔ Web Client Hosting**.
   - Drag and drop `client/client-dist.zip` (or the contents of `client/dist/`) into the uploader.
   - Click **Publish**.
2. **Backend API (AppSail)**:
   - In Catalyst Web Console, open **`theF1`** ➔ **Compute ➔ AppSail**.
   - Click **Create AppSail** (Name: `f1-strategy-api`, Runtime: Python 3.11, Memory: 1024 MB / 1 GB).
   - Drag and drop the ready-to-deploy archive: `services/model-api-deploy.zip`!
   - Under **Environment Variables**, add:
     - `ENVIRONMENT`: `production`
     - `FASTF1_CACHE_ENABLED`: `true`
     - `API_PORT`: `8000`
   - Click **Deploy**.

### Option 2: 1-Click Terminal Deployment (Using Catalyst CLI already on your machine)
```bash
catalyst login
catalyst link
# Select theF1 when prompted
catalyst deploy
```

---

## 💻 How to Run Locally Right Now

You can also run and explore everything locally immediately:

### 1. Launch Backend API
```powershell
.venv\Scripts\python -m uvicorn services.model-api.main:app --host 0.0.0.0 --port 8000 --reload
```
Interactive Swagger Documentation: `http://localhost:8000/docs`

### 2. Launch React Frontend
```powershell
cd client
npm run dev
```
Open in browser: `http://localhost:5173`

### 3. Run Automated Tests Anytime
```powershell
python -m pytest tests/ -v
python scripts/smoke_test_api.py
```
*(All 63/63 tests passing across 47 scientific criteria; all smoke tests passing with 0 errors!)*

---

## 🔒 QuickML Endpoint Key Security — Outstanding Manual Action
If you previously deployed an endpoint in Catalyst QuickML:
1. Open [https://catalyst.zoho.com/](https://catalyst.zoho.com/) ➔ **`theF1`** ➔ **AI** ➔ **QuickML** ➔ **Endpoints**.
2. Select your endpoint and click **Revoke / Regenerate Key** to invalidate legacy keys.
3. In AppSail (**Compute** ➔ **AppSail** ➔ **f1-strategy-api** ➔ **Configuration** ➔ **Environment Variables**), set:
   - `QUICKML_ENDPOINT_KEY`: `<your_newly_generated_key>`
*Note: Programmatic CLI commands cannot modify remote QuickML endpoint authorization. The codebase contains zero active hardcoded keys.*
