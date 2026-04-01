import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import cv2
from PIL import Image, ImageTk
import threading
import time
from datetime import datetime, date
import pandas as pd
import os

from database import DatabaseManager
from face_recognition_module import FaceRecognition

class FaceRecognitionAttendance:
    def __init__(self, root):
        self.root = root
        self.root.title("Face Recognition Attendance System")
        self.root.geometry("1200x800")

        # Initialize components
        self.db = DatabaseManager()
        self.face_recognizer = FaceRecognition()

        # Camera variables
        self.cap = None
        self.camera_running = False
        self.current_frame = None

        # Create GUI
        self.create_widgets()

    def create_widgets(self):
        """Create the main GUI widgets"""
        # Create notebook for tabs
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill='both', expand=True, padx=10, pady=10)

        # Create tabs
        self.create_registration_tab()
        self.create_attendance_tab()
        self.create_reports_tab()
        self.create_settings_tab()

    def create_registration_tab(self):
        """Create student registration tab"""
        reg_frame = ttk.Frame(self.notebook)
        self.notebook.add(reg_frame, text="Student Registration")

        # Left panel - Form
        form_frame = ttk.LabelFrame(reg_frame, text="Student Information", padding=10)
        form_frame.pack(side=tk.LEFT, fill=tk.Y, padx=10, pady=10)

        # Student ID
        ttk.Label(form_frame, text="Student ID:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.student_id_var = tk.StringVar()
        ttk.Entry(form_frame, textvariable=self.student_id_var).grid(row=0, column=1, pady=5)

        # Student Name
        ttk.Label(form_frame, text="Name:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.student_name_var = tk.StringVar()
        ttk.Entry(form_frame, textvariable=self.student_name_var).grid(row=1, column=1, pady=5)

        # Buttons
        button_frame = ttk.Frame(form_frame)
        button_frame.grid(row=2, column=0, columnspan=2, pady=10)

        ttk.Button(button_frame, text="Start Camera", command=self.start_camera_registration).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Capture & Register", command=self.register_student).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Stop Camera", command=self.stop_camera).pack(side=tk.LEFT, padx=5)

        # Right panel - Camera feed
        camera_frame = ttk.LabelFrame(reg_frame, text="Camera Feed", padding=10)
        camera_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=10, pady=10)

        self.camera_label_reg = ttk.Label(camera_frame)
        self.camera_label_reg.pack(fill=tk.BOTH, expand=True)

    def create_attendance_tab(self):
        """Create attendance marking tab"""
        att_frame = ttk.Frame(self.notebook)
        self.notebook.add(att_frame, text="Mark Attendance")

        # Camera feed
        camera_frame = ttk.LabelFrame(att_frame, text="Live Camera Feed", padding=10)
        camera_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        self.camera_label_att = ttk.Label(camera_frame)
        self.camera_label_att.pack(fill=tk.BOTH, expand=True)

        # Control buttons
        control_frame = ttk.Frame(att_frame)
        control_frame.pack(fill=tk.X, padx=10, pady=5)

        ttk.Button(control_frame, text="Start Attendance", command=self.start_attendance).pack(side=tk.LEFT, padx=5)
        ttk.Button(control_frame, text="Stop Camera", command=self.stop_camera).pack(side=tk.LEFT, padx=5)

        # Status label
        self.status_var = tk.StringVar()
        self.status_var.set("Ready to start attendance")
        ttk.Label(att_frame, textvariable=self.status_var, font=("Arial", 12)).pack(pady=5)

    def create_reports_tab(self):
        """Create reports tab"""
        rep_frame = ttk.Frame(self.notebook)
        self.notebook.add(rep_frame, text="Reports")

        # Date selection
        date_frame = ttk.Frame(rep_frame)
        date_frame.pack(fill=tk.X, padx=10, pady=10)

        ttk.Label(date_frame, text="Select Date:").pack(side=tk.LEFT)
        self.report_date_var = tk.StringVar()
        self.report_date_var.set(str(date.today()))
        ttk.Entry(date_frame, textvariable=self.report_date_var).pack(side=tk.LEFT, padx=5)
        ttk.Button(date_frame, text="Generate Daily Report", command=self.generate_daily_report).pack(side=tk.LEFT, padx=5)
        ttk.Button(date_frame, text="Export to CSV", command=self.export_to_csv).pack(side=tk.LEFT, padx=5)

        # Report display
        report_frame = ttk.LabelFrame(rep_frame, text="Attendance Report", padding=10)
        report_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Treeview for report
        columns = ("Student ID", "Name", "Time", "Confidence")
        self.report_tree = ttk.Treeview(report_frame, columns=columns, show="headings")

        for col in columns:
            self.report_tree.heading(col, text=col)
            self.report_tree.column(col, width=150)

        scrollbar = ttk.Scrollbar(report_frame, orient=tk.VERTICAL, command=self.report_tree.yview)
        self.report_tree.configure(yscrollcommand=scrollbar.set)

        self.report_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

    def create_settings_tab(self):
        """Create settings tab"""
        set_frame = ttk.Frame(self.notebook)
        self.notebook.add(set_frame, text="Settings")

        # Settings options
        ttk.Label(set_frame, text="Face Recognition Settings", font=("Arial", 14)).pack(pady=10)

        # Confidence threshold
        ttk.Label(set_frame, text="Confidence Threshold:").pack(anchor=tk.W, padx=20)
        self.confidence_var = tk.DoubleVar(value=0.7)
        ttk.Scale(set_frame, from_=0.1, to=1.0, variable=self.confidence_var, orient=tk.HORIZONTAL).pack(fill=tk.X, padx=20, pady=5)

        # Buttons
        button_frame = ttk.Frame(set_frame)
        button_frame.pack(pady=20)

        ttk.Button(button_frame, text="Save Settings", command=self.save_settings).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Reset Database", command=self.reset_database).pack(side=tk.LEFT, padx=5)

    def start_camera_registration(self):
        """Start camera for registration"""
        if self.cap is None:
            self.cap = cv2.VideoCapture(0)
            if not self.cap.isOpened():
                messagebox.showerror("Error", "Could not open camera")
                return

        self.camera_running = True
        self.update_camera_feed_registration()

    def start_attendance(self):
        """Start attendance marking"""
        if self.cap is None:
            self.cap = cv2.VideoCapture(0)
            if not self.cap.isOpened():
                messagebox.showerror("Error", "Could not open camera")
                return

        self.camera_running = True
        self.update_camera_feed_attendance()

    def update_camera_feed_registration(self):
        """Update camera feed for registration"""
        if self.camera_running and self.cap:
            ret, frame = self.cap.read()
            if ret:
                # Flip frame horizontally for mirror effect
                frame = cv2.flip(frame, 1)

                # Detect faces and draw rectangles
                faces = self.face_recognizer.detect_faces(frame)
                for (x, y, w, h) in faces:
                    cv2.rectangle(frame, (x, y), (x+w, y+h), (255, 0, 0), 2)

                # Convert to PIL Image for Tkinter
                frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                img = Image.fromarray(frame_rgb)
                img.thumbnail((640, 480))
                imgtk = ImageTk.PhotoImage(image=img)

                self.camera_label_reg.imgtk = imgtk
                self.camera_label_reg.configure(image=imgtk)

            self.root.after(10, self.update_camera_feed_registration)

    def update_camera_feed_attendance(self):
        """Update camera feed for attendance"""
        if self.camera_running and self.cap:
            ret, frame = self.cap.read()
            if ret:
                # Flip frame horizontally
                frame = cv2.flip(frame, 1)

                # Recognize faces
                recognized_students = self.face_recognizer.recognize_face(frame)

                # Mark attendance for recognized students
                for student in recognized_students:
                    if self.db.mark_attendance(student['student_id'], student['name'], student['confidence']):
                        self.status_var.set(f"Attendance marked for {student['name']}")
                    else:
                        self.status_var.set(f"Attendance already marked for {student['name']}")

                # Draw faces on frame
                frame = self.face_recognizer.draw_faces(frame, recognized_students)

                # Convert to PIL Image
                frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                img = Image.fromarray(frame_rgb)
                img.thumbnail((640, 480))
                imgtk = ImageTk.PhotoImage(image=img)

                self.camera_label_att.imgtk = imgtk
                self.camera_label_att.configure(image=imgtk)

            self.root.after(100, self.update_camera_feed_attendance)  # Slower update for attendance

    def register_student(self):
        """Register a new student"""
        student_id = self.student_id_var.get().strip()
        name = self.student_name_var.get().strip()

        if not student_id or not name:
            messagebox.showerror("Error", "Please enter both Student ID and Name")
            return

        if not self.cap or not self.camera_running:
            messagebox.showerror("Error", "Please start the camera first")
            return

        # Capture current frame
        ret, frame = self.cap.read()
        if not ret:
            messagebox.showerror("Error", "Could not capture image")
            return

        # Register face
        success, message = self.face_recognizer.register_student_face(student_id, name, frame)

        if success:
            # Add to database
            self.db.add_student(student_id, name)

            # Save image
            self.face_recognizer.capture_and_save_image(student_id, frame)

            messagebox.showinfo("Success", f"Student {name} registered successfully!")
            self.student_id_var.set("")
            self.student_name_var.set("")
        else:
            messagebox.showerror("Error", message)

    def stop_camera(self):
        """Stop camera feed"""
        self.camera_running = False
        if self.cap:
            self.cap.release()
            self.cap = None

    def generate_daily_report(self):
        """Generate daily attendance report"""
        try:
            report_date = self.report_date_var.get()
            records = self.db.get_daily_report(report_date)

            # Clear existing items
            for item in self.report_tree.get_children():
                self.report_tree.delete(item)

            # Add new records
            for record in records:
                self.report_tree.insert("", tk.END, values=record)

        except Exception as e:
            messagebox.showerror("Error", f"Could not generate report: {e}")

    def export_to_csv(self):
        """Export attendance report to CSV"""
        try:
            filename = filedialog.asksaveasfilename(
                defaultextension=".csv",
                filetypes=[("CSV files", "*.csv"), ("All files", "*.*")]
            )

            if filename:
                report_date = self.report_date_var.get()
                records = self.db.get_daily_report(report_date)

                if records:
                    df = pd.DataFrame(records, columns=["Student ID", "Name", "Time", "Confidence"])
                    df.to_csv(filename, index=False)
                    messagebox.showinfo("Success", f"Report exported to {filename}")
                else:
                    messagebox.showwarning("Warning", "No attendance records found for selected date")

        except Exception as e:
            messagebox.showerror("Error", f"Could not export report: {e}")

    def save_settings(self):
        """Save application settings"""
        # For now, just show a message
        messagebox.showinfo("Settings", "Settings saved successfully!")

    def reset_database(self):
        """Reset the database (with confirmation)"""
        if messagebox.askyesno("Confirm", "Are you sure you want to reset the database? This will delete all data."):
            try:
                # Remove database file
                if os.path.exists('attendance.db'):
                    os.remove('attendance.db')

                # Remove face data file
                if os.path.exists('face_data.pkl'):
                    os.remove('face_data.pkl')

                # Remove student images
                if os.path.exists('student_images'):
                    import shutil
                    shutil.rmtree('student_images')
                    os.makedirs('student_images')

                # Reinitialize database
                self.db = DatabaseManager()
                self.face_recognizer = FaceRecognition()

                messagebox.showinfo("Success", "Database reset successfully!")

            except Exception as e:
                messagebox.showerror("Error", f"Could not reset database: {e}")

    def on_closing(self):
        """Handle application closing"""
        self.stop_camera()
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = FaceRecognitionAttendance(root)
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop()
