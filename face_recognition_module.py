import cv2
import numpy as np
import os
import pickle
import base64
from datetime import datetime
from PIL import Image
import io

class FaceRecognition:
    def __init__(self):
        # Load Haar Cascade for face detection
        self.face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')

        # Initialize LBPH face recognizer (Local Binary Patterns Histograms)
        self.recognizer = cv2.face.LBPHFaceRecognizer_create()

        # Face encodings storage
        self.known_face_encodings = []
        self.known_face_names = []
        self.known_student_ids = []

        # Load existing face data
        self.load_face_data()

    def load_face_data(self):
        """Load face encodings and names from database or pickle files"""
        try:
            # Try to load from pickle file first (for faster loading)
            if os.path.exists('face_data.pkl'):
                with open('face_data.pkl', 'rb') as f:
                    data = pickle.load(f)
                    self.known_face_encodings = data['encodings']
                    self.known_face_names = data['names']
                    self.known_student_ids = data['ids']
                    print(f"Loaded {len(self.known_face_names)} face encodings")
            else:
                print("No face data file found. Please register students first.")
        except Exception as e:
            print(f"Error loading face data: {e}")

    def save_face_data(self):
        """Save face encodings to pickle file"""
        data = {
            'encodings': self.known_face_encodings,
            'names': self.known_face_names,
            'ids': self.known_student_ids
        }
        with open('face_data.pkl', 'wb') as f:
            pickle.dump(data, f)

    def detect_faces(self, frame):
        """Detect faces in a frame using Haar Cascade"""
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = self.face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(30, 30))
        return faces

    def extract_face_encoding(self, frame, face_rect):
        """Extract face encoding from detected face"""
        x, y, w, h = face_rect
        face_roi = frame[y:y+h, x:x+w]
        face_roi_gray = cv2.cvtColor(face_roi, cv2.COLOR_BGR2GRAY)

        # Resize to standard size for LBPH
        face_roi_resized = cv2.resize(face_roi_gray, (100, 100))

        # Simple encoding using histogram
        hist = cv2.calcHist([face_roi_resized], [0], None, [256], [0, 256])
        hist = cv2.normalize(hist, hist).flatten()

        return hist

    def register_student_face(self, student_id, name, frame):
        """Register a student's face"""
        faces = self.detect_faces(frame)

        if len(faces) == 0:
            return False, "No face detected"

        if len(faces) > 1:
            return False, "Multiple faces detected. Please ensure only one face is visible"

        # Extract face encoding
        face_encoding = self.extract_face_encoding(frame, faces[0])

        # Add to known faces
        self.known_face_encodings.append(face_encoding)
        self.known_face_names.append(name)
        self.known_student_ids.append(student_id)

        # Save to file
        self.save_face_data()

        return True, "Face registered successfully"

    def recognize_face(self, frame):
        """Recognize faces in the frame"""
        faces = self.detect_faces(frame)
        recognized_students = []

        for (x, y, w, h) in faces:
            face_encoding = self.extract_face_encoding(frame, faces[0])

            # Find best match
            if len(self.known_face_encodings) > 0:
                distances = []
                for known_encoding in self.known_face_encodings:
                    # Calculate similarity using histogram correlation
                    similarity = cv2.compareHist(face_encoding, known_encoding, cv2.HISTCMP_CORREL)
                    distances.append(similarity)

                # Find best match
                best_match_idx = np.argmax(distances)
                confidence = distances[best_match_idx]

                # Threshold for recognition (adjust as needed)
                if confidence > 0.7:  # 70% confidence threshold
                    student_id = self.known_student_ids[best_match_idx]
                    name = self.known_face_names[best_match_idx]
                    recognized_students.append({
                        'student_id': student_id,
                        'name': name,
                        'confidence': confidence,
                        'location': (x, y, w, h)
                    })

        return recognized_students

    def draw_faces(self, frame, recognized_students):
        """Draw rectangles and labels on detected faces"""
        for student in recognized_students:
            x, y, w, h = student['location']
            name = student['name']
            confidence = student['confidence']

            # Draw rectangle
            cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 255, 0), 2)

            # Draw label
            label = f"{name} ({confidence:.2f})"
            cv2.putText(frame, label, (x, y-10), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 0), 2)

        return frame

    def capture_and_save_image(self, student_id, frame):
        """Capture and save student's face image"""
        if not os.path.exists('student_images'):
            os.makedirs('student_images')

        filename = f"student_images/{student_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
        cv2.imwrite(filename, frame)
        return filename

    def decode_base64_image(self, base64_string):
        """Decode base64 string to OpenCV image"""
        try:
            # Remove data URL prefix if present
            if ',' in base64_string:
                base64_string = base64_string.split(',')[1]

            # Decode base64
            image_data = base64.b64decode(base64_string)
            image = Image.open(io.BytesIO(image_data))

            # Convert PIL to OpenCV format
            opencv_image = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)
            return opencv_image
        except Exception as e:
            print(f"Error decoding base64 image: {e}")
            return None
