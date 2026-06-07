import os
import requests
import base64
from dotenv import load_dotenv
import anthropic
from typing import Optional, Dict, Any, List

# Load environment variables
load_dotenv()

class LLMProviderError(Exception):
    """Custom exception for LLM provider failures."""
    pass

class ClaudeProvider:
    """
    A service class to interact with Anthropic's Claude API.
    Isolated to ensure modularity and ease of provider swapping.
    """
    def __init__(self):
        api_key = os.environ.get("ANTHROPIC_API_KEY")
        
        if not api_key:
            raise LLMProviderError("Anthropic API key not found in environment variables.")
            
        self.client = anthropic.Anthropic(api_key=api_key)
        self.default_model = "claude-haiku-4-5-20251001"
        
    def generate_response(
        self, 
        system_prompt: str, 
        user_prompt: str, 
        image_url: Optional[str] = None, 
        model: Optional[str] = None,
        max_tokens: int = 4096,
        expect_json: bool = False
    ) -> str:
        """
        Sends a request to Claude. 
        Supports optional image URLs for multimodal input and strict JSON output forcing.
        """
        target_model = model or self.default_model
        
        # Prepare the message content list
        content_blocks: List[Dict[str, Any]] = []
        
        # 1. Handle multimodal input if an image URL is provided
        if image_url:
            try:
                img_response = requests.get(image_url, timeout=10)
                img_response.raise_for_status()
                image_base64 = base64.b64encode(img_response.content).decode('utf-8')
                media_type = img_response.headers.get('Content-Type', 'image/jpeg')
                
                content_blocks.append({
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": media_type,
                        "data": image_base64
                    }
                })
            except Exception as e:
                raise LLMProviderError(f"Failed to fetch or encode image: {e}")
                
        # 2. Add the main text prompt
        content_blocks.append({
            "type": "text",
            "text": user_prompt
        })
        
        # 3. Setup the API call arguments
        api_kwargs = {
            "model": target_model,
            "max_tokens": max_tokens,  # Increased from 1024 to 4096 so it never truncates explanations
            "system": system_prompt,
            "messages": [
                {"role": "user", "content": content_blocks}
            ]
        }
        
        try:
            response = self.client.messages.create(**api_kwargs)
            text_output = response.content[0].text
            
            if expect_json:
                # Robust cleanup: Use regex to extract only the valid JSON object or array
                # just in case the LLM appends trailing markdown tags (like ```json) or text
                import re
                json_match = re.search(r'(\{.*\}|\[.*\])', text_output, re.DOTALL)
                if json_match:
                    return json_match.group(1)
                return text_output
                
            return text_output
            
        except Exception as e:
            raise LLMProviderError(f"Failed to generate response from Anthropic: {e}")

# Global instance for easy importing
llm_service = ClaudeProvider()
