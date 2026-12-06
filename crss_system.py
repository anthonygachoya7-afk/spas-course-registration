import sqlite3


# =====================================================================
#  DatabaseManager  (unchanged from before)
# =====================================================================
class DatabaseManager:
    """Handles every read/write to the CRSS database (SQLite file)."""

    def __init__(self, db_file="crss.db"):
        self.conn = sqlite3.connect(db_file)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.create_tables()

    def create_tables(self):
        self.conn.executescript("""
        CREATE TABLE IF NOT EXISTS students (
            student_id TEXT PRIMARY KEY,
            name       TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS lecturers (
            lecturer_id TEXT PRIMARY KEY,
            name        TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS courses (
            course_code TEXT PRIMARY KEY,
            course_name TEXT NOT NULL,
            credits     INTEGER NOT NULL DEFAULT 3,
            capacity    INTEGER NOT NULL DEFAULT 30,
            lecturer_id TEXT REFERENCES lecturers(lecturer_id),
            day         TEXT,
            start_hour  INTEGER,
            end_hour    INTEGER
        );
        CREATE TABLE IF NOT EXISTS registrations (
            student_id  TEXT NOT NULL REFERENCES students(student_id),
            course_code TEXT NOT NULL REFERENCES courses(course_code),
            PRIMARY KEY (student_id, course_code)
        );
        """)
        self.conn.commit()

    def add_student(self, student_id, name):
        self.conn.execute("INSERT OR IGNORE INTO students VALUES (?, ?)", (student_id, name))
        self.conn.commit()

    def add_lecturer(self, lecturer_id, name):
        self.conn.execute("INSERT OR IGNORE INTO lecturers VALUES (?, ?)", (lecturer_id, name))
        self.conn.commit()

    def save_course(self, course_code, course_name, credits=3, capacity=30):
        self.conn.execute("""
            INSERT INTO courses (course_code, course_name, credits, capacity)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(course_code) DO UPDATE SET
                course_name = excluded.course_name,
                credits     = excluded.credits,
                capacity    = excluded.capacity
        """, (course_code, course_name, credits, capacity))
        self.conn.commit()

    def assign_lecturer(self, course_code, lecturer_id):
        self.conn.execute("UPDATE courses SET lecturer_id = ? WHERE course_code = ?",
                          (lecturer_id, course_code))
        self.conn.commit()

    def set_schedule(self, course_code, day, start_hour, end_hour):
        self.conn.execute("""UPDATE courses SET day = ?, start_hour = ?, end_hour = ?
                             WHERE course_code = ?""", (day, start_hour, end_hour, course_code))
        self.conn.commit()

    def register(self, student_id, course_code):
        """Returns (True, message) or (False, reason)."""
        course = self.conn.execute("SELECT * FROM courses WHERE course_code = ?",
                                   (course_code,)).fetchone()
        if course is None:
            return False, "Course does not exist"
        already = self.conn.execute(
            "SELECT 1 FROM registrations WHERE student_id = ? AND course_code = ?",
            (student_id, course_code)).fetchone()
        if already:
            return False, "Already registered"
        if self.count_students(course_code) >= course["capacity"]:
            return False, "Course is full"
        if course["day"] is not None:
            clash = self.conn.execute("""
                SELECT c.course_code FROM registrations r
                JOIN courses c ON c.course_code = r.course_code
                WHERE r.student_id = ? AND c.day = ?
                  AND c.start_hour < ? AND ? < c.end_hour
            """, (student_id, course["day"], course["end_hour"], course["start_hour"])).fetchone()
            if clash:
                return False, f"Clashes with {clash['course_code']}"
        self.conn.execute("INSERT INTO registrations VALUES (?, ?)", (student_id, course_code))
        self.conn.commit()
        return True, "Registered"

    def drop(self, student_id, course_code):
        self.conn.execute("DELETE FROM registrations WHERE student_id = ? AND course_code = ?",
                          (student_id, course_code))
        self.conn.commit()

    def count_students(self, course_code):
        return self.conn.execute("SELECT COUNT(*) FROM registrations WHERE course_code = ?",
                                 (course_code,)).fetchone()[0]

    def get_courses(self):
        return self.conn.execute("""
            SELECT c.*, l.name AS lecturer_name FROM courses c
            LEFT JOIN lecturers l ON l.lecturer_id = c.lecturer_id
            ORDER BY c.course_code""").fetchall()

    def get_student_courses(self, student_id):
        return self.conn.execute("""
            SELECT c.* FROM registrations r
            JOIN courses c ON c.course_code = r.course_code
            WHERE r.student_id = ? ORDER BY c.day, c.start_hour""", (student_id,)).fetchall()

    def get_lecturer_courses(self, lecturer_id):
        return self.conn.execute("SELECT * FROM courses WHERE lecturer_id = ?",
                                 (lecturer_id,)).fetchall()

    def get_course_students(self, course_code):
        return self.conn.execute("""
            SELECT s.student_id, s.name FROM registrations r
            JOIN students s ON s.student_id = r.student_id
            WHERE r.course_code = ? ORDER BY s.name""", (course_code,)).fetchall()

    def close(self):
        self.conn.close()


