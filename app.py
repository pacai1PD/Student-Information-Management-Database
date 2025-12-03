from flask import Flask, render_template, request, redirect, url_for, flash
import sqlite3, os
DB = os.path.join(os.path.dirname(__file__), 'database.db')

def get_conn():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    # 连接到数据库，无论文件是否存在
    conn = get_conn()
    cur = conn.cursor()
    
    # 检查表是否存在
    cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='Student'")
    if not cur.fetchone():
        # 表不存在，创建表结构并插入初始数据
        cur.executescript("""
            CREATE TABLE Student (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            age INTEGER,
            major TEXT
            );

            CREATE TABLE Course (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            credit INTEGER,
            teacher TEXT
            );

            CREATE TABLE Grade (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER,
            course_id INTEGER,
            score REAL,
            exam_date TEXT,
            FOREIGN KEY(student_id) REFERENCES Student(id),
            FOREIGN KEY(course_id) REFERENCES Course(id)
            );

            INSERT INTO Student (name,age,major) VALUES
            ('陈小龙',20,'Computer Science'),
            ('郑帅君',21,'Mathematics'),
            ('张椿婷',21,'Physics');

            INSERT INTO Course (name,credit,teacher) VALUES
            ('编译原理',5,'肖桐'),
            ('数据库原理',3,'李芳芳'),
            ('人工智能的数学基础',2,'栗伟');

            INSERT INTO Grade (student_id,course_id,score,exam_date) VALUES
            (1,2,95,'2025-11-30'),
            (2,1,88,'2025-11-29'),
            (3,3,76,'2025-11-30');
            """)
        conn.commit()
    conn.close()

init_db()

app = Flask(__name__)
app.secret_key = 'devkey'
# 首页
@app.route('/')
def index():
    return render_template('index.html')
# 学生列表
@app.route('/students')
def students():
    q = request.args.get('q','').strip()
    conn = get_conn()
    if q:
        students = conn.execute("SELECT * FROM Student WHERE name LIKE ? ORDER BY id", ('%'+q+'%',)).fetchall()
    else:
        students = conn.execute("SELECT * FROM Student ORDER BY id").fetchall()
    conn.close()
    return render_template('students.html', students=students, q=q)
# 添加学生
@app.route('/add_student', methods=['GET','POST'])
def add_student():
    if request.method == 'POST':
        name = request.form.get('name','').strip()
        age = request.form.get('age') or None
        major = request.form.get('major','').strip()
        if not name:
            flash('姓名为必填项')
            return redirect(url_for('add_student'))
        conn = get_conn()
        conn.execute("INSERT INTO Student (name,age,major) VALUES (?,?,?)",
                     (name, age, major))
        conn.commit()
        conn.close()
        return redirect(url_for('students'))
    return render_template('add_student.html')
# 搜索学生
@app.route('/students/search')
def search_students():
    q = request.args.get('q','').strip()
    conn = get_conn()
    if q:
        students = conn.execute("SELECT * FROM Student WHERE name LIKE ? ORDER BY id", ('%'+q+'%',)).fetchall()
    else:
        students = conn.execute("SELECT * FROM Student ORDER BY id").fetchall()
    conn.close()
    return render_template('students.html', students=students, q=q)
# 学生详情
@app.route('/student_detail')
def student_detail():
    # 从查询参数中获取id
    id = request.args.get('id')
    if not id:
        flash('缺少学生ID')
        return redirect(url_for('students'))
    
    conn = get_conn()
    student = conn.execute('SELECT * FROM Student WHERE id=?',(id,)).fetchone()
    grades = conn.execute('''SELECT Grade.id AS gid, Course.name AS course, Grade.score AS score, Grade.exam_date AS exam_date
                             FROM Grade JOIN Course ON Grade.course_id=Course.id
                             WHERE Grade.student_id=?''',(id,)).fetchall()
    all_courses = conn.execute('SELECT * FROM Course').fetchall()
    conn.close()
    if not student:
        flash('学生不存在')
        return redirect(url_for('students'))
    return render_template('student_detail.html', student=student, grades=grades, courses=all_courses)
    
@app.route('/student_detail/<int:id>')
def student_detail_redirect(id):
    return redirect(url_for('student_detail', id=id))
