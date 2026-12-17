from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask import render_template
from flask import Flask, render_template, request, redirect, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
import os
from werkzeug.utils import secure_filename
from sqlalchemy import func




app=Flask(__name__)
app.config['SECRET_KEY']="students123"
app.config['SQLALCHEMY_DATABASE_URI'] = "sqlite:///students.db"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

UPLOAD_FOLDER = "static/uploads"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER


class User(db.Model):
    id = db.Column(db.Integer,primary_key=True)
    username=db.Column(db.String(100),nullable=False)
    email=db.Column(db.String(100),unique=True,nullable=False)
    password=db.Column(db.String(200),nullable=False)
class Students(db.Model):
    id = db.Column(db.Integer,primary_key=True)
    roll_number = db.Column(db.String(20),unique=True)
    name = db.Column(db.String(100))
    branch = db.Column(db.String(50))
    semester = db.Column(db.String(20))
    phone = db.Column(db.String(15))
    email = db.Column(db.String(100))
    marks = db.Column(db.Float)
    attendance = db.Column(db.Float)
    photo = db.Column(db.String(200))

    status = db.Column(db.String(20))
    total_fee = db.Column(db.Float)
    paid_fee = db.Column(db.Float)
    due_fee = db.Column(db.Float)
    fee_status = db.Column(db.String(20))
        
delete route

class Attendance(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, nullable=False)
    day = db.Column(db.Date, nullable=False)
    present = db.Column(db.Boolean, nullable=False)

def update_fees(s):
    s.total_fee = s.total_fee or 0
    s.paid_fee = s.paid_fee or 0
    s.due_fee = max(s.total_fee - s.paid_fee, 0)
    s.fee_status = "Paid" if s.due_fee == 0 else "Pending"

def update_attendance(s):
    q = Attendance.query.filter_by(student_id=s.id)
    total = q.count()
    present = q.filter_by(present=True).count()
    s.attendance = round(present * 100 / total, 1) if total else 0

#home route

@app.route('/')
def home():
    return render_template("home.html")


#signup route

@app.route('/signup', methods=['GET', 'POST'])
def signup():

    if request.method == 'POST':

        username = request.form['username']
        email = request.form['email']
        password = request.form['password']

        user = User.query.filter_by(email=email).first()

        if user:
            flash("Email already exists!", "danger")
            return redirect('/signup')

        hashed_password = generate_password_hash(password)

        new_user = User(
            username=username,
            email=email,
            password=hashed_password
        )

        db.session.add(new_user)
        db.session.commit()

        flash("Account Created Successfully!", "success")

        return redirect('/login')

    return render_template('signup.html')


#login route

@app.route('/login', methods=['GET', 'POST'])
def login():

    if request.method == 'POST':

        email = request.form['email']
        password = request.form['password']

        user = User.query.filter_by(email=email).first()

        if user and check_password_hash(user.password, password):

            session['user_id'] = user.id
            session['username'] = user.username

            flash("Login Successful!", "success")

            return redirect('/dashboard')

        flash("Invalid Email or Password", "danger")

    return render_template('login.html')


# Dashboard route

@app.route('/dashboard')
def dashboard():

    if 'user_id' not in session:
        return redirect('/login')

    total_students = Students.query.count()
    total_branches = db.session.query(Students.branch).distinct().count()
    topper = Students.query.order_by(Students.marks.desc()).first()

    avg_attendance = db.session.query(db.func.avg(Students.attendance)).scalar()

    recent_students = Students.query.order_by(Students.id.desc()).limit(5).all()


    total_fee = db.session.query(func.sum(Students.total_fee)).scalar() or 0
    paid_fee = db.session.query(func.sum(Students.paid_fee)).scalar() or 0
    due_fee = db.session.query(func.sum(Students.due_fee)).scalar() or 0
    paid_students = Students.query.filter_by(fee_status="Paid").count()
    pending_students = Students.query.filter_by(fee_status="Pending").count()

    return render_template(
        'dashboard.html',
        username=session['username'],
        total_students= total_students,
        total_branches=total_branches,
        topper=topper,
        avg_attendance=round(avg_attendance or 0, 2),
        recent_students=recent_students,

        total_fee=total_fee,
        paid_fee=paid_fee,
        due_fee=due_fee,
        paid_students=paid_students,
        pending_students=pending_students
    )



