-- Synthetic four-table sample. Never substitute a live or backed-up database.
CREATE TABLE courses (id INTEGER PRIMARY KEY, course_code TEXT NOT NULL, course_name TEXT NOT NULL);
CREATE TABLE semesters (id INTEGER PRIMARY KEY, term TEXT NOT NULL, year INTEGER NOT NULL);
CREATE TABLE reviews (
    id INTEGER PRIMARY KEY,
    course_id INTEGER NOT NULL REFERENCES courses(id),
    semester_id INTEGER NOT NULL REFERENCES semesters(id),
    professor TEXT NOT NULL,
    difficulty_rating INTEGER NOT NULL,
    overall_rating INTEGER NOT NULL,
    workload_hours INTEGER NOT NULL,
    would_recommend INTEGER NOT NULL
);
CREATE TABLE course_stats (course_id INTEGER PRIMARY KEY REFERENCES courses(id));

INSERT INTO courses VALUES (1, 'DEMO101', 'Fictional course');
INSERT INTO semesters VALUES (1, 'Fall', 2026);
INSERT INTO reviews VALUES (1, 1, 1, 'Synthetic instructor', 3, 4, 5, 1);
INSERT INTO course_stats VALUES (1);
