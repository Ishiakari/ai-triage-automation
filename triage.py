import os
import time
from typing import Literal
from pydantic import BaseModel, Field
from google import genai
from google.genai import types
from google.genai.errors import APIError, ServerError

# 1. Define the structured data schema using Pydantic
class EmailTriage(BaseModel):
    category: Literal["Network", "Security", "Hardware", "Software", "Unknown"] = Field(
        description="The IT department category this issue belongs to."
    )
    priority: Literal["Low", "Medium", "High", "Critical"] = Field(
        description="The urgency of the issue based on system downtime or security risks."
    )
    summary: str = Field(
        description="A concise, one-sentence summary of the user's core problem."
    )
    suggested_initial_step: str = Field(
        description="The very first technical troubleshooting step an IT engineer should take."
    )

# 2. Initialize the Gemini client
# It automatically reads your key from the GEMINI_API_KEY environment variable
client = genai.Client()

def triage_email(email_content: str) -> EmailTriage:
    """
    Sends raw email content to Gemini and returns a structured Pydantic object.
    """
    system_instruction = (
        "You are an advanced IT Support Triage AI. Your job is to analyze incoming "
        "support emails, categorize them accurately, determine their operational priority, "
        "and provide a brief summary and initial troubleshooting direction."
    )

    # Call the model with Structured Outputs enabled
    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents=f"Please triage the following incoming email:\n\n{email_content}",
        config=types.GenerateContentConfig(
            system_instruction=system_instruction,
            response_mime_type="application/json",
            response_schema=EmailTriage,
            temperature=0.1,  # Low temperature makes the categorization predictable and stable
        ),
    )
    
    # Returns the automatically parsed Pydantic object
    return response.parsed

# --- Simulating the Automation Workflow ---

# Mock Email 1: Critical infrastructure alert
incoming_email_1 = """
Subject: Internet is completely down in Room 302
Hey Support, none of the desktop computers in the computer lab (Room 302) can connect 
to the internet. The router on the wall has a blinking red light next to 'WAN'. 
We have a class starting in 15 minutes, please help!
- Instructor Blanco
"""

# Mock Email 2: Standard hardware request
incoming_email_2 = """
Subject: Need a replacement mouse
Hi, the scroll wheel on my office mouse stopped working today. It clicks fine but won't scroll. 
Can I drop by the IT office later to pick up a spare one? Thanks.
- Zach
"""

# Process the simulated incoming tickets
for i, email in enumerate([incoming_email_1, incoming_email_2], 1):
    print(f"\n--- Processing Email #{i} ---")
    
    try:
        result = triage_email(email)
        
        # Access the clean, structured fields directly in Python
        print(f"Category:  {result.category}")
        print(f"Priority:  {result.priority}")
        print(f"Summary:   {result.summary}")
        print(f"Next Step: {result.suggested_initial_step}")
        
        # Programmatic routing based on the AI's structural decision
        if result.priority in ["High", "Critical"]:
            print("🚨 ACTION TAKEN: Alert sent to IT Slack channel and escalated to on-duty engineer.")
        else:
            print("📋 ACTION TAKEN: Logged into lower-priority support queue.")
            
    except (ServerError, APIError) as e:
        print(f"⚠️ AUTOMATION WARNING: Server temporarily unavailable for Email #{i}.")
        print(f"Details: {e}")
        print("⏭️ SYSTEM ACTION: Skipping this item to prevent pipeline crash. Will retry on next cycle.")
        
    # Give the API a small break (2 seconds) between calls to prevent rate limiting / spikes
    time.sleep(2.0)