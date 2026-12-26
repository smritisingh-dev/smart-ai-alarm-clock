# Smart AI Alarm Clock

A simple, student-friendly alarm clock project built with **Python, Basic DSA, AI, LLM, OpenCV, and MediaPipe**.
The alarm stops only after you wake up and complete a physical activity in front of the camera.

## Key Features
- **Basic DSA (`dsa_engine.py`)**:
  - **Sorting (Insertion Sort):** Sorts alarms by time and priority.
  - **Binary Search:** Quickly finds the next upcoming alarm and the right insert position.
  - **Hash Map (`dict`):** Stores alarm details and snooze counts for fast lookup.
  - **Queue (`deque`):** Manages upcoming alarms in FIFO order.
  - **Stack (`list`):** Tracks snoozed alarms in LIFO order.
- **AI (`ai_llm_engine.py`)**:
  - Calculates a wake-up difficulty score (0–100) using alarm time and snooze history.
- **LLM (`ai_llm_engine.py`)**:
  - Generates a short, motivating wake-up message (supports Gemini API with `GEMINI_API_KEY`, plus an offline fallback).
  - Includes a quick basic-DSA brain-check quiz.
- **OpenCV + MediaPipe (`vision_activity.py`)**:
  - Tracks your body pose through the webcam and checks **Hands Up Hold**, **Arm Raises (5 reps)**, or **Squats (5 reps)**.

## How to Run Locally
```bash
pip install -r requirements.txt
streamlit run app.py
```

### Optional: Enable Gemini LLM Messages
```powershell
$env:GEMINI_API_KEY="YOUR_API_KEY"
streamlit run app.py
```
