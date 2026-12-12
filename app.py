import io
import os
from contextlib import redirect_stdout

from flask import Flask, jsonify, request, send_from_directory

from crss_system import (DatabaseManager, CourseRegistrationSystem, ChairOfDepartment,
                         Student, Lecturer, Course, Registration)

HERE = os.path.dirname(os.path.abspath(__file__))
db = DatabaseManager(os.environ.get("CRSS_DB", os.path.join(HERE, "crss.db")))
system = CourseRegistrationSystem(db)
cod = ChairOfDepartment("Chairman", system)
app = Flask(__name__)

DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri"]
SLOTS = [8, 10, 14, 16]


# ---------- helpers ----------
def quiet(fn, *args):
    """Runs one of your methods, captures what it prints, returns (ok, last message)."""
    buf = io.StringIO()
    with redirect_stdout(buf):
        ok = fn(*args)
    lines = [l.strip(" .") for l in buf.getvalue().splitlines() if l.strip()]
    return bool(ok), (lines[-1] if lines else "")


def fail(message, code=400):
    return jsonify({"error": message}), code


def body():
    return request.get_json(force=True, silent=True) or {}


def courses_json():
    return [{
        "code": r["course_code"], "title": r["course_name"], "credits": r["credits"],
        "capacity": r["capacity"], "lecturer": r["lecturer_id"], "lecturer_name": r["lecturer_name"],
        "day": r["day"], "start": r["start_hour"], "end": r["end_hour"],
        "enrolled": db.count_students(r["course_code"]),
    } for r in db.get_courses()]


# ---------- startup: load the database into your classes ----------
def load_from_db():
    for r in db.conn.execute("SELECT * FROM students"):
        system.students.append(Student(r["name"], r["student_id"]))
    for r in db.conn.execute("SELECT * FROM lecturers"):
        system.lecturers.append(Lecturer(r["name"], r["lecturer_id"]))
    for r in db.conn.execute("SELECT * FROM courses"):
        c = Course(r["course_name"], r["course_code"], r["capacity"])
        system.courses.append(c)
        lec = system.find_lecturer(r["lecturer_id"]) if r["lecturer_id"] else None
        if lec:
            lec.assigned_courses.append(c)
            c.lecturer = lec
        if r["day"]:
            c.day, c.start, c.end = r["day"], r["start_hour"], r["end_hour"]
            system.schedule.timetable.setdefault(c.day, {})[c.start] = c
    for r in db.conn.execute("SELECT * FROM registrations"):
        s = system.find_student(r["student_id"])
        c = system.find_course(r["course_code"])
        if s and c:
            s.registered_courses.append(c)
            c.students.append(s)
            system.registrations.append(Registration(s, c))



def seed():
    """Add demo courses only. Students and lecturers start empty."""
    with redirect_stdout(io.StringIO()):
        for name, code, cap, cr in [
            ("BSc. in Statistics", "S101", 40, 3),
            ("BSc. in Actuarial Science", "AS201", 35, 3),
            ("BSc. in Mathematics", "MH301", 30, 4),
            ("BSc. in Chemistry", "CH210", 30, 3)
        ]:
            system.add_course(name, code, cap)
            db.save_course(code, name, cr, cap)



def init():
    load_from_db()
    if not system.courses and not system.students:
        seed()


# ---------- routes ----------
@app.route("/")
def home():
    return send_from_directory(HERE, "index.html")


@app.get("/api/students")
def get_students():
    return jsonify([{"id": s.person_id, "name": s.name} for s in system.students])


@app.post("/api/students")
def post_student():
    d = body()
    if not d.get("id") or not d.get("name"):
        return fail("id and name are required")
    ok, msg = quiet(system.add_student, d["name"], d["id"])
    return jsonify({"message": msg}) if ok else fail(msg)


@app.get("/api/lecturers")
def get_lecturers():
    return jsonify([{"id": l.person_id, "name": l.name} for l in system.lecturers])


@app.post("/api/lecturers")
def post_lecturer():
    d = body()
    if not d.get("id") or not d.get("name"):
        return fail("id and name are required")
    ok, msg = quiet(system.add_lecturer, d["name"], d["id"])
    return jsonify({"message": msg}) if ok else fail(msg)


@app.get("/api/courses")
def get_courses():
    return jsonify(courses_json())


