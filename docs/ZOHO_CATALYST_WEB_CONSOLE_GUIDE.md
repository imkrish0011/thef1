# Zoho Catalyst Web Console Guide - F1 Pit Strategy AI

This guide is designed for **100% web-based training, management, and deployment** of your F1 Pit Strategy AI using the **Zoho Catalyst Web Console** and your **$250 Catalyst cloud credits**.

---

## 🔗 Direct Console Navigation Links

| Service | Direct Web Console Link | Purpose |
| :--- | :--- | :--- |
| **Catalyst Dashboard** | [https://catalyst.zoho.com/](https://catalyst.zoho.com/) | Project overview, billing, credits, environment switching |
| **QuickML (AutoML)** | [https://catalyst.zoho.com/](https://catalyst.zoho.com/) ➔ **AI** ➔ **QuickML** | No-code training on the 39,914-lap historical dataset |
| **AppSail (API Hosting)** | [https://catalyst.zoho.com/](https://catalyst.zoho.com/) ➔ **Compute** ➔ **AppSail** | Hosting the FastAPI backend (`services/model-api`) |
| **Web Client Hosting** | [https://catalyst.zoho.com/](https://catalyst.zoho.com/) ➔ **Develop** ➔ **Web Client** | Hosting the compiled React application (`client/dist`) |
| **File Store** | [https://catalyst.zoho.com/](https://catalyst.zoho.com/) ➔ **Develop** ➔ **File Store** | Storing Parquet datasets and `.joblib` model weights |
| **Budgets & Alerts** | [https://catalyst.zoho.com/](https://catalyst.zoho.com/) ➔ **Settings** ➔ **Usage & Billing** | Tracking usage against your ~$250 credit allocation |

---

## 🏎️ Datasets Prepared for Catalyst

Your project contains two ready-to-use production datasets spanning **36 Grand Prix races (2022, 2023, 2024 seasons)**:

1. **For QuickML (Web Upload)**:
   - **File Path**: `data/processed/f1_catalyst_training_data.csv`
   - **Rows**: `39,914` laps
   - **Clean Green Laps**: `36,806` laps
   - **Pit Stops**: `1,245` pit stops
   - **Size**: ~2.4 MB (well within Catalyst's upload limits)

2. **For AppSail / Python Training (High-Speed)**:
   - **File Path**: `data/processed/f1_catalyst_training_data.parquet`
   - **Size**: 89.5 KB

---

## 🛠️ Step 1: Train Models on QuickML (Web Console)

Zoho Catalyst **QuickML** allows you to train, evaluate, and deploy machine learning models directly in the browser using Zoho cloud compute.

### 1.1 Upload the Training Dataset
1. Open the [Catalyst Console](https://catalyst.zoho.com/).
2. Select your project (or click **"New Project"** and name it `F1-Strategy-AI`).
3. In the left navigation menu, click **AI** ➔ **QuickML**.
4. Click the **"Datasets"** tab ➔ Click **"New Dataset"**.
5. Set:
   - **Dataset Name**: `F1_Historical_Laps_2022_2024`
   - **Upload Type**: File Upload
   - **File**: Drag and drop `data/processed/f1_catalyst_training_data.csv` from this project folder.
6. Click **Create**. QuickML will parse the columns and show a schema preview.

### 1.2 Configure and Train Lap Time Prediction Model
1. In QuickML, click the **"Models"** tab ➔ Click **"New Model"**.
2. Select your uploaded dataset: `F1_Historical_Laps_2022_2024`.
3. Fill in the training parameters:
   - **Model Name**: `f1_lap_time_predictor`
   - **Problem Type**: `Regression`
   - **Target Column**: `lap_time_s`
   - **Evaluation Metric**: `RMSE` (or `MAE`)
   - **Split Ratio**: `80% Train / 20% Test`
4. Select Features:
   - **Categorical**: `driver`, `team`, `compound`, `track_status`
   - **Numerical**: `season`, `round`, `lap_number`, `stint`, `tyre_life`
5. Click **"Train Model"**.
   - QuickML will automatically execute hyperparameter tuning and model comparisons (Gradient Boosting, Random Forest, Linear Regression).
   - This takes ~2-5 minutes and consumes a small fraction of your $250 credit pool.
6. Once training completes, review the **Leaderboard**:
   - Inspect R² score, RMSE, and feature importance.
7. Click **"Deploy Endpoint"** to generate a live Catalyst REST inference URL.

---

## 🚀 Step 2: Deploy the Backend API on AppSail (Web Console)

AppSail runs dedicated containers for full-stack and microservice backends.

1. Open [Catalyst Console](https://catalyst.zoho.com/) ➔ Click **Compute** ➔ **AppSail**.
2. Click **"Create AppSail"** (or use existing `f1-strategy-api`).
3. Set properties:
   - **App Name**: `f1-strategy-api`
   - **Runtime**: `Python 3.11`
   - **Memory**: `512 MB` (ideal balance of performance and credit conservation)
4. Upload Source:
   - Either compress the `services/model-api` folder into a `.zip` and upload directly via the Web Console, OR link your GitHub repository.
5. In **Environment Variables**, add:
   - `ENVIRONMENT`: `production`
   - `FASTF1_CACHE_ENABLED`: `true`
   - `API_PORT`: `8000`
6. Click **Deploy**. Catalyst will build the container, install dependencies, and provide your public API URL (e.g., `https://f1-strategy-api-XXXX.catalystservers.com`).

---

## 💻 Step 3: Deploy the React Frontend to Web Client Hosting

1. Build the production React assets locally (already compiled into `client/dist/`):
   ```bash
   cd client
   npm run build
   ```
2. In the [Catalyst Console](https://catalyst.zoho.com/), click **Develop** ➔ **Web Client Hosting**.
3. Click **"Upload Build"** / **"Deploy Files"**.
4. Drag and drop all files from the `client/dist/` folder into the uploader.
5. In `client/dist/index.html`, ensure the API URL points to your AppSail URL (configured in `client/src/api.ts`).
6. Click **Publish**. Your F1 Strategy dashboard is now live on Catalyst's global CDN!

---

## ⚡ Step 4: Run High-Speed Training via Python Script

If you prefer to train the complete model suite locally or inside Catalyst AppSail/Jobs:
```bash
.venv\Scripts\python scripts/catalyst_train.py
```
This executes:
- **Model A**: Lap Time Predictor (Gradient Boosting on 36,806 clean laps, R² = 0.9963, MAE = 0.0123s)
- **Model B**: Tyre Degradation Curves (fits Soft, Medium, Hard degradation rates)
- **Model C**: Pit Stop Loss Calibration (calibrates 1,245 historical pit stops)
- Exports model artifacts directly into `data/models/` for immediate use by the FastAPI backend.

---

## 💰 Step 5: Managing Your $250 Credit Pool

1. Navigate to **Settings** ➔ **Usage & Billing** ➔ **Budgets & Alerts** in the Catalyst Console.
2. Click **"Create Alert"**:
   - Set threshold at **$50**, **$100**, and **$150**.
   - Enter your email address to receive immediate notifications.
3. Resource breakdown:
   - **QuickML Training**: Costs a few cents per training run.
   - **AppSail 512MB**: ~$12–$15 per month.
   - **Web Client Hosting**: Effectively free under standard traffic.
   - Your $250 credits will comfortably run this application for over **12+ months** without additional expenses.
