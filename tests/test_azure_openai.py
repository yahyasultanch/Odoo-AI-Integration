"""
Test Azure OpenAI connection
"""
import os
from openai import AzureOpenAI
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def test_azure_openai_connection():
    """Test if we can connect to Azure OpenAI and get a response"""
    try:
        # Initialize Azure OpenAI client
        client = AzureOpenAI(
            api_key=os.getenv("AZURE_OPENAI_KEY"),
            api_version=os.getenv("AZURE_OPENAI_API_VERSION"),
            azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT")
        )
        
        print("Testing Azure OpenAI connection...")
        print(f"Endpoint: {os.getenv('AZURE_OPENAI_ENDPOINT')}")
        print(f"Deployment: {os.getenv('AZURE_OPENAI_DEPLOYMENT')}")
        print(f"API Version: {os.getenv('AZURE_OPENAI_API_VERSION')}")
        print("\nSending test request...")
        
        # Send a simple test message
        response = client.chat.completions.create(
            model=os.getenv("AZURE_OPENAI_DEPLOYMENT"),
            messages=[
                {"role": "system", "content": "You are a helpful assistant."},
                {"role": "user", "content": "Say 'Connection successful!' if you can read this."}
            ],
            max_tokens=50
        )
        
        # Print response
        message = response.choices[0].message.content
        print(f"\n✅ SUCCESS! Response from Azure OpenAI:")
        print(f"   {message}")
        print(f"\n   Model: {response.model}")
        print(f"   Tokens used: {response.usage.total_tokens}")
        
        return True
        
    except Exception as e:
        print(f"\n❌ ERROR: Failed to connect to Azure OpenAI")
        print(f"   {type(e).__name__}: {str(e)}")
        return False

if __name__ == "__main__":
    success = test_azure_openai_connection()
    exit(0 if success else 1)
