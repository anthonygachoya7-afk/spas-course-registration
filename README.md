# SPAS – Course Registration and Scheduling System (CRSS)

<p align="center">
  **A University Course Registration and Timetable Management System**
</p>

## Overview

The SPAS Course Registration and Scheduling System (CRSS) is a web-based application developed to simplify and automate university academic administration.

The system provides a centralized platform for students to register for courses, lecturers to manage their assigned teaching responsibilities, and the Chairman of Department (CoD) to oversee course management, lecturer allocation, student enrolment and timetable scheduling.

The application is built using Python and Flask, with SQLite handling persistent data storage. A browser-based frontend communicates with the backend through REST API endpoints that exchange JSON data.

## Features

### 1. Student Management
- Register students using their registration numbers and full names.
- Browse available courses.
- View course details and availability.
- Register for courses.
- Drop registered courses.
- View registered courses.
- Access personal course schedules.

### 2. Lecturer Management
- Register lecturers using their staff IDs and names.
- View assigned courses.
- Access student enrolment information.
- View course scheduling information.

### 3. Chairman of Department (CoD)
- Add and manage academic courses.
- Assign lecturers to courses.
- Change or clear lecturer assignments.
- View student enrolment across courses.
- Generate course timetables.
- Manage academic registration activities.

### 4. Course Registration Validation

The system implements registration checks to maintain data integrity and prevent invalid registrations.

These include:
- Preventing duplicate course registrations.
- Checking course capacity before registration.
- Checking for timetable conflicts.
- Ensuring registration records are stored persistently.

### 5. Timetable Scheduling

The system includes an automatic scheduling mechanism that allocates courses to available teaching slots.

Scheduling rules include:
- Classes run Monday to Friday.
- Each class lasts two hours.
- Teaching hours are restricted to the defined academic schedule.
- Lecturers should not have overlapping classes.
- Students should not have overlapping registered courses.
- Only one course can occupy a particular starting time because the prototype assumes one teaching venue.

## Technology Stack

| Technology | Application |
|---|---|
| Python 3 | Backend logic and object-oriented programming |
| Flask | REST API and application server |
| SQLite | Database and persistent storage |
| HTML5 | Frontend structure |
| CSS3 | Interface styling |
| JavaScript | Frontend functionality |
| JSON | Communication between frontend and backend |
| Git & GitHub | Version control |

## System Architecture

The application follows a layered architecture consisting of three main components.

**1. Presentation Layer**

The frontend provides the user interface through which students, lecturers and the Chairman of Department interact with the system.

**2. Application Layer**

The Python backend contains the business logic, system operations, registration validation and scheduling functionality.

Flask exposes REST API endpoints that allow the frontend to communicate with the backend.

**3. Database Layer**

SQLite stores application data, including student information, lecturer details, courses and registration records.

The DatabaseManager class handles database operations.

## Project Structure

The main project files are organized as follows:

```text
SPAS-CRSS/
│
├── app.py
│   └── Flask application and REST API
│
├── crss_system.py
│   └── Core system classes and business logic
│
├── index.html
│   └── Browser-based user interface
│
├── crss.db
│   └── SQLite database (created/used at runtime)
│
└── README.md
    └── Project documentation
```

*Note: This represents the main files identified in the project discussions, not necessarily every file in the repository.*

## Object-Oriented Design

The backend uses object-oriented programming to organize the system's functionality into separate classes.

| Class | Responsibility |
|---|---|
| `Student` | Represents students and their registration activities. |
| `Lecturer` | Represents lecturers and their teaching assignments. |
| `Course` | Stores and manages course information. |
| `Registration` | Represents student-course registration records. |
| `ChairOfDepartment` | Handles administrative course and academic management. |
| `CourseRegistrationSystem` | Coordinates the overall registration system. |
| `DatabaseManager` | Manages database operations and persistence. |

This approach separates responsibilities and makes the application easier to maintain and extend.

## REST API

The Flask backend provides endpoints for communication between the frontend and the application logic.

