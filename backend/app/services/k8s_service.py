import json
import subprocess
from typing import Dict, Any, List

def get_kubernetes_pods(namespace: str = "perfpilot") -> Dict[str, Any]:
    try:
        command = [
            "kubectl", "get", "pods",
            "-n", namespace,
            "-o", "json"
        ]
        result = subprocess.run(command, capture_output=True, text=True, timeout=5)
        
        if result.returncode != 0:
            return {
                "namespace": namespace,
                "status": "error",
                "message": result.stderr.strip(),
                "pod_count": 0,
                "pods": []
            }
            
        data = json.loads(result.stdout)
        items = data.get("items", [])
        
        pod_list = []
        running_count = 0
        total_restarts = 0
        
        for item in items:
            metadata = item.get("metadata", {})
            status = item.get("status", {})
            spec = item.get("spec", {})
            
            pod_name = metadata.get("name")
            pod_phase = status.get("phase", "Unknown")
            pod_ip = status.get("podIP", "N/A")
            node_name = spec.get("nodeName", "N/A")
            
            # Container details & restart counts
            container_statuses = status.get("containerStatuses", [])
            restarts = sum(c.get("restartCount", 0) for c in container_statuses)
            total_restarts += restarts
            
            containers = [c.get("name") for c in spec.get("containers", [])]
            
            if pod_phase == "Running":
                running_count += 1
                
            pod_list.append({
                "name": pod_name,
                "phase": pod_phase,
                "pod_ip": pod_ip,
                "node": node_name,
                "restarts": restarts,
                "containers": containers
            })
            
        return {
            "namespace": namespace,
            "status": "active",
            "total_pods": len(pod_list),
            "running_pods": running_count,
            "total_pod_restarts": total_restarts,
            "pods": pod_list
        }
    except Exception as e:
        return {
            "namespace": namespace,
            "status": "error",
            "message": str(e),
            "total_pods": 0,
            "running_pods": 0,
            "pods": []
        }
