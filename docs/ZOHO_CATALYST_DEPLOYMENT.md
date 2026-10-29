# Zoho Catalyst Deployment Guide - F1 Pit Strategy AI

This guide walks you step-by-step through deploying the **Formula 1 Pit Strategy AI** system to **Zoho Catalyst** using your available cloud credits (~$250).

---

## 1. Architecture on Zoho Catalyst

| Component | Catalyst Service | Description | Memory / Scale |
| :--- | :--- | :--- | :--- |
| **Inference API** | **AppSail** (`f1-strategy-api`) | Python 3.11 FastAPI backend serving predictions and simulations | 512 MB - 1 GB (Min: 1, Max: 2) |
| **Fast Function** | **Functions** (`strategy-calculator`) | AdvancedIO Serverless Python Function for lightweight pit calculations | 256 MB (On-demand) |
| **Frontend UI** | **Web Client Hosting** | Production Vite + React single-page static build (`client/dist`) | Edge CDN |
| **Data & Models** | **File Store / Data Store** | Stores pre-trained `.joblib` models and `.parquet` historical datasets | Catalyst Cloud Storage |

---

## 2. Prerequisites

1. **Zoho Catalyst Account**: Signed up at [https://catalyst.zoho.com](https://catalyst.zoho.com) with active project.
2. **Node.js & npm** (Already installed on your machine: v24.16.0).
3. **Zoho Catalyst CLI**:
   ```bash
   npm install -g zcatalyst-cli
   ```

---

## 3. Deployment Steps

### Step 1: Login to Catalyst
```bash
catalyst login
```
This opens your browser to authenticate with your Zoho account.

### Step 2: Initialize / Link Project
In the root directory of this repository:
```bash
catalyst link
```
Select your existing Catalyst Project (e.g. `F1-Strategy-AI`) and environment (`Development` or `Production`).

### Step 3: Build the Frontend
Compile the React TypeScript frontend into static production assets:
```bash
cd client
npm run build
cd ..
```
This generates the optimized bundle in `client/dist/`.

### Step 4: Configure Environment Variables in AppSail
In the Catalyst Web Console:
1. Navigate to **AppSail** ➔ Select `f1-strategy-api`.
2. Go to **Environment Variables** and add:
   - `ENVIRONMENT`: `production`
   - `FASTF1_CACHE_ENABLED`: `true`
   - `API_PORT`: `8000`
   - *(Optional)* `F1_USERNAME`: `your_f1_account_email`
   - *(Optional)* `F1_PASSWORD`: `your_f1_password`

### Step 5: Deploy to Cloud
Deploy AppSail, Functions, and Client hosting in a single command:
```bash
catalyst deploy
```
Or deploy AppSail specifically:
```bash
catalyst deploy --only appsail
```

---

## 4. Cost & Credit Optimization ($250 Budget)

With approximately $250 in Catalyst credits:
- **AppSail 512MB Instance**: ~$12-15/month under continuous moderate load.
- **Serverless Functions**: 125,000 invocations free per month; negligible cost thereafter.
- **Data Store / File Store**: Free tier covers up to 1GB; minimal storage usage for parquet files (~10MB total).
- **Tip**: Set an Alert in Catalyst Console under **Usage & Billing ➔ Budgets & Alerts** at $50, $100, and $200.

---

## 5. Local Verification Before Deploying
Run locally to test full end-to-end communication:
1. Backend:
   ```bash
   .venv\Scripts\python -m uvicorn services.model-api.main:app --port 8000
   ```
2. Frontend:
   ```bash
   cd client
   npm run dev
   ```
Visit `http://localhost:5173` in your browser.
