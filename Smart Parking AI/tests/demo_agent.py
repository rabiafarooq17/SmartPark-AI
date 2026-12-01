import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from agent.core import SmartParkAgent

agent = SmartParkAgent(provider="offline", user_id=1)

print("--- DEMO 1: CHEAPEST PARKING REQUEST ---")
r1 = agent.chat("Find me the cheapest available parking space for 3 hours")
print(f"User: 'Find me the cheapest available parking space for 3 hours'")
print(f"Agent Mode: {r1['agent_mode']}")
print(f"Tools Called: {r1['tools_called']}")
print(f"Agent Response:\n{r1['response']}\n")

print("--- DEMO 2: ML AVAILABILITY FORECAST ---")
r2 = agent.chat("Is Area A crowded at 9 AM?")
print(f"User: 'Is Area A crowded at 9 AM?'")
print(f"Tools Called: {r2['tools_called']}")
print(f"Agent Response:\n{r2['response']}\n")

print("--- DEMO 3: MULTI-TURN BOOKING WITH CONFIRMATION SAFEGUARD ---")
agent.reset_conversation()
r3_a = agent.chat("Please book slot B-08 for 2 hours")
print(f"Turn 1 User: 'Please book slot B-08 for 2 hours'")
print(f"Booking Status: {r3_a['booking_status']}")
print(f"Agent Response:\n{r3_a['response']}\n")

r3_b = agent.chat("Yes, confirm reservation")
print(f"Turn 2 User: 'Yes, confirm reservation'")
print(f"Booking Status: {r3_b['booking_status']}")
print(f"Agent Response:\n{r3_b['response']}\n")
