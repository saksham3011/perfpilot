from fastapi import APIRouter, Query
from app.services.k8s_service import get_kubernetes_pods

router = APIRouter(prefix="/api/v1/k8s", tags=["Kubernetes Telemetry API"])

@router.get("/pods")
def get_k8s_pods_telemetry(namespace: str = Query("perfpilot", description="Target Kubernetes namespace")):
    return get_kubernetes_pods(namespace=namespace)