# 编辑学生信息
@app.route('/edit_student/<int:id>', methods=['GET','POST'])
def edit_student(id):
    conn = get_conn()
    student = conn.execute('SELECT * FROM Student WHERE id=?',(id,)).fetchone()
    if not student:
        conn.close()
        flash('学生不存在')
        return redirect(url_for('students'))
    if request.method == 'POST':
        name = request.form.get('name','').strip()
        age = request.form.get('age') or None
        major = request.form.get('major','').strip()
        if not name:
            flash('姓名为必填项')
            return redirect(url_for('edit_student', id=id))
        conn.execute('UPDATE Student SET name=?,age=?,major=? WHERE id=?',
                     (name, age, major, id))
        conn.commit()
        conn.close()
        return redirect(url_for('student_detail', id=id))
    conn.close()
    return render_template('edit_student.html', student=student)
# 删除学生
@app.route('/delete_student/<int:id>', methods=['GET', 'POST'])
def delete_student(id):
    if request.method == 'GET':
        # 显示确认页面
        conn = get_conn()
        student = conn.execute('SELECT * FROM Student WHERE id=?',(id,)).fetchone()
        conn.close()
        if not student:
            flash('学生不存在')
            return redirect(url_for('students'))
        return render_template('delete_student.html', student=student)
    
    # POST方法执行删除
    conn = get_conn()
    conn.execute('DELETE FROM Grade WHERE student_id=?',(id,))
    conn.execute('DELETE FROM Student WHERE id=?',(id,))
    conn.commit()
    conn.close()
    flash('已删除学生及其成绩')
    return redirect(url_for('students'))

# 课程列表
@app.route('/courses')
def courses():
    conn = get_conn()
    courses = conn.execute('SELECT * FROM Course ORDER BY id').fetchall()
    conn.close()
    return render_template('courses.html', courses=courses)
# 课程详情
@app.route('/courses/<int:id>')
def course_detail(id):
    conn = get_conn()
    # 查询课程基本信息
    course = conn.execute('SELECT * FROM Course WHERE id=?', (id,)).fetchone()
    if not course:
        conn.close()
        flash('课程不存在')
        return redirect(url_for('courses'))
    
    # 查询该课程的所有学生成绩
    students_scores = conn.execute('''SELECT Student.id, Student.name, Student.age, Student.major, Grade.score
                                     FROM Grade JOIN Student ON Grade.student_id=Student.id
                                     WHERE Grade.course_id=?
                                     ORDER BY Student.name''', (id,)).fetchall()
    
    conn.close()
    return render_template('course_detail.html', course=course, students_scores=students_scores)
# 添加课程
@app.route('/add_course', methods=['GET','POST'])
def add_course():
    if request.method == 'POST':
        name = request.form.get('name','').strip()
        credit = request.form.get('credit') or None
        teacher = request.form.get('teacher','').strip()
        if not name:
            flash('课程名必填')
            return redirect(url_for('add_course'))
        conn = get_conn()
        conn.execute('INSERT INTO Course (name,credit,teacher) VALUES (?,?,?)',(name,credit,teacher))
        conn.commit()
        conn.close()
        return redirect(url_for('courses'))
    return render_template('add_course.html')
# 编辑课程
@app.route('/edit_courses/<int:id>', methods=['GET','POST'])
def edit_course(id):
    conn = get_conn()
    course = conn.execute('SELECT * FROM Course WHERE id=?',(id,)).fetchone()
    if not course:
        conn.close()
        flash('课程不存在')
        return redirect(url_for('courses'))
    if request.method == 'POST':
        name = request.form.get('name','').strip()
        credit = request.form.get('credit') or None
        teacher = request.form.get('teacher','').strip()
        conn.execute('UPDATE Course SET name=?,credit=?,teacher=? WHERE id=?',(name,credit,teacher,id))
        conn.commit()
        conn.close()
        return redirect(url_for('courses'))
    conn.close()
    return render_template('edit_course.html', course=course)
# 删除课程
@app.route('/delete_course/<int:id>', methods=['GET', 'POST'])
def delete_course(id):
    conn = get_conn()
    course = conn.execute('SELECT * FROM Course WHERE id=?',(id,)).fetchone()
            
    if request.method == 'GET':
        conn.close()
        return render_template('delete_course.html', course=course)
        
    if request.method == 'POST':
        conn.execute('DELETE FROM Grade WHERE course_id=?',(id,))
        conn.execute('DELETE FROM Course WHERE id=?',(id,))
        conn.commit()
        conn.close()
        flash('已删除课程及其相关成绩')
        return redirect(url_for('courses'))

