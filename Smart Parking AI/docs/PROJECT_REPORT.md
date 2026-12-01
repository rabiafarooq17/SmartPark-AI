# SmartPark AI: Intelligent AI-Powered Parking Management Agent
## Final University Academic Project Report

---

**Degree:** Bachelor of Science in Computer Science (BS CS)  
**Subject:** Artificial Intelligence (CS-401)  
**Project Title:** SmartPark AI – Autonomous Multi-Tier Parking Management and Decision Agent  
**Academic Term:** Final Year / Semester Project  
**Submission Date:** November 2026  
**Status:** Fully Implemented, Verified, and Evaluated  

---

## Executive Abstract

Urban parking congestion is a prominent operational bottleneck in contemporary metropolitan infrastructure, contributing to lost commuter time, fuel waste, carbon emissions, and traffic gridlock. Conventional parking applications operate predominantly as basic Create-Read-Update-Delete (CRUD) databases that present static slot lists, lacking real predictive intelligence, autonomous problem-solving capabilities, and user personalization.

This project designs, engineers, and rigorously evaluates **SmartPark AI**, an autonomous, intelligent multi-tier parking management agent. SmartPark AI integrates:
1. An **Agentic Reasoning Core** featuring a Dual-Engine architecture (Online LLM integration with Google Gemini and OpenAI, backed by a 100% deterministic, zero-cost offline rule/intent parsing engine).
2. A **Human-in-the-Loop Confirmation Protocol** ensuring critical state mutations (reservations and cancellations) strictly require explicit user approval.
3. A **Machine Learning Predictive Engine** utilizing an optimized Scikit-learn **Random Forest Regressor** ($R^2 = 0.9775$, $\text{MAE} = 0.0359$) trained on 5,764 historical records to forecast temporal crowd levels and parking availability across facility zones.
4. An **Explainable Multi-Criteria Decision Analysis (MCDA)** recommendation engine utilizing weighted multi-attribute utility theory ($U(s) = \sum w_i S_i(s)$) to balance cost, distance, crowd dynamics, and special vehicle amenities (EV pedestals, handicap accessibility).
5. A **Relational Persistence Layer** built with SQLite, enforcing interval collision algebra to mathematically prevent double-booking.
6. A **Streamlit Web Application** featuring live Plotly visualizations, an interactive 2D parking facility map, an AI assistant with reasoning inspection, and an administrative audit panel.

The complete system has been verified through an automated suite of **51 comprehensive unit and integration tests** with a 100% passing rate.

---

## 1. Introduction & Background

Parking in metropolitan shopping centers, airport terminals, commercial business districts, and university campuses is notoriously stressful. Commuters spend an average of 12 to 20 minutes circling parking lots searching for open bays. This pattern results in localized traffic jams, increased fuel consumption, and commuter frustration.

Traditional software systems address this issue through static booking forms. However, these systems have fundamental flaws:
- They do not model temporal trends (e.g., peak morning rush vs. night lulls).
- They lack multi-factor optimization (e.g., trading off walking distance against hourly budget).
- They lack conversational accessibility (e.g., natural voice/text commands).
- They lack stateful safety guardrails to prevent accidental mutations.

SmartPark AI bridges this gap by combining modern AI agent paradigms, supervised machine learning, multi-attribute decision mathematics, and robust transactional software engineering.

---

## 2. Problem Statement

Drivers and facility managers face critical operational challenges:
1. **Lack of Predictive Foresight:** Commuters arrive at parking lots without knowing whether spaces will be available upon arrival.
2. **Suboptimal Space Allocation:** Without intelligent routing, drivers cluster near entrance bays, leaving distant or budget bays underutilized.
3. **Complex Trade-offs:** Drivers with electric vehicles (EVs) or mobility impairments must manually filter parking lots to find suitable infrastructure.
4. **Agent Reliability and Safety Risks:** Pure LLM agents can hallucinate, suffer network timeouts, incur API billing costs, or book slots without driver consent.

