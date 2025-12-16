import os
from dotenv import load_dotenv
from openai import OpenAI

# 1. Load the secret .env file
load_dotenv()

# 2. Get the key from the loaded file
api_key = os.getenv("OPENAI_API_KEY")

# 3. Connect to OpenAI
client = OpenAI(api_key=api_key)
print("✅ Authentication successful! Sending message to GPT...")

# 4. Send a test message
try:
    completion = client.chat.completions.create(
        model="gpt-4o-mini",  # Using the cheaper model for testing
        messages=[
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": "Say 'Hello! Your setup is working perfectly!'"}
        ]
    )
    # 5. Print the result
    print(completion.choices[0].message.content)

except Exception as e:
    print(f"❌ Error: {e}")