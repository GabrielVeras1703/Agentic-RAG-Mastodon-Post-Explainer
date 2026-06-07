import json
import sys
import os
from typing import Dict, Any, List

# Ensure we can run this file directly from the backend folder
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.extractor import extract_mastodon_post
from services.search import perform_search_and_rerank
from core.llm_provider import llm_service
from typing import Union, Dict, Any

def plan_and_solve(mastodon_url: str, verbose: bool = False, return_trace: bool = False) -> Union[str, Dict[str, Any]]:
    """
    The main orchestration pipeline.
    1. Ingestion (Mastodon API - grabs text and images)
    2. Agent 1 (Planner - analyzes multimodal context, generates queries)
    3. Search & Triage (DuckDuckGo + FlashRank + Trafilatura)
    4. Agent 2 (Explainer - synthesizes final markdown bullet points)
    """
    # Step 1: Ingestion
    print(f"\n[1/4] Extracting post from: {mastodon_url}")
    post_data = extract_mastodon_post(mastodon_url)
    original_text = post_data['clean_text']
    images = post_data['image_urls']
    
    # Check if there's an image to pass to the Vision model
    primary_image = images[0] if len(images) > 0 else None
    if primary_image:
        print(f"      -> [Multimodal] Found an image! Passing to Claude: {primary_image}")

    # Step 2: Agent 1 (The Planner)
    print("\n[2/4] Agent 1: Analyzing text/image and generating search queries...")
    planner_system = (
        "You are an analytical research planning agent. "
        "Your task is to formulate 1 to 2 highly targeted search engine queries to find missing context "
        "needed to explain the given social media post to a layperson. "
        "If an image is provided, use it to understand the full context (e.g. memes, screenshots). "
        "CRITICAL: Your queries will be passed directly to the DuckDuckGo API. You MUST avoid ALL special characters (like &, ?, #, %). Use ONLY alphanumeric characters and spaces. For example, use 'SP 500' instead of 'S&P 500'. "
        "You MUST return STRICT JSON using DOUBLE QUOTES for all keys and string values. "
        "Schema: {\"reasoning\": \"your thought process\", \"search_queries\": [\"query1\", \"query2\"]}"
    )
    
    planner_user = f"Post Text:\n{original_text}"
    
    # Call the LLM Provider, enforcing JSON extraction and passing the image
    planner_output_json = llm_service.generate_response(
        system_prompt=planner_system,
        user_prompt=planner_user,
        image_url=primary_image,
        expect_json=True
    )
    
    try:
        plan = json.loads(planner_output_json)
        print(f"      -> Planner Reasoning: {plan.get('reasoning')}")
        queries = plan.get("search_queries", [])
    except json.JSONDecodeError as e:
        print(f"[Error] Failed to parse Planner JSON: {e}\nOutput was:\n{planner_output_json}")
        queries = []

    # Step 3: Search & Triage
    print(f"\n[3/4] Searching web for context using {len(queries)} queries...")
    
    # Extract context using our new tools
    web_context_blocks = []
    full_trace_documents = []
    
    for query in queries:
        print(f"      -> Executing Query: {query}")
        # Search DDG, Rerank against original text, Extract HTML
        results = perform_search_and_rerank(query, original_text, top_k=2, verbose=verbose)
        for idx, r in enumerate(results):
            if verbose:
                print(f"         [Rank {idx+1}] Deep Extracted: {r['title']} (URL: {r['url']})")
                print(f"         Preview: {r['content'][:250]}...\n")
            # Truncate to 25,000 characters to give plenty of context without blowing up limits
            truncated_content = r['content'][:25000]
            context_block = f"Title: {r['title']}\nURL: {r['url']}\nContent:\n{truncated_content}"
            web_context_blocks.append(context_block)
            
            # Save the exact same truncated document for the Evaluation Trace
            full_trace_documents.append(f"Title: {r['title']}\nURL: {r['url']}\nContent:\n{truncated_content}")
            
    full_web_context = "\n\n---\n\n".join(web_context_blocks)
    
    # Step 4: Agent 2 (The Explainer)
    print("\n[4/4] Agent 2: Synthesizing final explanation...")
    explainer_system = (
        "You are an expert context explainer. Your task is to EXPLAIN the social media post "
        "by correlating it with the factual context found on the web. "
        "Strict Formatting Rules:\n"
        "- Respond in Markdown format using a bulleted list.\n"
        "- The response MUST contain a MINIMUM of 3 and a MAXIMUM of 5 bullet points.\n"
        "- Explain the context clearly to a layperson.\n"
        "- Never include preambles, greetings, or conclusions.\n"
        "- If a bullet point introduces external facts from the search results, you MUST cite the source using [Source](URL).\n"
        "- If the EXTRACTED WEB DATA is irrelevant or empty, DO NOT complain or apologize. Simply fall back to your internal knowledge to explain the post."
    )
    
    explainer_user = f"ORIGINAL POST:\n{original_text}\n\nEXTRACTED WEB DATA:\n{full_web_context}"
    
    final_explanation = llm_service.generate_response(
        system_prompt=explainer_system,
        user_prompt=explainer_user,
        image_url=primary_image # Pass image here too so the explainer can describe visual jokes/memes accurately
    )
    
    print("\n====== PIPELINE COMPLETE ======\n")
    
    if return_trace:
        return {
            "explanation": final_explanation,
            "web_documents": full_trace_documents,
            "queries": queries,
            "original_post_text": original_text,
            "original_image_url": primary_image
        }
        
    return final_explanation

if __name__ == "__main__":
    # Test execution for the pipeline
    test_url = "https://mastodon.social/@arstechnica/116698984063039344"
    print("Starting End-to-End Pipeline Test...\n")
    result = plan_and_solve(test_url, verbose=True)
    print(result)
