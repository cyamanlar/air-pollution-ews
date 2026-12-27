@rem SPDX-FileCopyrightText: 2026 cyamanlar
@rem SPDX-License-Identifier: LicenseRef-cyamanlar-All-Rights-Reserved
@echo off
rem Daily live forecast, run by Windows Task Scheduler at 13:05 Istanbul time (10:05 UTC).
rem Writes dashboard\data\live_log.csv and live.json and pushes them to GitHub.
cd /d "%~dp0.."
if not exist data\live mkdir data\live
echo ==== %date% %time% ==== >> data\live\run.log
".venv\Scripts\python.exe" pipeline\live_forecast.py --push >> data\live\run.log 2>&1
