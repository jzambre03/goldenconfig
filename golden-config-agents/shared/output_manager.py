"""
Output Manager
Manages agent output storage in config_data directory.
"""

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional, List

from config.settings import settings

logger = logging.getLogger(__name__)


class OutputManager:
    """
    Manages agent outputs in config_data directory.
    
    Each validation run gets a unique directory containing:
    - metadata.json: Run information
    - collector_output.json: Config Collector results
    - guardrails_output.json: Guardrails scan results
    - diff_engine_output.json: Diff Engine validation
    """
    
    def __init__(self, base_path: Optional[str] = None):
        """
        Initialize output manager.
        
        Args:
            base_path: Base directory for outputs (defaults to settings)
        """
        self.base_path = Path(base_path or settings.config_data_path)
        self.runs_path = self.base_path / "runs"
        
        # Ensure directories exist
        self.runs_path.mkdir(parents=True, exist_ok=True)
        
        logger.debug(f"OutputManager initialized: {self.runs_path}")
    
    # ========================================================================
    # Run Management
    # ========================================================================
    
    def create_run(
        self, 
        project_id: str,
        mr_iid: str,
        source_branch: str,
        target_branch: str
    ) -> str:
        """
        Create a new validation run directory.
        
        Args:
            project_id: GitLab project ID
            mr_iid: Merge request IID
            source_branch: Source branch name
            target_branch: Target branch name
            
        Returns:
            Unique run ID
            
        Example:
            >>> mgr = OutputManager()
            >>> run_id = mgr.create_run("myorg/myrepo", "123", "feature", "main")
            >>> print(run_id)
            run_20240115_143022_123
        """
        # Generate unique run ID
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        run_id = f"run_{timestamp}_{mr_iid}"
        
        # Create run directory
        run_path = self.runs_path / run_id
        run_path.mkdir(parents=True, exist_ok=True)
        
        # Save metadata
        metadata = {
            "run_id": run_id,
            "project_id": project_id,
            "mr_iid": mr_iid,
            "source_branch": source_branch,
            "target_branch": target_branch,
            "created_at": datetime.now().isoformat(),
            "status": "in_progress"
        }
        
        self.save_output(run_id, "metadata", metadata)
        
        logger.info(f"Created validation run: {run_id}")
        return run_id
    
    def get_run_path(self, run_id: str) -> Path:
        """
        Get path to run directory.
        
        Args:
            run_id: Run identifier
            
        Returns:
            Path to run directory
        """
        return self.runs_path / run_id
    
    def run_exists(self, run_id: str) -> bool:
        """
        Check if run exists.
        
        Args:
            run_id: Run identifier
            
        Returns:
            True if run directory exists
        """
        return self.get_run_path(run_id).exists()
    
    # ========================================================================
    # Output Storage
    # ========================================================================
    
    def save_output(
        self, 
        run_id: str, 
        agent_name: str, 
        data: Dict[str, Any]
    ) -> None:
        """
        Save agent output to JSON file.
        
        Args:
            run_id: Unique run identifier
            agent_name: Agent name (collector, guardrails, diff_engine, metadata)
            data: Output data to save
            
        Example:
            >>> mgr = OutputManager()
            >>> mgr.save_output("run_123", "collector", {"files": 5})
        """
        run_path = self.get_run_path(run_id)
        
        if not run_path.exists():
            raise ValueError(f"Run directory not found: {run_id}")
        
        output_file = run_path / f"{agent_name}_output.json"
        
        # Add timestamp if not present
        if "timestamp" not in data:
            data["timestamp"] = datetime.now().isoformat()
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, default=str)
        
        logger.debug(f"Saved {agent_name} output for run {run_id}")
    
    def load_output(
        self, 
        run_id: str, 
        agent_name: str
    ) -> Optional[Dict[str, Any]]:
        """
        Load agent output from JSON file.
        
        Args:
            run_id: Unique run identifier
            agent_name: Agent name
            
        Returns:
            Output data or None if not found
            
        Example:
            >>> mgr = OutputManager()
            >>> data = mgr.load_output("run_123", "collector")
        """
        run_path = self.get_run_path(run_id)
        output_file = run_path / f"{agent_name}_output.json"
        
        if not output_file.exists():
            logger.warning(f"Output not found: {agent_name} for run {run_id}")
            return None
        
        with open(output_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        logger.debug(f"Loaded {agent_name} output for run {run_id}")
        return data
    
    def get_all_outputs(self, run_id: str) -> Dict[str, Any]:
        """
        Get all agent outputs for a run.
        
        Args:
            run_id: Unique run identifier
            
        Returns:
            Dictionary with all outputs: {agent_name: output_data}
            
        Example:
            >>> mgr = OutputManager()
            >>> outputs = mgr.get_all_outputs("run_123")
            >>> print(outputs.keys())
            dict_keys(['metadata', 'collector', 'guardrails', 'diff_engine'])
        """
        outputs = {}
        
        # Standard agent names
        agent_names = ["metadata", "collector", "guardrails", "diff_engine"]
        
        for agent_name in agent_names:
            output = self.load_output(run_id, agent_name)
            if output:
                outputs[agent_name] = output
        
        return outputs
    
    # ========================================================================
    # Status Management
    # ========================================================================
    
    def update_run_status(
        self,
        run_id: str,
        status: str
    ) -> None:
        """
        Update run status in metadata.
        
        Args:
            run_id: Run identifier
            status: New status (in_progress, completed, failed)
        """
        metadata = self.load_output(run_id, "metadata")
        
        if metadata:
            metadata["status"] = status
            metadata["updated_at"] = datetime.now().isoformat()
            self.save_output(run_id, "metadata", metadata)
            logger.info(f"Updated run {run_id} status: {status}")
    
    # ========================================================================
    # Cleanup
    # ========================================================================
    
    def list_runs(self) -> List[str]:
        """
        List all validation runs.
        
        Returns:
            List of run IDs
        """
        if not self.runs_path.exists():
            return []
        
        return [
            d.name 
            for d in self.runs_path.iterdir() 
            if d.is_dir() and d.name.startswith("run_")
        ]
    
    def cleanup_old_runs(self, days: int = 7) -> int:
        """
        Clean up runs older than specified days.
        
        Args:
            days: Delete runs older than this many days
            
        Returns:
            Number of runs deleted
        """
        import shutil
        from datetime import timedelta
        
        cutoff_time = datetime.now() - timedelta(days=days)
        deleted_count = 0
        
        for run_dir in self.runs_path.iterdir():
            if not run_dir.is_dir():
                continue
            
            # Get creation time from directory
            created_time = datetime.fromtimestamp(run_dir.stat().st_ctime)
            
            if created_time < cutoff_time:
                logger.info(f"Deleting old run: {run_dir.name}")
                shutil.rmtree(run_dir)
                deleted_count += 1
        
        logger.info(f"Cleaned up {deleted_count} old runs")
        return deleted_count


# ============================================================================
# Convenience Functions
# ============================================================================

def get_default_output_manager() -> OutputManager:
    """
    Get default output manager using settings.
    
    Returns:
        Configured OutputManager instance
    """
    return OutputManager()