# logout route

@app.route('/logout')
def logout():

    session.clear()

    flash("Logged Out Successfully!", "success")

    return redirect('/login')





# add student route

@app.route('/add_student', methods=['GET', 'POST'])
def add_student():

    if 'user_id' not in session:
        return redirect('/login')

    if request.method == 'POST':

        photo = request.files['photo']
        total_fee = float(request.form['total_fee'])
        paid_fee = float(request.form['paid_fee'])
        due_fee = total_fee - paid_fee
        fee_status = "Paid" if due_fee == 0 else "Pending"


        filename = ""

        if photo and photo.filename != "":
            filename = secure_filename(photo.filename)
            photo.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))

        total_students = Students(

            roll_number=request.form['roll_number'],
            name=request.form['name'],
            branch=request.form['branch'],
            semester=request.form['semester'],
            phone=request.form['phone'],
            email=request.form['email'],
            marks=float(request.form['marks']),
            attendance=float(request.form['attendance']),
            status=request.form['status'],
            photo=filename,

            total_fee=total_fee,
            paid_fee=paid_fee,
            due_fee=due_fee,
            fee_status=fee_status
        )

        db.session.add(total_students)
        db.session.commit()

        flash("Student Added Successfully!", "success")

        return redirect('/view_students')

    return render_template("add_student.html")

#view student

@app.route('/view_students')
def view_students():

    if 'user_id' not in session:
        return redirect('/login')

    students = Students.query.all()

    return render_template(
        'view_students.html',
        students=students
    )


#update student

@app.route('/update_student/<int:id>', methods=['GET', 'POST'])
def update_student(id):

    if 'user_id' not in session:
        return redirect('/login')

    total_students = Students.query.get_or_404(id)

    if request.method == 'POST':

        total_students.roll_number = request.form['roll_number']
        total_students.name = request.form['name']
        total_students.branch = request.form['branch']
        total_students.semester = request.form['semester']
        total_students.phone = request.form['phone']
        total_students.email = request.form['email']
        total_students.marks = float(request.form['marks'])
        total_students.attendance = float(request.form['attendance'])

        photo = request.files['photo']

        if photo and photo.filename != "":
            filename = secure_filename(photo.filename)
            photo.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            total_students.photo = filename

        total_students.status = request.form['status']
        total_students.total_fee = float(request.form['total_fee'])
        total_students.paid_fee = float(request.form['paid_fee'])
        total_students.due_fee = total_students.total_fee - total_students.paid_fee
        total_students.fee_status = "Paid" if total_students.due_fee == 0 else "Pending"


        db.session.commit()

        flash("Student Updated Successfully!", "success")

        return redirect('/view_students')

    return render_template(
    "update_student.html",
    student=total_students
)


#delete student

@app.route('/delete_student/<int:id>')
def delete_student(id):

    if 'user_id' not in session:
        return redirect('/login')

    total_students = Students.query.get_or_404(id)

    db.session.delete(total_students)
    db.session.commit()

    flash("Student Deleted Successfully!", "success")

    return redirect('/view_students')


#search student

@app.route('/search_students', methods=['GET', 'POST'])
def search_students():

    if 'user_id' not in session:
        return redirect('/login')

    students = []

    if request.method == 'POST':

        keyword = request.form['keyword']

        students = Students.query.filter(
            (Students.roll_number.contains(keyword)) |
            (Students.name.contains(keyword)) |
            (Students.branch.contains(keyword)) |
            (Students.status.contains(keyword))
        ).all()

    return render_template(
        "search_students.html",
        students=students
    )



@app.route('/student/<int:id>')
def student_profile(id):

    student = Students.query.get_or_404(id)

    return render_template(
        'student_profile.html',
        student=student
    )

    
    return render_template(
        "search_students.html",
        students=students
    )

   
with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(debug=True)

            

