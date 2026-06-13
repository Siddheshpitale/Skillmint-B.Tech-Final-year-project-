# SkillMint

An AI-powered online examination and proctoring platform built for academic institutions. Developed as a final-year B.Tech project for the Department of Computer Technology, YCCE Nagpur.

## Overview

SkillMint allows administrators to create exams, auto-generate questions using Google's Gemini AI, and monitor students through real-time proctoring (face detection, gaze tracking, phone detection, tab-switch monitoring). Students can take exams in a secure environment with violation tracking, and view their results, performance analytics, and notifications.

## Features

- Role-based authentication (Admin / Student)
- AI-powered question generation (MCQ, True/False, Short Answer) via Gemini API
- Exam creation and management across multiple engineering departments
- Real-time proctoring: face detection, gaze tracking, multiple-face detection, phone detection, tab-switch and copy-paste blocking, fullscreen enforcement
- Automatic violation logging with snapshot evidence
- Auto-submit on repeated violations
- Admin analytics dashboard with charts (score distribution, pass/fail ratio, violation timeline)
- Risk-level classification for exam attempts (High / Medium / Low)
- CSV export of exam results
- Student profile page with performance trends
- In-app notification system
- Admin force-submit for attempts

## Tech Stack

- **Backend:** Django 4.2 (Python)
- **Database:** SQLite
- **AI Engine:** Google Gemini API (`google-genai`)
- **Frontend:** HTML, CSS, Chart.js
- **Proctoring:** face-api.js, TensorFlow.js, custom canvas-based phone detection

## Project Structure

```
SkillMint/
├── accounts/       # Authentication, user roles, profiles
├── ai_engine/       # Gemini-based question generation
├── analytics/       # Charts, reports, CSV export
├── exams/           # Exam, question, and attempt models & views
├── config/          # Django project settings
├── static/          # CSS, JS, face detection models
├── templates/        # HTML templates
└── manage.py
```

## Setup Instructions

1. **Clone the repository**
   ```
   git clone <repo-url>
   cd SkillMint
   ```

2. **Create a virtual environment**
   ```
   python -m venv venv
   venv\Scripts\activate
   ```

3. **Install dependencies**
   ```
   pip install -r requirements.txt
   ```

4. **Set up environment variables**

   Create a `.env` file in the project root (use `.env.example` as a reference):
   ```
   SECRET_KEY=your-django-secret-key
   DEBUG=True
   GEMINI_API_KEY=your-gemini-api-key
   ```

   Get a free Gemini API key from [Google AI Studio](https://aistudio.google.com/).

5. **Run migrations**
   ```
   python manage.py migrate
   ```

6. **Create a superuser (admin account)**
   ```
   python manage.py createsuperuser
   ```

7. **Run the development server**
   ```
   python manage.py runserver
   ```

8. Visit `http://127.0.0.1:8000/` in your browser.

## Team

- **Siddhesh Pitale** — Project Lead, Backend, AI Engine, Proctoring
- **Parth Ubgade** — Database, Authentication, Admin Portal, Exam CRUD
- **Kajal Kushwaha** — Frontend, Student Portal, Notifications
- **Shreyash Namdeo** — Analytics, Charts, CSV Export, Violation Timeline

**Guide:** Dr. Rakhi D. Wajgi, Dept. of Computer Technology, YCCE Nagpur

## Status

~90% complete. Core features (auth, exams, AI question generation, proctoring, analytics, notifications) are functional. Final polishing and bug fixes in progress.

## License

© 2026 Siddhesh Pitale, Parth Ubgade, Kajal Kushwaha, Shreyash Namdeo. All Rights Reserved.
 
This project is developed for academic purposes as part of a final-year B.Tech project at YCCE Nagpur. No part of this repository may be copied, reproduced, or distributed without explicit permission from the authors.
