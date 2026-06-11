# CronCryptex 🔐
### *Turn cryptic cron syntax into something you can actually read and trust.*

---

## 📖 Description

CronCryptex is a developer tool that decodes any cron expression into a clear, human-readable breakdown — instantly. It explains each field in plain English, detects common scheduling patterns like *"every weekday at 9am"*, and visualises the next 10 firing times on a mini calendar heatmap. No more staring at `0 9 * * 1-5` and wondering if it's right.

---

## ✨ Features

- 🧠 **Plain-English Explanations** — each field (minute, hour, day, month, weekday) is described in natural language
- 🗓️ **Next 10 Firing Times** — see exactly when your job will run next, rendered as a calendar heatmap
- 🔍 **Smart Pattern Detection** — automatically recognises common schedules like *"every weekday at 9am"*, *"midnight daily"*, and more
- ✅ **Expression Validation** — instant feedback when a cron expression is invalid, with a clear error message
- 🌐 **Timezone Aware** — evaluate firing times in any timezone
- 🎨 **Beautiful Dark UI** — a polished, responsive interface built with Bootstrap 5 and JetBrains Mono
- ⚡ **Zero Config** — paste an expression and get results immediately, no login required

---

## 🚀 Installation & Running

### 1. Clone the repository

```bash
git clone https://github.com/sami-23/CronCryptex.git
cd CronCryptex
```

### 2. Create and activate a virtual environment

```bash
python -m venv venv

# macOS / Linux
source venv/bin/activate

# Windows
venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Start the server

```bash
python server.py
```

### 5. Open in your browser

```
http://localhost:5000
```

> The terminal will confirm: `Server started OK on :5000`

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| **Language** | Python 3.9+ |
| **Web Framework** | [Flask](https://flask.palletsprojects.com/) ≥ 3.0 |
| **Cron Parsing** | [croniter](https://github.com/kiorky/croniter) ≥ 2.0 |
| **Frontend** | Bootstrap 5.3, Bootstrap Icons, JetBrains Mono |
| **Timezone Support** | `zoneinfo` (stdlib) / `backports.zoneinfo` |
| **Deployment** | Any WSGI host (Render, Railway, Fly.io, etc.) |

---

## 📸 Screenshot

![Screenshot](screenshot.png)

---

## 🙌 Credits

Built by **Sami Malik** using **Claude** (Anthropic) + **GPT-4o** (OpenAI) via [Project Factory](https://github.com/sami-23)