# 成绩列表
@app.route('/grades')
def grades():
    conn = get_conn()
    rows = conn.execute('''SELECT Grade.id AS id, Student.name AS student, Course.name AS course, Grade.score AS score
                           FROM Grade JOIN Student ON Grade.student_id=Student.id
                           JOIN Course ON Grade.course_id=Course.id
                           ORDER BY Grade.id''').fetchall()
    # 查询学生和课程数据用于下拉列表
    students = conn.execute('SELECT * FROM Student').fetchall()
    courses = conn.execute('SELECT * FROM Course').fetchall()
    conn.close()
    return render_template('grades.html', grades=rows, students=students, courses=courses)
# 添加成绩
@app.route('/add_grade', methods=['GET','POST'])
def add_grade():
    conn = get_conn()
    students = conn.execute('SELECT * FROM Student').fetchall()
    courses = conn.execute('SELECT * FROM Course').fetchall()
    if request.method == 'POST':
        student_id = request.form.get('student_id')
        course_id = request.form.get('course_id')
        score = request.form.get('score') or None
        conn.execute('INSERT INTO Grade (student_id,course_id,score) VALUES (?,?,?)',
                     (student_id, course_id, score))
        conn.commit()
        conn.close()
        return redirect(url_for('grades'))
    conn.close()
    return render_template('add_grade.html', students=students, courses=courses)
# 编辑成绩
@app.route('/edit_grades/<int:id>', methods=['GET','POST'])
def edit_grade(id):
    conn = get_conn()
    grade = conn.execute('SELECT * FROM Grade WHERE id=?',(id,)).fetchone()
    students = conn.execute('SELECT * FROM Student').fetchall()
    courses = conn.execute('SELECT * FROM Course').fetchall()
    if not grade:
        conn.close()
        flash('成绩不存在')
        return redirect(url_for('grades'))
    if request.method == 'POST':
        student_id = request.form.get('student_id')
        course_id = request.form.get('course_id')
        score = request.form.get('score') or None
        conn.execute('UPDATE Grade SET student_id=?,course_id=?,score=? WHERE id=?',
                     (student_id, course_id, score, id))
        conn.commit()
        conn.close()
        return redirect(url_for('grades'))
    conn.close()
    return render_template('edit_grade.html', grade=grade, students=students, courses=courses)
# 删除成绩
@app.route('/delete_grades/<int:id>', methods=['GET', 'POST'])
def delete_grade(id):
    conn = get_conn()
    grade = conn.execute('''SELECT Grade.id, Student.name AS student, Course.name AS course, Grade.score, Grade.exam_date
                          FROM Grade JOIN Student ON Grade.student_id=Student.id
                          JOIN Course ON Grade.course_id=Course.id
                          WHERE Grade.id=?''',(id,)).fetchone()
                          
    if request.method == 'GET':
        conn.close()
        return render_template('delete_grade.html', grade=grade)
    
    if request.method == 'POST':
        conn.execute('DELETE FROM Grade WHERE id=?',(id,))
        conn.commit()
        conn.close()
        flash('成绩已删除')
        return redirect(url_for('grades'))

# 统计分析
@app.route('/stats')
def stats():
    conn = get_conn()
    # 学生总数
    total_students = conn.execute("SELECT COUNT(*) FROM Student").fetchone()[0]
    # 课程总数
    total_courses = conn.execute("SELECT COUNT(*) FROM Course").fetchone()[0]
    # 每门课程的平均成绩
    course_avgs = conn.execute("""
        SELECT Course.id, Course.name, AVG(Grade.score) AS avg_score
        FROM Course
        LEFT JOIN Grade ON Course.id = Grade.course_id
        GROUP BY Course.id
        ORDER BY Course.id;
    """).fetchall()
    conn.close()
    return render_template("stats.html",
                           total_students=total_students,
                           total_courses=total_courses,
                           course_avgs=course_avgs)

if __name__ == '__main__':
    app.run(debug=True)