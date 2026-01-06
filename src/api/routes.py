from fastapi import APIRouter, HTTPException
from src.api.schemas import CurriculumRequest, CurriculumResponse, HealthResponse
from src.agent_graph import forge_app
from src.config import settings
from qdrant_client import QdrantClient

router = APIRouter()

@router.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint"""
    # Check Qdrant connection
    qdrant_ready = False
    try:
        client = QdrantClient(host=settings.qdrant_host, port=settings.qdrant_port)
        collections = client.get_collections()
        qdrant_ready = True
    except:
        pass
    
    return HealthResponse(
        status="healthy",
        version="1.0.0",
        groq_configured=bool(settings.groq_api_key),
        qdrant_ready=qdrant_ready
    )

@router.post("/generate", response_model=CurriculumResponse)
async def generate_curriculum(request: CurriculumRequest):
    """
    Generate inclusive curriculum content using the AI agent workflow.
    
    This endpoint triggers the LangGraph agent which will:
    1. Retrieve relevant standards from Qdrant
    2. Generate initial curriculum draft (async)
    3. Audit for accessibility and quality (async)
    4. Revise if needed (up to max_iterations)
    5. Return the final approved content
    """
    try:
        # Prepare initial state
        initial_state = {
            "topic": request.topic,
            "target_standard_id": request.standard_id,
            "iteration": 0,
            "quality_check_passed": False,
            "current_draft": "",
            "critique_feedback": "",
            "standard_description": ""
        }
        
        # Run the agent workflow asynchronously
        final_state = await forge_app.ainvoke(initial_state)
        
        # Construct response
        return CurriculumResponse(
            success=True,
            topic=request.topic,
            standard_id=final_state.get('target_standard_id', 'General'),
            standard_description=final_state.get('standard_description', ''),
            content=final_state.get('current_draft', ''),
            iterations=final_state.get('iteration', 0),
            quality_passed=final_state.get('quality_check_passed', False),
            critique_feedback=final_state.get('critique_feedback', '')
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error generating curriculum: {str(e)}"
        )

@router.get("/standards/search")
async def search_standards(query: str, limit: int = 5):
    """Search for standards by query"""
    from src.standards_loader import StandardsDatabase
    
    try:
        db = StandardsDatabase()
        results = await db.query_standards(query, n_results=limit)
        
        return {
            "query": query,
            "results": [
                {
                    "id": doc.metadata.get("id"),
                    "description": doc.page_content,
                    "level": doc.metadata.get("level"),
                    "cluster": doc.metadata.get("cluster")
                }
                for doc in results
            ]
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error searching standards: {str(e)}"
        )