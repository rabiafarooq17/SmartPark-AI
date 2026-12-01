"""
SmartPark AI - Machine Learning Parking Occupancy Prediction Page
Provides interactive traffic forecasting powered by Scikit-learn Random Forest model.
"""

import sys
import json
from pathlib import Path
from datetime import datetime
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ml.predictor import predict_parking_occupancy, compare_all_areas_at_time
from config import BASE_DIR, MODELS_DIR, PARKING_AREAS
from ui.components import render_header, render_metric_card

ML_MODEL_METRICS_PATH = MODELS_DIR / "model_metrics.json"
ML_PLOTS_DIR = BASE_DIR / "ml" / "plots"


def render_prediction_page():
    """Renders the interactive ML parking prediction interface."""
    render_header(
        title="ML Parking Occupancy Predictor",
        subtitle="Forecasting facility traffic and parking availability using a trained Random Forest Regressor.",
        icon="🧠"
    )

    tab_predictor, tab_eval = st.tabs(["🔮 Interactive Traffic Forecast", "📈 Model Training & Evaluation Metrics"])

    with tab_predictor:
        col_ctrl, col_result = st.columns([1.2, 1.8])

        with col_ctrl:
            st.markdown("### 🎛️ Forecast Parameters")
            
            area_names = {a["code"]: f"Area {a['code']} ({a['name']})" for a in PARKING_AREAS}
            selected_area = st.selectbox(
                "Select Parking Area",
                options=list(area_names.keys()),
                format_func=lambda x: area_names[x],
                index=0
            )

            days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
            current_day_idx = datetime.now().weekday()
            selected_day_name = st.selectbox("Day of Week", options=days, index=current_day_idx)
            day_idx = days.index(selected_day_name)

            current_hr = datetime.now().hour
            selected_hour = st.slider("Time of Day (Hour: 00 - 23)", min_value=0, max_value=23, value=current_hr)

            weather_opts = ["Clear", "Rainy", "Cloudy", "Foggy"]
            selected_weather = st.selectbox("Weather Condition", options=weather_opts, index=0)

        # Execute prediction
        pred = predict_parking_occupancy(
            area_code=selected_area,
            hour=selected_hour,
            day_of_week=day_idx,
            weather=selected_weather
        )

        with col_result:
            st.markdown(f"### 📊 Prediction for **Area {selected_area}** at **{selected_hour:02d}:00**")
            
            occ_pct = pred.get("predicted_occupancy_pct", pred.get("predicted_occupancy_percentage", 0.0))
            crowd = pred.get("crowd_level", "Moderate")
            total_slots = pred.get("total_slots", 10)
            est_occ = pred.get("predicted_occupied_slots", pred.get("estimated_occupied_slots", 0))
            est_avail = pred.get("predicted_available_slots", pred.get("estimated_available_slots", 0))
            explanation = pred.get("explanation", "")

            crowd_colors = {
                "Low": "#10b981",
                "Moderate": "#3b82f6",
                "High": "#f59e0b",
                "Near Capacity": "#ef4444"
            }
            c_color = crowd_colors.get(crowd, "#3b82f6")

            # Progress / Gauge card
            st.markdown(
                f"""
                <div style="background: #ffffff; border: 1px solid #e2e8f0; border-radius: 12px; padding: 20px; box-shadow: 0 1px 3px rgba(0,0,0,0.05); margin-bottom: 16px;">
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px;">
                        <span style="font-size: 1rem; font-weight: 600; color: #475569;">Predicted Occupancy</span>
                        <span style="background: {c_color}22; color: {c_color}; border: 1px solid {c_color}66; padding: 3px 12px; border-radius: 9999px; font-weight: 700; font-size: 0.85rem;">
                            Crowd Level: {crowd}
                        </span>
                    </div>
                    <div style="font-size: 2.5rem; font-weight: 800; color: #0f172a; margin-bottom: 8px;">
                        {occ_pct}%
                    </div>
                    <div style="background-color: #f1f5f9; border-radius: 9999px; height: 12px; overflow: hidden; margin-bottom: 12px;">
                        <div style="background: {c_color}; width: {min(occ_pct, 100)}%; height: 100%;"></div>
                    </div>
                    <div style="display: flex; justify-content: space-between; font-size: 0.9rem; color: #64748b;">
                        <span>Est. Occupied: <b style="color: #0f172a;">{est_occ}</b> / {total_slots} slots</span>
                        <span>Est. Available: <b style="color: #16a34a;">{est_avail}</b> bays</span>
                    </div>
                </div>
                """,
                unsafe_allow_html=True
            )

            st.info(f"💡 **AI Forecast Insight:** {explanation}")

        # Row 2: 24-Hour Forecast Curve for Selected Area & Area Comparison
        st.markdown("---")
        ch_col1, ch_col2 = st.columns([1.5, 1.2])

        with ch_col1:
            st.markdown(f"#### 🕒 24-Hour Occupancy Curve (Area {selected_area} - {selected_day_name})")
            curve_hours = list(range(24))
            curve_preds = [
                predict_parking_occupancy(
                    area_code=selected_area,
                    hour=h,
                    day_of_week=day_idx,
                    weather=selected_weather
                ).get("predicted_occupancy_pct", 0.0)
                for h in curve_hours
            ]

            fig_curve = go.Figure()
            fig_curve.add_trace(go.Scatter(
                x=curve_hours,
                y=curve_preds,
                mode='lines+markers',
                line=dict(color='#2563eb', width=3),
                marker=dict(size=6, color='#1d4ed8'),
                name='Occupancy %'
            ))
            # Highlight currently selected hour
            fig_curve.add_trace(go.Scatter(
                x=[selected_hour],
                y=[occ_pct],
                mode='markers',
                marker=dict(size=14, color='#ef4444', symbol='diamond'),
                name=f'Selected Hour ({selected_hour}:00)'
            ))
            fig_curve.update_layout(
                height=320,
                margin=dict(l=20, r=20, t=10, b=20),
                xaxis=dict(title="Hour of Day (24-hour)", dtick=2),
                yaxis=dict(title="Occupancy Percentage (%)", range=[0, 100]),
                plot_bgcolor='rgba(0,0,0,0)',
                paper_bgcolor='rgba(0,0,0,0)'
            )
            st.plotly_chart(fig_curve, use_container_width=True)

        with ch_col2:
            st.markdown(f"#### 🏢 Multi-Area Comparison at {selected_hour:02d}:00")
            all_comp = compare_all_areas_at_time(hour=selected_hour, day_of_week=day_idx, weather=selected_weather)
            
            df_comp = pd.DataFrame([
                {
                    "Area": f"Area {c['area_code']} ({c['area_name']})",
                    "Occupancy %": c["predicted_occupancy_pct"],
                    "Available Bays": c["predicted_available_slots"]
                }
                for c in all_comp
            ])

            fig_comp = px.bar(
                df_comp,
                x="Occupancy %",
                y="Area",
                orientation='h',
                color="Occupancy %",
                color_continuous_scale="Blues",
                text="Occupancy %"
            )
            fig_comp.update_layout(
                height=320,
                margin=dict(l=20, r=20, t=10, b=20),
                plot_bgcolor='rgba(0,0,0,0)',
                paper_bgcolor='rgba(0,0,0,0)',
                xaxis=dict(range=[0, 100])
            )
            fig_comp.update_traces(texttemplate='%{text:.1f}%', textposition='outside')
            st.plotly_chart(fig_comp, use_container_width=True)

    with tab_eval:
        st.markdown("### 🏆 Scikit-learn Model Evaluation (Viva Presentation)")
        
        # Load model metrics from JSON
        if ML_MODEL_METRICS_PATH.exists():
            with open(ML_MODEL_METRICS_PATH, "r", encoding="utf-8") as f:
                metrics_data = json.load(f)
            
            nested_metrics = metrics_data.get("metrics", {})
            rf_metrics = nested_metrics.get("random_forest", {})
            base_metrics = nested_metrics.get("baseline", {})
            improvement = nested_metrics.get("mae_improvement_pct", 0.0)

            m_col1, m_col2, m_col3, m_col4 = st.columns(4)
            with m_col1:
                render_metric_card("Random Forest R²", f"{rf_metrics.get('r2_score', 0.0):.4f}", "Variance Explained", "🎯")
            with m_col2:
                render_metric_card("RF Test MAE", f"{rf_metrics.get('mae', 0.0):.4f}", "Mean Absolute Error", "📉")
            with m_col3:
                render_metric_card("Baseline MAE", f"{base_metrics.get('mae', 0.0):.4f}", "Dummy Mean Regressor", "⚠️")
            with m_col4:
                render_metric_card("Accuracy Gain", f"+{improvement:.2f}%", "RF vs Baseline Error Reduction", "🚀")

        st.markdown("---")
        st.markdown("#### 📊 Evaluation Visualizations (Phase 2 Artifacts)")
        
        plot_col1, plot_col2 = st.columns(2)
        plot_files = [
            ("hourly_occupancy_pattern.png", "Hourly Commute Patterns by Area"),
            ("model_comparison.png", "Random Forest vs Baseline Comparison"),
            ("actual_vs_predicted.png", "Actual vs Predicted Scatter Plot"),
            ("feature_importance.png", "Random Forest Feature Importances")
        ]

        for i, (p_name, p_title) in enumerate(plot_files):
            target_col = plot_col1 if i % 2 == 0 else plot_col2
            p_path = ML_PLOTS_DIR / p_name
            with target_col:
                st.markdown(f"**{p_title}**")
                if p_path.exists():
                    st.image(str(p_path), use_container_width=True)
                else:
                    st.caption(f"Plot file `{p_name}` not found.")
