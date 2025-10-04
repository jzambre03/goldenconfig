#!/bin/bash
# Installation Script using Python 3.11
# Solves both Python version and git metadata issues

set -e

echo "========================================================================"
echo "📦 INSTALLING GOLDEN CONFIG MULTI-AGENT SYSTEM"
echo "    Using Python 3.11 with version workaround"
echo "========================================================================"
echo ""

# Check if Python 3.11 is installed
if ! command -v python3.11 &> /dev/null; then
    echo "❌ Python 3.11 not found!"
    echo ""
    echo "Please install Python 3.11 first:"
    echo "   brew install python@3.11"
    echo ""
    exit 1
fi

# Navigate to project
cd "/Users/jayeshzambre/Downloads/AI Project/AI_Agents/golden-config-agents"
echo "📁 Working directory: $(pwd)"
echo ""

# Show Python version
echo "🐍 Python version:"
python3.11 --version
echo ""

# Step 1: Clean and create venv
echo "1️⃣  Creating virtual environment with Python 3.11..."
rm -rf venv
python3.11 -m venv venv
echo "   ✅ Virtual environment created"
echo ""

# Step 2: Activate
echo "2️⃣  Activating virtual environment..."
source venv/bin/activate
echo "   ✅ Activated"
echo ""

# Step 3: Upgrade pip
echo "3️⃣  Upgrading pip..."
pip install --upgrade pip setuptools wheel
echo "   ✅ Pip upgraded"
echo ""

# Step 4: Install Strands SDK
echo "4️⃣  Installing Strands SDK from local folder..."
export SETUPTOOLS_SCM_PRETEND_VERSION_FOR_STRANDS=1.0.0
pip install -e "/Users/jayeshzambre/Downloads/AI Project/Strands-agent/sdk-python-main"
echo "   ✅ Strands SDK installed"
echo ""

# Step 5: Install Strands Tools
echo "5️⃣  Installing Strands Tools from local folder..."
export SETUPTOOLS_SCM_PRETEND_VERSION_FOR_STRANDS_TOOLS=1.0.0
pip install -e "/Users/jayeshzambre/Downloads/AI Project/Strands-agent/tools-main"
echo "   ✅ Strands Tools installed"
echo ""

# Step 6: Install other dependencies
echo "6️⃣  Installing other dependencies..."
pip install \
    fastapi \
    uvicorn \
    pydantic \
    pydantic-settings \
    requests \
    httpx \
    boto3 \
    botocore \
    pyyaml \
    python-multipart \
    python-dotenv \
    python-dateutil \
    pytest \
    pytest-asyncio \
    pytest-cov
echo "   ✅ Dependencies installed"
echo ""

# Step 7: Create .env
echo "7️⃣  Creating .env file..."
if [ -f ".env" ]; then
    echo "   ⚠️  .env already exists, skipping..."
else
    cp env.example .env
    echo "GITLAB_TOKEN=test-token-placeholder" >> .env
    echo "   ✅ .env created"
    echo "   📝 IMPORTANT: Edit .env with real tokens!"
    echo "      nano .env"
fi
echo ""

# Step 8: Verify
echo "8️⃣  Verifying installation..."
python -c "from strands import Agent; print('   ✅ Strands SDK')"
python -c "from strands_tools import calculator; print('   ✅ Strands Tools')"
python -c "import fastapi; print('   ✅ FastAPI')"
python -c "import boto3; print('   ✅ Boto3')"
echo ""

# Step 9: Test
echo "9️⃣  Running system test..."
echo ""
python test_system.py

echo ""
echo "========================================================================"
echo "✅ INSTALLATION COMPLETE!"
echo "========================================================================"
echo ""
echo "🎉 Your system is ready to use!"
echo ""
echo "📋 Next steps:"
echo "   1. Configure AWS credentials:"
echo "      aws configure"
echo ""
echo "   2. Edit .env with real GitLab token:"
echo "      nano .env"
echo ""
echo "   3. Test the agents:"
echo "      python agents/workers/config_collector.py"
echo ""
echo "   4. Run the server:"
echo "      python run.py"
echo ""
echo "📖 See QUICKSTART.md for more details"
echo ""

