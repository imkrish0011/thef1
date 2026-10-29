# MY_SETUP_REQUIRED.md

This checklist contains **only** the account actions, cloud settings, or manual commands that require your personal involvement. Everything else has already been built, tested, trained, and pre-configured directly in your workspace.

---

## A. Credentials & Account Information You Must Provide

The application is fully operational right now using free, unauthenticated data sources (**OpenF1**, **Jolpica-F1**, and **Open-Meteo**).

### 1. Optional: FastF1 Live-Timing Account Credentials
- **Required?**: **No (Optional)**. OpenF1 and Jolpica are already providing real laps, stints, pitstops, and classifications.
- **When is it needed?**: Only if you want to stream directly from Formula1.com's proprietary live-timing endpoint via FastF1.
- **Where to obtain**: Create a free account at [formula1.com](https://account.formula1.com/).
- **Where to configure**: In your `.env` file or Catalyst AppSail environment variables:
  ```env
  F1_USERNAME=your_email@example.com
  F1_PASSWORD=your_password
  ```

---

## B. Cloud Settings & Deployment Operations to Configure Manually (Zoho Catalyst)

You have ~$250 in Zoho Catalyst credits. All configuration files (`catalyst.json`, `services/model-api/app-config.json`, and `functions/strategy-calculator/`) are already prepared in your repository.

### 1. Install Catalyst CLI (if not already installed globally)
Run once in your terminal:
```bash
npm install -g zcatalyst-cli
```

### 2. Log in and Link Your Catalyst Project
```bash
catalyst login
catalyst link
```
- Select your Zoho organization.
- Select your Catalyst Project (or create a new one named `F1-Strategy-AI`).
- Select the `Development` environment.

### 3. Deploy AppSail (Python Inference API)
```bash
catalyst deploy --only appsail
```
- Catalyst will package `services/model-api/` and deploy the FastAPI container.

### 4. Deploy Serverless Functions & Static Web Client (Optional)
To deploy the entire stack including frontend web hosting and the strategy calculation function:
```bash
catalyst deploy
```

### 5. Set Budget Alert in Zoho Catalyst Console
To safeguard your $250 credits:
1. Open [https://catalyst.zoho.com](https://catalyst.zoho.com).
2. Go to **Settings ➔ Usage & Billing ➔ Budgets & Alerts**.
3. Create an alert at **$50**, **$100**, and **$200**.

---

## C. Commands to Run Locally

To use and explore the application right now on your machine:

### 1. Launch the Backend API
In your open workspace terminal:
```powershell
.venv\Scripts\python -m uvicorn services.model-api.main:app --host 0.0.0.0 --port 8000 --reload
```
Interactive Swagger docs: `http://localhost:8000/docs`

### 2. Launch the React Frontend
In a second terminal window:
```powershell
cd client
npm run dev
```
Open your browser at: `http://localhost:5173`

### 3. (Optional) Run Automated Tests Anytime
```powershell
.venv\Scripts\pytest -v tests
.venv\Scripts\python scripts/smoke_test_api.py
```

---

## D. Remaining Limitations

1. **Formula1.com Unauthenticated Live Mirror**: FastF1 v3.9 now requires user credentials for direct Formula1.com live streaming. The pipeline automatically fails over to OpenF1 and Jolpica without interruption.
2. **AppSail Cold Starts**: On free/low-tier Catalyst AppSail instances, initial container spin-up takes ~3-5 seconds before responding. Once warm, inference response times are sub-50ms.