### Available Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Serves the main application interface. |
| GET | `/api/students` | Retrieves student records. |
| POST | `/api/students` | Registers a student. |
| GET | `/api/lecturers` | Retrieves lecturer records. |
| POST | `/api/lecturers` | Registers a lecturer. |
| GET | `/api/courses` | Retrieves available courses. |
| POST | `/api/courses` | Adds a course. |
| PUT | `/api/courses/<code>/lecturer` | Assigns or updates a course lecturer. |
| GET | `/api/students/<sid>/registrations` | Retrieves a student's registrations. |
| POST | `/api/registrations` | Registers a student for a course. |
| DELETE | `/api/registrations` | Removes a course registration. |
| GET | `/api/enrollment` | Retrieves course enrolment information. |
| POST | `/api/schedule/generate` | Generates the course timetable. |

The API returns JSON responses that the frontend uses to display information and communicate operation results.

## Database Management

The application uses SQLite as its relational database management system.

The database file is:

```text
crss.db
```

The system maintains records relating to:

- Students
- Lecturers
- Courses
- Course registrations
- Lecturer assignments
- Course scheduling information

The DatabaseManager component is responsible for database access and data persistence.

The database is designed to retain information between application sessions, meaning that restarting the Flask server should not erase existing records.

## Installation and Setup

### Prerequisites

Before running the application, ensure you have:

- Python 3.10 or later.
- pip installed.
- A modern web browser.
- Git (optional, for cloning the repository).

### 1. Clone the Repository

```bash
git clone https://github.com/YOUR-USERNAME/YOUR-REPOSITORY.git
```

Navigate into the project directory:

```bash
cd SPAS-CRSS
```

Replace the repository URL with the actual GitHub repository address.

### 2. Create a Virtual Environment

```bash
python -m venv .venv
```

Activate the environment on Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

### 3. Install Dependencies

Install Flask:

```bash
pip install Flask
```

SQLite and the other standard-library Python modules do not require separate pip installations.

### 4. Run the Application

Start the Flask server:

```bash
python app.py
```

### 5. Access the Application

Open your browser and visit:

```text
http://127.0.0.1:5000
```

The application interface should now be accessible through your browser.

## Data Persistence

CRSS uses a persistent SQLite database to retain information between application sessions.

Changes to Python source files do not require deleting the database.

The application uses the `CRSS_DB` environment variable to allow the database location to be configured. If it is not provided, the application uses its default `crss.db` database.

## Current Development Scope

The current project is a functional academic registration and scheduling prototype.

Some functionality, including production authentication, password management, advanced timetable optimization and additional administrative features, remains outside the current scope.

The prototype uses role selection rather than password-based authentication. A production implementation would require proper authentication and role-based authorization.

## Future Improvements

Potential improvements include:

- Secure authentication and role-based access control.
- More advanced timetable optimization algorithms.
- Manual timetable editing through the REST API.
- Database migration management.
- Automated notifications for registration activities.
- Improved administrative analytics and reporting.
- Deployment to a production server.
- Automated testing and expanded error handling.

## Project Objectives

The primary objectives of the system are to:

1. Automate university course registration.
2. Reduce manual administrative work.
3. Improve lecturer and course allocation.
4. Minimize student and lecturer timetable conflicts.
5. Simplify academic scheduling.
6. Maintain accurate and persistent academic records.

## Contributors

This project was developed as part of a Software Engineering project.

| No. | Contributor | Registration Number |
|---|---|---|
| 1 | [Member Name] | [Registration Number] |
| 2 | [Member Name] | [Registration Number] |
| 3 | [Member Name] | [Registration Number] |
| 4 | [Member Name] | [Registration Number] |
| 5 | [Member Name] | [Registration Number] |

## Conclusion

The SPAS Course Registration and Scheduling System demonstrates the application of object-oriented programming, database management and web development in solving practical academic administration challenges.

By integrating Python, Flask and SQLite, the project provides a foundation for automating course registration, lecturer allocation and academic timetable management.

---

**Project:** SPAS Course Registration and Scheduling System (CRSS)  
**Backend:** Python and Flask  
**Database:** SQLite  
**Frontend:** HTML, CSS and JavaScript  
**Architecture:** Layered architecture with REST API integration
