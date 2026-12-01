# SmartPark AI – University Presentation Deck (15 Slides)
## BS Computer Science | Artificial Intelligence Final Project

> **Note:** `python-pptx` is not installed in the Python environment, so this complete 15-slide deck is provided in clean Markdown format with bullet points, visual asset instructions, and spoken viva presenter notes.

---

### Slide 1: Project Title
**Title:** SmartPark AI – Intelligent AI-Powered Parking Management Agent  
**Subtitle:** Autonomous Multi-Tier Parking Decision, Prediction & Reservation System  
**Bullet Points:**
- **Course:** Artificial Intelligence (BS Computer Science)
- **Core Capabilities:** Conversational AI Agent, Machine Learning Traffic Forecasting, Multi-Criteria Optimization, Atomic SQLite Booking
- **Operating Mode:** Dual-Engine (Online Cloud LLM + 100% Free Offline Fallback)

**Speaker Notes:**  
"Good morning/afternoon respected examiners. Today I am presenting SmartPark AI, an intelligent AI-powered parking management agent. Unlike a regular booking form, SmartPark AI predicts future traffic using Machine Learning, ranks parking spots mathematically using Multi-Criteria Decision Analysis, and communicates naturally with drivers while keeping bookings safe with Human-in-the-Loop confirmation."

---

### Slide 2: Problem Statement
**Title:** Why Traditional Parking Systems Fall Short  
**Bullet Points:**
- **No Traffic Foresight:** Drivers arrive at busy lots with no idea whether bays will be free.
- **Blind Spot Hunting:** Commuters circle near entrances, causing localized congestion and fuel waste.
- **Unbalanced Pricing vs. Convenience:** Standard CRUD apps show raw lists instead of optimizing for budget, distance, or EV charging.
- **Unsafe AI Risks:** Unconstrained chatbots can hallucinate prices or book slots without explicit user permission.

**Speaker Notes:**  
"In everyday city parking, drivers waste time circling because traditional apps only show static tables. Furthermore, if we plug an AI chatbot directly into a database without guardrails, it might accidentally double-book a slot or confirm a payment without asking the user."

---

### Slide 3: Project Objectives
**Title:** Engineering & AI Objectives  
**Bullet Points:**
1. **Predictive Intelligence:** Train a Scikit-learn Random Forest model ($R^2 > 0.95$) to forecast area occupancy by hour, day, and weather.
2. **Explainable Recommendation Engine:** Rank available slots transparently on a 0–100 scale using weighted Multi-Criteria Decision Analysis (MCDA).
3. **Autonomous Dual-Engine AI Agent:** Support natural-language requests via Google Gemini/OpenAI or a zero-cost offline fallback.
4. **Fail-Safe Booking Integrity:** Prevent double-booking via SQLite interval checks and enforce Human-in-the-Loop confirmation.
5. **Interactive Web Interface:** Deliver 8 live analytics, map, chat, and admin audit views using Streamlit and Plotly.

**Speaker Notes:**  
"We set five concrete engineering goals: accurate ML prediction, explainable mathematical ranking, reliable offline-capable AI reasoning, strict booking safety, and an intuitive visual dashboard."

---

### Slide 4: Proposed Solution
**Title:** How SmartPark AI Solves the Problem  
**Bullet Points:**
- **4 Distinct Parking Zones (44 Bays Total):**
  - **Area A (Premium Entrance):** 15m walk | Rs. 80/hr | 10 bays
  - **Area B (Central Standard):** 45m walk | Rs. 50/hr | 12 bays
  - **Area C (Budget & Long Stay):** 110m walk | Rs. 30/hr | 14 bays
  - **Area D (Covered & EV Charging):** 60m walk | Rs. 65/hr | 8 bays
- **Dynamic Peak Pricing:** Automatic 1.25x multiplier during rush hours (08:00–10:00 and 17:00–20:00).
- **End-to-End Autonomous Loop:** Perceive Prompt $\to$ Select Tools $\to$ Compute ML & MCDA $\to$ Request Confirmation $\to$ Execute SQL Transaction.

**Speaker Notes:**  
"Our facility simulates four realistic zones with trade-offs between price, distance, shelter, and EV charging. SmartPark AI dynamically adjusts rates during peak windows and guides each driver to their ideal bay."

---

### Slide 5: System Architecture
**Title:** Five-Tier Modular Architecture  
**Visual Diagram (Show on Slide):**
```text
[1. Presentation Layer]  -> Streamlit Web App (8 Views, Plotly Charts, 2D Map)
          |
[2. Agentic Core Layer]  -> SmartParkAgent (Online LLM / Offline Fallback + HITL Gate)
          |
[3. Decision & Tools]    -> 8 Agent Tools + MCDA Utility Ranker (0-100 Score)
          |
[4. ML Analytics Layer]  -> Random Forest Regressor (100 Trees, R² = 0.9775)
          |
[5. Persistence Layer]   -> SQLite 3 (6 Tables, Foreign Keys, Interval Collision Check)
```
**Speaker Notes:**  
"We designed the project in five decoupled layers so every component—from the database to the ML predictor and UI—can be tested independently."

