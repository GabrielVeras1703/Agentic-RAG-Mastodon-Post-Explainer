import requests
import re
from bs4 import BeautifulSoup
from typing import Dict, Any, List

class ExtractorError(Exception):
    """Custom exception for extraction failures."""
    pass

def extract_mastodon_post(url: str) -> Dict[str, Any]:
    """
    Extracts text and media from a Mastodon post URL using its public API.
    
    Args:
        url (str): The public URL of the Mastodon post.
        
    Returns:
        Dict[str, Any]: A dictionary containing clean text, image URLs, author, and timestamp.
    """
    # Extract domain and post ID from URL
    match = re.match(r'(https://[^/]+)/@[^/]+/(\d+)', url)
    if not match:
        raise ExtractorError(f"Invalid Mastodon URL format: {url}")
        
    domain = match.group(1)
    post_id = match.group(2)
    
    api_url = f"{domain}/api/v1/statuses/{post_id}"
    
    try:
        response = requests.get(api_url, timeout=10)
        response.raise_for_status()
    except requests.RequestException as e:
        raise ExtractorError(f"Failed to fetch data from Mastodon API: {e}")
        
    data = response.json()
    
    # Extract and clean HTML content into plain text
    html_content = data.get('content', '')
    clean_text = BeautifulSoup(html_content, "html.parser").get_text(separator="\n").strip()
    
    # Extract image URLs from media attachments
    image_urls: List[str] = []
    for media in data.get('media_attachments', []):
        if media.get('type') == 'image' and 'url' in media:
            image_urls.append(media.get('url'))
            
    return {
        'clean_text': clean_text,
        'image_urls': image_urls,
        'author': data.get('account', {}).get('username', 'Unknown'),
        'created_at': data.get('created_at'),
        'original_url': data.get('url', url)
    }
