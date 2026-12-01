# SmartPark AI: 50 Comprehensive Viva Questions & Model Answers
## BS Computer Science – Artificial Intelligence Project Viva Guide

This guide is designed for beginners. Each question includes:
1. **The Question** asked by the university examiner.
2. **Simple Beginner-Friendly Answer:** Plain English that you can speak directly in your viva.
3. **SmartPark AI Example:** How our exact project implements this concept.
4. **Technical Explanation:** Academic depth to impress the examiner and secure top marks.

---

### Category 1: Python Fundamentals in SmartPark AI

#### Q1: Why did you choose Python for developing SmartPark AI?
- **Simple Answer:** Python is the industry standard for Artificial Intelligence and Machine Learning. It has powerful libraries for ML (Scikit-learn), data analysis (Pandas), web interfaces (Streamlit), and databases (SQLite).
- **SmartPark AI Example:** We used Python 3.14 to build everything from the ML predictor and recommendation engine to the Streamlit UI without needing different languages.
- **Technical Explanation:** Python provides unified cross-platform execution, dynamic typing, rich standard libraries (`sqlite3`, `json`, `datetime`, `unittest`), and vectorized computation via NumPy.

#### Q2: What are Python decorators and where did you use them?
- **Simple Answer:** A decorator is a function that takes another function, adds some behavior to it, and returns it without modifying the original code.
- **SmartPark AI Example:** In `agent/core.py`, we used `@property` to turn methods like `provider_type` and `pending_confirmation` into readable attributes like `agent.provider_type`.
- **Technical Explanation:** `@property` implements the Python descriptor protocol, allowing getter and setter encapsulation while maintaining clean dot-notation syntax.

#### Q3: What is the purpose of `sys.path.insert(0, str(PROJECT_ROOT))` in your scripts?
- **Simple Answer:** It tells Python where the root folder of our project is so that any script inside subfolders (like `database/init_db.py` or `ml/train_model.py`) can easily import modules from other folders.
- **SmartPark AI Example:** When running `python database/init_db.py`, without this line Python would say `ModuleNotFoundError: No module named 'config'`.
- **Technical Explanation:** By default, Python puts the script's immediate directory into `sys.path[0]`. Prepending the absolute path of `PROJECT_ROOT` ensures consistent absolute package imports across submodules.

#### Q4: How does SmartPark AI handle JSON serialization of custom objects?
- **Simple Answer:** SQLite stores text, but our agent deals with Python dictionaries and lists. We convert Python dictionaries into JSON strings to save them, and decode them back when reading.
- **SmartPark AI Example:** In `database/queries.py::log_agent_activity()`, we use `json.dumps(tools_called)` and `default=str` to safely store agent tool calls into the `agent_activity_logs` table.
- **Technical Explanation:** `json.dumps(obj, default=str)` gracefully handles non-serializable objects (such as `datetime` objects or NumPy floats) by coercing them to strings, avoiding `TypeError: Object not JSON serializable`.

---

### Category 2: SQLite & Database Engineering

#### Q5: Why did you use SQLite instead of MySQL or PostgreSQL?
- **Simple Answer:** SQLite is a serverless, self-contained database stored in a single file (`data/parking.db`). It requires zero setup, runs fast locally, and is ideal for university projects and embedded systems.
- **SmartPark AI Example:** Anyone can clone our repository and run the application instantly without installing or configuring a MySQL server.
- **Technical Explanation:** SQLite complies with ACID (Atomicity, Consistency, Isolation, Durability) properties, supports SQL transactions, foreign keys, and WAL (Write-Ahead Logging) with zero network latency.

#### Q6: How do you enforce relational data integrity in SQLite?
- **Simple Answer:** We enabled foreign key constraints (`PRAGMA foreign_keys = ON;`) so child records cannot reference non-existent parent records.
- **SmartPark AI Example:** If someone attempts to book a slot with an invalid `area_id = 999`, SQLite rejects the insertion with a `FOREIGN KEY constraint failed` error.
- **Technical Explanation:** SQLite does not enable foreign keys by default for backward compatibility. In `database/connection.py`, we set a connection factory hook executing `PRAGMA foreign_keys = ON;` on every connection.

