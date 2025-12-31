"""
Integration tests for the end-to-end API mapping.

Run with: pytest backend/tests/test_integration.py -v
"""
import pytest
from httpx import AsyncClient
from app.main import app


@pytest.fixture
def anyio_backend():
    return 'asyncio'


@pytest.mark.anyio
async def test_health_check():
    """Test API health endpoint."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get("/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"


@pytest.mark.anyio
async def test_recruitment_health():
    """Test recruitment service health."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get("/api/recruitment/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"


@pytest.mark.anyio
async def test_jobs_list():
    """Test listing jobs."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get("/api/recruitment/jobs")
        assert response.status_code == 200
        assert isinstance(response.json(), list)


@pytest.mark.anyio
async def test_create_job():
    """Test creating a job."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        job_data = {
            "title": "Software Engineer",
            "department": "Engineering",
            "raw_text": """
            We are looking for a Software Engineer with:
            - 3+ years of Python experience
            - Experience with FastAPI or Django
            - Knowledge of PostgreSQL
            - Strong problem-solving skills
            
            Responsibilities:
            - Design and develop APIs
            - Write clean, maintainable code
            - Participate in code reviews
            """
        }
        response = await client.post("/api/recruitment/job", json=job_data)
        assert response.status_code == 200
        data = response.json()
        assert "id" in data
        assert data["title"] == "Software Engineer"


@pytest.mark.anyio
async def test_candidates_list():
    """Test listing candidates."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get("/api/recruitment/candidates")
        assert response.status_code == 200
        assert isinstance(response.json(), list)


@pytest.mark.anyio
async def test_analytics_dashboard():
    """Test analytics endpoint."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get("/api/recruitment/analytics/dashboard")
        assert response.status_code == 200
        data = response.json()
        assert "total_candidates" in data


@pytest.mark.anyio
async def test_chat_query():
    """Test HR chatbot query."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.post(
            "/api/chat/query",
            json={"query": "What are the leave policies?"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "answer" in data
        assert "confidence" in data
