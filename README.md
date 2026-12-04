# 🎉 FESTORA – College Fest Ticket Booking System

FESTORA is a web-based College Fest Ticket Booking System developed using Python Flask. It helps students explore college events, book tickets, and manage their bookings through a simple and user-friendly interface.

The platform also provides an Admin Dashboard to manage events and monitor student bookings.

## 🚀 Features

### 👨‍💼 Admin Module
- Secure Admin Login
- Admin Dashboard
- Create and Manage Events
- View Student Booking Details
- Manage Event Information

### 🎓 Student Module
- Student Registration
- Secure Student Login
- Browse Available Events
- View Event Details
- Book Individual Tickets
- View My Bookings
- QR Code Ticket Generation
- Booking Confirmation

### 🔐 Security Features
- Password Hashing
- Role-Based Access Control
- Separate Admin and Student Login
- Protected Dashboard Routes
- Environment-Based Secret Configuration
- Secure Session Management

## 🛠️ Technologies Used

| Technology | Purpose |
|---|---|
| Python | Backend Programming |
| Flask | Web Framework |
| SQLite | Database |
| HTML5 | Page Structure |
| CSS3 | Styling |
| JavaScript | Frontend Interactions |
| Bootstrap | Responsive UI |

## 📂 Project Structure

```text
FESTORA/
│
├── app.py
├── config.py
├── extensions.py
├── models.py
├── init_db.py
├── password_reset.py
├── requirements.txt
├── .env.example
├── .gitignore
│
├── static/
│   ├── css/
│   ├── js/
│   └── uploads/
│
├── templates/
│   ├── admin/
│   └── student/
│
└── README.md
```

## ⚙️ Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/maramakshaya-code/FESTORA-fest-ticket-booking.git
```

### 2. Open Project Folder

```bash
cd FESTORA-fest-ticket-booking
```

### 3. Create Virtual Environment

```bash
python -m venv venv
```

### 4. Activate Virtual Environment

**Windows:**

```powershell
venv\Scripts\activate
```

### 5. Install Dependencies

```bash
pip install -r requirements.txt
```

### 6. Configure Environment Variables

Create a `.env` file using `.env.example` as a template.

Set your own secure `SECRET_KEY` and `ADMIN_SETUP_CODE` values. Never upload your actual `.env` file to GitHub.

### 7. Initialize Database

```bash
python init_db.py
```

### 8. Run the Application

```bash
python app.py
```

Open your browser and visit:

```text
http://127.0.0.1:5000
```

## 🎬 Demo Video

Watch the FESTORA project demonstration:
https://github.com/maramakshaya-code/FESTORA-fest-ticket-booking/blob/main/fest%20ticket%20booking%20video%20(1)-compress-video-to-size.mp4

## 🎯 Project Objective

The main objective of FESTORA is to simplify college fest event management and ticket booking by providing a centralized online platform for students and administrators.

## 👩‍💻 Developer

**Akshaya**

GitHub: [maramakshaya-code](https://github.com/maramakshaya-code)

---

⭐ If you like this project, consider giving it a star on GitHub!

**FESTORA – Discover Events. Book Tickets. Celebrate Together!**
