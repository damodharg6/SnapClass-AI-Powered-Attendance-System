# SnapClass - AI-Powered Attendance System

[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![Streamlit](https://img.shields.io/badge/streamlit-latest-FF4B4B.svg)](https://streamlit.io/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

SnapClass is an intelligent attendance management system powered by AI that uses facial recognition and voice identification to automate the tedious process of taking attendance in classrooms.

## 🎯 Features

- **Face Recognition Attendance**: Automatically identify and mark students present using advanced facial recognition
- **Voice Recognition Attendance**: Identify students through voice analysis for enhanced accuracy
- **Teacher Portal**: 
  - Create and manage subjects/courses
  - Take attendance using photos or voice
  - View attendance records and statistics
  - Share subject codes with students via QR code
  
- **Student Portal**:
  - Face-based login using facial recognition
  - Enroll in subjects using join codes
  - Voice profile registration (optional)
  - Track personal attendance records
  
- **Modern UI**: Beautiful, intuitive interface built with Streamlit
- **Secure Authentication**: Password-protected teacher accounts with bcrypt hashing
- **Database Integration**: Supabase backend for reliable data management

## 📖 Theory of Operation & End-to-End Functionality

SnapClass uses state-of-the-art machine learning models to provide biometric authentication and smart attendance tracking. Below is a detailed technical breakdown of how each feature operates under the hood.

### 1. System Architecture & Data Flow

```mermaid
graph TD
    A[User Frontend: Streamlit] --> B[ML Processing Pipelines]
    A --> C[Database Abstraction Layer]
    B -->|Face Features| D[dlib HOG & SVM Classifier]
    B -->|Voice Signature| E[Resemblyzer & Librosa]
    C -->|Auto-Intercept| F[Supabase PostgreSQL Cloud]
    C -->|Offline Fallback| G[Local SQLite db]
```

* **Frontend UI (Streamlit)**: Serves as the interactive dashboards. Since Streamlit is state-driven, user actions trigger a top-down execution of the script. We use Streamlit's `st.session_state` to maintain biometric context, user sessions, active modal dialogs, and cache heavy machine learning models using `@st.cache_resource` for optimized memory footprint.
* **ML Pipelines**: Written as modular processing classes in Python. They process raw webcam frames (using PIL/NumPy) and microphone recordings (using Wave/Librosa) to extract feature embeddings.
* **Dual Database Engine**: The system communicates via a Supabase-compatible query-builder interface. If cloud connection details are absent or local testing is desired, the database client transparently falls back to a custom-built local SQLite client (`sqlite_fallback.py`) that emulates Supabase APIs locally.

---

### 2. Facial Recognition Pipeline (FaceID)

SnapClass implements a passwordless facial biometric authentication flow for the Student Portal and classroom photo-scanning for the Teacher Portal.

#### Step A: Face Detection & Localization
When a frame is captured, we convert the image into a NumPy array and pass it to a Histogram of Oriented Gradients (HOG) detector combined with a linear classifier. This scans the image to identify bounding boxes of human faces.

#### Step B: Facial Landmarks (68-Point Pose Estimator)
For each detected face, we apply dlib's 68-point facial landmark predictor. This identifies key parts of the face (eyes, nose, mouth, jawline) and aligns the face to normalize for pose, rotation, and tilt.

#### Step C: 128-Dimensional Face Embedding
The aligned face image is passed through a deep residual network (ResNet) trained to output a 128-dimensional vector (embedding). In this vector space, images of the same person are close to each other, while images of different people are far apart.

#### Step D: Machine Learning Classification (Support Vector Machine)
* When a student registers, their 128D embedding is stored in the database.
* During system execution, the app fetches all registered student embeddings and trains a **Support Vector Machine (SVM)** classifier.
* For single-student lookups, the system predicts the identity directly. If multiple students are registered, the SVM draws optimal hyperplanes to classify the incoming face embedding into a specific student ID.

---

### 3. Voice Identification Pipeline (Speaker Verification)

The Voice Attendance feature allows bulk speaker verification, detecting who spoke in a recording.

#### Step A: Audio Preprocessing & Noise Gating
Raw microphone bytes are loaded using **Librosa** at a sample rate of 16,000Hz (standard for speech recognition). Silent zones are removed using dynamic signal thresholding (`librosa.effects.split`), dividing the audio into distinct segments where speech occurs.

#### Step B: Speaker Encoder (Resemblyzer d-vectors)
Each speech segment is processed by **Resemblyzer**, a PyTorch-based neural speaker encoder trained on Generalized End-to-End Loss (GE2E). The encoder extracts high-level voice characteristics (timbre, pitch, speech patterns) and generates a 256-dimensional numerical voiceprint (d-vector).

#### Step C: Cosine Similarity Matching
To verify a speaker, the system compares the recorded segment's 256D embedding against the enrolled voiceprints in the database using **Cosine Similarity**:

$$\text{Similarity} = \frac{\mathbf{A} \cdot \mathbf{B}}{\|\mathbf{A}\| \|\mathbf{B}\|}$$

If the cosine similarity score is above the matching threshold (default `0.65`), the student is classified as present, mapping their identity to the attendance sheet.

---

### 4. Portal Architectures & Operations

#### A. Student Portal (Self-Service)
* **FaceID Sign-In**: Captures webcam photo $\rightarrow$ matches face against database $\rightarrow$ redirects to dashboard.
* **Course Enrollment**: Students join subjects using a 6-character unique join code.
* **Voice Profile Enrollment**: Students record a 5-second voice sample, which is parsed and saved as a float array in the database.

#### B. Teacher Portal (Administrative Control)
* **Classroom Photo Attendance**: Teachers take or upload classroom pictures. The system runs multi-face detection, recognizes all faces present in the photo, matches them to the course roster, and logs attendance.
* **Classroom Voice Attendance**: Teachers record class responses. The engine segments the recording, matches each voice segment against candidate enrolled students, and logs attendance logs.
* **Course Management**: Teachers can create courses, generate shareable QR codes (generated using **Segno**), and display/export attendance logs as tables.

## 📋 Prerequisites

Before you begin, ensure you have the following installed on your system:

- **Python 3.8 or higher** - [Download Python](https://www.python.org/downloads/)
- **Git** - [Download Git](https://git-scm.com/downloads)
- **pip** - Usually comes with Python
- **Supabase Account** - [Create Free Account](https://supabase.com)

### System Requirements
- macOS, Windows, or Linux
- At least 4GB RAM
- Webcam (for face recognition features)
- Microphone (for voice recognition features)

## 🚀 Quick Start Guide

### Step 1: Clone the Repository

```bash
# Clone the repository
git clone 

# Navigate to the project directory
cd ai-attendance-project-app
```

### Step 2: Create Virtual Environment

```bash
# Create Python virtual environment
python -m venv venv

# Activate virtual environment
# On macOS/Linux:
source venv/bin/activate

# On Windows:
venv\Scripts\activate
```

### Step 3: Install Dependencies

```bash
# Upgrade pip to latest version
pip install --upgrade pip

# Install all required packages
pip install -r requirements.txt
```

**Note**: If you encounter issues with `dlib-bin`, ensure you have the required build tools:
- **macOS**: Install Xcode Command Line Tools (`xcode-select --install`)
- **Linux**: Install build essentials (`sudo apt-get install build-essential`)
- **Windows**: Install Microsoft C++ Build Tools

### Step 4: Configure Database Setup (Optional - Supabase Cloud Mode)

By default, the application runs entirely locally out-of-the-box using a local SQLite database (`snapclass.db`). **No database setup or installation is required** for local testing.

If you wish to use the cloud Supabase database instead:

#### 4.1 Create Supabase Account & Project
1. Go to [Supabase](https://supabase.com) and sign up for a free account
2. Create a new project:
   - Click "New Project"
   - Enter project name (e.g., "snapclass")
   - Set a strong database password
   - Choose your preferred region
   - Click "Create new project" and wait for it to initialize

#### 4.2 Get Your Credentials
1. In your Supabase dashboard:
   - Go to **Settings** → **API**
   - Copy your **Project URL** (under "Project API keys")
   - Copy your **Anon/Public Key** (under "Project API keys")

#### 4.3 Create Required Tables
Run the following SQL queries in your Supabase SQL Editor:

```sql
-- Teachers Table
CREATE TABLE teachers (
  teacher_id BIGSERIAL PRIMARY KEY,
  username VARCHAR(255) UNIQUE NOT NULL,
  password VARCHAR(255) NOT NULL,
  name VARCHAR(255) NOT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Students Table
CREATE TABLE students (
  student_id BIGSERIAL PRIMARY KEY,
  name VARCHAR(255) NOT NULL,
  face_embedding TEXT,
  voice_embedding TEXT,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Subjects Table
CREATE TABLE subjects (
  subject_id BIGSERIAL PRIMARY KEY,
  teacher_id BIGINT NOT NULL REFERENCES teachers(teacher_id) ON DELETE CASCADE,
  subject_code VARCHAR(50) UNIQUE NOT NULL,
  name VARCHAR(255) NOT NULL,
  section VARCHAR(50),
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Subject Students (Enrollment) Table
CREATE TABLE subject_students (
  id BIGSERIAL PRIMARY KEY,
  subject_id BIGINT NOT NULL REFERENCES subjects(subject_id) ON DELETE CASCADE,
  student_id BIGINT NOT NULL REFERENCES students(student_id) ON DELETE CASCADE,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  UNIQUE(subject_id, student_id)
);

-- Attendance Logs Table
CREATE TABLE attendance_logs (
  id BIGSERIAL PRIMARY KEY,
  subject_id BIGINT NOT NULL REFERENCES subjects(subject_id) ON DELETE CASCADE,
  student_id BIGINT NOT NULL REFERENCES students(student_id) ON DELETE CASCADE,
  timestamp TIMESTAMP NOT NULL,
  is_present BOOLEAN DEFAULT FALSE,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes for better performance
CREATE INDEX idx_teachers_username ON teachers(username);
CREATE INDEX idx_subjects_teacher_id ON subjects(teacher_id);
CREATE INDEX idx_subjects_code ON subjects(subject_code);
CREATE INDEX idx_subject_students_subject ON subject_students(subject_id);
CREATE INDEX idx_subject_students_student ON subject_students(student_id);
CREATE INDEX idx_attendance_subject ON attendance_logs(subject_id);
CREATE INDEX idx_attendance_student ON attendance_logs(student_id);
CREATE INDEX idx_attendance_timestamp ON attendance_logs(timestamp);
```

### Step 5: Configure Environment Secrets (Optional - Supabase Cloud Mode)

If you are using Supabase Cloud mode:

#### Option A: Using Streamlit Secrets (Recommended)

1. Create the `.streamlit` directory structure:
```bash
mkdir -p .streamlit
```

2. Create `.streamlit/secrets.toml`:
```toml
SUPABASE_URL = "https://your-project-id.supabase.co"
SUPABASE_KEY = "your-anon-key"
```

Replace:
- `your-project-id` with your Supabase project ID
- `your-anon-key` with your Supabase Anon/Public key

#### Option B: Using Environment Variables

Create a `.env` file in the project root:
```bash
SUPABASE_URL=https://your-project-id.supabase.co
SUPABASE_KEY=your-anon-key
```

**⚠️ Important**: Add `.env` and `.streamlit/secrets.toml` to `.gitignore` to prevent accidentally committing secrets:
```bash
echo ".env" >> .gitignore
echo ".streamlit/secrets.toml" >> .gitignore
```

### Step 6: Run the Application

```bash
# Make sure you're in the project directory with activated venv
streamlit run app.py
```

The application will start and open in your default browser at `http://localhost:8501`

## 📁 Project Structure

```
ai-attendance-project-app/
├── app.py                          # Main entry point
├── requirements.txt                # Python dependencies
├── README.md                       # This file
├── .env                           # Environment variables (not in repo)
├── .streamlit/
│   └── secrets.toml              # Streamlit secrets (not in repo)
└── src/
    ├── components/               # Reusable UI components
    │   ├── dialog_add_photo.py
    │   ├── dialog_attendance_results.py
    │   ├── dialog_auto_enroll.py
    │   ├── dialog_create_subject.py
    │   ├── dialog_enroll.py
    │   ├── dialog_share_subject.py
    │   ├── dialog_voice_attendance.py
    │   ├── footer.py
    │   ├── header.py
    │   └── subject_card.py
    ├── database/                 # Database configuration and functions
    │   ├── config.py            # Supabase client setup
    │   └── db.py                # Database operations
    ├── pipelines/               # AI/ML processing
    │   ├── face_pipeline.py     # Face recognition logic
    │   └── voice_pipeline.py    # Voice recognition logic
    ├── screens/                 # Main application screens
    │   ├── home_screen.py       # Landing page
    │   ├── teacher_screen.py    # Teacher portal
    │   └── student_screen.py    # Student portal
    └── ui/                      # Styling and layout
        └── base_layout.py       # Base CSS styling
```

## 🔐 User Roles & Features

### Teacher Account
- **Login**: Username and password authentication
- **Dashboard Features**:
  - Create new subjects with unique course codes
  - Take attendance using:
    - Photo scanning (face recognition)
    - Audio recording (voice recognition)
  - View attendance records and generate reports
  - Share subject codes via QR code
  - View student enrollment in courses

### Student Account
- **Login**: Facial recognition authentication
- **Dashboard Features**:
  - Enroll in subjects using course codes or QR codes
  - Optional voice profile registration
  - View enrolled subjects
  - Track personal attendance records
  - Unenroll from courses

## 🔧 Troubleshooting

### Common Issues & Solutions

#### 1. **ImportError: No module named 'streamlit'**
```bash
# Solution: Install dependencies
pip install -r requirements.txt
```

#### 2. **Supabase Connection Error**
```
Error: Creating a client with no API key!
```
**Solution**: 
- Verify `SUPABASE_URL` and `SUPABASE_KEY` are correctly set
- Check `.streamlit/secrets.toml` exists and has correct credentials
- Ensure your Supabase project is active and running

#### 3. **dlib Installation Issues**
```bash
# macOS - Install Xcode Command Line Tools
xcode-select --install

# Then reinstall dlib
pip install --upgrade dlib-bin
```

#### 4. **Face Recognition Not Working**
- Ensure adequate lighting in the room
- Position face clearly in the center of camera
- Allow camera access when prompted by browser

#### 5. **Port Already in Use**
```bash
# Run on a different port
streamlit run app.py --server.port 8502
```

#### 6. **ModuleNotFoundError: No module named 'src'**
```bash
# Make sure you're running from the project root directory
pwd  # Should show: /path/to/ai-attendance-project-app
```

## 📚 Usage Workflow

### For Teachers:
1. Register a new account
2. Login with credentials
3. Create subjects
4. Share subject codes with students
5. Take attendance during class
6. Review attendance reports

### For Students:
1. Register using facial recognition
2. Optionally register voice profile
3. Enroll in subjects using codes
4. Provide face/voice during attendance
5. View personal attendance

## 🔄 API & Database

The application uses **Supabase** with the following key tables:
- `teachers`: Teacher authentication and profile
- `students`: Student information and embeddings
- `subjects`: Course information
- `subject_students`: Student-course enrollment
- `attendance_logs`: Attendance records with timestamps

## 🛠️ Development

### Adding New Features
1. Create feature branch: `git checkout -b feature/your-feature`
2. Make changes
3. Test thoroughly
4. Commit with clear messages
5. Push and create pull request

### Running Tests
```bash
python -m pytest tests/
```

## 📦 Dependencies Overview

| Package | Purpose |
|---------|---------|
| **streamlit** | Web framework |
| **supabase** | Backend database |
| **dlib** | Face detection & recognition |
| **scikit-learn** | ML classification |
| **librosa** | Audio processing |
| **resemblyzer** | Voice embedding |
| **bcrypt** | Password hashing |
| **pillow** | Image processing |
| **pandas** | Data manipulation |
| **numpy** | Numerical computing |

## 🌐 Deployment

### Deploy to Streamlit Cloud
1. Push code to GitHub
2. Go to [Streamlit Cloud](https://streamlit.io/cloud)
3. Create new app and select your repository
4. Add secrets in **Settings** → **Secrets**
5. Deploy!

### Environment Variables for Deployment
```toml
# In Streamlit Cloud Secrets settings
SUPABASE_URL = "your-project-url"
SUPABASE_KEY = "your-anon-key"
```

## 📄 Resume / CV Ready Bullet Points

If you want to showcase this project on your resume, here are 4 easy-to-defend bullet points:

* **Smart Attendance System & Portals**: Designed and built **SnapClass**, a smart attendance system using **Python** and **Streamlit**, consisting of a **Teacher Portal** (to manage subjects and take attendance) and a **Student Portal** (to enroll and track logs).
* **Biometric FaceID Login**: Developed a passwordless login system using **dlib** and a **Support Vector Machine (SVM)** classifier, extracting 128-dimensional facial descriptors to scan student faces and automatically log them in.
* **Voice Signature Matching**: Built a voice recognition pipeline using **Librosa** and **Resemblyzer** to extract 256-dimensional voiceprints, matching students by speaker similarity (cosine similarity) from audio recordings.
* **Dual Database Architecture**: Implemented a dual-database design featuring an offline-first **SQLite** local database fallback that mirrors the cloud **Supabase (PostgreSQL)** database API, enabling zero-config offline testing.

## 🤝 Contributing

Contributions are welcome! Please follow these steps:
1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see LICENSE file for details

## 👨‍💻 Author

Created with ❤️ by [Your Name/Team]

## 🙋 Support

For issues and questions:
- Open an issue on GitHub
- Check existing issues for solutions
- Review the troubleshooting section above

## 📝 Changelog

### Version 1.0.0
- Initial release
- Face recognition attendance
- Voice recognition attendance
- Teacher and student portals
- QR code sharing system

---

**Last Updated**: June 2026

**Happy Teaching! 📚✨**