# MLC Auto-Response Workflow

## Current Setup
- **WhatsApp:** Twilio Sandbox (whatsapp:+14155238886)
- **Email:** IMAP/SMTP configured for info@mlcapital.co.za
- **CRM:** SQLite database at ~/Eman_Records/mlc/leads.db

## Proposed Workflow

```mermaid
flowchart TD
    subgraph Input["📥 Incoming Channels"]
        WA[("WhatsApp<br/>Twilio")]
        EM[("📧 Email<br/>IMAP")]
    end
    
    subgraph Processing["🔄 Auto-Responder"]
        WH[Webhook Listener]
        EL[Email Listener]
        QP[Query Parser]
        DB[(CRM Lookup)]
        GP[Generate Reply]
    end
    
    subgraph Output["📤 Responses"]
        WR[WhatsApp Reply]
        ER[Email Reply]
    end
    
    WA --> WH
    EM --> EL
    WH --> QP
    EL --> QP
    QP --> DB
    DB --> GP
    GP --> WR
    GP --> ER
    
    style WA fill:#25D366,color:#fff
    EM fill:#4285F4,color:#fff
    DB fill:#FF9800,color:#fff
```

## Query Types to Handle
1. **Status Check** - "What's my application status?"
2. **Quote Request** - "I need a quote for..."
3. **Document Request** - "Can you send me..."
4. **General Inquiry** - "Do you do..."

## Data Points to Match
- Phone number → leads.phone
- Email → leads.email  
- Name → leads.name
- Company → leads.company

## Response Templates
- Application status + next steps
- Latest quote details
- Document links
- Business hours / contact info

---

**Question:** Do you have a dedicated WhatsApp business number, or should we stick with the sandbox for now?
