"""
Observability module for logging, tracing, and metrics
"""
import json
import time
from datetime import datetime
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
from collections import defaultdict
import pandas as pd


@dataclass
class TraceEvent:
    """Single trace event"""
    timestamp: str
    step: str
    agent: str
    action: str
    duration_ms: float
    input_size: int  # approximate size in bytes
    output_size: int
    metadata: Optional[Dict] = None


@dataclass
class Metric:
    """Metric data point"""
    timestamp: str
    metric_name: str
    value: float
    tags: Optional[Dict] = None


class ObservabilityService:
    """Service for logging, tracing, and metrics collection"""
    
    def __init__(self):
        self.traces: List[TraceEvent] = []
        self.metrics: List[Metric] = []
        self.logs: List[Dict] = []
        self.step_timings: Dict[str, List[float]] = defaultdict(list)
    
    def log_event(self, agent_name: str, step: str, payload: Dict, action: str = "execute"):
        """Log an event"""
        log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "agent": agent_name,
            "step": step,
            "action": action,
            "payload": payload
        }
        self.logs.append(log_entry)
        return log_entry
    
    def start_trace(self, step: str, agent: str, action: str = "execute") -> float:
        """Start tracing an operation, returns start time"""
        return time.time()
    
    def end_trace(self, start_time: float, step: str, agent: str, action: str = "execute", 
                  input_data: Any = None, output_data: Any = None, metadata: Optional[Dict] = None):
        """End tracing and record event
        
        Args:
            start_time: Start time from start_trace()
            step: Step name (e.g., "data_ingestion", "classification")
            agent: Agent name (e.g., "DataIngestionAgent")
            action: Action name (default: "execute")
            input_data: Optional input data for size estimation
            output_data: Optional output data for size estimation
            metadata: Optional metadata dictionary
        """
        duration_ms = (time.time() - start_time) * 1000
        
        # Estimate data sizes
        input_size = len(json.dumps(input_data).encode('utf-8')) if input_data else 0
        output_size = len(json.dumps(output_data).encode('utf-8')) if output_data else 0
        
        event = TraceEvent(
            timestamp=datetime.utcnow().isoformat(),
            step=step,
            agent=agent,
            action=action,
            duration_ms=duration_ms,
            input_size=input_size,
            output_size=output_size,
            metadata=metadata
        )
        
        self.traces.append(event)
        self.step_timings[step].append(duration_ms)
        
        return event
    
    def record_metric(self, metric_name: str, value: float, tags: Optional[Dict] = None):
        """Record a metric"""
        metric = Metric(
            timestamp=datetime.utcnow().isoformat(),
            metric_name=metric_name,
            value=value,
            tags=tags or {}
        )
        self.metrics.append(metric)
        return metric
    
    def get_trace_table(self) -> pd.DataFrame:
        """Get trace events as DataFrame"""
        if not self.traces:
            return pd.DataFrame()
        
        data = [asdict(trace) for trace in self.traces]
        df = pd.DataFrame(data)
        return df
    
    def get_metrics_summary(self) -> Dict[str, Dict]:
        """Get summary of metrics"""
        summary = {}
        
        # Step timings
        for step, timings in self.step_timings.items():
            if timings:
                summary[f"{step}_timing"] = {
                    "mean_ms": sum(timings) / len(timings),
                    "min_ms": min(timings),
                    "max_ms": max(timings),
                    "count": len(timings)
                }
        
        # Custom metrics
        metric_groups = defaultdict(list)
        for metric in self.metrics:
            metric_groups[metric.metric_name].append(metric.value)
        
        for metric_name, values in metric_groups.items():
            summary[metric_name] = {
                "mean": sum(values) / len(values),
                "min": min(values),
                "max": max(values),
                "count": len(values)
            }
        
        return summary
    
    def extract_severity_metrics(self, classification_data: Dict) -> Dict:
        """Extract severity distribution metrics"""
        if not classification_data or "summary_stats" not in classification_data:
            return {}
        
        stats = classification_data["summary_stats"]
        severity_dist = stats.get("severity_distribution", {})
        total = stats.get("total_messages", 0)
        critical = stats.get("critical_count", 0)
        
        metrics = {
            "total_messages": total,
            "critical_count": critical,
            "critical_percentage": (critical / total * 100) if total > 0 else 0,
            "severity_distribution": severity_dist
        }
        
        # Record metrics
        self.record_metric("total_messages", total)
        self.record_metric("critical_percentage", metrics["critical_percentage"])
        
        return metrics
    
    def extract_coverage_metrics(self, response_plan_data: Dict) -> Dict:
        """Extract coverage metrics"""
        if not response_plan_data or "response_plan" not in response_plan_data:
            return {}
        
        plan = response_plan_data["response_plan"]
        if not plan:
            return {}
        
        coverages = [r.get("estimated_coverage", 0) for r in plan]
        avg_coverage = sum(coverages) / len(coverages) if coverages else 0
        resource_utilization = response_plan_data.get("resource_utilization", 0)
        
        metrics = {
            "average_coverage": avg_coverage,
            "resource_utilization": resource_utilization,
            "regions_in_plan": len(plan)
        }
        
        # Record metrics
        self.record_metric("average_coverage", avg_coverage)
        self.record_metric("resource_utilization", resource_utilization)
        
        return metrics
    
    def get_summary_report(self) -> Dict:
        """Get comprehensive observability summary"""
        trace_df = self.get_trace_table()
        
        summary = {
            "timestamp": datetime.utcnow().isoformat(),
            "total_events": len(self.traces),
            "total_logs": len(self.logs),
            "total_metrics": len(self.metrics),
            "metrics_summary": self.get_metrics_summary(),
            "trace_summary": {}
        }
        
        if not trace_df.empty:
            summary["trace_summary"] = {
                "total_duration_ms": trace_df["duration_ms"].sum(),
                "avg_duration_ms": trace_df["duration_ms"].mean(),
                "steps": trace_df.groupby("step")["duration_ms"].agg(["mean", "sum", "count"]).to_dict("index")
            }
        
        return summary
    
    def clear(self):
        """Clear all observability data"""
        self.traces.clear()
        self.metrics.clear()
        self.logs.clear()
        self.step_timings.clear()


# Global observability service instance
_observability_service: Optional[ObservabilityService] = None


def get_observability_service() -> ObservabilityService:
    """Get or create global observability service"""
    global _observability_service
    if _observability_service is None:
        _observability_service = ObservabilityService()
    return _observability_service



