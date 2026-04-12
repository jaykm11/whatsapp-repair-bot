# WhatsApp Home Repair AI Agent - Claude Instructions

Project-specific guidance for working with the WhatsApp repair bot codebase.

## Project Overview

This is a WhatsApp chatbot that uses Google Gemini AI to diagnose household repair issues (plumbing, HVAC, furniture) from photos and recommends local professionals.

**Tech Stack:**
- **Backend:** FastAPI (Python 3.12), async/await
- **AI/ML:** Google Gemini (`gemini-3.1-pro-preview`)
- **Messaging:** Meta WhatsApp Cloud API (direct, no Twilio)
- **Deployment:** Local + Pinggy tunnel (dev), Google Cloud Run (production)

## Key Files

| File | Purpose |
|------|---------|
| `app/main.py` | FastAPI app with webhook endpoints |
| `app/services/gemini.py` | Gemini AI image analysis service |
| `app/services/whatsapp.py` | WhatsApp API client (send/download) |
| `app/services/agent.py` | Message routing and orchestration |
| `app/services/professional_matcher.py` | Smart professional recommendations |
| `app/config.py` | Pydantic settings (loads .env) |
| `app/models.py` | Pydantic models for WhatsApp webhooks |
| `professionals.json` | Local professional directory (50 contacts) |
| `.env` | **NEVER COMMIT** - API keys and tokens |

## Critical Patterns

### 1. Gemini Model Name

**ALWAYS use:** `gemini-3.1-pro-preview`

```python
# ✅ Correct
self.model = genai.GenerativeModel("gemini-3.1-pro-preview")

# ❌ Wrong - these don't exist
self.model = genai.GenerativeModel("gemini-1.5-pro")
self.model = genai.GenerativeModel("gemini-1.5-pro-latest")
```

**Why:** The Gemini API model names change. Always verify model exists before deploying.

### 2. Running the App

**Start bot (from whatsapp-repair-bot directory):**
```bash
PYTHONPATH=. python app/main.py
# Or use convenience script:
./start.sh
```

**Why PYTHONPATH?** The app uses `from app.config import settings` - needs to be run from the repo root with PYTHONPATH set.

### 3. Environment Variables (.env)

**Required variables:**
```bash
# WhatsApp Cloud API
WHATSAPP_TOKEN=EAAi5zvz...  # Changes frequently - get from Meta console
PHONE_NUMBER_ID=1016577688214830
VERIFY_TOKEN=houston_repair_webhook_secret_2026

# Google Gemini AI
GEMINI_API_KEY=AIzaSyC...

# Server
PORT=8000
LOG_LEVEL=INFO
WHATSAPP_API_VERSION=v21.0
```

**NEVER commit `.env`** - it's in `.gitignore` for a reason.

### 4. Webhook Setup (Development)

**Step 1:** Start Pinggy tunnel (in separate terminal):
```bash
ssh -p 443 -R0:localhost:8000 a.pinggy.io
# Copy the HTTPS URL (e.g., https://xyz-123.run.pinggy-free.link)
```

