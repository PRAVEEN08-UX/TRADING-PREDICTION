@echo off
echo Starting MMC Quant Pipeline...

start cmd /k "pip install -r requirements.txt && python app.py"
echo Backend starting on http://localhost:5000

cd vite_react_app
echo Starting Frontend (requires Node.js)...
start cmd /k "npm install && npm run dev"

echo Done. Check the new terminal windows for logs.
