import sys
import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn

# Ensure we can import our services
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from services.agent_pipeline import plan_and_solve

app = FastAPI(title="Contextual Post Explainer API")

# Enable CORS so the React frontend can talk to this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ExplainRequest(BaseModel):
    url: str

class ExplainResponse(BaseModel):
    explanation: str

@app.post("/api/explain", response_model=ExplainResponse)
async def explain_post(request: ExplainRequest):
    try:
        if not request.url:
            raise HTTPException(status_code=400, detail="URL cannot be empty")
            
        print(f"\n---> Received API request to explain: {request.url}")
        # Run the full agentic pipeline
        result = plan_and_solve(request.url, verbose=True)
        return ExplainResponse(explanation=result)
        
    except Exception as e:
        print(f"[Error] API failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    print("Starting FastAPI server on http://localhost:8000")
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
