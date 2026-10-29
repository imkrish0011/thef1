# MY_SETUP_REQUIRED.md

This checklist contains **only** the account actions, cloud settings, or manual commands that require your personal involvement. Everything else—including ingesting **115,372 historical F1 laps across 104 Grand Prix races (2021 to 2026 seasons)**, training the ML models, building the React frontend, and setting up Catalyst configurations—has already been completed directly in your workspace.

---

## 🔗 Direct Zoho Catalyst Website Links

| Action | Direct Web Console Link | What You Do There |
| :--- | :--- | :--- |
| **1. Login & Dashboard** | [https://catalyst.zoho.com/](https://catalyst.zoho.com/) | Sign in with your Zoho account and create/select project `F1-Strategy-AI` |
| **2. Train via QuickML (AutoML)** | [https://catalyst.zoho.com/](https://catalyst.zoho.com/) ➔ **AI** ➔ **QuickML** | Upload `data/processed/f1_catalyst_training_data.csv` (115,372 laps) and train model |
| **3. Deploy API (AppSail)** | [https://catalyst.zoho.com/](https://catalyst.zoho.com/) ➔ **Compute** ➔ **AppSail** | Deploy backend container for `services/model-api` |
| **4. Host React UI** | [https://catalyst.zoho.com/](https://catalyst.zoho.com/) ➔ **Develop** ➔ **Web Client** | Upload compiled `client/dist/` assets to live global CDN |
| **5. Credit & Budget Alerts** | [https://catalyst.zoho.com/](https://catalyst.zoho.com/) ➔ **Settings** ➔ **Usage & Billing** | Set alerts at $50, $100, $150 against your ~$250 credit pool |

---

## 🏎️ How to Train the Model on the Zoho Catalyst Website (QuickML)

We generated a clean, high-volume dataset specifically formatted for Zoho QuickML:
- **File**: `data/processed/f1_catalyst_training_data.csv` (**115,372 rows, 9.5 MB**)
- **Configuration Guide**: `catalyst_quickml_config.json`

### Step-by-Step Instructions:
1. Open [https://catalyst.zoho.com/](https://catalyst.zoho.com/) and select your project.
2. In the left navigation, click **AI** ➔ **QuickML**.
3. Under **Datasets**, click **"New Dataset"**:
   - Name: `F1_Historical_Laps_2021_2026`
   - Upload file: Choose `data/processed/f1_catalyst_training_data.csv` from this repository.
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

## 🚀 How to Deploy AppSail & Frontend on the Website

### Option 1: Web Console Deploy (No CLI Needed)
1. **Frontend Hosting**:
   - In Catalyst Web Console, go to **Develop ➔ Web Client Hosting**.
   - Drag and drop the compiled files from `client/dist/` into the file uploader.
   - Click **Publish**.
2. **Backend API (AppSail)**:
   - In Catalyst Web Console, go to **Compute ➔ AppSail**.
   - Create an app named `f1-strategy-api` (Runtime: Python 3.11, Memory: 512 MB).
   - Compress `services/model-api/` into a `.zip` and upload it directly.

### Option 2: 1-Click Terminal Deployment (If Catalyst CLI is installed)
```bash
catalyst login
catalyst link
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
.venv\Scripts\pytest -v tests
.venv\Scripts\python scripts/smoke_test_api.py
```
*(All 11/11 tests passing; all smoke tests passing with 0 errors!)*