#### Q7: How does SmartPark AI prevent double-booking if two users request the same slot at the same time?
- **Simple Answer:** We use an interval collision formula inside an atomic database transaction. Before creating any booking, the system checks if the new time overlaps with any existing booking.
- **SmartPark AI Example:** If Slot A-01 is booked from 10:00 to 12:00, and a user tries to book it from 11:00 to 13:00, the system detects the overlap and rejects the request.
- **Technical Explanation:** Overlap condition: `(existing.start_time < requested.end_time) AND (existing.end_time > requested.start_time)`. This is checked inside `BEGIN IMMEDIATE TRANSACTION` so concurrent transactions are locked.

#### Q8: What is an atomic database transaction?
- **Simple Answer:** "All or nothing." Either every step in the transaction succeeds, or if anything fails, all changes are undone (rolled back) so the database is never left corrupted.
- **SmartPark AI Example:** When booking a slot in `queries.py::create_reservation_record()`, we insert the reservation AND update the slot status to `'reserved'`. If one fails, `conn.rollback()` restores the slot to `'available'`.
- **Technical Explanation:** Atomicity is enforced using `conn.commit()` upon successful completion of all operations and `conn.rollback()` in the `except` block.

---

### Category 3: Machine Learning & Dataset Engineering

#### Q9: What is the Machine Learning task in SmartPark AI?
- **Simple Answer:** It is a supervised regression task that predicts the future occupancy percentage of a parking area based on the hour, day of the week, and weather.
- **SmartPark AI Example:** Predicting that Area A will be 98% full at 9:00 AM on Monday, but only 12% full at 2:00 AM on Sunday.
- **Technical Explanation:** The model maps multi-dimensional input vectors $\mathbf{x} = [\text{hour}, \text{day}, \text{is\_weekend}, \text{weather}, \text{area\_code}]$ to a continuous target variable $\hat{y} \in [0.0, 1.0]$.

#### Q10: Why did you create a synthetic dataset instead of using real sensor data?
- **Simple Answer:** Real parking facilities rarely share months of continuous IoT sensor logs. We engineered a realistic synthetic dataset of 5,764 records that mirrors real urban commute patterns.
- **SmartPark AI Example:** Our synthetic data explicitly models morning rush hours (8-10 AM), evening commute (5-8 PM), and weekend leisure peaks.
- **Technical Explanation:** Synthetic data generation allows controllable testing of edge cases (e.g., severe weather anomalies, capacity extremes) and ensures reproducible evaluation for academic viva examination.

#### Q11: What features (independent variables) does your ML model use?
- **Simple Answer:** We use 5 main features: Hour of the day (0-23), Day of the week (0-6), Is Weekend (0 or 1), Parking Area (A, B, C, D), and Weather condition (Clear, Rainy, Cloudy, Foggy).
- **SmartPark AI Example:** For Area D on a rainy Tuesday at 5 PM: `hour=17`, `day_of_week=1`, `is_weekend=0`, `area_code='D'`, `weather='Rainy'`.
- **Technical Explanation:** Categorical features (`area_code`, `weather`) are one-hot encoded into binary columns, while temporal features are maintained as numerical inputs.

---

### Category 4: Random Forest Regressor

#### Q12: What is a Random Forest Regressor and how does it work?
- **Simple Answer:** A Random Forest is an ensemble of many Decision Trees. Each tree makes an individual prediction, and the forest averages all predictions together to give a stable and accurate final result.
- **SmartPark AI Example:** In `ml/train_model.py`, we created a forest of 100 decision trees (`n_estimators=100`) to predict occupancy.
- **Technical Explanation:** Random Forest uses *Bagging* (Bootstrap Aggregating) and feature subsampling. Each tree is trained on a bootstrap sample of the dataset, reducing variance without increasing bias.

