"""
Azure OpenAI service wrapper
"""
import os
import json
from typing import List, Dict, Any
from openai import AzureOpenAI
from dotenv import load_dotenv

load_dotenv()

class AIService:
    def __init__(self):
        self.client = AzureOpenAI(
            api_key=os.getenv("AZURE_OPENAI_KEY"),
            api_version=os.getenv("AZURE_OPENAI_API_VERSION"),
            azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT")
        )
        self.deployment = os.getenv("AZURE_OPENAI_DEPLOYMENT")
    
    def chat_completion(self, messages: List[Dict[str, str]], 
                       temperature: float = 0.7,
                       max_tokens: int = 1000) -> str:
        """Get chat completion from Azure OpenAI"""
        response = self.client.chat.completions.create(
            model=self.deployment,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens
        )
        return response.choices[0].message.content
    
    def extract_order_from_email(self, email_content: str) -> Dict[str, Any]:
        """
        Extract order details from customer email using AI
        Returns comprehensive contact and order information
        """
        system_prompt = """You are an order processing assistant. Extract order details and contact information from customer emails.
Return a JSON object with this exact structure:
{
    "customer_name": "Full Name",
    "customer_email": "email@example.com",
    "company": "Company Name (if mentioned)",
    "phone": "Phone number",
    "mobile": "Mobile number",
    "street": "Street address",
    "city": "City",
    "zip": "Postal code",
    "country": "Country name",
    "state": "State/Province",
    "job_position": "Job title/position",
    "website": "Website URL",
    "vat": "VAT/Tax ID",
    "products": [
        {"name": "Product Name", "quantity": 2, "price": 100.00}
    ],
    "notes": "Any additional notes or special requests"
}

EXTRACTION RULES:
- Look for contact details in email signature, body, and headers
- Extract all available fields - set to null if not found
- For country: Belgium is default if not specified
- Phone/Mobile: extract any phone numbers found
- Company: look for company names in signature or from field
- Address: extract complete address if present
- Job title: look in signature (e.g., "CEO", "Manager", "Director")
- VAT: look for VAT numbers, tax IDs, or company registration numbers
- Be thorough but accurate - only extract what's clearly stated"""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Extract order details from this email:\n\n{email_content}"}
        ]
        
        response = self.chat_completion(messages, temperature=0.3, max_tokens=500)
        
        try:
            # Extract JSON from response
            response = response.strip()
            if response.startswith("```json"):
                response = response[7:]
            if response.startswith("```"):
                response = response[3:]
            if response.endswith("```"):
                response = response[:-3]
            return json.loads(response.strip())
        except json.JSONDecodeError as e:
            raise ValueError(f"Failed to parse AI response as JSON: {e}\nResponse: {response}")
