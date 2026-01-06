from fastmcp import FastMCP
from src.standards_loader import StandardsDatabase
from src.config import settings
from typing import List, Optional
import asyncio

# Initialize FastMCP server
mcp = FastMCP("Curriculum Standards Server")

# Initialize standards database
standards_db = StandardsDatabase()

@mcp.tool()
async def search_standards(query: str, limit: int = 5) -> List[dict]:
    """
    Search for educational standards by topic or description.
    
    Args:
        query: The search query (e.g., "fractions", "water cycle")
        limit: Maximum number of results to return
    
    Returns:
        List of matching standards with their IDs and descriptions
    """
    results = await standards_db.query_standards(query, n_results=limit)
    
    return [
        {
            "id": doc.metadata.get("id", "Unknown"),
            "description": doc.page_content,
            "level": doc.metadata.get("level", "Unknown"),
            "cluster": doc.metadata.get("cluster", "None")
        }
        for doc in results
    ]

@mcp.tool()
async def get_standard_by_id(standard_id: str) -> Optional[dict]:
    """
    Retrieve a specific standard by its exact ID.
    
    Args:
        standard_id: The standard ID (e.g., "K.CC.B.4")
    
    Returns:
        Dictionary containing standard details, or None if not found
    """
    doc = await standards_db.get_standard_by_id(standard_id)
    
    if doc:
        return {
            "id": doc.metadata.get("id"),
            "description": doc.page_content,
            "level": doc.metadata.get("level"),
            "cluster": doc.metadata.get("cluster"),
            "source": doc.metadata.get("source")
        }
    return None

@mcp.resource("standards://list")
async def list_all_standards() -> str:
    """
    List all available standards in the database.
    Returns a formatted string of all standards.
    """
    return "Standards database contains Common Core standards. Use search_standards() to query."

# Run the MCP server
if __name__ == "__main__":
    mcp.run(transport="stdio")