#### Q13: Why choose Random Forest over Linear Regression or a Neural Network?
- **Simple Answer:** Parking traffic is non-linear (occupancy spikes abruptly at 8 AM and drops at night). Linear regression cannot capture sharp peaks easily, and neural networks require massive data and high compute. Random Forest handles non-linear patterns effortlessly.
- **SmartPark AI Example:** Random Forest captured the dual-peak curve (morning and evening rush) with an $R^2$ of 0.9775, whereas linear regression had high errors.
- **Technical Explanation:** Decision trees partition feature space using orthogonal hyperplanes, effectively modeling step-functions and interaction terms without requiring feature scaling or iterative gradient descent.

#### Q14: What is overfitting and how did you prevent it?
- **Simple Answer:** Overfitting is when a model memorizes the training data perfectly but fails on new unseen test data. We prevented it by limiting tree depth and splitting our data into train and test sets.
- **SmartPark AI Example:** We capped tree depth to `max_depth=12` and used an 80/20 train/test split.
- **Technical Explanation:** Unconstrained decision trees can grow until every leaf has pure samples (variance explosion). Restricting `max_depth` and requiring minimum samples per leaf acts as regularization.

---

### Category 5: Model Evaluation Metrics (MAE, RMSE, R²)

#### Q15: What is Mean Absolute Error (MAE) and what was your result?
- **Simple Answer:** MAE is the average difference between what the model predicted and what actually happened. Our MAE is 0.0359, meaning on average the model is off by only 3.59%.
- **SmartPark AI Example:** In a 10-slot parking area, an error of 3.59% is less than half a parking bay.
- **Technical Explanation:** $\text{MAE} = \frac{1}{n} \sum_{i=1}^n |y_i - \hat{y}_i|$. It measures error in the same units as the target variable and is robust against extreme outliers.

#### Q16: What is Root Mean Squared Error (RMSE) and why is it important?
- **Simple Answer:** RMSE squares errors before averaging them, meaning it penalizes large mistakes much more heavily than small ones. Our RMSE is 0.0475 (4.75%).
- **SmartPark AI Example:** If our model predicted 90% full when a lot was actually empty (0%), RMSE would heavily punish that big mistake.
- **Technical Explanation:** $\text{RMSE} = \sqrt{\frac{1}{n} \sum_{i=1}^n (y_i - \hat{y}_i)^2}$. Because errors are squared, RMSE is sensitive to large deviations and serves as an upper bound for MAE.

#### Q17: What does an R-squared ($R^2$) score of 0.9775 mean?
- **Simple Answer:** $R^2$ measures how well the model explains the variations in parking traffic. 0.9775 means our model explains 97.75% of all traffic patterns in the test data.
- **SmartPark AI Example:** Only 2.25% of occupancy variation is unexplained noise or randomness.
- **Technical Explanation:** $R^2 = 1 - \frac{\sum (y_i - \hat{y}_i)^2}{\sum (y_i - \bar{y})^2}$. A score of 1.0 represents a perfect fit, while 0.0 represents a baseline model that simply predicts the mean.

#### Q18: What was your Baseline Model and how did Random Forest compare to it?
- **Simple Answer:** Our baseline was a "Dummy Mean Regressor" that always predicted the average occupancy (48%). Its MAE was 0.2931 (29.3%). Our Random Forest reduced error by 87.7% down to 0.0359.
- **SmartPark AI Example:** During peak hours, the baseline still guessed 48% (which was completely wrong), while Random Forest accurately predicted 98%.
- **Technical Explanation:** Comparing against a dummy baseline proves to examiners that the machine learning model genuinely learned meaningful feature dependencies rather than exploiting trivial averages.

---

### Category 6: Multi-Criteria Recommendation Engine (MCDA)

#### Q19: What is Multi-Criteria Decision Analysis (MCDA)?
- **Simple Answer:** It is a mathematical method for choosing the best option when you have multiple conflicting goals, such as wanting the lowest price while also wanting the shortest walking distance.
- **SmartPark AI Example:** Area A is closest (15m) but costs Rs. 80/hr. Area C is cheap (Rs. 30/hr) but is 110m away. MCDA balances both based on user preference.
- **Technical Explanation:** We implement Multi-Attribute Utility Theory (MAUT). Each criterion is normalized to a $[0, 1]$ utility scale and combined via a linear additive weighting formula: $U(s) = \sum w_i S_i(s)$.

