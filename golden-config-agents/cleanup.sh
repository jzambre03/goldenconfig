#!/bin/bash
# Cleanup Script - Remove temporary files and test data

cd "/Users/jayeshzambre/Downloads/AI Project/AI_Agents/golden-config-agents"

echo "🧹 Cleaning up temporary files..."

# Remove test run outputs
if [ -d "config_data/runs" ]; then
    find config_data/runs -mindepth 1 -maxdepth 1 -type d -exec rm -rf {} +
    echo "   ✅ Cleaned test runs"
fi

# Remove Python cache
find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null
echo "   ✅ Cleaned Python cache"

# Remove pytest cache
rm -rf .pytest_cache
echo "   ✅ Cleaned pytest cache"

# Remove coverage files
rm -rf htmlcov .coverage
echo "   ✅ Cleaned coverage files"

echo ""
echo "✅ Cleanup complete!"
echo ""
echo "📁 Project is clean and ready"