@app.post("/api/courses")
def save_course():
    d = body()
    code = str(d.get("code", "")).strip().upper()
    title = str(d.get("title", "")).strip()
    try:
        credits, capacity = int(d.get("credits")), int(d.get("capacity"))
    except (TypeError, ValueError):
        return fail("Credits and capacity must be numbers")
    if not code or not title or credits < 1 or capacity < 1:
        return fail("Fill in all fields correctly")
    course = system.find_course(code)
    if course:                                   # edit
        course.course_name, course.capacity = title, capacity
    else:                                        # add
        quiet(system.add_course, title, code, capacity)
    db.save_course(code, title, credits, capacity)
    return jsonify({"message": "Course saved"})


@app.put("/api/courses/<code>/lecturer")
def assign_lecturer(code):
    course = system.find_course(code)
    if not course:
        return fail("Course not found", 404)
    lid = body().get("lecturer_id")
    if lid:
        if course.lecturer and course.lecturer.person_id == lid:
            return jsonify({"message": "No change"})
        ok, msg = quiet(system.assign_course_to_lecturer, lid, code)
        return jsonify({"message": msg}) if ok else fail(msg)
    if course.lecturer:                          # unassign
        course.lecturer.assigned_courses.remove(course)
        course.lecturer = None
    db.assign_lecturer(code, None)
    return jsonify({"message": "Unassigned"})

@app.put("/api/courses/<code>/schedule")
def update_schedule(code):
    course = system.find_course(code)

    if not course:
        return fail("Course not found", 404)

    d = body()
    day = d.get("day")
    start = d.get("start")
    end = d.get("end")

    # Handle clearing/removing a course from the timetable
    if day is None and start is None and end is None:
        if course.day is None:
            return jsonify({"message": "Course is already unscheduled"})

        ok, msg = quiet(cod.unschedule_course, code)
        return jsonify({"message": msg}) if ok else fail(msg)

    # Validate the submitted schedule
    if not day or start is None or end is None:
        return fail("Day, start time and end time are required")

    if day not in DAYS:
        return fail("Invalid day selected")

    try:
        start = int(start)
        end = int(end)
    except (TypeError, ValueError):
        return fail("Start and end times must be numbers")

    if end <= start:
        return fail("End time must be later than start time")

    if end - start != system.schedule.CLASS_LENGTH:
        return fail("Classes must be exactly 2 hours long")

    # Schedule for the first time or move an existing course
    if course.day is None:
        ok, msg = quiet(cod.schedule_course, code, day, start)
    else:
        ok, msg = quiet(cod.reschedule_course, code, day, start)

    return jsonify({"message": msg}) if ok else fail(msg)



@app.get("/api/students/<sid>/registrations")
def student_registrations(sid):
    return jsonify([c["course_code"] for c in db.get_student_courses(sid)])


@app.post("/api/registrations")
def register():
    d = body()
    ok, msg = quiet(system.register_student_for_course, d.get("student_id"), d.get("course_code"))
    return jsonify({"message": msg}) if ok else fail(msg)


@app.delete("/api/registrations")
def drop():
    d = body()
    s, c = system.find_student(d.get("student_id")), system.find_course(d.get("course_code"))
    if not s or not c:
        return fail("Student or Course not found", 404)
    db.drop(s.person_id, c.course_code)
    if c in s.registered_courses:
        s.registered_courses.remove(c)
    if s in c.students:
        c.students.remove(s)
    system.registrations[:] = [r for r in system.registrations
                               if not (r.student is s and r.course is c)]
    return jsonify({"message": "Dropped"})


@app.get("/api/enrollment")
def enrollment():
    return jsonify({c.course_code: [{"id": r["student_id"], "name": r["name"]}
                                    for r in db.get_course_students(c.course_code)]
                    for c in system.courses})


@app.post("/api/schedule/generate")
def generate_schedule():
    system.schedule.timetable.clear()
    for c in system.courses:
        c.day = c.start = c.end = None
    db.conn.execute("UPDATE courses SET day = NULL, start_hour = NULL, end_hour = NULL")
    db.conn.commit()
    unplaced = []
    with redirect_stdout(io.StringIO()):
        for c in system.courses:
            placed = False
            for t in SLOTS:                      # spread courses across days at the same hour first
                for day in DAYS:
                    if system.schedule.add_course_to_schedule(c, day, t):
                        placed = True
                        break
                if placed:
                    break
            if not placed:
                unplaced.append(c.course_code)
    return jsonify({"unplaced": unplaced})


if __name__ == "__main__":
    init()
    # threaded=False because one SQLite connection is shared by every request
    app.run(port=5000, debug=False, threaded=False)

