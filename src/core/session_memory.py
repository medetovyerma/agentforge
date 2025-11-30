"""
Session Memory Service for Disaster Response System
Manages incident-level memory, session memory, and long-term knowledge
"""
import json
import os
from datetime import datetime
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
import pickle


@dataclass
class IncidentMemory:
    """Memory structure for a single incident"""
    incident_id: str
    created_at: str
    updated_at: str
    data_ingestion: Optional[Dict] = None
    classification: Optional[Dict] = None
    geo_analysis: Optional[Dict] = None
    response_plan: Optional[Dict] = None
    final_report: Optional[Dict] = None
    metadata: Optional[Dict] = None


class InMemorySessionService:
    """In-memory session service for managing incident data"""
    
    def __init__(self, storage_path: Optional[str] = None):
        """
        Initialize session service
        
        Args:
            storage_path: Optional path to persist data (JSON file)
        """
        self.incidents: Dict[str, IncidentMemory] = {}
        self.storage_path = storage_path
        self.session_id: Optional[str] = None
        
        # Load persisted data if exists
        if storage_path and os.path.exists(storage_path):
            self._load_from_disk()
    
    def create_session(self, incident_id: str) -> str:
        """Create a new session for an incident"""
        self.session_id = incident_id
        
        if incident_id not in self.incidents:
            self.incidents[incident_id] = IncidentMemory(
                incident_id=incident_id,
                created_at=datetime.utcnow().isoformat(),
                updated_at=datetime.utcnow().isoformat()
            )
        
        return self.session_id
    
    def get_session(self, incident_id: str) -> Optional[IncidentMemory]:
        """Get session data for an incident"""
        return self.incidents.get(incident_id)
    
    def update_step(self, incident_id: str, step: str, data: Dict):
        """Update a specific step in incident memory"""
        if incident_id not in self.incidents:
            self.create_session(incident_id)
        
        incident = self.incidents[incident_id]
        incident.updated_at = datetime.utcnow().isoformat()
        
        if step == "data_ingestion":
            incident.data_ingestion = data
        elif step == "classification":
            incident.classification = data
        elif step == "geo_analysis":
            incident.geo_analysis = data
        elif step == "response_plan":
            incident.response_plan = data
        elif step == "final_report":
            incident.final_report = data
        elif step == "metadata":
            incident.metadata = data
        
        self._save_to_disk()
    
    def get_incident_history(self, incident_id: str) -> Dict:
        """Get full history of an incident"""
        incident = self.get_session(incident_id)
        if not incident:
            return {}
        
        return {
            "incident_id": incident.incident_id,
            "created_at": incident.created_at,
            "updated_at": incident.updated_at,
            "steps": {
                "data_ingestion": incident.data_ingestion,
                "classification": incident.classification,
                "geo_analysis": incident.geo_analysis,
                "response_plan": incident.response_plan,
                "final_report": incident.final_report
            },
            "metadata": incident.metadata
        }
    
    def list_incidents(self) -> List[str]:
        """List all incident IDs"""
        return list(self.incidents.keys())
    
    def _save_to_disk(self):
        """Save incidents to disk"""
        if not self.storage_path:
            return
        
        try:
            data = {
                incident_id: asdict(incident)
                for incident_id, incident in self.incidents.items()
            }
            with open(self.storage_path, 'w') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            print(f"Warning: Failed to save session data: {e}")
    
    def _load_from_disk(self):
        """Load incidents from disk"""
        try:
            with open(self.storage_path, 'r') as f:
                data = json.load(f)
                for incident_id, incident_data in data.items():
                    self.incidents[incident_id] = IncidentMemory(**incident_data)
        except Exception as e:
            print(f"Warning: Failed to load session data: {e}")
    
    def clear_session(self, incident_id: str):
        """Clear session data for an incident"""
        if incident_id in self.incidents:
            del self.incidents[incident_id]
            self._save_to_disk()


# Global session service instance
_session_service: Optional[InMemorySessionService] = None


def get_session_service(storage_path: Optional[str] = None) -> InMemorySessionService:
    """Get or create global session service"""
    global _session_service
    if _session_service is None:
        _session_service = InMemorySessionService(storage_path=storage_path)
    return _session_service



