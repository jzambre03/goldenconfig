"""
GitLab Webhooks
Handles GitLab webhook events for merge requests.
"""

import logging
from typing import Dict, Any

from fastapi import APIRouter, BackgroundTasks, HTTPException, Header, Request
from fastapi.responses import JSONResponse

from config.settings import settings
from shared.output_manager import OutputManager
from agents.supervisor.supervisor import run_validation

logger = logging.getLogger(__name__)

router = APIRouter()


# ============================================================================
# WEBHOOK HANDLERS
# ============================================================================

@router.post("/gitlab/mr")
async def gitlab_mr_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
    x_gitlab_token: str = Header(None)
):
    """
    Handle GitLab merge request webhook events.
    
    Triggered when:
    - MR is opened
    - MR is updated
    - MR is merged/closed
    
    Args:
        request: FastAPI request object
        background_tasks: Background task manager
        x_gitlab_token: GitLab webhook secret token
        
    Returns:
        Immediate response (validation runs in background)
        
    Example webhook configuration in GitLab:
        URL: http://your-server:8000/webhooks/gitlab/mr
        Secret Token: (set in .env as GITLAB_WEBHOOK_SECRET)
        Trigger: Merge request events
    """
    try:
        # Parse webhook payload
        payload = await request.json()
        
        # Verify webhook secret if configured
        if settings.gitlab_webhook_secret:
            if x_gitlab_token != settings.gitlab_webhook_secret:
                logger.warning("Invalid webhook secret")
                raise HTTPException(status_code=401, detail="Invalid webhook secret")
        
        # Extract event type
        object_kind = payload.get("object_kind")
        event_type = payload.get("event_type")
        
        logger.info(f"Received GitLab webhook: {object_kind} - {event_type}")
        
        # Only process merge request events
        if object_kind != "merge_request":
            return {
                "status": "ignored",
                "message": f"Not a merge request event: {object_kind}"
            }
        
        # Extract MR details
        object_attributes = payload.get("object_attributes", {})
        project = payload.get("project", {})
        
        mr_iid = str(object_attributes.get("iid"))
        project_id = str(project.get("id"))
        project_path = project.get("path_with_namespace")  # e.g., "myorg/myrepo"
        source_branch = object_attributes.get("source_branch")
        target_branch = object_attributes.get("target_branch")
        action = object_attributes.get("action")  # open, update, merge, close
        state = object_attributes.get("state")  # opened, merged, closed
        
        logger.info(f"MR {mr_iid} in {project_path}: action={action}, state={state}")
        logger.info(f"  {source_branch} → {target_branch}")
        
        # Only validate on open or update actions
        if action not in ["open", "update", "reopen"]:
            return {
                "status": "ignored",
                "message": f"MR action '{action}' does not trigger validation",
                "mr_iid": mr_iid
            }
        
        # Trigger validation in background
        background_tasks.add_task(
            validate_mr_background,
            project_path or project_id,
            mr_iid,
            source_branch,
            target_branch
        )
        
        return {
            "status": "accepted",
            "message": f"Validation started for MR {mr_iid}",
            "mr_iid": mr_iid,
            "project": project_path or project_id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.exception(f"Webhook processing failed: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Webhook processing failed: {str(e)}"
        )


async def validate_mr_background(
    project_id: str,
    mr_iid: str,
    source_branch: str,
    target_branch: str
):
    """
    Background task to run validation.
    
    Args:
        project_id: GitLab project ID or path
        mr_iid: Merge request IID
        source_branch: Source branch
        target_branch: Target branch
    """
    try:
        logger.info(f"Background validation started for MR {mr_iid}")
        
        # Run validation
        result = run_validation(
            project_id=project_id,
            mr_iid=mr_iid,
            source_branch=source_branch,
            target_branch=target_branch,
            post_comment=True
        )
        
        logger.info(f"Background validation completed: {result.verdict}")
        
    except Exception as e:
        logger.exception(f"Background validation failed for MR {mr_iid}: {e}")
        
        # Try to post error comment to MR
        try:
            from shared.gitlab_client import GitLabClient
            
            error_comment = f"""## ⚠️ Golden Config Validation Error

Validation failed due to an internal error:

```
{str(e)}
```

Please contact the platform team for assistance.

---
*Golden Config Multi-Agent System*
"""
            
            gitlab = GitLabClient()
            gitlab.post_merge_request_comment(project_id, mr_iid, error_comment)
            
        except Exception as comment_error:
            logger.error(f"Failed to post error comment: {comment_error}")


# ============================================================================
# MANUAL TRIGGER ENDPOINT
# ============================================================================

@router.post("/validate")
async def manual_validation(
    project_id: str,
    mr_iid: str,
    background_tasks: BackgroundTasks,
    source_branch: str = None,
    target_branch: str = "main"
):
    """
    Manually trigger validation for an MR.
    
    Useful for:
    - Testing
    - Re-running validation
    - Validating existing MRs
    
    Args:
        project_id: GitLab project ID or path
        mr_iid: Merge request IID
        source_branch: Source branch (fetched from MR if not provided)
        target_branch: Target branch (default: main)
        background_tasks: Background task manager
        
    Returns:
        Validation trigger confirmation
        
    Example:
        POST /webhooks/validate?project_id=myorg/myrepo&mr_iid=123
    """
    try:
        # Fetch MR details if source_branch not provided
        if not source_branch:
            from shared.gitlab_client import GitLabClient
            
            gitlab = GitLabClient()
            mr = gitlab.get_merge_request(project_id, mr_iid)
            source_branch = mr.get("source_branch")
            target_branch = mr.get("target_branch")
        
        logger.info(f"Manual validation triggered for MR {mr_iid}")
        
        # Trigger validation in background
        background_tasks.add_task(
            validate_mr_background,
            project_id,
            mr_iid,
            source_branch,
            target_branch
        )
        
        return {
            "status": "accepted",
            "message": f"Validation started for MR {mr_iid}",
            "mr_iid": mr_iid,
            "project_id": project_id,
            "source_branch": source_branch,
            "target_branch": target_branch
        }
        
    except Exception as e:
        logger.exception(f"Manual validation trigger failed: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to trigger validation: {str(e)}"
        )


# ============================================================================
# STATUS ENDPOINT
# ============================================================================

@router.get("/status/{run_id}")
async def get_validation_status(run_id: str):
    """
    Get status of a validation run.
    
    Args:
        run_id: Validation run ID
        
    Returns:
        Validation run status and results
        
    Example:
        GET /webhooks/status/run_20240115_143022_123
    """
    try:
        output_mgr = OutputManager()
        
        if not output_mgr.run_exists(run_id):
            raise HTTPException(status_code=404, detail=f"Run not found: {run_id}")
        
        # Load all outputs
        all_outputs = output_mgr.get_all_outputs(run_id)
        
        metadata = all_outputs.get("metadata", {})
        diff_engine = all_outputs.get("diff_engine", {})
        
        return {
            "run_id": run_id,
            "status": metadata.get("status", "unknown"),
            "verdict": diff_engine.get("verdict"),
            "created_at": metadata.get("created_at"),
            "project_id": metadata.get("project_id"),
            "mr_iid": metadata.get("mr_iid"),
            "outputs_available": list(all_outputs.keys())
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.exception(f"Failed to get status: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get status: {str(e)}"
        )

