// Vercel Client-Side Face Recognition with face-api.js + localStorage
// No server dependencies - works 100% on Vercel static hosting

class AttendanceSystem {
  constructor() {
    this.students = JSON.parse(localStorage.getItem('students')) || {};
    this.attendanceRecords = JSON.parse(localStorage.getItem('attendance')) || {};
    this.video = document.getElementById('video');
    this.canvas = document.getElementById('canvas');
    this.resultsDiv = document.getElementById('results');
    this.recognizedFaces = [];
  }

  async init() {
    await this.loadFaceApi();
    await faceapi.nets.tinyFaceDetector.load('/static/js/models');
    await faceapi.nets.faceRecognitionNet.load('/static/js/models');
    await faceapi.nets.faceLandmark68Net.load('/static/js/models');
    this.setupCamera();
  }

  async loadFaceApi() {
    // Load face-api.js models (host on Vercel static)
    const MODEL_URL = '/static/js/models';
    await Promise.all([
      faceapi.nets.tinyFaceDetector.load(MODEL_URL),
      faceapi.nets.faceLandmark68Net.load(MODEL_URL),
      faceapi.nets.faceRecognitionNet.load(MODEL_URL)
    ]);
  }

  setupCamera() {
    navigator.mediaDevices.getUserMedia({ video: {} })
      .then(stream => {
        this.video.srcObject = stream;
        this.video.play();
        requestAnimationFrame(this.onFrame.bind(this));
      })
      .catch(err => console.error('Camera error:', err));
  }

  async onFrame() {
    if (this.video.readyState === this.video.video.readyState.HAVE_ENOUGH_DATA) {
      const detections = await faceapi.detectAllFaces(this.video, new faceapi.TinyFaceDetectorOptions())
        .withFaceLandmarks()
        .withFaceDescriptors();

      if (detections.length > 0) {
        const resizedDetections = faceapi.resizeResults(detections, this.canvas);
        faceapi.draw.drawDetections(this.canvas, resizedDetections);
        
        // Match against known students
        const match = this.matchFace(detections[0].descriptor);
        if (match) {
          this.markAttendance(match.studentId, match.name, match.confidence);
        }
      }
    }
    requestAnimationFrame(this.onFrame.bind(this));
  }

  matchFace(descriptor) {
    let bestMatch = null;
    let bestScore = 0.6; // threshold

    for (const [studentId, data] of Object.entries(this.students)) {
      const distance = faceapi.euclideanDistance(
        Array.from(descriptor),
        new Float32Array(data.descriptor)
      );
      
      if (distance < bestScore) {
        bestScore = distance;
        bestMatch = {
          studentId,
          name: data.name,
          confidence: (1 - distance).toFixed(2)
        };
      }
    }
    return bestMatch;
  }

  markAttendance(studentId, name, confidence) {
    const today = new Date().toISOString().split('T')[0];
    if (!this.attendanceRecords[today]) this.attendanceRecords[today] = [];
    
    const record = {
      studentId, name, confidence,
      time: new Date().toLocaleTimeString(),
      date: today
    };

    // Avoid duplicates
    const exists = this.attendanceRecords[today].some(r => 
      r.studentId === studentId && 
      Math.abs(new Date(r.time) - new Date()) < 60000 // 1 min
    );

    if (!exists) {
      this.attendanceRecords[today].push(record);
      localStorage.setItem('attendance', JSON.stringify(this.attendanceRecords));
      this.showResult(record);
    }
  }

  showResult(record) {
    this.resultsDiv.innerHTML += `
      <div class="attendance-record">
        ✅ ${record.name} (${record.studentId})<br>
        📅 ${record.date} ${record.time} (${record.confidence * 100}%)
      </div>
    `;
  }

  // Faculty registration (via form)
  registerStudent(studentId, name, descriptor) {
    this.students[studentId] = {
      name,
      descriptor: Array.from(descriptor)
    };
    localStorage.setItem('students', JSON.stringify(this.students));
    alert(`Registered ${name} (${studentId})`);
  }
}

// Initialize when page loads
document.addEventListener('DOMContentLoaded', () => {
  const attendance = new AttendanceSystem();
  
  // Register button handler (faculty)
  const registerBtn = document.getElementById('registerBtn');
  if (registerBtn) {
    registerBtn.addEventListener('click', async () => {
      const studentId = document.getElementById('studentId').value;
      const name = document.getElementById('studentName').value;
      // Capture face from current video frame
      const canvas = document.createElement('canvas');
      canvas.width = video.videoWidth;
      canvas.height = video.videoHeight;
      canvas.getContext('2d').drawImage(video, 0, 0);
      const detection = await faceapi.detectSingleFace(canvas).withFaceDescriptor();
      
      if (detection) {
        attendance.registerStudent(studentId, name, detection.descriptor);
      }
    });
  }

  attendance.init();
});

// Export CSV
function exportCSV() {
  const records = JSON.parse(localStorage.getItem('attendance') || '{}');
  let csv = 'StudentID,Name,Date,Time,Confidence\n';
  for (const [date, attends] of Object.entries(records)) {
    for (const record of attends) {
      csv += `"${record.studentId}","${record.name}","${record.date}","${record.time}","${record.confidence}"\n`;
    }
  }
  const blob = new Blob([csv], { type: 'text/csv' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = 'attendance.csv';
  a.click();
}

