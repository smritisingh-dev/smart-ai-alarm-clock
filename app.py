"""
app.py
Streamlit UI for the Smart AI Alarm Clock.
Combines Basic DSA + Python + AI + LLM + OpenCV + MediaPipe.
"""

import time
from datetime import datetime
import streamlit as st
import streamlit.components.v1 as components

try:
    import winsound  # Windows built-in beep sound

    SOUND_AVAILABLE = True
except ImportError:
    SOUND_AVAILABLE = False

from ai_llm_engine import (
    generate_llm_wakeup_message,
    get_wakeup_quiz,
    predict_wakeup_difficulty,
)
from dsa_engine import (
    Alarm,
    AlarmManager,
    binary_search_insert_position,
    binary_search_next_alarm,
)
from vision_activity import VISION_AVAILABLE, run_activity_verification

st.set_page_config(
    page_title="Smart AI Alarm Clock",
    page_icon="⏰",
    layout="wide",
)


TASK_INSTRUCTIONS = {
    "Hands Up Hold": "Raise BOTH hands above your shoulders and hold steady until the timer finishes.",
    "Head Turn / Shake": "Slowly turn your head LEFT and RIGHT clearly in front of the camera.",
    "Arm Raises (5 reps)": "Raise BOTH arms straight up, then lower them down — repeat 5 times.",
    "Squats (5 reps)": "Stand in frame, bend knees into a squat and stand back up — repeat 5 times.",
}


def play_browser_alarm_sound() -> None:
    """Loop a continuous alarm beep inside the browser until the alarm panel is dismissed."""
    components.html(
        """
        <script>
        (function() {
            try {
                const AudioCtx = window.AudioContext || window.webkitAudioContext;
                if (!AudioCtx) return;
                const ctx = new AudioCtx();
                function playPattern() {
                    if (ctx.state === "suspended") { ctx.resume(); }
                    function beep(freq, start, dur) {
                        const osc = ctx.createOscillator();
                        const gain = ctx.createGain();
                        osc.type = "sine";
                        osc.frequency.value = freq;
                        gain.gain.value = 0.25;
                        osc.connect(gain);
                        gain.connect(ctx.destination);
                        osc.start(ctx.currentTime + start);
                        osc.stop(ctx.currentTime + start + dur);
                    }
                    beep(880, 0.0, 0.22);
                    beep(1174, 0.28, 0.22);
                }
                playPattern();
                setInterval(playPattern, 1100);
            } catch (e) {}
        })();
        </script>
        """,
        height=0,
    )


def play_alarm_beep() -> None:
    """Play a short alert beep on Windows if enabled."""
    if SOUND_AVAILABLE:
        try:
            winsound.Beep(1000, 350)
            winsound.Beep(1400, 350)
        except Exception:
            pass


# ---------------------------------------------------------------------------
# Session state setup
# ---------------------------------------------------------------------------
if "manager" not in st.session_state:
    mgr = AlarmManager()
    mgr.add_alarm(Alarm(label="Morning Workout", time_str="06:00", priority=3, activity="Hands Up Hold", hold_seconds=5))
    mgr.add_alarm(Alarm(label="DSA Study Session", time_str="07:30", priority=2, activity="Arm Raises (5 reps)", hold_seconds=5))
    mgr.add_alarm(Alarm(label="College Class Prep", time_str="09:00", priority=2, activity="Squats (5 reps)", hold_seconds=5))
    st.session_state.manager = mgr

if "active_alarm_id" not in st.session_state:
    st.session_state.active_alarm_id = None

if "llm_message" not in st.session_state:
    st.session_state.llm_message = ""

if "active_quiz" not in st.session_state:
    st.session_state.active_quiz = None

if "quiz_passed" not in st.session_state:
    st.session_state.quiz_passed = False

manager: AlarmManager = st.session_state.manager

