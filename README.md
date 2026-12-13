# TailorConnect

A web-based tailoring business management and customer booking platform built using Flask and Python.

## Overview

TailorConnect aims to simplify tailoring business operations by bringing customer management, stitching orders, measurements, delivery scheduling and payment tracking into a single platform.

The project is inspired by real-world challenges faced by independent tailoring businesses, particularly managing multiple customer orders and keeping track of promised delivery dates.

## Features

### Tailor Management
- Tailor dashboard with order statistics.
- Create, view, edit and delete stitching orders.
- Maintain customer contact information and measurements.
- Track order progress and delivery dates.
- Record total amounts and advance payments.

### Customer Services
- Customer registration and login interface.
- Customer dashboard.
- Tailoring service booking interface.

### Additional Features
- Delivery-date availability checking.
- Order status tracking.
- Tailoring materials catalogue interface.

## Technology Stack

- **Backend:** Python, Flask
- **Database:** SQLite
- **ORM:** Flask-SQLAlchemy
- **Authentication:** Flask-Login (integration in progress)
- **Frontend:** HTML, CSS, JavaScript
- **Version Control:** Git and GitHub

## Project Structure

```text
TailorConnect/
├── app.py
├── requirements.txt
├── .env.example
├── .gitignore
├── instance/
├── static/
│   ├── css/
│   ├── images/
│   └── uploads/
├── templates/
└── README.md
```

## Local Setup

1. Clone the repository:

```bash
git clone https://github.com/achaitanyasri/TailorConnect.git
cd TailorConnect
```

2. Create and activate a virtual environment:

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

3. Install dependencies:

```bash
pip install -r requirements.txt
```

4. Create a `.env` file using `.env.example` as a reference and configure your own secret key.

5. Run the application:

```bash
python app.py
```

6. Open `http://127.0.0.1:5000/` in your browser.

## Development Status

TailorConnect is currently under active development. The initial Flask application and order-management foundation have been implemented. Authentication improvements, customer booking workflows, delivery scheduling enhancements, testing and deployment are planned.

## Future Enhancements

- Secure authentication and role-based authorization.
- Customer-to-tailor order management.
- Improved delivery scheduling and workload monitoring.
- Payment and order history.
- Responsive user interface.
- Public deployment.