# =====================================================================
#  Core classes
# =====================================================================
class Person:                                      # shared parent for students and lecturers
    def __init__(self, name, person_id):
        self.name = name
        self.person_id = person_id


class Course:
    def __init__(self, course_name, course_code, capacity=30):
        self.course_name = course_name
        self.course_code = course_code
        self.capacity = capacity
        self.lecturer = None
        self.students = []
        self.day = None            # set by Schedule
        self.start = None
        self.end = None

    def is_full(self):
        return len(self.students) >= self.capacity

    def view_course_details(self):
        print(f"Course Name: {self.course_name}")
        print(f"Course Code: {self.course_code}")
        print(f"Lecturer: {self.lecturer.name if self.lecturer else 'Not assigned'}")

    def enrol(self, student):
        if student in self.students or self.is_full():
            return False
        self.students.append(student)
        return True

    def view_students(self):
        print(f"Students in {self.course_code}:")
        if not self.students:
            print("  No students yet")
        for s in self.students:
            print(f"  {s.person_id}: {s.name}")


class Student(Person):
    def __init__(self, name, person_id):
        super().__init__(name, person_id)
        self.registered_courses = []

    def clashes_with(self, course):
        """Returns the registered course that overlaps in time, or None."""
        if course.day is None:
            return None
        for c in self.registered_courses:
            if c.day == course.day and c.start < course.end and course.start < c.end:
                return c
        return None

    def register_course(self, course):
        """Returns True if registered, False if refused (prints the reason once)."""
        if course in self.registered_courses:
            print(f"{self.name} is already registered for {course.course_name}")
            return False
        if course.is_full():
            print(f"{self.name} cannot register: {course.course_name} is full")
            return False
        clash = self.clashes_with(course)
        if clash:
            print(f"{self.name} cannot register: {course.course_code} clashes with {clash.course_code}")
            return False
        self.registered_courses.append(course)
        course.enrol(self)
        print(f"{self.name} has registered for {course.course_name}")
        return True

    def view_timetable(self):
        print(f"{self.name}'s timetable:")
        for c in self.registered_courses:
            when = f"{c.day} {c.start}:00-{c.end}:00" if c.day else "not scheduled"
            print(f"  {c.course_code} - {c.course_name} ({when})")


class Lecturer(Person):
    def __init__(self, name, person_id):
        super().__init__(name, person_id)
        self.assigned_courses = []

    def assign_course(self, course):
        if course in self.assigned_courses:
            print(f"{course.course_name} is already assigned to {self.name}")
            return False
        if course.lecturer is not None:                      # move it off the old lecturer
            course.lecturer.assigned_courses.remove(course)
        self.assigned_courses.append(course)
        course.lecturer = self
        return True

    def view_assigned_course(self):
        for c in self.assigned_courses:
            print(f"{self.name} is assigned to teach {c.course_name} with course code {c.course_code}")

    def view_student_list(self):
        for c in self.assigned_courses:
            c.view_students()


class Registration:
    """One sign-up: a student in a course."""
    def __init__(self, student, course):
        self.student = student
        self.course = course

    def __str__(self):
        return f"{self.student.name} -> {self.course.course_code}"


class Schedule:
    CLASS_LENGTH = 2   # hours

    def __init__(self, db=None):
        self.timetable = {}     # {day: {start_hour: course}}
        self.db = db

    def add_course_to_schedule(self, course, day, time):
        end = time + self.CLASS_LENGTH
        slots = self.timetable.setdefault(day, {})
        if time in slots:
            print(f"{day} {time}:00 is already taken by {slots[time].course_code}")
            return False
        for t, other in slots.items():                       # same lecturer cannot be in two places
            if other.lecturer is not None and other.lecturer is course.lecturer \
                    and t < end and time < t + self.CLASS_LENGTH:
                print(f"{course.lecturer.name} already teaches {other.course_code} at that time")
                return False
        slots[time] = course
        course.day, course.start, course.end = day, time, end
        if self.db:
            self.db.set_schedule(course.course_code, day, time, end)
        print(f"{course.course_code} scheduled for {day} {time}:00-{end}:00")
        return True

    def view_schedule(self):
        for day, times in self.timetable.items():
            print(f"{day}:")
            for time in sorted(times):
                c = times[time]
                print(f"  {time}:00 - {c.course_name} ({c.course_code})")


