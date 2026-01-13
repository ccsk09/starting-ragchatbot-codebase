# Proposed Fixes for RAG System

## Fix 1: Improve Frontend Error Handling (CRITICAL)

**File:** `frontend/script.js`
**Line:** 79

### Current Code:
```javascript
if (!response.ok) throw new Error('Query failed');
```

### Proposed Fix:
```javascript
if (!response.ok) {
    // Try to extract error details from response
    const errorData = await response.json().catch(() => ({ detail: 'Unknown error' }));
    const errorMessage = errorData.detail || `Server error (${response.status})`;
    throw new Error(errorMessage);
}
```

### Why This Fixes It:
- Extracts actual error message from backend
- Shows HTTP status code if no detail available
- Gives users and developers visibility into actual problems
- Helps diagnose API key issues, rate limits, etc.

---

## Fix 2: Improve Backend Exception Handling (RECOMMENDED)

**File:** `backend/app.py`
**Line:** 81-82

### Current Code:
```python
except Exception as e:
    raise HTTPException(status_code=500, detail=str(e))
```

### Proposed Fix:
```python
except Exception as e:
    # Log the full error for debugging
    import traceback
    print(f"Error in /api/query: {e}")
    traceback.print_exc()

    # Return appropriate error code and message
    if "API" in str(type(e).__name__):
        # Anthropic API errors
        raise HTTPException(status_code=502, detail=f"AI service error: {str(e)}")
    elif isinstance(e, ValueError):
        # Validation errors
        raise HTTPException(status_code=400, detail=f"Invalid request: {str(e)}")
    else:
        # Other errors
        raise HTTPException(status_code=500, detail=f"Internal error: {str(e)}")
```

### Why This Fixes It:
- Provides detailed server-side logging
- Distinguishes between different error types
- Returns appropriate HTTP status codes
- Makes debugging much easier

---

## Fix 3: Add API Key Validation at Startup (RECOMMENDED)

**File:** `backend/app.py`
**Add after line 35 (after RAG system initialization)**

### Proposed Addition:
```python
# Validate API key at startup
@app.on_event("startup")
async def validate_config():
    """Validate configuration before starting"""
    if not config.ANTHROPIC_API_KEY:
        print("WARNING: ANTHROPIC_API_KEY not configured!")
        print("Set ANTHROPIC_API_KEY in your .env file")
    else:
        print(f"✓ ANTHROPIC_API_KEY configured (length: {len(config.ANTHROPIC_API_KEY)})")

    if not config.ANTHROPIC_MODEL:
        print("WARNING: ANTHROPIC_MODEL not configured!")
    else:
        print(f"✓ Using model: {config.ANTHROPIC_MODEL}")
```

### Why This Helps:
- Catches configuration issues at startup
- Prevents confusion when API calls fail
- Makes deployment issues obvious

---

## Fix 4: Add Request Logging (OPTIONAL)

**File:** `backend/app.py`
**Add inside the /api/query endpoint (after line 63)**

### Proposed Addition:
```python
@app.post("/api/query", response_model=QueryResponse)
async def query_documents(request: QueryRequest):
    """Process a query and return response with sources"""
    # Log the incoming request
    print(f"[QUERY] User query: '{request.query[:100]}...' Session: {request.session_id}")

    try:
        # ... existing code ...

        print(f"[QUERY] Success! Response length: {len(answer)}, Sources: {len(sources)}")
        return QueryResponse(...)

    except Exception as e:
        print(f"[QUERY] Failed! Error: {e}")
        # ... existing error handling ...
```

### Why This Helps:
- Provides visibility into request/response flow
- Helps identify patterns in failures
- Makes debugging production issues easier

---

## Fix 5: Add CORS Error Details (OPTIONAL)

**File:** `backend/app.py`
**Modify CORS middleware (lines 24-32)**

### Current Config:
```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"],
)
```

### If CORS issues occur, temporarily add:
```python
@app.middleware("http")
async def log_requests(request, call_next):
    print(f"Request: {request.method} {request.url}")
    response = await call_next(request)
    print(f"Response: {response.status_code}")
    return response
```

---

## Implementation Order

1. **Fix 1 (Frontend)** - Apply FIRST to see actual errors
2. **Fix 2 (Backend)** - Apply to improve error reporting
3. **Fix 3 (Validation)** - Apply to catch config issues
4. **Fix 4 (Logging)** - Optional, for production debugging
5. **Fix 5 (CORS)** - Only if CORS issues are suspected

---

## Quick Fix to Apply Now

The most important fix is **Fix 1** (frontend error handling). Here's the exact change:

**File:** `frontend/script.js`

**Find this line (79):**
```javascript
if (!response.ok) throw new Error('Query failed');
```

**Replace with:**
```javascript
if (!response.ok) {
    const errorData = await response.json().catch(() => ({ detail: 'Unknown error' }));
    throw new Error(errorData.detail || `Server error: ${response.status}`);
}
```

This single change will reveal what's actually failing!

---

## Testing the Fixes

After applying Fix 1:
1. Open the browser console (F12)
2. Try a query that fails
3. Check the error message in both:
   - The chat UI
   - The browser console
4. Check the backend terminal for logs

You should now see specific error messages like:
- "AI service error: Invalid API key"
- "AI service error: Rate limit exceeded"
- "Server error (500)"

This will tell you exactly what needs to be fixed.
