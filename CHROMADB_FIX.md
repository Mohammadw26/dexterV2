# Fixing ChromaDB/PyArrow Installation Issues

## Problem

ChromaDB requires PyArrow, which can fail to build on macOS (especially Apple Silicon) due to missing Arrow C++ libraries.

## Quick Fix

### Option 1: Install System Dependencies (macOS)

```bash
# Install Arrow via Homebrew
brew install apache-arrow

# Then install Python packages
source venv/bin/activate
pip install pyarrow
pip install chromadb
```

### Option 2: Use Pre-built Wheels

```bash
source venv/bin/activate
pip install --upgrade pip
pip install pyarrow --only-binary :all:
pip install chromadb
```

### Option 3: Use the Fix Script

```bash
./install_chromadb_fix.sh
```

## Manual Installation Steps

1. **Install Homebrew dependencies (macOS):**
   ```bash
   brew install apache-arrow cmake
   ```

2. **Set environment variables:**
   ```bash
   export ARROW_HOME=$(brew --prefix apache-arrow)
   export CMAKE_PREFIX_PATH=$ARROW_HOME:$CMAKE_PREFIX_PATH
   ```

3. **Install Python packages:**
   ```bash
   source venv/bin/activate
   pip install --upgrade pip cmake numpy
   pip install pyarrow
   pip install chromadb
   ```

## Alternative: Skip ChromaDB (Limited Functionality)

If ChromaDB installation continues to fail, the application can run without it, but RAG features will be disabled:

```bash
# Install other dependencies
pip install -r requirements.txt --ignore-installed chromadb

# The app will work, but vector store features won't be available
```

## Verify Installation

```bash
python -c "import chromadb; print('ChromaDB installed successfully')"
```

## Troubleshooting

### Error: "Failed building wheel for pyarrow"

**Solution:** Install system dependencies first:
```bash
brew install apache-arrow
pip install pyarrow
```

### Error: "cmake not found"

**Solution:**
```bash
brew install cmake
# OR
pip install cmake
```

### Error: "Arrow libraries not found"

**Solution:**
```bash
brew install apache-arrow
export ARROW_HOME=$(brew --prefix apache-arrow)
pip install pyarrow
```

## For Other Operating Systems

### Linux (Ubuntu/Debian)
```bash
sudo apt-get install libarrow-dev libparquet-dev
pip install pyarrow chromadb
```

### Linux (RHEL/CentOS)
```bash
sudo yum install arrow-devel parquet-devel
pip install pyarrow chromadb
```

### Windows
```bash
# Usually works with pre-built wheels
pip install pyarrow chromadb
```

