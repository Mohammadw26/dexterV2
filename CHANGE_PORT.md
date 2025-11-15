# Changing the API Port

## Quick Solution

If port 8000 is in use, the startup script will automatically try ports 8001-8010 and use the first available one.

## Manual Port Change

### Option 1: Update .env File

Edit `.env` file and change:
```bash
API_PORT=8001  # or any available port
```

### Option 2: Use Environment Variable

```bash
export API_PORT=8001
./start.sh
```

### Option 3: Find Available Port

```bash
# Find what's using port 8000
lsof -i :8000

# Kill the process (if needed)
kill -9 <PID>

# OR use a different port
export API_PORT=8001
./start.sh
```

## Verify Port Change

After changing the port, verify:
- API: http://localhost:NEW_PORT
- API Docs: http://localhost:NEW_PORT/docs
- Streamlit will automatically use the new port

## Common Ports

- 8000 - Default (often used by other services)
- 8001 - Common alternative
- 8080 - Alternative
- 3000 - Alternative
- 5000 - Alternative

## Troubleshooting

### Port Still in Use

If the script can't find an available port:
1. Check what's using the ports:
   ```bash
   lsof -i :8000-8010
   ```
2. Manually set a specific port in `.env`:
   ```bash
   API_PORT=9000
   ```
3. Restart the application

### Streamlit Can't Connect

If Streamlit shows "Cannot connect to API":
1. Ensure API_PORT environment variable is set
2. Check that API is running on the correct port
3. Verify the port in `.env` matches what API is using

