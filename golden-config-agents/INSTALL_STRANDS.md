# 📦 Installing Strands from Local SDK

## ⚠️ **Important Note**

Strands is **not on PyPI** - you need to install it from your local Strands SDK folder.

---

## 🎯 **Installation Steps**

### **Step 1: Navigate to Project**

```bash
cd "/Users/jayeshzambre/Downloads/AI Project/AI_Agents/golden-config-agents"
```

### **Step 2: Activate Virtual Environment**

```bash
# Create if doesn't exist
python3 -m venv venv

# Activate
source venv/bin/activate
```

### **Step 3: Upgrade pip**

```bash
pip install --upgrade pip
```

### **Step 4: Install Strands SDK (Local)**

```bash
# Install Strands SDK from your local folder
pip install -e "/Users/jayeshzambre/Downloads/AI Project/Strands-agent/sdk-python-main"

# Install Strands Tools from your local folder
pip install -e "/Users/jayeshzambre/Downloads/AI Project/Strands-agent/tools-main"
```

**Note:** The `-e` flag installs in "editable" mode from your local Strands folder.

### **Step 5: Install Other Dependencies**

```bash
# Now install the rest
pip install -r requirements.txt
```

---

## ✅ **Verify Installation**

```bash
# Test Strands import
python -c "from strands import Agent; print('✅ Strands installed successfully')"

# Test Strands tools import
python -c "from strands_tools import calculator; print('✅ Strands tools installed')"

# Check version
python -c "import strands; print(f'Strands version: {strands.__version__ if hasattr(strands, \"__version__\") else \"installed\"}')"
```

---

## 🚀 **Quick Install (One-Liner)**

```bash
cd "/Users/jayeshzambre/Downloads/AI Project/AI_Agents/golden-config-agents" && \
source venv/bin/activate && \
pip install --upgrade pip && \
pip install -e "/Users/jayeshzambre/Downloads/AI Project/Strands-agent/sdk-python-main" && \
pip install -e "/Users/jayeshzambre/Downloads/AI Project/Strands-agent/tools-main" && \
pip install -r requirements.txt
```

---

## 🔍 **Troubleshooting**

### Issue: "No module named 'strands'"

**Solution:**
```bash
# Ensure you installed from local path
pip install -e "/Users/jayeshzambre/Downloads/AI Project/Strands-agent/sdk-python-main"
```

### Issue: "directory not found"

**Solution:**
```bash
# Verify Strands SDK exists
ls "/Users/jayeshzambre/Downloads/AI Project/Strands-agent/sdk-python-main"

# Should see: src/, pyproject.toml, README.md
```

### Issue: pip version warning

**Solution:**
```bash
pip install --upgrade pip
```

---

## 📋 **What Gets Installed**

From **Local Strands SDK:**
- ✅ strands (core SDK)
- ✅ strands_tools (pre-built tools)

From **PyPI (requirements.txt):**
- ✅ fastapi
- ✅ uvicorn
- ✅ pydantic
- ✅ boto3
- ✅ requests
- ✅ pyyaml
- ✅ pytest
- ✅ etc.

---

## ✅ **After Installation**

You can now:

```bash
# Test the system
python test_system.py

# Create agents
python agents/workers/config_collector.py

# Run server
python run.py
```

---

## 🎯 **Complete Setup Sequence**

```bash
# 1. Navigate
cd "/Users/jayeshzambre/Downloads/AI Project/AI_Agents/golden-config-agents"

# 2. Setup venv
python3 -m venv venv
source venv/bin/activate

# 3. Install Strands (local)
pip install --upgrade pip
pip install -e "/Users/jayeshzambre/Downloads/AI Project/Strands-agent/sdk-python-main"
pip install -e "/Users/jayeshzambre/Downloads/AI Project/Strands-agent/tools-main"

# 4. Install other dependencies
pip install -r requirements.txt

# 5. Configure
cp env.example .env
echo "GITLAB_TOKEN=test-token" >> .env

# 6. Test!
python test_system.py
```

**That's it!** 🚀

