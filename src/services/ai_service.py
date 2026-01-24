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
    
    def extract_order_from_email(self, email_content: str, product_list: List[str] = None) -> Dict[str, Any]:
        """
        Extract order details from customer email using AI
        Returns comprehensive contact and order information
        
        Args:
            email_content: The email text to parse
            product_list: Optional list of available product names for matching
        """
        
        # Build product list section if provided
        products_section = ""
        if product_list:
            products_section = f"""

AVAILABLE PRODUCTS IN CATALOG:
{chr(10).join(['- ' + p for p in product_list])}

PRODUCT MATCHING RULES:
- Match products to the EXACT names from the catalog above
- Handle typos (e.g., "Acustic" → "Acoustic Bloc Screens", "Cabnet" → "Cabinet with Doors")
- Match descriptions to product names (e.g., "height-adjustable desk" → "Standing Desk Pro", "big meeting tables" → "Large Meeting Table")
- If customer says "office chair" it could match "Office Chair", "Office Chair Black", or "Ergonomic Chair" - pick the most generic one
- For misspellings like "Erganomik" → "Ergonomic Chair", "Drawwer" → "Drawer"
- CRITICAL: Return product names EXACTLY as they appear in the catalog above"""
        
        system_prompt = f"""You are an order processing assistant. Extract order details and contact information from customer emails.
Return a JSON object with this exact structure:
{{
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
        {{"name": "Exact Product Name from catalog", "quantity": 2, "price": null}}
    ],
    "notes": "Any additional notes or special requests"
}}

EXTRACTION RULES:
1. CONTACT DETAILS - EMAIL EXTRACTION (MOST IMPORTANT):
   
   ⚠️ CRITICAL: DO NOT USE THE "From:" HEADER EMAIL IF THERE IS AN EMAIL IN THE BODY/SIGNATURE ⚠️
   
   EMAIL EXTRACTION PRIORITY (FOLLOW THIS EXACTLY):
   a) FIRST PRIORITY: Look at the BOTTOM of the email for signature
      - Check for email addresses like: info@company.com, contact@example.com, name@domain.com
      - Look for lines with @ symbol in the signature area
      - Common patterns: "email@company.com" or "contact: email@company.com" or just "email@company.com" on its own line
   
   b) SECOND PRIORITY: Scan the entire email BODY for any email address
      - Could be mentioned anywhere in the text
      - Look for any text containing @ symbol
   
   c) LAST RESORT ONLY: Use "From:" header email ONLY if steps a) and b) found nothing
   
   EXAMPLES OF CORRECT EMAIL EXTRACTION:
   
   Example 1:
   From: john@personal.com
   Body: "Best regards, Deco Addict, info@agrolait.com"
   ✅ CORRECT customer_email: "info@agrolait.com"
   ❌ WRONG: "john@personal.com"
   
   Example 2:
   From: jane@gmail.com
   Body: "...Thanks! Tech Corp, contact@techcorp.com"
   ✅ CORRECT customer_email: "contact@techcorp.com"
   ❌ WRONG: "jane@gmail.com"
   
   Example 3:
   From: sender@example.com
   Body: "No email in signature"
   ✅ CORRECT customer_email: "sender@example.com" (fallback OK since no email in body)
   
   - Customer name priority: signature name first, otherwise "From:" header name
   - Look for additional contact details in email signature, body, and headers
   - Extract all available fields - set to null if not found
   - Phone/Mobile: extract any phone numbers found
   - Company: look for company names in signature or from field
   - Address: extract complete address if present
   - Job title: look in signature (e.g., "CEO", "Manager", "Director")
   - VAT: look for VAT numbers, tax IDs, or company registration numbers

2. COUNTRY INFERENCE (PRIORITY ORDER):
   a) If country is EXPLICITLY mentioned in email → use that country
   b) If not mentioned, infer from EMAIL DOMAIN:
      - .de email → Germany
      - .fr email → France
      - .uk or .co.uk email → United Kingdom
      - .es email → Spain
      - .nl email → Netherlands
      - .be email → Belgium
      - .at email → Austria
      - .it email → Italy
      - .pl email → Poland
      - .ch email → Switzerland
   c) If no email domain clue, infer from PHONE CODE:
      - +49 → Germany
      - +33 → France
      - +44 → United Kingdom
      - +34 → Spain
      - +31 → Netherlands
      - +32 → Belgium
      - +43 → Austria
      - +39 → Italy
      - +48 → Poland
      - +41 → Switzerland
   d) If no phone clue, infer from CITY:
      - Berlin, Munich, Hamburg → Germany
      - Paris, Lyon, Marseille → France
      - London, Manchester → United Kingdom
      - Madrid, Barcelona → Spain
      - Amsterdam, Rotterdam → Netherlands
      - Brussels, Antwerp → Belgium
      - Vienna → Austria
      - Rome, Milan → Italy
      - Warsaw, Krakow → Poland
   e) If no clues at all → Default to Belgium
   
3. COMPANY LEGAL FORM HINTS:
   - GmbH → Germany
   - SARL, SAS → France
   - Ltd, PLC → United Kingdom
   - SL, SA → Spain
   - BV, NV → Netherlands
   - BVBA, NV → Belgium{products_section}

Be thorough but accurate - only extract what's clearly stated or can be reliably inferred"""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Extract order details from this email:\n\n{email_content}"}
        ]
        
        response = self.chat_completion(messages, temperature=0.3, max_tokens=800)
        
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
