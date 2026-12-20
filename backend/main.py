"""FastAPI application entry point for the Doctor Availability Scheduler Platform."""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from database import get_connection, init_db
from routers import admin, appointments, availability, clinics, dashboard, doctors


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Ensure the shared SQLite schema is initialized on startup."""
    init_db()
    yield


app = FastAPI(
    title="Doctor Availability Scheduler Platform",
    description=(
        "Layered monolithic REST API built with FastAPI and Python sqlite3 "
        "(raw parameterized SQL, no ORM)."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# Configure CORS for the React (Vite) frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", tags=["Health"])
def health_check():
    """Verify API and SQLite database connectivity."""
    conn = get_connection()
    try:
        conn.execute("SELECT 1").fetchone()
    finally:
        conn.close()
    return {"status": "healthy", "database": "connected"}


@app.get("/", tags=["Health"])
def root():
    """Provide a helpful landing response instead of a 404 at the API root."""
    return {
        "message": "Doctor Availability Scheduler Platform API",
        "docs": "/docs",
        "health": "/health",
    }


# Register module routers
app.include_router(doctors.router)
app.include_router(clinics.router)
app.include_router(availability.router)
app.include_router(appointments.router)
app.include_router(admin.router)
app.include_router(dashboard.router)
