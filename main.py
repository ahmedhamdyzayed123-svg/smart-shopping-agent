import asyncio
from fastapi import FastAPI, BackgroundTasks, HTTPException, status
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import httpx

app = FastAPI(
    title="Smart Shopping AI Agent",
    description="Autonomous market analysis agent with resilience guardrails and async execution.",
    version="1.0.0"
)

# --- Schemas ---
class SearchQuery(BaseModel):
    product_name: str = Field(..., min_length=2)
    max_budget: Optional[float] = None
    max_iterations: int = Field(default=3, ge=1, le=5)

class ProductResult(BaseModel):
    title: str
    price: float
    vendor: str
    authenticity_score: float

class AgentResponse(BaseModel):
    task_id: str
    query: str
    status: str
    results: List[ProductResult]
    fallback_triggered: bool

# --- Mock Circuit Breaker Cache ---
LOCAL_CACHE: Dict[str, List[Dict[str, Any]]] = {
    "default": [
        {"title": "Cached Sample Item", "price": 99.99, "vendor": "Local Store", "authenticity_score": 0.95}
    ]
}

# --- Agentic Logic ---
async def fetch_vendor_data(client: httpx.AsyncClient, query: str) -> List[Dict[str, Any]]:
    # Simulating external supplier API fetch with potential timeout
    try:
        # Placeholder for external HTTP call
        await asyncio.sleep(0.5) 
        return [
            {"title": f"{query.capitalize()} Pro", "price": 149.99, "vendor": "Supplier Alpha", "authenticity_score": 0.92},
            {"title": f"{query.capitalize()} Lite", "price": 89.99, "vendor": "Supplier Beta", "authenticity_score": 0.88}
        ]
    except Exception:
        return []

@app.get("/health")
async def health_check():
    return {"status": "operational", "agent": "Smart Shopping Agent"}

@app.post("/analyze", response_model=AgentResponse)
async def analyze_market(query: SearchQuery, background_tasks: BackgroundTasks):
    fallback_triggered = False
    results = []
    
    # Loop Guardrail Implementation
    iterations = 0
    async with httpx.AsyncClient(timeout=3.0) as client:
        while iterations < query.max_iterations:
            iterations += 1
            try:
                fetched_data = await fetch_vendor_data(client, query.product_name)
                if fetched_data:
                    results = fetched_data
                    break
            except Exception:
                # Fault-Tolerant Circuit Breaker fallback
                fallback_triggered = True
                results = LOCAL_CACHE.get("default", [])
                break

    if not results and not fallback_triggered:
        fallback_triggered = True
        results = LOCAL_CACHE.get("default", [])

    parsed_results = [ProductResult(**item) for item in results]
    
    return AgentResponse(
        task_id=f"task_{query.product_name}_001",
        query=query.product_name,
        status="COMPLETED",
        results=parsed_results,
        fallback_triggered=fallback_triggered
    )