**Step 2:** Configure Meta webhook:
1. Go to [Meta Developer Console](https://developers.facebook.com/apps)
2. WhatsApp → Configuration → Webhook
3. Callback URL: `https://YOUR-PINGGY-URL/webhook`
4. Verify Token: `houston_repair_webhook_secret_2026`
5. Subscribe to: `messages` field

**Note:** Pinggy free tunnels expire after 60 minutes and generate new URLs each time.

### 5. WhatsApp Message Flow

```
User sends image via WhatsApp
    ↓
Meta sends POST to /webhook
    ↓
agent.py routes to handle_image_message()
    ↓
whatsapp.py downloads image bytes
    ↓
gemini.py analyzes image (Gemini 3.1)
    ↓
professional_matcher.py recommends 3 pros
    ↓
whatsapp.py sends formatted response
```

### 6. Testing

**Health check:**
```bash
curl http://localhost:8000/health
```

**Webhook verification (simulates Meta):**
```bash
curl "http://localhost:8000/webhook?hub.mode=subscribe&hub.challenge=test123&hub.verify_token=houston_repair_webhook_secret_2026"
# Should return: test123
```

**Test image analysis:**
Send a photo of a broken pipe/AC/chair to the WhatsApp business number.

### 7. Common Issues & Fixes

**Issue:** "ModuleNotFoundError: No module named 'app'"
```bash
# Fix: Run from repo root with PYTHONPATH
cd whatsapp-repair-bot
PYTHONPATH=. python app/main.py
```

**Issue:** "404 models/gemini-1.5-pro is not found"
```bash
# Fix: Update model name in app/services/gemini.py
self.model = genai.GenerativeModel("gemini-3.1-pro-preview")
```

**Issue:** Messages not reaching bot
```bash
# Check:
# 1. Is Pinggy tunnel running? (60 min expiration)
# 2. Is webhook URL updated in Meta console?
# 3. Check app logs for incoming webhooks
```

**Issue:** App auto-reloading constantly
```bash
# Fix: Don't redirect output to a file in the repo (triggers watchfiles)
# Instead: Run without --reload or use external log file
```

## Code Style & Conventions

### Async/Await
All service methods are `async` because WhatsApp requires fast 200 OK responses.

```python
# ✅ Good
async def process_message(message: MessageContent, sender: str):
    await whatsapp_service.send_text_message(sender, "Processing...")
    analysis = await gemini_service.analyze_image(image_bytes)

# ❌ Bad - blocks event loop
def process_message(message: MessageContent, sender: str):
    time.sleep(5)  # Don't do this!
```

### Error Handling
Always catch errors in agent.py and send user-friendly messages:

```python
try:
    analysis = await gemini_service.analyze_image(image_bytes)
except Exception as e:
    logger.error(f"Error: {e}", exc_info=True)
    await send_error_message(sender)  # Generic user message
```

### Logging
Use structured logging with context:

```python
logger.info(f"Processing message from {sender}, type: {message.type}")
logger.error(f"Error downloading media {media_id}: {e}")
```

## Deployment (Production)

**Goal:** Replace Pinggy with permanent URL on Google Cloud Run.

**Steps:**
1. Create `Dockerfile` (FastAPI + uvicorn)
2. Deploy to Cloud Run: `gcloud run deploy whatsapp-bot`
3. Get permanent URL: `https://whatsapp-bot-xyz.run.app`
4. Update Meta webhook URL **once** (no more Pinggy!)
5. Set environment variables in Cloud Run

**Benefits:**
- Permanent HTTPS URL
- Auto-scaling (0 → N instances)
- Free tier: 2M requests/month
- No 60-minute expiration

## Professional Matching Logic

**Urgency-based recommendations:**
- **High urgency** (leaks, electrical, gas) → 24/7 emergency pros, same-day
- **Medium urgency** (broken fixtures, AC not cooling) → Balanced cost/speed
- **Low urgency** (maintenance, cosmetic) → Most cost-effective

**Smart filtering:**
```python
# app/services/professional_matcher.py
def recommend_professionals(profession_type, severity, max_recommendations=3):
    # 1. Filter by profession type (plumber, HVAC, handyman)
    # 2. Sort by urgency (24/7, same-day, next-day)
    # 3. Apply cost-benefit scoring
    # 4. Return top N with pros/cons
```

## Important Notes

### WhatsApp Token Expiration
Meta access tokens expire. If bot stops working:
1. Go to Meta Developer Console
2. WhatsApp → API Setup
3. Copy new temporary token (or generate long-lived token)
4. Update `.env`: `WHATSAPP_TOKEN=...`
5. Restart bot

### Gemini API Quotas
Free tier: 15 requests/minute, 1500/day
- Current usage: ~1-2 requests per image message
- Monitor: https://console.cloud.google.com/apis/api/generativelanguage.googleapis.com

### Professional Data
`professionals.json` is a **mock dataset** for demo purposes. 
- Production: Replace with real database (Postgres, Firebase)
- Add: Real phone numbers, availability API, pricing updates

## Git Workflow

**Branches:**
- `main` - production-ready code
- `whatsapp-repair-bot` - current development branch

**Before committing:**
```bash
# 1. Verify .env is NOT staged
git status | grep .env  # Should show nothing

# 2. Test locally
curl http://localhost:8000/health

# 3. Commit with descriptive message
git add <files>
git commit -m "Fix: <what> - <why>"

# 4. Push to GitHub
git push github whatsapp-repair-bot
```

## Quick Reference

**Start everything:**
```bash
# Terminal 1: Start bot
cd whatsapp-repair-bot
./start.sh

# Terminal 2: Start tunnel
ssh -p 443 -R0:localhost:8000 a.pinggy.io
# Copy HTTPS URL → Update Meta webhook
```

**Stop everything:**
```bash
# Kill bot
pkill -f "python app/main.py"

# Kill tunnel (Ctrl+C in terminal 2)
```

**Check logs:**
```bash
# Bot logs appear in stdout
# Look for: "Webhook received", "Analyzing image", "Message sent successfully"
```

## Resources

- **WhatsApp Cloud API Docs:** https://developers.facebook.com/docs/whatsapp/cloud-api
- **Gemini API Docs:** https://ai.google.dev/docs
- **FastAPI Docs:** https://fastapi.tiangolo.com
- **Pinggy Docs:** https://pinggy.io/docs

---

**Last Updated:** 2026-04-12  
**Maintainer:** Ravi Maranganti
