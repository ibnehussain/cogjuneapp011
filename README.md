# cogjuneapp011 – Weather App

A lightweight Flask weather application that displays current conditions and a 5-day forecast for any city. It works out of the box with built-in mock data and can be switched to live data by supplying an [OpenWeatherMap](https://openweathermap.org/) API key.

---

## Table of Contents

1. [Features](#features)
2. [Project Structure](#project-structure)
3. [Local Setup](#local-setup)
4. [Environment Variables](#environment-variables)
5. [Deploy to Azure App Service](#deploy-to-azure-app-service)
   - [Prerequisites](#prerequisites)
   - [Option A – Deploy via Azure CLI](#option-a--deploy-via-azure-cli)
   - [Option B – Deploy via GitHub Actions (CI/CD)](#option-b--deploy-via-github-actions-cicd)
   - [Set Environment Variables in Azure](#set-environment-variables-in-azure)
   - [Verify the Deployment](#verify-the-deployment)
6. [License](#license)

---

## Features

- Current weather (temperature, humidity, wind, visibility, conditions)
- 5-day forecast
- Automatic in-memory caching (10-minute TTL)
- Mock data fallback when no API key is configured
- Input validation and meaningful error messages

---

## Project Structure

```
cogjuneapp011/
├── app.py               # Flask application
├── requirements.txt     # Python dependencies
├── .env.example         # Example environment file
├── static/              # Front-end assets (HTML/CSS/JS)
└── README.md
```

---

## Local Setup

### 1. Clone the repository

```bash
git clone https://github.com/ibnehussain/cogjuneapp011.git
cd cogjuneapp011
```

### 2. Create and activate a virtual environment

```bash
python -m venv .venv
# Linux / macOS
source .venv/bin/activate
# Windows
.venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables (optional)

```bash
cp .env.example .env
# Edit .env and add your OpenWeatherMap API key
```

### 5. Run the app

```bash
python app.py
```

The app will start at `http://127.0.0.1:5000`. If no `OWM_API_KEY` is set it runs in mock mode – try cities such as **London**, **New York**, **Tokyo**, **Sydney**, **Dubai**, or **Paris**.

---

## Environment Variables

| Variable      | Required | Description                                              |
|---------------|----------|----------------------------------------------------------|
| `OWM_API_KEY` | No       | OpenWeatherMap API key. Omit to use built-in mock data.  |

---

## Deploy to Azure App Service

### Prerequisites

- An active [Azure subscription](https://azure.microsoft.com/free/)
- [Azure CLI](https://learn.microsoft.com/cli/azure/install-azure-cli) installed and logged in (`az login`)
- [Python 3.11+](https://www.python.org/downloads/) on the local machine (required to match the runtime selected in Azure; earlier versions may work for local development)

---

### Option A – Deploy via Azure CLI

#### Step 1 – Create a Resource Group

```bash
az group create \
  --name weather-app-rg \
  --location eastus
```

#### Step 2 – Create an App Service Plan

```bash
az appservice plan create \
  --name weather-app-plan \
  --resource-group weather-app-rg \
  --sku B1 \
  --is-linux
```

#### Step 3 – Create the Web App

```bash
az webapp create \
  --name cogjuneapp011 \
  --resource-group weather-app-rg \
  --plan weather-app-plan \
  --runtime "PYTHON:3.11"
```

> **Note:** The app name (`cogjuneapp011`) must be globally unique. Azure will create a default hostname `https://cogjuneapp011.azurewebsites.net`.

#### Step 4 – Configure the Startup Command

```bash
az webapp config set \
  --name cogjuneapp011 \
  --resource-group weather-app-rg \
  --startup-file "gunicorn --bind=0.0.0.0 --timeout 600 app:app"
```

> Add `gunicorn` to `requirements.txt` if it is not already present (check first to avoid duplicates):
> ```bash
> grep -q "gunicorn" requirements.txt || echo "gunicorn>=21.2" >> requirements.txt
> ```

#### Step 5 – Deploy the Application Code

```bash
az webapp up \
  --name cogjuneapp011 \
  --resource-group weather-app-rg \
  --runtime "PYTHON:3.11"
```

`az webapp up` zips and uploads your code, then triggers a remote build using Oryx.

---

### Option B – Deploy via GitHub Actions (CI/CD)

#### Step 1 – Get the Publish Profile

In the [Azure Portal](https://portal.azure.com/):

1. Go to **App Services** → select `cogjuneapp011`.
2. Click **Get publish profile** and save the downloaded `.PublishSettings` file.

#### Step 2 – Add the Publish Profile as a GitHub Secret

In your GitHub repository:

1. Go to **Settings** → **Secrets and variables** → **Actions** → **New repository secret**.
2. Name: `AZURE_WEBAPP_PUBLISH_PROFILE`
3. Value: paste the full contents of the `.PublishSettings` file.

#### Step 3 – Create the Workflow File

Create `.github/workflows/azure-deploy.yml`:

```yaml
name: Deploy to Azure App Service

on:
  push:
    branches:
      - master

jobs:
  deploy:
    runs-on: ubuntu-latest

    steps:
      - name: Checkout code
        uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'

      - name: Install dependencies
        run: pip install -r requirements.txt

      - name: Deploy to Azure Web App
        uses: azure/webapps-deploy@v3
        with:
          app-name: cogjuneapp011
          publish-profile: ${{ secrets.AZURE_WEBAPP_PUBLISH_PROFILE }}
```

Push the workflow file; every subsequent push to `master` will automatically deploy the app.

---

### Set Environment Variables in Azure

To use a live OpenWeatherMap API key instead of mock data, add the environment variable in Azure:

**Azure CLI:**

```bash
az webapp config appsettings set \
  --name cogjuneapp011 \
  --resource-group weather-app-rg \
  --settings OWM_API_KEY="<your_api_key>"
```

**Azure Portal:**

1. Go to **App Services** → `cogjuneapp011`.
2. Select **Settings** → **Environment variables**.
3. Click **+ Add** and set **Name** = `OWM_API_KEY`, **Value** = your key.
4. Click **Apply** and then **Confirm**.

---

### Verify the Deployment

Open a browser and navigate to:

```
https://cogjuneapp011.azurewebsites.net
```

To check application logs:

```bash
az webapp log tail \
  --name cogjuneapp011 \
  --resource-group weather-app-rg
```

---

## License

This project is provided as-is for demonstration purposes.
