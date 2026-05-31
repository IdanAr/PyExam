@echo off
cd /d "C:\Users\idan\Desktop\Idan\Personal\Claude\CoWork\Python Exam Prep"
start "" "C:\Program Files\Google\Chrome\Application\chrome.exe" "http://localhost:8000"
uvicorn server:app --reload