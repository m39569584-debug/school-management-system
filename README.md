# School Management System

A school management web application built with Django. It helps a school manage students, teachers, daily attendance and fees from one dashboard.

## Features

- Secure login with separate admin and teacher roles
- Admin: full access to students, teachers, attendance, fees and the dashboard
- Teacher: can view students, mark attendance and see attendance reports
- Student and teacher management (add, edit, delete, search)
- Daily attendance marking by class, with attendance reports
- Fee management with balance tracking and printable receipts
- Dashboard with totals, today's attendance, fee summary and charts
- Student detail page showing attendance and fee history
- Clean, responsive design

## Tech Stack

- Python, Django
- SQLite
- HTML, CSS

## How to Run

1. python -m venv venv
2. venv\Scripts\activate
3. pip install -r requirements.txt
4. python manage.py migrate
5. python manage.py createsuperuser
6. python manage.py runserver 8002

Then open http://127.0.0.1:8002/ in your browser.

## Creating a Teacher Login

1. Log in to http://127.0.0.1:8002/admin as the admin
2. Open Groups and add a group named Teacher
3. Open Users, add a new user, and put that user in the Teacher group
4. Leave Staff status and Superuser status unchecked