#### Q20: What are the 4 preference profiles in SmartPark AI?
- **Simple Answer:**
  1. `Balanced`: 35% price, 30% distance, 25% crowd, 10% features.
  2. `Cheapest`: 60% price, 15% distance, 15% crowd, 10% features.
  3. `Closest`: 15% price, 60% distance, 15% crowd, 10% features.
  4. `Least Crowded`: 15% price, 15% distance, 60% crowd, 10% features.
- **SmartPark AI Example:** When a user selects `cheapest`, Slot C-01 (Rs. 30/hr) ranks #1. When they select `closest`, Slot A-01 (15m) ranks #1.
- **Technical Explanation:** Dynamic weight re-allocation ensures that user priorities directly dictate the gradient of the utility hyper-plane.

#### Q21: How do you normalize criteria like price and distance so they can be added together?
- **Simple Answer:** You cannot add rupees to meters directly. We use Min-Max scaling to convert both into a unitless score between 0.0 (worst) and 1.0 (best).
- **SmartPark AI Example:** For price: $S_p = 1 - \frac{\text{Rate} - \text{Min}}{\text{Max} - \text{Min}}$. The cheapest slot gets 1.0, and the most expensive gets 0.0.
- **Technical Explanation:** Feature normalization ensures that high-magnitude variables (like distance in meters: 15–110) do not dominate low-magnitude variables (like price in rupees: 30–80).

#### Q22: How does dynamic peak pricing work in SmartPark AI?
- **Simple Answer:** During peak traffic hours (8–10 AM and 5–8 PM), a 1.25x surcharge (25% extra) is automatically added to base hourly rates.
- **SmartPark AI Example:** Area B base rate is Rs. 50/hr. During 9:00 AM rush hour, it costs $50 \times 1.25 = \text{Rs. } 62.50\text{/hr}$.
- **Technical Explanation:** Implemented in `config.py::is_peak_hour()`. Peak pricing models congestion pricing economics, encouraging drivers to park during off-peak windows.

---

### Category 7: AI Agent Architecture & Dual-Engine Design

#### Q23: What makes SmartPark AI an "AI Agent" rather than just a chatbot or CRUD app?
- **Simple Answer:** A CRUD app only reads and writes rows when you click buttons. SmartPark AI perceives user intent, reasons about goals, decides which tools to call, observes tool outputs, and applies safety guardrails before taking action.
- **SmartPark AI Example:** When a driver asks *"Where should I park for 3 hours on a budget?"*, the agent chooses `recommend_parking_slot`, runs MCDA calculations, and explains why Slot C-01 is best.
- **Technical Explanation:** The agent follows the **Perceive $\to$ Reason $\to$ Act $\to$ Observe** loop. It has autonomous tool selection capabilities and stateful memory.

#### Q24: What is the Dual-Engine Architecture in SmartPark AI?
- **Simple Answer:** It has two brains:
  1. **Online LLM:** Connects to Google Gemini or OpenAI when an API key is available.
  2. **Offline Fallback:** A 100% local rule-and-intent engine that runs with zero internet and zero cost.
- **SmartPark AI Example:** If you have no Gemini API key or your Wi-Fi disconnects during the viva exam, the agent switches to offline mode automatically without crashing!
- **Technical Explanation:** Handled by `agent/llm_provider.py::get_llm_provider()`. If the API key is missing or an HTTP network timeout occurs, it falls back gracefully to `LocalFallbackAgent`.

#### Q25: Why is the Offline Fallback essential for university viva demonstrations?
- **Simple Answer:** Cloud APIs can fail due to expired API keys, quota exhaustion, network firewalls, or internet outages. The offline fallback guarantees that our project will always run 100% reliably in front of the examiner.
- **SmartPark AI Example:** Examiners can run the entire live demonstration completely offline on localhost.
- **Technical Explanation:** Offline deterministic execution isolates the demonstration from third-party runtime dependencies and guarantees $O(1)$ response latency.

---

### Category 8: Tool Calling & Reusable Functions

