# Ollama Model Setup for Tool Calling

## Current Configuration

The application is configured to use **`llama3.2:3b`** which supports native tool calling.

## Installing the Model

To install the model, run:

```bash
ollama pull llama3.2:3b
```

## Alternative Models That Support Tool Calling

If you prefer a different model, here are other options that support tool calling:

### Small Models (Good for local development)
- **`llama3.2:3b`** (recommended) - ~2GB, fast, good tool calling support
- **`qwen2.5:3b`** - ~2GB, excellent tool calling
- **`phi4`** - ~2.3GB, good performance

### Medium Models (Better accuracy)
- **`llama3.1:8b`** - ~4.7GB, excellent tool calling
- **`qwen2.5:7b`** - ~4.4GB, very good tool calling
- **`mistral-nemo`** - Good tool calling support

### Large Models (Best accuracy, slower)
- **`llama3.1:70b`** - ~40GB, best tool calling
- **`firefunction-v2`** - Designed specifically for function calling
- **`command-r+`** - Excellent tool calling

## Updating Your Configuration

1. Pull the model:
   ```bash
   ollama pull llama3.2:3b
   ```

2. Update `.env` file:
   ```bash
   OLLAMA_MODEL=llama3.2:3b
   ```

3. Restart the application:
   ```bash
   ./start.sh
   ```

## Verifying Tool Calling Support

After starting the application, check the logs. You should see:
```
Model llama3.2:3b supports native tool calling
```

If you see:
```
Model [model] does not support native tool calling
Falling back to text-based tool selection
```

Then the model doesn't support native tool calling, but the application will still work using text-based parsing.

## Model Comparison

| Model | Size | Tool Calling | Speed | Quality |
|-------|------|--------------|-------|---------|
| llama3.2:3b | ~2GB | ✅ Native | Fast | Good |
| qwen2.5:3b | ~2GB | ✅ Native | Fast | Good |
| phi4 | ~2.3GB | ✅ Native | Fast | Good |
| llama3.1:8b | ~4.7GB | ✅ Native | Medium | Excellent |
| llama3.1:70b | ~40GB | ✅ Native | Slow | Best |

## Troubleshooting

### Model Not Found
If you get an error that the model doesn't exist:
```bash
ollama pull llama3.2:3b
```

### Model Too Large
If the model is too large for your system, try a smaller one:
```bash
ollama pull qwen2.5:3b
# or
ollama pull phi4
```

### Check Available Models
```bash
ollama list
```