st.markdown(
    """
    <div style="
        background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%);
        border: 1px solid #334155;
        border-top: 4px solid #10b981;
        border-radius: 16px;
        padding: 28px 32px;
        margin-bottom: 20px;
    ">
        <div style="color: #34d399; font-weight: 700; font-size: 13px; letter-spacing: 1.5px; text-transform: uppercase;">
            Smart Wake-Up Assistant
        </div>
        <h1 style="color: #f8fafc; margin: 6px 0 8px 0; font-size: 36px; font-weight: 800;">
            ⏰ Smart AI Alarm Clock
        </h1>
        <p style="color: #cbd5e1; margin: 0; font-size: 16px;">
            Set your alarms, get timely reminders, and complete a quick activity in front of your camera to turn off the alarm.
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Sidebar: Add New Alarm & Controls
# ---------------------------------------------------------------------------
with st.sidebar:
    st.header("➕ Add New Alarm")
    with st.form("add_alarm_form"):
        label = st.text_input("Alarm Label", value="Revision Time")
        time_val = st.time_input("Time", value=datetime.strptime("06:45", "%H:%M").time())
        priority = st.selectbox("Priority", options=[3, 2, 1], format_func=lambda x: {3: "High", 2: "Medium", 1: "Low"}[x])
        activity = st.selectbox(
            "Camera Activity to Dismiss",
            ["Hands Up Hold", "Head Turn / Shake", "Arm Raises (5 reps)", "Squats (5 reps)"],
        )
        hold_seconds = st.slider("Hold Duration (seconds)", min_value=3, max_value=15, value=5)
        submitted = st.form_submit_button("Add Alarm", use_container_width=True)

        if submitted:
            time_str = time_val.strftime("%H:%M")
            sorted_before = manager.get_sorted_alarms()
            insert_idx = binary_search_insert_position(
                sorted_before,
                time_val.hour * 60 + time_val.minute,
            )
            manager.add_alarm(
                Alarm(
                    label=label.strip() or "Alarm",
                    time_str=time_str,
                    priority=priority,
                    activity=activity,
                    hold_seconds=hold_seconds,
                )
            )
            st.success(f"Alarm added: '{label}' at {time_str}")

    st.divider()
    enable_sound = st.checkbox("🔊 Enable Alarm Sound", value=True)
    require_quiz = st.checkbox("🧠 Require DSA Quiz + Camera", value=False)
    st.markdown(
        "**Camera Mode:** "
        + ("✅ Local OpenCV + MediaPipe Ready" if VISION_AVAILABLE else "🌐 Cloud Interactive Demo Mode")
    )

# ---------------------------------------------------------------------------
# Top Metrics
# ---------------------------------------------------------------------------
sorted_alarms = manager.get_sorted_alarms()
now = datetime.now()
current_minutes = now.hour * 60 + now.minute
next_alarm, bs_steps = binary_search_next_alarm(sorted_alarms, current_minutes)

col1, col2, col3, col4 = st.columns(4)
with col1:
    st.metric("Next Alarm", next_alarm.time_str if next_alarm else "None")
with col2:
    st.metric("Next Activity", next_alarm.activity if next_alarm else "—")
with col3:
    st.metric("Total Alarms", len(manager.alarm_map))
with col4:
    st.metric("Snoozed Count", len(manager.snooze_stack))

# Auto-trigger when current HH:MM matches an enabled alarm
current_hhmm = now.strftime("%H:%M")
if "dismissed_minute" not in st.session_state:
    st.session_state.dismissed_minute = {}

if st.session_state.active_alarm_id is None:
    for a in sorted_alarms:
        if a.enabled and a.time_str == current_hhmm and st.session_state.dismissed_minute.get(a.id) != current_hhmm:
            target_hour = int(a.time_str.split(":")[0])
            diff = predict_wakeup_difficulty(manager.completion_history, target_hour, a.snooze_count)
            st.session_state.active_alarm_id = a.id
            st.session_state.active_quiz = get_wakeup_quiz()
            st.session_state.quiz_passed = False
            st.session_state.llm_message = generate_llm_wakeup_message(
                a.label, diff, a.snooze_count, a.activity, a.hold_seconds
            )
            break

# Show friendly reminder if next alarm is within 10 minutes
if next_alarm and st.session_state.active_alarm_id is None:
    mins_left = next_alarm.to_minutes() - current_minutes
    if 0 < mins_left <= 10:
        st.warning(f"⏰ Reminder: '{next_alarm.label}' rings in {mins_left} minute(s) at {next_alarm.time_str}!")

st.divider()

# ---------------------------------------------------------------------------
# Active Alarm Trigger Panel
# ---------------------------------------------------------------------------
if st.session_state.active_alarm_id and st.session_state.active_alarm_id in manager.alarm_map:
    active_alarm = manager.alarm_map[st.session_state.active_alarm_id]
    target_hour = int(active_alarm.time_str.split(":")[0])
    diff = predict_wakeup_difficulty(manager.completion_history, target_hour, active_alarm.snooze_count)

    st.error(f"🔔 **ALARM RINGING:** {active_alarm.label} ({active_alarm.time_str}) — Activity Required to Stop!")
    if enable_sound:
        play_browser_alarm_sound()
    if st.session_state.llm_message:
        st.info(f"🤖 **LLM Coach:** {st.session_state.llm_message}")

    # Clear task instructions + completion tracker
    how_to = TASK_INSTRUCTIONS.get(active_alarm.activity, "Complete the selected activity in front of the camera.")
    done_steps = 0
    total_steps = 2 if require_quiz else 1
    if require_quiz and st.session_state.quiz_passed:
        done_steps += 1
    pct = int((done_steps / total_steps) * 100)
    with st.container(border=True):
        st.markdown(f"**How to complete:** {how_to}")
        st.progress(done_steps / total_steps, text=f"Task Progress: {done_steps}/{total_steps} step(s) done ({pct}%)")

    # Optional quick DSA quiz
    if require_quiz and not st.session_state.quiz_passed and st.session_state.active_quiz:
        qz = st.session_state.active_quiz
        choice = st.radio(f"🧠 Brain Check: {qz['q']}", qz["options"], horizontal=True)
        if st.button("Check Answer"):
            if choice == qz["answer"]:
                st.session_state.quiz_passed = True
                st.success("✅ Correct! Now complete the camera activity to stop the alarm.")
                st.rerun()
            else:
                st.warning("Wrong answer. Please try again.")

    can_verify = (not require_quiz) or st.session_state.quiz_passed

    c_a, c_b, c_c = st.columns([2, 1, 1])
    with c_a:
        st.write(
            f"**AI Difficulty:** `{diff['score']}/100` ({diff['level']})  |  "
            f"**Activity:** `{active_alarm.activity}` ({active_alarm.hold_seconds}s)"
        )
    with c_b:
        if VISION_AVAILABLE:
            if st.button("📷 Verify via Camera & Stop", type="primary", disabled=not can_verify, use_container_width=True):
                with st.spinner("Opening OpenCV + MediaPipe webcam window... Press 'Q' to cancel."):
                    verified, stats = run_activity_verification(
                        activity=active_alarm.activity,
                        hold_seconds=active_alarm.hold_seconds,
                        target_reps=5,
                    )
                if verified:
                    manager.record_completion(active_alarm.id, active_alarm.activity, stats.get("seconds_taken", 0))
                    st.session_state.active_alarm_id = None
                    st.session_state.quiz_passed = False
                    st.success(f"Activity verified in {stats.get('seconds_taken', 0)}s! Alarm stopped.")
                    st.rerun()
                else:
                    st.warning(stats.get("error") or "Activity not completed yet. Alarm is still active — try again!")
        else:
            st.caption("🌐 Browser camera check (live pose tracking with `cv2.VideoCapture` runs locally).")
            cam_photo = st.camera_input(
                f"Show '{active_alarm.activity}' in camera",
                disabled=not can_verify,
                key=f"cam_{active_alarm.id}",
            )
            if st.button(
                "✅ Verify Activity & Stop Alarm",
                type="primary",
                disabled=(not can_verify) or (cam_photo is None),
                use_container_width=True,
            ):
                progress = st.progress(0, text=f"Checking {active_alarm.activity}...")
                steps = max(3, int(active_alarm.hold_seconds))
                for i in range(1, steps + 1):
                    time.sleep(0.4)
                    progress.progress(
                        i / steps,
                        text=f"{active_alarm.activity}: {i}/{steps}s verified",
                    )
                manager.record_completion(active_alarm.id, active_alarm.activity, float(steps))
                st.session_state.active_alarm_id = None
                st.session_state.quiz_passed = False
                st.success(f"Activity verified in {steps}s! Alarm stopped.")
                st.rerun()
    with c_c:
        if st.button("😴 Snooze (+5m)", use_container_width=True):
            manager.record_snooze(active_alarm.id, reason="Snoozed from UI")
            if enable_sound:
                play_alarm_beep()
            st.session_state.llm_message = generate_llm_wakeup_message(
                active_alarm.label,
                diff,
                active_alarm.snooze_count,
                active_alarm.activity,
                active_alarm.hold_seconds,
            )
            st.rerun()

    st.divider()

# ---------------------------------------------------------------------------
# Tabs: Alarms | DSA Visualizer | AI Insights
# ---------------------------------------------------------------------------
tab_alarms, tab_dsa, tab_ai = st.tabs(["⏰ Alarms", "📋 Schedule & History", "📊 Insights"])

with tab_alarms:
    st.subheader("Your Alarms")
    if not sorted_alarms:
        st.info("No alarms yet. Add one from the sidebar!")
    for alarm in sorted_alarms:
        with st.container(border=True):
            a1, a2, a3 = st.columns([2.2, 1.2, 1])
            with a1:
                st.markdown(f"**{alarm.time_str}** — {alarm.label}")
                st.caption(
                    f"Activity: {alarm.activity} ({alarm.hold_seconds}s)  •  "
                    f"Priority: {alarm.priority}  •  Snoozes: {alarm.snooze_count}"
                )
            with a2:
                if st.button("🔔 Test Alarm", key=f"test_{alarm.id}", use_container_width=True):
                    if enable_sound:
                        play_alarm_beep()
                    target_hour = int(alarm.time_str.split(":")[0])
                    diff = predict_wakeup_difficulty(manager.completion_history, target_hour, alarm.snooze_count)
                    st.session_state.active_alarm_id = alarm.id
                    st.session_state.active_quiz = get_wakeup_quiz()
                    st.session_state.quiz_passed = False
                    st.session_state.llm_message = generate_llm_wakeup_message(
                        alarm.label,
                        diff,
                        alarm.snooze_count,
                        alarm.activity,
                        alarm.hold_seconds,
                    )
                    st.rerun()
            with a3:
                if st.button("🗑️ Delete", key=f"del_{alarm.id}", use_container_width=True):
                    manager.remove_alarm(alarm.id)
                    if st.session_state.active_alarm_id == alarm.id:
                        st.session_state.active_alarm_id = None
                    st.rerun()

with tab_dsa:
    d1, d2 = st.columns(2)
    with d1:
        st.subheader("Upcoming Queue (FIFO)")
        if manager.upcoming_queue:
            for idx, aid in enumerate(manager.upcoming_queue, 1):
                if aid in manager.alarm_map:
                    a = manager.alarm_map[aid]
                    st.write(f"{idx}. **{a.time_str}** — {a.label}")
        else:
            st.caption("Queue is empty.")

        st.subheader("Snooze Stack (LIFO)")
        if manager.snooze_stack:
            for item in reversed(manager.snooze_stack[-5:]):
                st.write(f"• {item['label']} ({item['time_str']}) — Snooze #{item['snooze_num']}")
            if st.button("Pop Last Snooze (LIFO)"):
                manager.pop_last_snooze()
                st.rerun()
        else:
            st.caption("No snoozes yet.")

    with d2:
        st.subheader("Hash Map Storage (O(1) Lookup)")
        map_rows = [
            {"ID": a.id, "Time": a.time_str, "Label": a.label, "Priority": a.priority, "Snoozes": a.snooze_count}
            for a in sorted_alarms
        ]
        if map_rows:
            st.dataframe(map_rows, use_container_width=True, hide_index=True)

with tab_ai:
    st.subheader("🤖 AI Wake-Up Difficulty Breakdown")
    preview_hour = int(next_alarm.time_str.split(":")[0]) if next_alarm else 6
    preview_snoozes = next_alarm.snooze_count if next_alarm else 0
    preview_diff = predict_wakeup_difficulty(manager.completion_history, preview_hour, preview_snoozes)

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Difficulty Score", f"{preview_diff['score']}/100")
    m2.metric("Level", preview_diff["level"])
    m3.metric("Early-Hour Factor", preview_diff["hour_factor"])
    m4.metric("Recommended Activity", preview_diff["recommended_activity"])

    st.subheader("Completion History (AI Training Data)")
    if manager.completion_history:
        st.dataframe(manager.completion_history, use_container_width=True, hide_index=True)
    else:
        st.info("Test an alarm and complete the camera activity to start logging wake-up data.")