#### Q26: What is "Tool Calling" (or Function Calling) in AI agents?
- **Simple Answer:** Tool calling is giving the AI agent a set of Python functions it can execute to get real data or take actions, rather than guessing or making things up.
- **SmartPark AI Example:** The agent cannot know slot availability from memory, so it calls `search_available_slots()`.
- **Technical Explanation:** We define tools with structured JSON schemas (`AGENT_TOOLS_METADATA`). The agent matches user prompts to tool signatures, extracts arguments, executes the tool, and parses the structured response.

#### Q27: How many tools does SmartPark AI have and what are they?
- **Simple Answer:** We have 8 tools in `agent/tools.py`:
  1. `search_available_slots` (filter slots)
  2. `check_slot_details` (bay details)
  3. `recommend_parking_slot` (MCDA ranking)
  4. `calculate_parking_fee` (fee + peak surcharge)
  5. `predict_parking_availability` (ML occupancy prediction)
  6. `create_reservation` (book a bay)
  7. `cancel_reservation` (cancel booking)
  8. `get_user_reservations` (view booking history)
- **Technical Explanation:** Tools are registered in a centralized dictionary dispatcher (`execute_tool(tool_name, args)`), enabling decoupled extensibility.

---

### Category 9: Human-in-the-Loop & Safety Guardrails

#### Q28: What is the "Human-in-the-Loop" (HITL) safety mechanism?
- **Simple Answer:** It is a safety rule that prevents an AI agent from making irreversible changes (like spending money or booking a space) without first asking the human for explicit confirmation.
- **SmartPark AI Example:** When a user says *"Book slot C-01"*, the agent does NOT book it immediately. It shows a price quote and asks: *"Please confirm your booking for Slot C-01 (Rs. 75.00). Reply 'Yes' or 'Confirm'."*
- **Technical Explanation:** Enforced in `agent/tools.py::create_reservation()`. If `confirmed=False`, it returns a state `status="pending_confirmation"` with a confirmation token. The database transaction is executed ONLY when `confirmed=True`.

#### Q29: What happens if a user says "No" or cancels during the confirmation prompt?
- **Simple Answer:** The pending action is discarded, no database changes are made, and the agent responds politely that the action was cancelled.
- **SmartPark AI Example:** If you say *"no, cancel it"*, Slot C-01 remains available for other drivers.
- **Technical Explanation:** The agent resets `self.pending_action = None` and logs the cancellation in `agent_activity_logs` as `booking_status='cancelled_by_user'`.

---

### Category 10: Natural Language Processing (NLP) & Intent Parsing

#### Q30: How does the offline fallback agent understand user requests without an LLM?
- **Simple Answer:** It uses regular expressions (regex) and semantic keyword matching to detect the user's intent, extract slot numbers, durations, and preferences.
- **SmartPark AI Example:** If a prompt contains *"cheapest"*, intent is mapped to `recommend_parking_slot` with `preference='cheapest'`. If it contains *"slot B-02"*, it extracts slot `'B-02'`.
- **Technical Explanation:** Implemented in `agent/local_fallback.py`. Pattern matchers extract entities using regex `r'([A-D])-?([0-9]{2})'` and numeric duration capture `r'(\d+)\s*(?:hour|hr)'`.

#### Q31: How does SmartPark AI maintain conversation context across multiple turns?
- **Simple Answer:** It stores conversation messages in a list `conversation_history` and keeps track of any waiting confirmation in `pending_action`.
- **SmartPark AI Example:** Turn 1: *"Book slot B-01 for 2 hours."* $\to$ Turn 2: *"Yes."* The agent remembers in Turn 2 that "Yes" refers to booking Slot B-01.
- **Technical Explanation:** `SmartParkAgent` maintains stateful instance variables: `self.conversation_history` and `self.pending_action`. Streamlit persists this across re-renders using `st.session_state["agent"]`.

---

### Category 11: Security & Activity Logging