---

### Slide 6: Technologies Used
**Title:** Modern Python AI & Web Stack  
**Bullet Points:**
- **Core Language:** Python 3.14 (64-bit)
- **Web Interface & Visualization:** Streamlit 1.67.0, Plotly, Matplotlib
- **Machine Learning & Data:** Scikit-learn (`RandomForestRegressor`), Pandas, NumPy, Joblib
- **Database:** SQLite 3 with enforced Foreign Keys (`PRAGMA foreign_keys = ON`)
- **AI & Configuration:** Google Gemini / OpenAI HTTP API + Local Regex/Symbolic NLP, `python-dotenv`
- **Quality Assurance:** Python `unittest` + Streamlit `AppTest`

**Speaker Notes:**  
"The entire system runs cleanly in Python without heavy external servers, making installation and demonstration effortless."

---

### Slide 7: Database Design
**Title:** Relational SQLite Schema & Anti-Double-Booking  
**Bullet Points:**
- **6 Normalized Tables:** `parking_areas`, `parking_slots`, `users`, `reservations`, `occupancy_history`, `agent_activity_logs`.
- **Referential Integrity:** Strict Foreign Keys prevent orphaned slots or bookings.
- **Anti-Double-Booking Algorithm:** Atomic transaction checks interval collision:
  $$\text{Collision} \iff (\text{Existing.start} < \text{Requested.end}) \land (\text{Existing.end} > \text{Requested.start})$$
- **Full Auditability:** Every AI decision, tool call, and sanitized user prompt is stored in `agent_activity_logs`.

**Speaker Notes:**  
"Our SQLite schema goes beyond simple storage. Before any reservation is saved, an atomic transaction runs an interval overlap check to mathematically guarantee two cars can never book the same bay at the same time."

---

### Slide 8: Machine-Learning Prediction
**Title:** Random Forest Occupancy Forecasting  
**Visual Assets to Embed:** `ml/plots/model_comparison.png` & `ml/plots/hourly_occupancy_pattern.png`  
**Bullet Points:**
- **Dataset:** 5,764 hourly synthetic occupancy records (60 days across 4 areas), capturing morning/evening rush hours, weekends, and weather.
- **Model:** `RandomForestRegressor(n_estimators=100, max_depth=12)` with One-Hot Encoding.
- **Evaluation vs. Baseline Dummy Mean Regressor:**
  - **Random Forest $R^2$:** `0.9775` (explains 97.75% of variance)
  - **Random Forest MAE:** `0.0359` (vs. Baseline `0.2931` $\to$ **87.74% error reduction**)
  - **Random Forest RMSE:** `0.0475` (vs. Baseline `0.3170`)
- **Safety Clamping:** Outputs strictly bounded to $[0, \text{TotalSlots}]$.

**Speaker Notes:**  
"As shown in our evaluation chart, our Random Forest model reduces Mean Absolute Error by 87.74% compared to a baseline mean predictor, accurately forecasting peak rush-hour congestion at 98% while avoiding overfitting."

---

### Slide 9: Recommendation Engine
**Title:** Explainable Multi-Criteria Decision Analysis (MCDA)  
**Bullet Points:**
- **Transparent Utility Formula:**
  $$\text{Score}(s) = 100 \times (w_p S_{\text{price}} + w_d S_{\text{distance}} + w_c S_{\text{crowd}} + w_f S_{\text{features}})$$
- **4 Dynamic Weight Profiles:**
  - **Balanced** (35% price, 30% distance, 25% crowd, 10% features)
  - **Cheapest** (60% price — favors Area C at Rs. 30/hr)
  - **Closest** (60% distance — favors Area A at 15m)
  - **Least Crowded** (60% ML-predicted availability)
- **Hard Constraint Filters:** Enforces max budget, ⚡ EV charger availability, and ♿ accessibility before scoring.

**Speaker Notes:**  
"Instead of a black box, our recommendation engine produces an exact 0 to 100 score with a sub-score breakdown, allowing drivers and examiners to see precisely why Slot C-01 or Slot A-01 won."

---

### Slide 10: AI Agent & Human-in-the-Loop Safety
**Title:** Tool Calling, Dual Engine & Confirmation Guardrail  
**Bullet Points:**
- **8 Reusable Agent Tools:** `search_available_slots`, `check_slot_details`, `recommend_parking_slot`, `calculate_parking_fee`, `predict_parking_availability`, `create_reservation`, `cancel_reservation`, `get_user_reservations`.
- **Dual-Engine Reliability:** Automatically falls back from Gemini/OpenAI to our deterministic offline NLP engine when no API key is present.
- **Human-in-the-Loop Gate:**
  - Step 1: `"Book slot C-01"` $\to$ Tool runs with `confirmed=False`, quotes price, pauses in `pending_confirmation`.
  - Step 2: `"Yes, confirm"` $\to$ Executes `confirmed=True` atomic booking.
