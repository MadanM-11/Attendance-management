from flask import Flask, render_template, request, jsonify, redirect, url_for, session, flash
import os
from database import DatabaseManager
from face_recognition_module import FaceRecognition
import json
from datetime import datetime, date
from functools import wraps

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-here'

# Initialize components
db = DatabaseManager()
face_recognizer = FaceRecognition()

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def faculty_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session or session.get('role') != 'faculty':
            flash('Access denied. Faculty privileges required.', 'error')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated_function

@app.route('/')
def index():
    """Main page - direct access for students to mark attendance"""
    return redirect(url_for('attendance'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Login page"""
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()

        if not username or not password:
            flash('Please enter both username and password.', 'error')
            return render_template('login.html')

        user = db.authenticate_user(username, password)
        if user:
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['role'] = user['role']
            session['name'] = user['name']
            session['student_id'] = user['student_id']
            flash(f'Welcome back, {user["name"]}!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password.', 'error')

    return render_template('login.html')

@app.route('/logout')
def logout():
    """Logout user"""
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('login'))

@app.route('/demo_student')
def demo_student():
    """Demo student access - bypass login"""
    session['user_id'] = 'demo'
    session['username'] = 'demo_student'
    session['role'] = 'student'
    session['name'] = 'Demo Student'
    session['student_id'] = 'DEMO001'
    flash('Entered demo mode as student.', 'info')
    return redirect(url_for('dashboard'))

@app.route('/dashboard')
@login_required
def dashboard():
    """Dashboard page based on user role"""
    user_role = session.get('role')
    user_name = session.get('name')

    if user_role == 'faculty':
        return render_template('faculty_dashboard.html', name=user_name)
    else:
        return render_template('student_dashboard.html', name=user_name, student_id=session.get('student_id'))

@app.route('/register')
@login_required
@faculty_required
def register():
    """Student registration page"""
    return render_template('register.html')

@app.route('/attendance')
def attendance():
    """Attendance marking page - direct access for students"""
    return render_template('attendance.html')

@app.route('/reports')
def reports():
    """Reports page - direct access for students"""
    return render_template('reports.html')

@app.route('/settings')
@login_required
@faculty_required
def settings():
    """Settings page"""
    return render_template('settings.html')

@app.route('/student/profile')
@login_required
def student_profile():
    """Student profile page"""
    if session.get('role') != 'student':
        return redirect(url_for('dashboard'))

    student_id = session.get('student_id')
    # Get student's attendance history
    history = db.get_student_attendance_history(student_id)

    return render_template('student_profile.html', history=history)

@app.route('/api/register_student', methods=['POST'])
@login_required
@faculty_required
def api_register_student():
    """API endpoint for registering a student"""
    try:
        data = request.get_json()
        student_id = data.get('student_id', '').strip()
        name = data.get('name', '').strip()
        password = data.get('password', '').strip()
        image_data = data.get('image')

        if not student_id or not name or not password or not image_data:
            return jsonify({'success': False, 'message': 'Missing required fields'})

        # Decode base64 image
        frame = face_recognizer.decode_base64_image(image_data)
        if frame is None:
            return jsonify({'success': False, 'message': 'Invalid image data'})

        # Register face
        success, message = face_recognizer.register_student_face(student_id, name, frame)

        if success:
            # Add to database
            db.add_student(student_id, name)

            # Create student user account
            db.create_student_user(student_id, name, password)

            # Save image
            face_recognizer.capture_and_save_image(student_id, frame)

        return jsonify({'success': success, 'message': message})

    except Exception as e:
        return jsonify({'success': False, 'message': f'Error: {str(e)}'})

@app.route('/api/mark_attendance', methods=['POST'])
def api_mark_attendance():
    """API endpoint for marking attendance - direct access for students"""
    try:
        data = request.get_json()
        image_data = data.get('image')

        if not image_data:
            return jsonify({'success': False, 'message': 'No image provided'})

        # Decode base64 image
        frame = face_recognizer.decode_base64_image(image_data)
        if frame is None:
            return jsonify({'success': False, 'message': 'Invalid image data'})

        # Recognize faces
        recognized_students = face_recognizer.recognize_face(frame)

        results = []
        for student in recognized_students:
            # Mark attendance
            marked = db.mark_attendance(
                student['student_id'],
                student['name'],
                student['confidence']
            )
            results.append({
                'student_id': student['student_id'],
                'name': student['name'],
                'confidence': student['confidence'],
                'marked': marked
            })

        return jsonify({'success': True, 'results': results})

    except Exception as e:
        return jsonify({'success': False, 'message': f'Error: {str(e)}'})

@app.route('/api/get_daily_report', methods=['GET'])
def api_get_daily_report():
    """API endpoint for getting daily attendance report - direct access for students"""
    try:
        report_date = request.args.get('date', str(date.today()))
        records = db.get_daily_report(report_date)

        # Convert to dict format for JSON
        report_data = []
        for record in records:
            report_data.append({
                'student_id': record[0],
                'name': record[1],
                'time': record[2],
                'confidence': record[3]
            })

        return jsonify({'success': True, 'data': report_data})

    except Exception as e:
        return jsonify({'success': False, 'message': f'Error: {str(e)}'})

@app.route('/api/export_csv', methods=['GET'])
def api_export_csv():
    """API endpoint for exporting CSV report - direct access for students"""
    try:
        import pandas as pd
        report_date = request.args.get('date', str(date.today()))
        records = db.get_daily_report(report_date)

        if not records:
            return jsonify({'success': False, 'message': 'No records found'})

        # Create DataFrame and CSV
        df = pd.DataFrame(records, columns=["Student ID", "Name", "Time", "Confidence"])
        csv_data = df.to_csv(index=False)

        return jsonify({'success': True, 'csv': csv_data})

    except Exception as e:
        return jsonify({'success': False, 'message': f'Error: {str(e)}'})

@app.route('/api/reset_database', methods=['POST'])
@login_required
@faculty_required
def api_reset_database():
    """API endpoint for resetting database"""
    try:
        import shutil

        # Remove database file
        if os.path.exists('attendance.db'):
            os.remove('attendance.db')

        # Remove face data file
        if os.path.exists('face_data.pkl'):
            os.remove('face_data.pkl')

        # Remove student images
        if os.path.exists('student_images'):
            shutil.rmtree('student_images')
            os.makedirs('student_images')

        # Reinitialize
        global db, face_recognizer
        db = DatabaseManager()
        face_recognizer = FaceRecognition()

        return jsonify({'success': True, 'message': 'Database reset successfully'})

    except Exception as e:
        return jsonify({'success': False, 'message': f'Error: {str(e)}'})

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)