---

## 3. Project Objectives

The primary engineering and research objectives of SmartPark AI are:
- **Autonomous Agent Intelligence:** Develop an agent that interprets natural language requests, determines intent, selects appropriate domain tools, and explains recommendations transparently.
- **High-Accuracy Traffic Forecasting:** Train a supervised machine learning model to predict parking occupancy rates as a function of hour, day, weather, and area capacity, achieving $\text{MAE} < 0.05$ and $R^2 > 0.95$.
- **Transparent Multi-Criteria Optimization:** Implement an MCDA utility model ranking parking bays according to custom preference profiles (`balanced`, `cheapest`, `closest`, `least_crowded`).
- **Zero-Cost High-Reliability Dual Engine:** Guarantee 100% continuous uptime through an automatic offline local fallback engine requiring no external API keys or cloud dependencies.
- **Fail-Safe Booking Guardrails:** Mathematically prevent double-booking via atomic interval overlap transactions, paired with a mandatory human-in-the-loop confirmation gate.
- **Modern Interactive Web UI:** Deliver a responsive Streamlit dashboard with real-time KPI metrics, visual 2D maps, conversational chat, and full SQLite audit trails.

---

## 4. Scope of the Project

### In-Scope
- Modeling 4 distinct parking areas (Area A: Premium, Area B: Central, Area C: Budget, Area D: EV Covered) totaling 44 parking slots.
- 60 days of historical hourly synthetic occupancy data (5,764 records) matching realistic urban commute patterns.
- Random Forest regression with cross-validation and benchmark comparison against a Baseline Mean Regressor.
- 8 reusable agent tools for searching, inspecting, recommending, fee calculation, traffic prediction, reserving, cancelling, and querying booking history.
- Dual-engine AI execution with intent recognition, entity extraction, and stateful memory.
- Interactive Streamlit dashboard with 8 dedicated page modules.

### Out-of-Scope (Future Enhancements)
- Hardware deployment of ultrasonic/infrared IoT ground sensors or ANPR (Automatic Number Plate Recognition) cameras.
- Real-time credit card processing gateways (Stripe/PayPal integration).

---

## 4A. Existing System vs. Proposed System

| Feature / Dimension | Existing Conventional Systems | Proposed System (SmartPark AI) |
| :--- | :--- | :--- |
| **Core Paradigm** | Static CRUD database forms | Autonomous Multi-Tier AI Agent |
| **User Interaction** | Rigid manual dropdowns & filters | Natural-language conversational AI + interactive UI |
| **Occupancy Forecasting** | None (drivers arrive blindly) | Trained Scikit-learn Random Forest Regressor ($R^2 = 0.9775$) |
| **Slot Selection Logic** | First-come or manual sorting | Explainable MCDA utility scoring (0–100) across 4 profiles |
| **Safety Guardrails** | Minimal client-side validation | Atomic SQLite interval collision checks + Human-in-the-Loop confirmation |
| **Availability & Cost** | Often cloud/API-dependent | Dual-Engine (Online LLM + 100% Free Offline Fallback) |
| **Auditability** | Basic booking tables | Complete SQLite reasoning & tool execution audit trail |

---

## 5. Technology Stack & System Requirements

### Hardware Requirements
- **Processor:** Intel Core i3 (4th Gen) / AMD Ryzen 3 or higher.
- **Memory (RAM):** Minimum 4 GB RAM (8 GB recommended for ML training).
- **Storage:** Minimum 500 MB free hard drive space.

