# MMC Quant Pipeline

A high-precision multi-timeframe trading analysis engine with a React-based AI dashboard.

## Project Structure
- `/` - Backend (Flask) and Trading Logic
- `/vite_react_app` - Frontend (React + Vite + Tailwind)
- `/services` - Computer Vision and Signal Processing logic

## Quick Start

### 1. Start the Backend
```bash
# Install dependencies
pip install -r requirements.txt

# Run the Flask server
python app.py
```
Backend will run on `http://localhost:5000`.

### 2. Start the Frontend
```bash
cd vite_react_app

# Install dependencies
npm install

# Run the dev server
npm run dev
```
Frontend will run on `http://localhost:5173`. Requests to `/api` will be automatically proxied to the backend.

## Features
- **Multi-Timeframe Synthesis**: Upload up to 6 different timeframe charts.
- **AI Vision Pipeline**: Automated OHLC reconstruction from messy screenshots.
- **Structural Analysis**: Smart Money Concepts (SMC) and Money Making Concepts (MMC) logic.
- **Explainable AI**: Rule-by-rule breakdown of why a trade setup is valid or invalid.
- **Modern UI**: Sleek, white-themed dashboard with purple accents and glassmorphism.
