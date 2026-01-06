#!/usr/bin/env python3
"""
Setup script to initialize the Qdrant standards database.
Run this once before starting the API server.
"""

import sys
import os
import asyncio

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.standards_loader import StandardsDatabase
from src.config import settings

async def test_query(db):
    """Run a test query to verify the database is working."""
    print("Running test query...")
    results = await db.query_standards("kindergarten counting", n_results=2)
    
    if results:
        print(f"✓ Found {len(results)} results")
        print()
        print("Sample result:")
        print(f"  ID: {results[0].metadata.get('id')}")
        print(f"  Content: {results[0].page_content[:100]}...")
    else:
        print("⚠ No results found in test query")

def main():
    print("="*60)
    print("Inclusive Curriculum Forge - Database Setup")
    print("="*60)
    print()
    
    print(f"Qdrant host: {settings.qdrant_host}:{settings.qdrant_port}")
    print(f"Collection: {settings.qdrant_collection_name}")
    print()
    
    print("Initializing standards database...")
    print("This will download the achieve-the-core dataset and build the vector store.")
    print("This may take several minutes on first run.")
    print()
    
    try:
        db = StandardsDatabase()
        print()
        print("✓ Database initialized successfully!")
        print()
        
        # Test query
        asyncio.run(test_query(db))
        
        print()
        print("="*60)
        print("Setup complete! You can now run the API server.")
        print("="*60)
        
    except Exception as e:
        print(f"✗ Error during setup: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()