- **Privacy Sanitization:** Masks sensitive tokens before saving to audit logs.

**Speaker Notes:**  
"To demonstrate genuine agent behavior safely, our agent separates recommendation from execution. Even if instructed to book immediately, it stops to show the exact total fee and waits for explicit user confirmation."

---

### Slide 11: Application Views & Visual Analytics
**Title:** Streamlit Web Application (8 Interactive Views)  
**Visual Assets to Highlight Live (or capture during demo):** `ml/plots/feature_importance.png` & `ml/plots/actual_vs_predicted.png`  
**Bullet Points:**
1. **Facility Dashboard:** Real-time bay counts, hourly yield KPIs, stacked bar & donut charts.
2. **AI Assistant Chat:** Natural conversation, prompt chips, confirmation buttons, and **Viva Inspector**.
3. **Find Parking & Recommendations:** Interactive sliders and ranked MCDA cards.
4. **Visual Parking Map:** Color-coded 2D bay layout (🟢 Available, 🔴 Occupied, 🔵 Reserved, ⚪ Maintenance).
5. **My Reservations & Admin Audit Panel:** Booking tracker, manual slot overrides, and SQLite agent logs.

**Speaker Notes:**  
"All backend intelligence comes together in an eight-page Streamlit web interface, including a live 2D parking map and an expandable Viva Inspector inside the AI chat."

---

### Slide 12: Testing Results
**Title:** Automated Verification & Quality Assurance  
**Bullet Points:**
- **Complete Test Suite:** **51 / 51 Automated Tests PASSED (100%)** in `20.248s` (`python -m unittest discover tests`).
- **Breakdown by Phase:**
  - `test_database.py` (6 tests): Schema, FK enforcement, double-booking rejection.
  - `test_ml.py` (7 tests): Dataset integrity, bounds clamping, commute trends.
  - `test_recommendation.py` (7 tests): Profiles, budgets, peak fees, EV constraints.
  - `test_tools.py` (10 tests): All 8 tool contracts & confirmation safety gates.
  - `test_agent.py` (12 tests): Multi-turn booking/cancelling, offline fallback, mocked online LLM.
  - `test_ui.py` (9 tests): Styles, badges, map tiles, and full 8-page Streamlit `AppTest` rendering.

**Speaker Notes:**  
"We verified every tier using Python's unittest framework and Streamlit AppTest. All 51 automated tests pass cleanly."

---

### Slide 13: Limitations & Future Scope
**Title:** Current Boundaries & Real-World Roadmap  
**Bullet Points:**
- **Current Limitations:**
  - Uses synthetic historical occupancy logs modeled on urban commute patterns rather than live hardware sensors.
  - Designed for a single multi-zone facility (44 bays) using local SQLite storage.
- **Future Enhancements:**
  - **IoT Ground Sensors:** Real-time bay telemetry via ultrasonic/magnetic sensors and MQTT.
  - **Computer Vision (ANPR / Bay Detection):** YOLOv8 license plate recognition at barriers.
  - **Payment Gateway & Cloud Scale:** Stripe/JazzCash integration and PostgreSQL deployment.

**Speaker Notes:**  
"We are transparent about project scope: the current version uses realistic synthetic data and SQLite for local portability, and its modular architecture allows plugging in IoT sensors or YOLOv8 cameras in future work."

---

### Slide 14: Conclusion
**Title:** Project Summary & Impact  
**Bullet Points:**
- Transformed traditional static parking forms into a genuinely **autonomous, explainable AI agent**.
- Achieved **97.75% variance explanation ($R^2 = 0.9775$)** on occupancy forecasting.
- Guaranteed **zero-cost offline reliability**, **anti-double-booking transactions**, and **Human-in-the-Loop safety**.
- Verified end-to-end across **51 passing automated tests** and **8 working Streamlit views**.

**Speaker Notes:**  
"In summary, SmartPark AI successfully combines machine learning, multi-criteria decision analysis, and safe agentic execution into a reliable, viva-ready software engineering project."

---

### Slide 15: Live Demonstration
**Title:** Live System Walkthrough  
**Demo Checklist (Execute Live):**
1. Launch web interface: `streamlit run app.py`
2. Inspect live KPIs & peak-hour status on **Facility Dashboard**.
3. Compare **Cheapest** vs. **Closest** slots on **Find Parking**.
4. Slide hours (0–23) on **ML Occupancy Predictions** to inspect rush-hour spikes.
5. Chat with **AI Assistant**: *"Find cheapest parking for 2 hours"* $\to$ *"Book slot C-01"* $\to$ Confirm via button $\to$ Cancel safely.
6. Inspect bay layout on **Visual Parking Map** and SQLite logs in **Admin & Audit Panel**.

**Speaker Notes:**  
"Thank you! I will now switch to the running SmartPark AI application for a live step-by-step demonstration."
