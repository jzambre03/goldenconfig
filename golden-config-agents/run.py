#!/usr/bin/env python3
"""
Golden Config Multi-Agent System
Runner script to start the FastAPI server.
"""

import sys
import uvicorn

# Import settings first to validate configuration
try:
    from config.settings import settings
except Exception as e:
    print(f"❌ Configuration error: {e}")
    print("\nPlease ensure:")
    print("1. .env file exists (copy from env.example)")
    print("2. Required environment variables are set")
    print("3. GitLab token is configured")
    sys.exit(1)


def main():
    """Start the FastAPI server."""
    print("=" * 60)
    print("🚀 Golden Config Multi-Agent Validation System")
    print("=" * 60)
    print(f"\n📡 Server Configuration:")
    print(f"   Host: {settings.api_host}")
    print(f"   Port: {settings.api_port}")
    print(f"   URL: http://{settings.api_host}:{settings.api_port}")
    print(f"\n🔗 GitLab Integration:")
    print(f"   GitLab: {settings.gitlab_url}")
    print(f"   Webhook: http://your-server:{settings.api_port}/webhooks/gitlab/mr")
    print(f"\n🤖 Bedrock Configuration:")
    print(f"   Region: {settings.bedrock_region}")
    print(f"   Supervisor: {settings.supervisor_model_id}")
    print(f"   Workers: {settings.worker_model_id}")
    print(f"\n📊 Multi-Agent Pipeline:")
    print(f"   1. Config Collector → Fetches diffs")
    print(f"   2. Guardrails → Security scan")
    print(f"   3. Diff Engine → Policy validation")
    print(f"   4. Supervisor → Orchestrates & reports")
    print(f"\n📖 Documentation:")
    print(f"   Swagger UI: http://{settings.api_host}:{settings.api_port}/docs")
    print(f"   ReDoc: http://{settings.api_host}:{settings.api_port}/redoc")
    print("\n✨ Starting server...")
    print("=" * 60)
    print()
    
    # Run server
    uvicorn.run(
        "api.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=True,  # Auto-reload on code changes (disable in production)
        log_level=settings.log_level.lower()
    )


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n👋 Shutting down gracefully...")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Fatal error: {e}")
        sys.exit(1)

