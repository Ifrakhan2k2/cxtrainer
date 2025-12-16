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
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"), http_client=http_client)

def extract_text_from_pdf(uploaded_file):
    """Reads raw text from the PDF."""
    try:
        reader = PdfReader(uploaded_file)
        text = ""
        for page in reader.pages:
            text += page.extract_text()
        return text
    except Exception as e:
        return None

def generate_persona(pdf_text):
    """Creates the character profile from the PDF."""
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
    
    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[
            {"role": "system", "content": system_instruction},
            {"role": "user", "content": f"Coaching Plan:\n{pdf_text}"}
        ],
        response_format={ "type": "json_object" } 
    )
    return json.loads(response.choices[0].message.content)

def evaluate_performance(chat_history, winning_condition):
    """Grades the chat history."""
    system_instruction = """
    You are a QA Evaluator.
    Analyze the chat transcript. 
    Did the Trainee (User) satisfy the "Winning Condition"?
    
    Output JSON:
    - passed: boolean
    - feedback: Short explanation.
    - key_moment: Quote the success/fail message.
    """
    
    # Format chat for the LLM
    transcript = "\n".join([f"{msg['role']}: {msg['content']}" for msg in chat_history if msg['role'] != 'system'])
    
    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[
            {"role": "system", "content": system_instruction},
            {"role": "user", "content": f"Winning Condition: {winning_condition}\n\nTranscript:\n{transcript}"}
        ],
        response_format={ "type": "json_object" }
    )
    return json.loads(response.choices[0].message.content)

def get_ai_response(messages):
    """Gets the next chat message from GPT-4."""
    completion = client.chat.completions.create(
        model="gpt-4o",
        messages=messages,
        stream=True
    )
    return completion