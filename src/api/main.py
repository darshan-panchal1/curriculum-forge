from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from src.api.routes import router
from src.config import settings

# Initialize FastAPI application
app = FastAPI(
    title="Inclusive Curriculum Forge API",
    description="AI-powered curriculum generation with accessibility and standards alignment",
    version="1.0.0"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify actual origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routes
app.include_router(router, prefix="/api/v1", tags=["curriculum"])

@app.get("/", response_class=HTMLResponse)
async def root():
    """Root endpoint with API documentation"""
    return """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Inclusive Curriculum Forge</title>
        <style>
            body {
                font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
                max-width: 1200px;
                margin: 0 auto;
                padding: 2rem;
                line-height: 1.6;
                background: #f8f9fa;
            }
            .container {
                background: white;
                padding: 2rem;
                border-radius: 8px;
                box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            }
            h1 { color: #1a73e8; margin-top: 0; }
            .badge {
                display: inline-block;
                background: #34a853;
                color: white;
                padding: 0.25rem 0.5rem;
                border-radius: 4px;
                font-size: 0.875rem;
                margin-left: 0.5rem;
            }
            .endpoint {
                background: #f8f9fa;
                border-left: 4px solid #1a73e8;
                padding: 1rem;
                margin: 1rem 0;
                border-radius: 4px;
            }
            code {
                background: #e8eaed;
                padding: 0.2rem 0.4rem;
                border-radius: 3px;
                font-family: 'Monaco', monospace;
            }
            .button {
                display: inline-block;
                background: #1a73e8;
                color: white;
                padding: 0.75rem 1.5rem;
                text-decoration: none;
                border-radius: 4px;
                margin: 0.5rem 0.5rem 0.5rem 0;
                transition: background 0.3s;
            }
            .button:hover {
                background: #1557b0;
            }
            .feature {
                padding: 0.5rem 0;
            }
            .feature::before {
                content: "✓";
                color: #34a853;
                font-weight: bold;
                margin-right: 0.5rem;
            }
            pre {
                background: #2d2d2d;
                color: #f8f8f2;
                padding: 1rem;
                border-radius: 4px;
                overflow-x: auto;
            }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>🎓 Inclusive Curriculum Forge <span class="badge">v1.0 - Async + Qdrant</span></h1>
            <p>AI-powered curriculum generation with accessibility auditing and standards alignment</p>
            
            <div style="margin: 2rem 0;">
                <a href="/docs" class="button">📚 Interactive API Docs</a>
                <a href="/redoc" class="button">📖 ReDoc Documentation</a>
            </div>
            
            <h2>🚀 Quick Start</h2>
            
            <div class="endpoint">
                <h3>Generate Curriculum</h3>
                <p><strong>POST</strong> <code>/api/v1/generate</code></p>
                <pre>{
  "topic": "Introduction to Fractions",
  "standard_id": "3.NF.A.1"
}</pre>
            </div>
            
            <div class="endpoint">
                <h3>Search Standards</h3>
                <p><strong>GET</strong> <code>/api/v1/standards/search?query=fractions</code></p>
            </div>
            
            <div class="endpoint">
                <h3>Health Check</h3>
                <p><strong>GET</strong> <code>/api/v1/health</code></p>
            </div>
            
            <h2>✨ Key Features</h2>
            <div class="feature">Async/await throughout - non-blocking operations</div>
            <div class="feature">Qdrant vector database with Docker</div>
            <div class="feature">AsyncGroq for efficient LLM calls</div>
            <div class="feature">Async Playwright for accessibility auditing</div>
            <div class="feature">LangGraph with Reflexion pattern</div>
            <div class="feature">Standards-aligned using achieve-the-core dataset</div>
            <div class="feature">Automated WCAG 2.1 AA compliance testing</div>
            
            <h2>🏗️ Architecture</h2>
            <ul>
                <li><strong>Frontend:</strong> FastAPI with async routes</li>
                <li><strong>Orchestration:</strong> LangGraph with async nodes</li>
                <li><strong>LLM:</strong> AsyncGroq (non-blocking)</li>
                <li><strong>Vector DB:</strong> Qdrant (Docker)</li>
                <li><strong>Testing:</strong> async_playwright + Axe-core</li>
            </ul>
        </div>
    </body>
    </html>
    """

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "src.api.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.api_reload
    )