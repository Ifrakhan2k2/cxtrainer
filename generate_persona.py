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
    system_instruction = """
    You are an expert Actor Director. 
    Read the provided Coaching Plan.
    Create a detailed 'Roleplay Persona' for an AI to act out based on the 'What Could Be Better' section.
    
    Return a JSON object with these fields:
    - scenario_setup: Context for the call.
    - emotional_state: Adjectives describing the mood.
    - conversation_style: Instructions on how to speak.
    - difficult_behavior: A specific difficult trait to test the agent.
    - winning_condition: The exact action the agent must take to resolve the call.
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