# =====================================================================
#  The system (holds the lists, talks to the database)
# =====================================================================
class CourseRegistrationSystem:
    def __init__(self, db=None):
        self.db = db
        self.students = []
        self.lecturers = []
        self.courses = []
        self.registrations = []
        self.schedule = Schedule(db)

    # --- lookups by ID / code (names can repeat, IDs cannot) ---
    def find_student(self, person_id):
        return next((s for s in self.students if s.person_id == person_id), None)

    def find_lecturer(self, person_id):
        return next((l for l in self.lecturers if l.person_id == person_id), None)

    def find_course(self, course_code):
        return next((c for c in self.courses if c.course_code == course_code), None)

    # --- adding ---
    def add_student(self, name, person_id):
        if self.find_student(person_id):
            print(f"Student ID {person_id} already exists")
            return None
        student = Student(name, person_id)
        self.students.append(student)
        if self.db:
            self.db.add_student(person_id, name)
        print(f"student({name}) has been added to the registration system")
        return student

    def add_lecturer(self, name, person_id):
        if self.find_lecturer(person_id):
            print(f"Lecturer ID {person_id} already exists")
            return None
        new_lecturer = Lecturer(name, person_id)             # FIXED: no longer shadows the class
        self.lecturers.append(new_lecturer)
        if self.db:
            self.db.add_lecturer(person_id, name)
        print(f"lecturer({name}) has been added to the registration system")
        return new_lecturer

    def add_course(self, course_name, course_code, capacity=30):
        if self.find_course(course_code):
            print(f"Course {course_code} already exists")
            return None
        course = Course(course_name, course_code, capacity)
        self.courses.append(course)
        if self.db:
            self.db.save_course(course_code, course_name, capacity=capacity)
        print(f"course({course_name}) has been added to the registration system")
        return course

    # --- actions ---
    def assign_course_to_lecturer(self, lecturer_id, course_code):
        lec = self.find_lecturer(lecturer_id)
        course = self.find_course(course_code)
        if not lec or not course:
            print("Lecturer or Course not found")
            return False
        if lec.assign_course(course):
            if self.db:
                self.db.assign_lecturer(course_code, lecturer_id)
            print(f"{course.course_name} has been assigned to {lec.name}")
            return True
        return False

    def register_student_for_course(self, student_id, course_code):
        student = self.find_student(student_id)
        course = self.find_course(course_code)
        if not student or not course:
            print("Student or Course not found")
            return False
        # run the in-memory checks first (they print the reason if refused)
        if course in student.registered_courses or course.is_full() or student.clashes_with(course):
            return student.register_course(course)
        if self.db:
            ok, message = self.db.register(student_id, course_code)
            if not ok:
                print(f"{student.name} cannot register: {message}")
                return False
        if student.register_course(course):
            self.registrations.append(Registration(student, course))
            return True
        return False


class ChairOfDepartment:
    def __init__(self, name, system):
        self.name = name
        self.system = system

    def add_course(self, course_name, course_code, capacity=30):
        course = self.system.add_course(course_name, course_code, capacity)
        if course:
            print(f"  ...added by {self.name}")

    def view_courses(self):
        print(f"Courses in the department managed by {self.name}:")
        for c in self.system.courses:
            print(f"  {c.course_code} - {c.course_name}")

    def assign_course_to_lecturer(self, lecturer_id, course_code):
        return self.system.assign_course_to_lecturer(lecturer_id, course_code)

    def schedule_course(self, course_code, day, time):
        course = self.system.find_course(course_code)
        if not course:
            print("Course not found")
            return False
        return self.system.schedule.add_course_to_schedule(course, day, time)

    def student_enrollment(self, student_id, course_code):
        ok = self.system.register_student_for_course(student_id, course_code)
        if ok:                                               # FIXED: only report real successes
            print(f"  ...enrolled by {self.name}")
        return ok


# =====================================================================
#  Test run
# =====================================================================
if __name__ == "__main__":
    db = DatabaseManager(":memory:")          # use "crss.db" to keep data in a file
    system = CourseRegistrationSystem(db)
    cod = ChairOfDepartment("Dr. Mwangi", system)

    system.add_student("Amina", "S001")
    system.add_student("Brian", "S002")
    system.add_lecturer("Dr. Kamau", "L001")

    cod.add_course("Data Structures", "CS201", capacity=2)
    cod.add_course("Databases", "DS210")
    cod.assign_course_to_lecturer("L001", "CS201")
    cod.assign_course_to_lecturer("L001", "CS201")        # duplicate, refused
    cod.schedule_course("CS201", "Tue", 10)
    cod.schedule_course("DS210", "Tue", 11)               # same lecturer? not assigned, so OK

    print("\n--- registrations ---")
    cod.student_enrollment("S001", "CS201")
    cod.student_enrollment("S001", "CS201")               # already registered
    cod.student_enrollment("S001", "DS210")               # time clash
    cod.student_enrollment("S002", "CS201")

    print("\n--- views ---")
    system.find_student("S001").view_timetable()
    system.find_lecturer("L001").view_student_list()
    system.schedule.view_schedule()
    print("DB students in CS201:", [dict(r) for r in db.get_course_students("CS201")])
    db.close()
