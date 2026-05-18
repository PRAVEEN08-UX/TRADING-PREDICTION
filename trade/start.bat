@echo off
echo ===================================================
echo   Starting Money Making Concepts (MMC) Dashboard
echo ===================================================
echo.

echo [1/2] Starting Backend Server on http://localhost:5000...
start cmd /k "python app.py"

cd vite_react_app
echo [2/2] Starting Frontend Server...
start cmd /k "npm run dev"

echo.
echo ===================================================
echo   SUCCESS: Both servers launched in separate windows!
echo   * Keep the terminal windows open while using the app.
echo   * Visit the dashboard in your browser.
echo ===================================================
pause