### Software Requirements
- **Operating System:** Windows 10/11, macOS, or Ubuntu Linux.
- **Runtime Environment:** Python 3.10 to 3.14 (Verified on Python 3.14.7 64-bit).
- **Database Engine:** SQLite 3 (Serverless, zero-configuration relational database).
- **Frameworks & Libraries:**
  - `streamlit (>=1.30.0)`: Web application interface and component state management.
  - `scikit-learn (>=1.3.0)`: Machine learning pipeline, Random Forest, model evaluation metrics.
  - `pandas (>=2.0.0)`: Data manipulation, feature engineering, synthetic dataset curation.
  - `numpy (>=1.24.0)`: Matrix operations and numerical utility calculations.
  - `plotly (>=5.18.0)`: Interactive analytics charts (stacked bars, donuts, curves).
  - `joblib (>=1.3.0)`: Fast model serialization and persistence.
  - `python-dotenv`: Environment variable and API key configuration.

---

## 6. System Architecture

SmartPark AI follows a **5-tier decoupled modular architecture**:

```
+-----------------------------------------------------------------------------+
|                          PRESENTATION LAYER (UI)                            |
|  Streamlit 1.67.0 | Plotly Charts | 2D Bay Map | Assistant | Admin Audit    |
+-----------------------------------------------------------------------------+
                                      |
                                      v
+-----------------------------------------------------------------------------+
|                          AGENTIC & INTENT LAYER                             |
|  SmartParkAgent | Dual Engine (Online Gemini/OpenAI + Offline Fallback)     |
|  Human-in-the-Loop Confirmation Gate | Multi-Turn Context Memory            |
+-----------------------------------------------------------------------------+
                                      |
                                      v
+-----------------------------------------------------------------------------+
|                       DECISION & TOOL LAYER (TOOLS)                         |
|  8 Modular Agent Tools | MCDA Weighted Utility Engine (Score: 0-100)        |
|  Dynamic Peak Pricing Surcharge Engine (1.25x Multiplier)                   |
+-----------------------------------------------------------------------------+
                                      |
                                      v
+-----------------------------------------------------------------------------+
|                     PREDICTIVE ANALYTICS LAYER (ML)                         |
|  RandomForestRegressor (100 Trees, Max Depth 12) | R²=0.9775, MAE=0.0359    |
|  Temporal & Weather Feature Encoder | Physical Bounds Clamping              |
+-----------------------------------------------------------------------------+
                                      |
                                      v
+-----------------------------------------------------------------------------+
|                       DATA PERSISTENCE LAYER (DB)                           |
|  SQLite 3 (parking.db) | 6 Relational Tables | Atomic Transactions          |
|  Anti-Double-Booking Interval Collision Engine | Audit Activity Logs        |
+-----------------------------------------------------------------------------+
```

---

## 7. Database Design & Entity-Relationship Model

The relational database (`data/parking.db`) contains 6 normalized tables enforcing foreign key constraints and transactional integrity.

```mermaid
erDiagram
    PARKING_AREAS ||--o{ PARKING_SLOTS : contains
    PARKING_SLOTS ||--o{ RESERVATIONS : booked_in
    USERS ||--o{ RESERVATIONS : places
    USERS ||--o{ AGENT_ACTIVITY_LOGS : performs
    PARKING_AREAS ||--o{ OCCUPANCY_HISTORY : logs

    PARKING_AREAS {
        int id PK
        string code "A, B, C, D"
        string name
        float hourly_rate
        int distance_meters
        int total_slots
        string description
    }

    PARKING_SLOTS {
        int id PK
        int area_id FK
        string slot_number "A-01, B-03..."
        string slot_type "compact, standard, ev"
        string current_status "available, occupied, reserved, maintenance"
        boolean has_ev_charger
        boolean is_handicapped
        string notes
    }

    USERS {
        int id PK
        string username
        string full_name
        string phone
        string email
        string vehicle_plate
    }

    RESERVATIONS {
        int id PK
        string reservation_code UK "RES-XXX-XXXX"
        int user_id FK
        int slot_id FK
        datetime start_time
        datetime end_time
        float total_hours
        float hourly_rate
        float total_fee
        string status "confirmed, active, completed, cancelled"
    }

    OCCUPANCY_HISTORY {
        int id PK
        int area_id FK
        datetime timestamp
        int hour
        int day_of_week
        int is_weekend
        int total_slots
        int occupied_slots
        float occupancy_rate
        string weather_condition
    }

    AGENT_ACTIVITY_LOGS {
        int id PK
        datetime timestamp
        int user_id FK
        string user_prompt
        string agent_mode
        string intent_detected
        text tools_called
        text tool_results
        text recommendation_given
        string booking_status
        text reasoning_summary
    }
```

