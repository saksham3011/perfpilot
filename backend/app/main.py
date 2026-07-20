from fastapi import FastAPI

app = FastAPI(
    title="PerfPilot API",
    description="AI Performance Engineering Platform",
    version="1.0.0"
)


@app.get("/")
def root():
    return {
        "message": "Welcome to PerfPilot 🚀"
    }


@app.get("/health")
def health():
    return {
        "status": "healthy"
    }