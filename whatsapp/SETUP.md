# Twilio WhatsApp Configuration

## Webhook URL
```
https://itchy-months-count.loca.lt/webhook/whatsapp
```

## Manual Configuration Steps

1. Go to: https://console.twilio.com/us1/develop/sms/settings/whatsapp-sandbox

2. In "Sandbox Settings":
   - **Incoming Messages**: `https://itchy-months-count.loca.lt/webhook/whatsapp`
   - **Outgoing Messages**: Leave as is or set to your default

3. Save settings

## Alternative: Use Twilio Studio Flow (Programmatic)

Or I can create a Studio Flow that forwards WhatsApp to your webhook.

---

## Current Status
- ✅ Webhook server running on port 8443
- ✅ Localtunnel active: https://itchy-months-count.loca.lt
- ⚠️ Need to configure Twilio console

## Test the webhook:
```bash
curl -X POST https://itchy-months-count.loca.lt/webhook/whatsapp \
  -d "From=whatsapp:+27761234567" \
  -d "Body=Hello test"
```

## Note: Localtunnel URL changes on restart
When localtunnel restarts, the URL changes. For production, need:
1. Vercel/Cloudflare deployment (fixed URL)
2. Or ngrok with account (fixed subdomain)
