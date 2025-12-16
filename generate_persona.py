import os
import json
import httpx    # Checks bypassed
from openai import OpenAI
from PyPDF2 import PdfReader
from dotenv import load_dotenv

# 1. Load the API Key
load_dotenv()

# --- THE FIX: IGNORE SSL ERRORS ---
http_client = httpx.Client(verify=False)

client = OpenAI(
    api_key=os.getenv("OPENAI_API_KEY"),
    http_client=http_client
)
# ----------------------------------

def extract_text_from_pdf(pdf_path):
    try:
        reader = PdfReader(pdf_path)
        text = ""
        for page in reader.pages:
            text += page.extract_text()
        return text
    except FileNotFoundError:
        print(f"Error: Could not find file named {pdf_path}")
        return None

def generate_simulation_prompt(coaching_plan_text):
   """
    Analyzes the coaching text to build a persona that specifically tests
    the identified weaknesses and rewards the identified action steps.
    """
    
    system_instruction = """
    ### ROLE
    You are an expert AI Simulation Architect. Your goal is to create a realistic roleplay scenario to test a Support Agent based on their specific coaching plan.

    ### INPUT ANALYSIS
    Read the provided text. Search for sections describing:
    - **Weaknesses / What could be better / Gaps:** These are the Agent's failure points.
    - **Action Steps / Key Learnings / To-Do:** These are the skills the Agent must demonstrate.
    - **Context:** Any mention of specific call types (billing, delivery, refunds).

    ### GENERATION LOGIC (THE INVERSION METHOD)
    1. **Topic Selection:** Map the issue to one of these: [Resend order confirmation, Trouble with discount/offer, Delivered but not received, Cart/checkout issues, Refund inquiries, Rewards redemption, Receipt request]. If it fits none, create a custom topic.
    2. **Persona Construction:**
       - If the agent lacks empathy, create a **High Emotion/Frustrated** persona.
       - If the agent is too slow, create an **Impatient/Rushed** persona.
       - If the agent gives wrong info, create a **Detail-Oriented/Skeptical** persona.
    3. **Guardrails (The Test):** - **Escalation Trigger:** The persona must get ANGRY if the agent repeats a "Weakness" found in the text.
       - **Resolution Trigger:** The persona must only CALM DOWN if the agent performs an "Action Step" found in the text.

    ### OUTPUT FORMAT (JSON ONLY)
    Return a single JSON object. Do not include markdown formatting.
    {
        "simulation_meta": {
            "topic": "The selected topic",
            "difficulty_level": "Hard (if multiple weaknesses) or Medium",
            "scenario_summary": "One sentence describing the situation."
        },
        "customer_persona": {
            "name": "A realistic name",
            "profile": "Who they are (e.g., 'Busy professional', 'Confused elderly person')",
            "mood": "Starting emotional state",
            "tone_instructions": "How the AI should speak (e.g., 'Cut the agent off', 'Ask repeated questions')",
            "opening_message": "The first thing the customer says."
        },
        "dynamic_behaviors": {
            "escalation_triggers": [
                "SPECIFIC behavior based on Agent Weakness 1",
                "SPECIFIC behavior based on Agent Weakness 2"
            ],
            "deescalation_triggers": [
                "SPECIFIC behavior based on Agent Action Step 1",
                "SPECIFIC behavior based on Agent Action Step 2"
            ]
        },
        "evaluation_checklist": [
            "Did the agent [Action Step 1]?",
            "Did the agent avoid [Weakness 1]?"
        ]
    }
    """

    print("Analyzing PDF and generating persona... (this may take a few seconds)")
    
    # We suppress the warning messages so your terminal stays clean
    import logging
    logging.getLogger("httpx").setLevel(logging.ERROR)

    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[
            {"role": "system", "content": system_instruction},
            {"role": "user", "content": f"Here is the coaching plan:\n\n{coaching_plan_text}"}
        ],
        response_format={ "type": "json_object" } 
    )

    return response.choices[0].message.content

# --- MAIN EXECUTION ---
pdf_filename = "testing email from chat 1765534996.pdf" 

print(f"Reading {pdf_filename}...")
pdf_text = extract_text_from_pdf(pdf_filename)

if pdf_text:
    persona_json = generate_simulation_prompt(pdf_text)
    
    with open("persona.json", "w") as f:
        f.write(persona_json)
        
    print("\nSUCCESS! Persona generated and saved to 'persona.json'.")
    print("Preview of generated persona:")
    print(persona_json)