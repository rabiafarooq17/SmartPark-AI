"""
SmartPark AI - About & University Viva Reference Page
Provides comprehensive architectural documentation, mathematical formulas, and viva questions.
"""

import sys
from pathlib import Path
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ui.components import render_header


def render_about_page():
    """Renders the project architecture, academic mathematical models, and viva guide."""
    render_header(
        title="About SmartPark AI & Academic Guide",
        subtitle="System architecture, mathematical algorithms, machine learning models, and university viva preparation.",
        icon="🎓"
    )

    tab_arch, tab_math, tab_ml, tab_viva = st.tabs([
        "🏗️ System Architecture",
        "📐 Mathematical Algorithms",
        "🧠 Machine Learning Design",
        "🎙️ University Viva Q&A"
    ])

    # Tab 1: System Architecture
    with tab_arch:
        st.markdown("### 🏛️ Multi-Tier Modular Architecture")
        st.markdown(
            """
            SmartPark AI is organized into clean, independent architectural layers:
            
            1. **Presentation Layer (Streamlit & Plotly):**
               - Modern responsive UI with 7 dedicated pages.
               - 2D facility map with color-coded bay status, EV and accessibility indicators.
               - Conversational assistant with tool execution inspector.
            2. **Agentic Core & Intent Layer (`agent/`):**
               - **Dual Engine:** Real LLM API (Google Gemini / OpenAI) with automatic fallback to **100% Offline Rule/Intent Engine**.
               - **Human-in-the-Loop Guardrail:** State-changing actions (`create_reservation`, `cancel_reservation`) strictly require explicit user confirmation.
               - **Audit Trail:** Every agent turn and tool invocation is logged into SQLite.
            3. **Decision & Tool Layer (`recommendation/` & `agent/tools.py`):**
               - 8 modular tools for search, inspection, calculation, prediction, and booking.
               - Multi-Criteria Decision Analysis (MCDA) ranking with customizable utility weights.
            4. **Predictive Analytics Layer (`ml/`):**
               - Scikit-learn Random Forest Regressor trained on 5,760 hourly temporal records.
               - Outperforms baseline dummy regressor by over 87% in Mean Absolute Error.
            5. **Data Persistence Layer (`database/`):**
               - SQLite relational schema with 6 tables, foreign key constraints, and atomic transactions.
               - Interval collision checking for anti-double-booking guarantee.
            """
        )

    # Tab 2: Mathematical Algorithms
    with tab_math:
        st.markdown("### 📐 Algorithmic & Mathematical Formulations")
        
        st.markdown("#### 1. Multi-Criteria Decision Analysis (MCDA) Scoring")
        st.markdown(
            """
            Parking slots are ranked using a multi-attribute utility function:
            
            $$\\text{Score}(s) = 100 \\times \\sum_{i \\in \\{p, d, c, f\\}} w_i \\cdot S_i(s)$$
            
            Where:
            - $S_p(s) = 1 - \\frac{\\text{HourlyRate}(s) - \\text{MinRate}}{\\text{MaxRate} - \\text{MinRate}}$ *(Price Utility)*
            - $S_d(s) = 1 - \\frac{\\text{Distance}(s) - \\text{MinDistance}}{\\text{MaxDistance} - \\text{MinDistance}}$ *(Distance Utility)*
            - $S_c(s) = 1 - \\text{OccupancyRate}(\\text{Area}(s))$ *(Crowd Utility)*
            - $S_f(s) = \\text{FeatureMatch}(s)$ *(EV / Disability Compatibility)*
            - $\\sum w_i = 1.0$ across all preference profiles (`balanced`, `cheapest`, `closest`, `least_crowded`).
            """
        )

        st.markdown("#### 2. Anti-Double-Booking Collision Algorithm")
        st.markdown(
            """
            Two reservations for slot $S$ overlap if and only if:
            
            $$\\text{Collision} \\iff (\\text{Start}_{\\text{existing}} < \\text{End}_{\\text{requested}}) \\land (\\text{End}_{\\text{existing}} > \\text{Start}_{\\text{requested}})$$
            
            This is executed inside an atomic SQLite transaction before any reservation record is inserted.
            """
        )

        st.markdown("#### 3. Dynamic Peak-Hour Pricing")
        st.markdown(
            """
            $$\\text{Total Fee} = \\text{BaseRate} \\times \\text{Duration} \\times \\begin{cases} 1.25 & \\text{if } \\text{Hour} \\in [8, 10] \\cup [17, 20] \\\\ 1.00 & \\text{otherwise} \\end{cases}$$
            """
        )

    # Tab 3: Machine Learning Design
    with tab_ml:
        st.markdown("### 🧠 Machine Learning Model Specifications")
        st.markdown(
            """
            | Parameter | Specification |
            | :--- | :--- |
            | **Model Architecture** | `RandomForestRegressor(n_estimators=100, max_depth=12, random_state=42)` |
            | **Target Variable** | Parking bay occupancy percentage ($y \\in [0.0, 1.0]$) |
            | **Input Features** | Hour of day (0-23), Day of week (0-6), Is Weekend (0/1), Total slots, Area code (One-Hot), Weather |
            | **Dataset Size** | 5,760 hourly temporal records across 4 facility areas (60 days) |
            | **Test $R^2$ Score** | **0.9775** (97.75% of occupancy variance explained) |
            | **Test MAE** | **0.0359** (vs. Baseline Mean Regressor MAE: **0.2931**) |
            | **Test RMSE** | **0.0475** |
            | **Safety Guardrail** | Clamped strictly to physical bounds: $0 \\le \\text{OccupiedSlots} \\le \\text{TotalCapacity}$ |
            """
        )

    # Tab 4: Viva Q&A
    with tab_viva:
        st.markdown("### 🎙️ University Viva Exam Preparation")
        
        qa_pairs = [
            (
                "Q1: Why is SmartPark AI an 'AI Agent' and not just a standard CRUD web application?",
                "SmartPark AI demonstrates core agentic characteristics: it autonomously interprets natural language requests, decomposes user intent, decides which specific tools to invoke from an extensible registry, observes the environment (database and ML predictions), applies multi-criteria utility optimization, and adheres to safety guardrails before executing state mutations."
            ),
            (
                "Q2: How does the agent prevent double-booking if two users reserve simultaneously?",
                "We enforce double-booking prevention at both the agent tool layer and the SQLite database layer. An interval overlap algorithm checks whether (existing_start < requested_end AND existing_end > requested_start) within an atomic transaction. If a collision is detected, the transaction aborts with a clear conflict response."
            ),
            (
                "Q3: Why did you implement a dual-engine (LLM + Offline Fallback)?",
                "In real-world deployment and academic viva demonstrations, external cloud LLM APIs can suffer from latency, rate limits, quota exhaustion, or internet disconnections. The offline fallback ensures 100% operational reliability, zero-cost execution, and guarantees the examiner can test the application anytime."
            ),
            (
                "Q4: What is the purpose of the Human-in-the-Loop Confirmation Gate?",
                "Autonomous AI agents must not make irreversible real-world decisions (like financial transactions, booking deductions, or cancellations) without human approval. Our agent enters a 'pending_confirmation' state with a confirmation token, strictly awaiting explicit driver confirmation before mutating database records."
            ),
            (
                "Q5: How does the Recommendation Engine balance price and distance?",
                "We use Multi-Criteria Decision Analysis (MCDA). We normalize both price and distance to a [0, 1] utility scale and compute a weighted sum based on user-selected profiles: 'cheapest' places 60% weight on price, 'closest' places 60% weight on walking distance, and 'balanced' distributes weights evenly."
            )
        ]

        for question, answer in qa_pairs:
            with st.expander(f"📌 {question}"):
                st.write(answer)
