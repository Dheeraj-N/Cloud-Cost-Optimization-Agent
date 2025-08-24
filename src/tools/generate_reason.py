import os
import logging
from dotenv import load_dotenv
import openai

# Load environment variables
load_dotenv()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
openai.api_key = OPENAI_API_KEY

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)

def generate_reason(resource: dict) -> str:
    """
    Generate AI reasoning for why a resource should be terminated, resized, or kept.
    """
    try:
        prompt = f"""
        You are a cloud cost optimization expert.
        Explain why this AWS resource should be {resource.get('action', 'unknown')}.
        
        Resource details:
        Service: {resource.get('service')}
        Instance/Class: {resource.get('instance_class', 'N/A')}
        Monthly Cost: {resource.get('monthly_cost_usd', 'N/A')}
        Metrics: {resource.get('metrics', {})}
        Size/Volume: {resource.get('size_gb', 'N/A')}
        
        Provide a concise, human-readable reason for this action.
        """
        
        response = openai.chat.completions.create(
            model="gpt-4.1-mini",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7,
            max_tokens=200
        )
        return response.choices[0].message.content.strip()
    
    except Exception as e:
        logging.error(f"OpenAI reason generation failed: {e}")
        return "Failed to generate reason"
