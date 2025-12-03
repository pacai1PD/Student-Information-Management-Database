CREATE TABLE Student (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    age INTEGER,
    major TEXT
);

CREATE TABLE Course (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    credit INTEGER
);

CREATE TABLE Grade (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER,
    course_id INTEGER,
    score REAL,
    FOREIGN KEY(student_id) REFERENCES Student(id),
    FOREIGN KEY(course_id) REFERENCES Course(id)
);