### Anti-Double-Booking Interval Collision Formula
To mathematically guarantee that no two overlapping reservations can be scheduled on the same slot, the database executes an atomic check prior to record insertion:

$$\text{Collision} \iff (\text{Existing.start} < \text{Requested.end}) \land (\text{Existing.end} > \text{Requested.start})$$

If this condition evaluates to true for any non-cancelled reservation on the slot, SQLite aborts the operation and returns an explicit conflict error.

---

## 8. Machine Learning Predictive Methodology

### 8.1 Dataset Engineering
A realistic synthetic dataset of **5,764 hourly records** (60 days across 4 areas) was generated with real-world urban dynamics:
- **Morning Commute Peak:** 08:00–10:00 (Occupancy up to 98%).
- **Evening Rush Peak:** 17:00–20:00 (Occupancy up to 95%).
- **Lunch Fluctuation:** 12:00–14:00 (Moderate increase).
- **Night Lows:** 23:00–06:00 (Occupancy drops to 5–15%).
- **Weekend Shift:** Saturday/Sunday shifts peak hours toward afternoon leisure hours (13:00–18:00).
- **Weather Dampening:** Rainy/Foggy conditions introduce realistic variance in driver arrival patterns.

### 8.2 Model Training Pipeline
The ML pipeline utilizes `scikit-learn`:
- **Algorithm:** `RandomForestRegressor(n_estimators=100, max_depth=12, random_state=42)`
- **Preprocessing:** One-Hot Encoding for categorical features (`area_code`, `weather`), feature scaling, and 80/20 train/test split.
- **Physical Bounds Clamping:** Predictions are strictly bound to valid physical limits:

$$0.0 \le \hat{y} \le 1.0 \quad \text{and} \quad 0 \le \text{OccupiedBays} \le \text{Capacity}$$

### 8.3 Performance Evaluation & Benchmarking

| Metric | Random Forest Model | Baseline Dummy Regressor (Mean) | Academic Evaluation |
| :--- | :--- | :--- | :--- |
| **$R^2$ Score (Variance Explained)** | **0.9775 (97.75%)** | -0.0011 | Excellent |
| **Mean Absolute Error (MAE)** | **0.0359 (3.59%)** | 0.2931 (29.31%) | **87.74% Error Reduction** |
| **Root Mean Squared Error (RMSE)**| **0.0475 (4.75%)** | 0.3170 (31.70%) | Highly Robust |

---

## 9. Multi-Criteria Recommendation Algorithm (MCDA)

Rather than treating slot selection as a black box, SmartPark AI employs a transparent **Multi-Attribute Utility Theory (MAUT)** model.

### Mathematical Formulation
For each available candidate slot $s$, a normalized composite score $\text{Score}(s) \in [0, 100]$ is computed:

$$\text{Score}(s) = 100 \times \sum_{i \in \{p, d, c, f\}} w_i \cdot S_i(s)$$

Where the sub-utility scores $S_i(s) \in [0, 1]$ are defined as:
1. **Price Utility ($S_p$):**

$$S_p(s) = 1 - \frac{\text{HourlyRate}(s) - \text{MinPrice}}{\text{MaxPrice} - \text{MinPrice}}$$

2. **Distance Utility ($S_d$):**

$$S_d(s) = 1 - \frac{\text{Distance}(s) - \text{MinDist}}{\text{MaxDist} - \text{MinDist}}$$