#### Q32: How does SmartPark AI protect API keys and sensitive credentials?
- **Simple Answer:** We never hardcode API keys in the source code. We store them in an external `.env` file that is ignored by Git (`.gitignore`).
- **SmartPark AI Example:** `.env` contains `GEMINI_API_KEY=your_key_here`, while `.env.example` provides an empty template for other developers.
- **Technical Explanation:** Loaded dynamically at runtime via `python-dotenv`. This adheres to the Twelve-Factor App methodology for config separation.

#### Q33: How does SmartPark AI sanitize activity logs to protect driver privacy?
- **Simple Answer:** Before saving user messages into the database audit log, we mask sensitive tokens (like phone numbers, passwords, and API keys) with asterisks.
- **SmartPark AI Example:** A phone number `0300-1234567` is logged as `0300-***-***`.
- **Technical Explanation:** Handled by `agent/activity_logger.py::sanitize_log_text()`. Regex masks credit card formats, phone numbers, and bearer authorization headers before calling SQL insert.

---

### Category 12: Streamlit Web Architecture

#### Q34: What is Streamlit and how does it work?
- **Simple Answer:** Streamlit is an open-source Python framework that allows developers to create interactive, modern web applications purely in Python without writing HTML, CSS, or JavaScript.
- **SmartPark AI Example:** Our entire frontend (`app.py`, 2D parking map, live dashboard, and chat assistant) is written in Python.
- **Technical Explanation:** Streamlit uses a reactive execution model: whenever a user interacts with a widget (slider, button, text box), Python re-executes the script from top to bottom while preserving cache and session state.

#### Q35: What is `st.session_state` and why is it crucial in your project?
- **Simple Answer:** Since Streamlit re-runs the code on every click, regular variables get wiped out. `st.session_state` is a dictionary that survives re-runs so user chat messages and logins are never lost.
- **SmartPark AI Example:** We use `st.session_state["messages"]` to keep the chat history and `st.session_state["admin_authenticated"]` to remember admin login.
- **Technical Explanation:** `st.session_state` is a session-scoped key-value store associated with the user's browser WebSocket connection.

#### Q36: How did you implement custom CSS in Streamlit?
- **Simple Answer:** We created `ui/styles.py` with custom CSS classes and injected them using `st.markdown(CUSTOM_CSS, unsafe_allow_html=True)`.
- **SmartPark AI Example:** We designed `.slot-tile`, `.metric-card`, and status badges (`.badge-available`, `.badge-occupied`) with sleek shadows and hover effects.
- **Technical Explanation:** CSS overrides default DOM elements and applies responsive Flexbox styling, Inter typography, and color-coded status backgrounds.

---

### Category 13: Software Testing & Quality Assurance

#### Q37: What testing framework did you use and how many tests did you write?
- **Simple Answer:** We used Python's built-in `unittest` framework and wrote **51 comprehensive unit and integration tests** across all 5 project phases (including Streamlit `AppTest` verification for all 8 UI pages).
- **SmartPark AI Example:** Running `python -m unittest discover tests` executes all 51 tests and outputs `OK` in ~20 seconds.
- **Technical Explanation:** Tests cover database constraints, ML prediction ranges, MCDA weight sensitivity, agent multi-turn confirmation transitions, and UI HTML generation.

#### Q38: Can you explain one critical unit test you wrote?
- **Simple Answer:** `test_04_anti_double_booking_prevention` in `tests/test_database.py`. It books Slot A-01, tries to book an overlapping time on the same slot, and verifies that SQLite rejects the second booking.
- **Technical Explanation:** The test asserts `with self.assertRaises(ValueError):` when attempting to book a slot that violates the interval overlap condition.

---

### Category 14: Project Architecture & Code Quality

#### Q39: What design patterns did you use in SmartPark AI?
- **Simple Answer:**
  1. **Singleton/Factory Pattern:** `get_llm_provider()` creates and caches the LLM provider.
  2. **Strategy Pattern:** MCDA preference profiles (`balanced`, `cheapest`, `closest`, `least_crowded`) apply different weighting algorithms.
  3. **Dispatcher Pattern:** `execute_tool()` dispatches tool calls to matching functions.
  4. **State Machine Pattern:** Agent tracks conversation turns and pending confirmation states.
- **Technical Explanation:** Applying recognized Gang of Four (GoF) patterns ensures separation of concerns, high cohesion, and low coupling.

