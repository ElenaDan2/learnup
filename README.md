# LearnUp

An accessible e-learning web application for students with disabilities, built as my Bachelor's thesis in Computers and Information Technology.

> **Demo notice:** LearnUp is a thesis and personal project. All data shown in the application and in the screenshots is fictional, including the figures on the home page (partner universities, active students), pricing and universities.

## Features

**Platform**
- Multiple universities on one platform, with logically separated data
- Three roles: student, teacher, university administrator
- Courses, lessons, learning materials, assignments, quizzes and grade export to Excel
- Private messaging, course forum, announcements and notifications
- AI-generated self-assessment tests (Groq, gpt-oss-120b) based on lesson materials
- Automatic video subtitles and text extraction from documents

**Accessibility**
- Saved preferences: larger font, high contrast, reduced motion, color blindness filters, OpenDyslexic
- Read aloud, focus line, simplified and distraction-free modes, 20-20-20 break reminder
- Highlights and notes saved per student
- AI tests adapted to dyslexia, ADHD, visual impairment and cognitive difficulties
- Test adaptations set by the administrator, such as 25% extra time and one question at a time for ADHD

## Screenshots

The interface is in Romanian.

### Home page

![Home page](screenshots/1-home.png)

### Student dashboard

![Student dashboard](screenshots/2-dashboard.png)

### Accessibility preferences

![Accessibility preferences](screenshots/3-accesibilitate.png)

### Lesson with highlights and notes

![Lesson with highlights and notes](screenshots/4-lectie.png)

### Focus line while reading

![Focus line while reading](screenshots/8-lectura.png)

### AI-generated test

![AI-generated test](screenshots/5-test-ai.png)

### Teacher: course management

![Teacher: course management](screenshots/6-profesor.png)

### Administrator dashboard

![Administrator dashboard](screenshots/7-admin.png)

## Tech stack

Python, Django 6, MySQL, JavaScript, HTML/CSS

## Accessibility and testing

- WCAG 2.2 AA guidelines, checked manually and with Lighthouse (accessibility score 100)
- Session-based exploratory testing
- Security testing with OWASP ZAP

## Run locally

Requires Python 3.12+ and a MySQL server with an empty database.

```bash
python -m venv .venv
.venv\Scripts\activate        # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env        # Linux/macOS: cp .env.example .env
python manage.py migrate
python manage.py runserver
```

Fill in `.env` before running `migrate`.

This is a development setup (`DEBUG = True`), not a production deployment.

