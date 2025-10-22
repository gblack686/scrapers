@echo off
REM YouTube Transcript Scraper - Windows Task Scheduler Runner
REM Update the paths below to match your system

REM Change to the scraper directory
cd /d "%~dp0"

REM Activate virtual environment (if using one)
REM Uncomment the line below if you set up a venv
REM call venv\Scripts\activate

REM Run the scraper
python youtube_scraper.py

REM Deactivate virtual environment (if using one)
REM Uncomment the line below if you set up a venv
REM deactivate

exit