3. **Crowd Availability Utility ($S_c$):**

$$S_c(s) = 1 - \hat{y}_{\text{occupancy}}(\text{Area}(s))$$

4. **Feature Compatibility Utility ($S_f$):**

$$S_f(s) = 0.5 \cdot \text{EV\_Match}(s) + 0.5 \cdot \text{Accessible\_Match}(s)$$

### Weight Profiles ($\sum w_i = 1.0$)

| Profile Name | $w_p$ (Price) | $w_d$ (Distance) | $w_c$ (Crowd) | $w_f$ (Feature) | Recommended Use Case |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **Balanced** | 0.35 | 0.30 | 0.25 | 0.10 | General optimal trade-off |
| **Cheapest** | 0.60 | 0.15 | 0.15 | 0.10 | Budget-conscious long stays |
| **Closest** | 0.15 | 0.60 | 0.15 | 0.10 | Inclement weather or tight schedule |
| **Least Crowded** | 0.15 | 0.15 | 0.60 | 0.10 | Stress-free parking, wide spaces |

---

## 10. AI Agent Architecture & Reusable Tools

### 10.1 Reusable Agent Tools (`agent/tools.py`)
SmartPark AI implements **8 modular tools** with strict parameter validation:
1. `search_available_slots(area_code, needs_ev, needs_accessible)`: Filters inventory by hardware constraints.
2. `check_slot_details(slot_number)`: Fetches comprehensive bay data and live status.
3. `recommend_parking_slot(duration_hours, preference, max_budget, ...)`: Executes MCDA ranking.
4. `calculate_parking_fee(slot_number, duration_hours, start_hour)`: Evaluates base fees and dynamic peak surcharges.
5. `predict_parking_availability(area_code, hour, day_of_week)`: Invokes ML model for predictive crowd estimates.
6. `create_reservation(slot_number, duration_hours, user_id, confirmed)`: Atomic booking with confirmation safety check.
7. `cancel_reservation(reservation_code, user_id, confirmed)`: Atomic cancellation and slot release.
8. `get_user_reservations(user_id, status)`: Queries booking records.

### 10.2 Human-in-the-Loop Confirmation Protocol
Autonomous agents must not execute irreversible mutations without human consent. When `create_reservation` or `cancel_reservation` is invoked with `confirmed=False`:
1. The tool **does not mutate SQLite records**.
2. It generates a price summary, expiration time, and confirmation token.
3. The agent enters a `pending_confirmation` state and prompts the user: *"Please confirm your booking for Slot C-01 (Rs. 75.00). Reply 'Yes' or 'Confirm' to proceed."*
4. Only when the driver explicitly confirms (`confirmed=True`) is the atomic SQL transaction executed.

---

## 11. Streamlit User Interface Modules & Visual Artifacts

The user interface (`app.py`, running via Streamlit) delivers 8 verified views (tested end-to-end with Streamlit `AppTest`):
1. **Facility Dashboard:** Live capacity dials, hourly yield calculations, Plotly stacked bar charts, and status donut charts.
2. **AI Conversational Assistant:** Natural language chat interface with quick chips, confirmation buttons, and a viva decision inspector.
3. **Find Parking & Recommendations:** Interactive MCDA finder with duration sliders, budget filters, and ranked option cards.
4. **Visual Parking Map:** 2D interactive grid with color-coded bay status, EV and accessibility indicators, and quick-booking modal.
5. **My Reservations:** Driver booking overview with active/confirmed bookings and safe cancellation triggers.
6. **ML Occupancy Predictions:** Interactive 24-hour occupancy curve, multi-area comparison chart, and Phase 2 training plots.
7. **Admin & Audit Panel:** Password-protected management dashboard (configured via `ADMIN_PASSWORD` in `.env`) with manual status overrides and live SQLite audit logs.
8. **About & Viva Guide:** Comprehensive academic documentation, mathematical formulations, and sample viva Q&As.