#### Q40: What is the folder structure of your project and why is it organized this way?
- **Simple Answer:**
  - `agent/`: AI brain, LLM providers, offline fallback, and tools.
  - `database/`: SQLite schema, connections, queries, and initialization.
  - `ml/`: Dataset, training script, predictor, and model evaluation plots.
  - `recommendation/`: MCDA utility algorithm and preference weights.
  - `ui/`: Streamlit pages, visual map, and CSS styling.
  - `tests/`: Automated unit and integration test suites.
  - `docs/`: Academic project reports, presentation slides, and guides.
- **Technical Explanation:** Modular packaging adheres to standard Python project packaging conventions and enables independent module testing.

---

### Category 15: Practical Viva Scenario Questions

#### Q41: "Show me how the system handles a driver who needs an EV charger."
- **Answer:** In the Assistant, type *"I need a parking space with an EV charger for 2 hours."* The agent calls `recommend_parking_slot(needs_ev=True)`. The engine filters out all standard slots and recommends Slot D-01 or A-01 (which have EV pedestals).

#### Q42: "What happens if a driver specifies a budget that is too low?"
- **Answer:** If a driver sets a maximum budget of Rs. 40 for 2 hours, the engine checks the cheapest available slot (Area C: Rs. 30/hr = Rs. 60 total). Since Rs. 60 > Rs. 40, the system informs the user: *"No slots match your budget (Minimum fee for 2h is Rs. 60)."* It handles the constraint safely without crashing.

#### Q43: "How does the admin panel work?"
- **Answer:** Navigate to *Admin & Audit Panel* and authenticate using the administrator password configured in `.env` (`ADMIN_PASSWORD`). The admin can manually change any slot status (e.g., mark Slot B-01 as 'Maintenance'), inspect the SQLite activity logs, or view all reservations.

#### Q44: "How does the system know when a slot should be released after cancellation?"
- **Answer:** When a reservation is cancelled, `queries.py::cancel_reservation_record()` checks if there is any *other* confirmed reservation currently active on that slot. If none exists, it updates `parking_slots.current_status = 'available'`.

---

### Category 16: Final Comprehensive Viva Questions

#### Q45: What was the hardest technical challenge in this project and how did you solve it?
- **Answer:** Ensuring that the AI agent never hallucinates a successful reservation. We solved this by creating the Human-in-the-Loop Confirmation Gate: separating the price estimation step (`confirmed=False`) from the database mutation step (`confirmed=True`).

#### Q46: How would you scale SmartPark AI to handle 50,000 parking slots across an entire city?
- **Answer:**
  1. Migrate SQLite to PostgreSQL with TimescaleDB for high-throughput time-series occupancy data.
  2. Implement Redis caching for frequent slot status queries.
  3. Deploy the Streamlit frontend and FastAPI backend into Docker containers on Kubernetes.

#### Q47: Why did you use Scikit-learn rather than Deep Learning (PyTorch/TensorFlow)?
- **Answer:** Our dataset consists of tabular temporal and categorical data (5,764 records). Empirical research consistently shows that tree-based ensembles (Random Forest, XGBoost) outperform Deep Learning on tabular data with smaller sample sizes, train 50x faster, and require zero GPU compute.

#### Q48: How do you verify that your ML model did not overfit?
- **Answer:** We evaluated the model on a completely separate test set (20% holdout) that the model never saw during training. The test MAE was 0.0359 and test $R^2$ was 0.9775, confirming strong generalization without memorization.

#### Q49: What is the time complexity of the MCDA recommendation algorithm?
- **Answer:** It is $O(N)$ where $N$ is the number of available slots. It performs a single linear pass to filter constraints, compute normalized utility scores, and a quick sort $O(N \log N)$ to rank the top $K$ options. For 44 slots, execution takes less than 2 milliseconds.

#### Q50: If you had one more month to work on this project, what feature would you add?
- **Answer:** I would integrate real-time Computer Vision using YOLOv8 to automatically detect occupied parking bays from overhead CCTV camera video feeds, feeding live status directly into our SQLite database.
