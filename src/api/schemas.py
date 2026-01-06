from pydantic import BaseModel, Field
from typing import Optional

class CurriculumRequest(BaseModel):
    """Request schema for curriculum generation"""
    topic: str = Field(..., description="The topic or subject for the curriculum")
    standard_id: Optional[str] = Field(None, description="Specific standard ID (e.g., K.CC.B.4)")
    
    class Config:
        json_schema_extra = {
            "example": {
                "topic": "Introduction to Fractions",
                "standard_id": "3.NF.A.1"
            }
        }

class CurriculumResponse(BaseModel):
    """Response schema for curriculum generation"""
    success: bool
    topic: str
    standard_id: str
    standard_description: str
    content: str
    iterations: int
    quality_passed: bool
    critique_feedback: str
    
    class Config:
        json_schema_extra = {
            "example": {
                "success": True,
                "topic": "Introduction to Fractions",
                "standard_id": "3.NF.A.1",
                "standard_description": "Standard description here...",
                "content": "<h2>Lesson content...</h2>",
                "iterations": 2,
                "quality_passed": True,
                "critique_feedback": "APPROVED"
            }
        }

class HealthResponse(BaseModel):
    """Health check response"""
    status: str
    version: str
    groq_configured: bool
    qdrant_ready: bool