*(Note: Saved Matplotlib training and evaluation plots generated from Phase 2 are stored locally at `ml/plots/hourly_occupancy_pattern.png`, `ml/plots/model_comparison.png`, `ml/plots/actual_vs_predicted.png`, and `ml/plots/feature_importance.png` and are rendered directly inside Tab 2 of the ML Occupancy Predictions page. Static UI browser screenshots are not embedded in this repository; all 8 views are demonstrated live during the Streamlit presentation.)*

---

## 12. Verification & Testing Results

A comprehensive unit and UI integration test suite was executed across all 5 project phases:

```text
======================================================================
Ran 51 tests in 20.248s
OK
======================================================================
```

| Phase | Test Module | Test Count | Status | Key Verifications |
| :--- | :--- | :---: | :---: | :--- |
| **Phase 1** | `test_database.py` | 6 | **PASS** | 6 Tables created, foreign key constraints, anti-double-booking interval collision prevention, seed counts |
| **Phase 2** | `test_ml.py` | 7 | **PASS** | Dataset schema integrity, model loading, capacity bound clamping, peak vs. night trend verification |
| **Phase 3** | `test_recommendation.py` | 7 | **PASS** | 4 MCDA weight profiles, peak surcharge math, budget exclusions, EV/accessible filtering |
| **Phase 3** | `test_tools.py` | 10 | **PASS** | Tool metadata registry, 8 tool execution contracts, confirmation safety gates |
| **Phase 4** | `test_agent.py` | 12 | **PASS** | Multi-turn confirmation state machine, offline fallback, activity sanitization, mocked online LLM |
| **Phase 5** | `test_ui.py` | 9 | **PASS** | Custom CSS classes, status badge generation, 2D tile layout, dashboard metrics integrity, admin overrides, Streamlit `AppTest` 8-page rendering |
| **Total** | **All Modules** | **51** | **PASS** | **100% Operational Readiness** |

---

## 13. System Limitations & Future Scope

### Limitations
1. **Synthetic Training Data:** While modeled after real metropolitan commuter behavior, the dataset is synthetic and does not reflect sudden weather anomalies or special public holidays.
2. **Single Facility Layout:** The current deployment models a single facility with 4 zones (44 bays), rather than a distributed city-wide network.

### Future Scope
1. **IoT Sensor Integration:** Integrating ultrasonic ground sensors and Raspberry Pi microcontroller gateways via MQTT.
2. **Computer Vision (ANPR):** Deploying YOLOv8 license plate recognition cameras at entry and exit barriers.
3. **Automated Payment Processing:** Integrating Stripe or JazzCash APIs for automatic fee deductions upon vehicle exit.

---

## 14. Conclusion

SmartPark AI demonstrates how modern Artificial Intelligence concepts—autonomous agent orchestration, supervised machine learning, multi-criteria decision mathematics, and relational integrity—can transform an everyday problem like parking into an intelligent, seamless user experience.

By combining an explainable MCDA recommendation algorithm with a Scikit-learn Random Forest regressor ($R^2 = 0.9775$), a zero-cost offline fallback agent, and atomic interval collision prevention, SmartPark AI satisfies all rigorous academic requirements for a Bachelor of Science in Computer Science final AI project.

---

## 15. Academic References

1. Russell, S., & Norvig, P. (2020). *Artificial Intelligence: A Modern Approach* (4th ed.). Pearson.
2. Breiman, L. (2001). Random Forests. *Machine Learning*, 45(1), 5-32.
3. Keeney, R. L., & Raiffa, H. (1993). *Decisions with Multiple Objectives: Preferences and Value Trade-Offs*. Cambridge University Press.
4. Pedregosa, F., et al. (2011). Scikit-learn: Machine Learning in Python. *Journal of Machine Learning Research*, 12, 2825-2830.
5. SQLite Consortium. (2024). *SQLite Database Architecture and Transactional Locking*.
