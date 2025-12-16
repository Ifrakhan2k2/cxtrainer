import os
import json
import httpx
from openai import OpenAI
from PyPDF2 import PdfReader
from dotenv import load_dotenv

# 1. Setup
load_dotenv()

# The "Unsafe" Fix for your SSL issues
http_client = httpx.Client(verify=False)
client = OpenAI(
    api_key=os.getenv("OPENAI_API_KEY"),
    http_client=http_client
)

def extract_text_from_pdf(uploaded_file):
    """Reads raw text from the PDF."""
    try:
        reader = PdfReader(uploaded_file)
        text = ""
        for page in reader.pages:
            text += page.extract_text()
        return text
    except Exception as e:
        print(f"Error reading PDF: {e}")
        return None

def generate_persona(pdf_text):
    """Creates a DYNAMIC character profile from the PDF."""
    system_instruction = """
    You are an expert AI Simulation Architect. 
    Analyze the Coaching Plan text.
    
    1. Identify the Agent's WEAKNESSES -> Turn these into 'Escalation Triggers' (things that make the customer angry).
    2. Identify the ACTION ITEMS -> Turn these into the 'Winning Condition' (what the agent MUST do).
    
    Return a JSON object with these fields:
    - scenario_setup: Context for the call.
    - emotional_state: Adjectives describing the mood.
    - difficult_behavior: A specific difficult trait to test the weakness (e.g., "Interrupts frequently").
    - winning_condition: The exact action step the agent must perform to pass.
    """
    
    try:
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": system_instruction},
                {"role": "user", "content": f"Coaching Plan:\n{pdf_text}"}
            ],
            response_format={ "type": "json_object" } 
        )
        return json.loads(response.choices[0].message.content)
    except Exception as e:
        print(f"Error generating persona: {e}")
        return {
            "scenario_setup": "Error reading PDF",
            "emotional_state": "Neutral", 
            "difficult_behavior": "None",
            "winning_condition": "System Error"
        }

def evaluate_performance(chat_history, winning_condition):
    """Grades the chat history."""
    system_instruction = """
    You are a QA Compliance Auditor.
    
    ### INPUT DATA
    1. **Winning Conditions:** A text describing what the Agent needed to do.
    2. **Transcript:** A conversation between an Agent and a Customer.

    ### YOUR TASK
    1. Break the "Winning Conditions" text into distinct, granular requirements (e.g., if it says "Apologize and ask for ID", split it into "Apologize" and "Ask for ID").
    2. Review the transcript to see if the Agent satisfied each specific requirement.
    3. Mark each as "Followed" or "Not Followed".

    ### OUTPUT FORMAT (JSON)
    Return a JSON object with this exact structure:
    {
        "overall_passed": boolean (true only if ALL critical conditions are Followed),
        "feedback": "Overall summary of performance",
        "condition_breakdown": [
            {
                "condition": "Short description of the specific rule (e.g. 'Ask for Order ID')",
                "status": "Followed" or "Not Followed",
                "evidence": "Quote from transcript or 'N/A'"
            }
        ]
    }
    """
    
    # Format chat for the LLM
    transcript = "\n".join([f"{msg['role']}: {msg['content']}" for msg in chat_history if msg['role'] != 'system'])
    
    try:
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": system_instruction},
                {"role": "user", "content": f"Winning Condition: {winning_condition}\n\nTranscript:\n{transcript}"}
            ],
            response_format={ "type": "json_object" }
        )
        return json.loads(response.choices[0].message.content)
    except Exception as e:
        print(f"Error evaluating performance: {e}")
        return {
            "overall_passed": False,
            "feedback": "Error during evaluation.",
            "condition_breakdown": []
        }

def get_ai_response(messages):
    """Gets the next chat message from GPT-4."""
    try:
        completion = client.chat.completions.create(
            model="gpt-4o",
            messages=messages,
            stream=True
        )
        return completion
    except Exception as e:
        return f"Error: {str(e)}"