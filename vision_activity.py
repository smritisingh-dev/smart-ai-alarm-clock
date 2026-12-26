"""
vision_activity.py
Real-time webcam activity verification using OpenCV + MediaPipe Pose.
Supports:
  1. "Hands Up Hold"       - raise both hands above shoulders and hold for N seconds
  2. "Arm Raises (5 reps)" - raise and lower both hands N times
  3. "Squats (5 reps)"     - perform N squats using hip-knee-ankle angle
"""

import math
import time
from typing import Dict, Tuple

try:
    import cv2  # type: ignore
    import mediapipe as mp  # type: ignore

    VISION_AVAILABLE = True
except ImportError:
    VISION_AVAILABLE = False


def _calculate_angle(a, b, c) -> float:
    """Calculate the angle (in degrees) at point b given points a, b, c."""
    radians = math.atan2(c.y - b.y, c.x - b.x) - math.atan2(a.y - b.y, a.x - b.x)
    angle = abs(radians * 180.0 / math.pi)
    if angle > 180.0:
        angle = 360.0 - angle
    return angle


def run_activity_verification(
    activity: str = "Hands Up Hold",
    hold_seconds: int = 5,
    target_reps: int = 5,
    camera_index: int = 0,
    timeout_seconds: int = 120,
) -> Tuple[bool, Dict]:
    """
    Opens the webcam window and tracks the user using MediaPipe Pose.
    Returns (verified: bool, stats: dict).
    Press 'q' in the camera window to cancel early.
    """
    if not VISION_AVAILABLE:
        return False, {
            "error": "OpenCV or MediaPipe not installed. Run: pip install opencv-python mediapipe"
        }

    mp_pose = mp.solutions.pose
    mp_drawing = mp.solutions.drawing_utils

    cap = cv2.VideoCapture(camera_index)
    if not cap.isOpened():
        return False, {"error": "Webcam could not be opened. Check camera permissions or index."}

    start_time = time.time()
    hold_elapsed = 0.0
    last_frame_time = time.time()
    reps = 0
    stage = "up"
    arms_were_up = False
    verified = False

    with mp_pose.Pose(
        min_detection_confidence=0.7,
        min_tracking_confidence=0.7,
        model_complexity=1,
    ) as pose:
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break

            now = time.time()
            dt = now - last_frame_time
            last_frame_time = now

            if now - start_time > timeout_seconds:
                break

            frame = cv2.flip(frame, 1)
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = pose.process(rgb)

            active_pose = False
            status_text = "Step back so your body is clearly visible"

            if results.pose_landmarks:
                mp_drawing.draw_landmarks(
                    frame,
                    results.pose_landmarks,
                    mp_pose.POSE_CONNECTIONS,
                )
                lm = results.pose_landmarks.landmark

                if activity == "Squats (5 reps)":
                    hip = lm[mp_pose.PoseLandmark.LEFT_HIP]
                    knee = lm[mp_pose.PoseLandmark.LEFT_KNEE]
                    ankle = lm[mp_pose.PoseLandmark.LEFT_ANKLE]
                    angle = _calculate_angle(hip, knee, ankle)

                    if angle < 110:
                        stage = "down"
                        active_pose = True
                        status_text = f"Squat down detected ({int(angle)} deg) — now stand up!"
                    elif angle > 160 and stage == "down":
                        stage = "up"
                        reps += 1
                        active_pose = True
                        status_text = f"Great squat! Reps: {reps} / {target_reps}"
                        if reps >= target_reps:
                            verified = True
                    else:
                        status_text = f"Do squats ({reps}/{target_reps}) | Knee angle: {int(angle)} deg"
                else:
                    left_wrist = lm[mp_pose.PoseLandmark.LEFT_WRIST]
                    right_wrist = lm[mp_pose.PoseLandmark.RIGHT_WRIST]
                    left_shoulder = lm[mp_pose.PoseLandmark.LEFT_SHOULDER]
                    right_shoulder = lm[mp_pose.PoseLandmark.RIGHT_SHOULDER]

                    both_hands_up = (
                        left_wrist.y < left_shoulder.y - 0.05
                        and right_wrist.y < right_shoulder.y - 0.05
                    )

                    if activity == "Hands Up Hold":
                        if both_hands_up:
                            active_pose = True
                            hold_elapsed += dt
                            status_text = f"Hold hands up: {hold_elapsed:.1f} / {hold_seconds}s"
                            if hold_elapsed >= hold_seconds:
                                verified = True
                        else:
                            status_text = "Raise BOTH hands above your shoulders!"
                    else:
                        if both_hands_up and not arms_were_up:
                            arms_were_up = True
                            active_pose = True
                            status_text = "Hands UP! Now lower them."
                        elif not both_hands_up and arms_were_up:
                            arms_were_up = False
                            reps += 1
                            active_pose = True
                            status_text = f"Rep counted! {reps} / {target_reps}"
                            if reps >= target_reps:
                                verified = True
                        else:
                            status_text = f"Raise & lower BOTH hands ({reps}/{target_reps})"

            # UI header & progress bar
            h, w, _ = frame.shape
            cv2.rectangle(frame, (0, 0), (w, 72), (20, 20, 30), -1)
            color = (0, 230, 118) if (active_pose or verified) else (0, 195, 255)
            cv2.putText(
                frame,
                f"SMART ALARM VERIFY: {activity}",
                (16, 28),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (255, 255, 255),
                2,
            )
            cv2.putText(
                frame,
                status_text,
                (16, 56),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.62,
                color,
                2,
            )

            if activity == "Hands Up Hold":
                progress = min(1.0, hold_elapsed / max(1, hold_seconds))
            else:
                progress = min(1.0, reps / max(1, target_reps))
            bar_w = int((w - 32) * progress)
            cv2.rectangle(frame, (16, h - 32), (w - 16, h - 14), (60, 60, 70), -1)
            cv2.rectangle(frame, (16, h - 32), (16 + bar_w, h - 14), (0, 230, 118), -1)

            cv2.imshow("Smart AI Alarm - Activity Verification (Press Q to exit)", frame)
            if verified:
                cv2.waitKey(700)
                break
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

    cap.release()
    cv2.destroyAllWindows()

    return verified, {
        "activity": activity,
        "seconds_taken": round(time.time() - start_time, 1),
        "hold_elapsed": round(hold_elapsed, 1),
        "reps_completed": reps,
    }
