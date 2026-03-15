# MLC Finance Origination Smart-Flow

## 1. Language Detection
- **Input Afrikaans → Reply Afrikaans + English**
- **Input English → Reply English only**
- Detection via keyword matching (isie, graag, asseblief, dankie, etc.)

## 2. POPIA Verification (2-Step)
```
Step 1: Recognize number → "We have this number connected to [Company Partial]. Please confirm full name to ensure privacy protection."
Step 2: User confirms → Pull full CRM record → Provide status
```

## 3. Status Types
- `NEW` - Just received
- `INCOMPLETE` - Missing docs
- `PENDING` - Submitted to bank
- `APPROVED` - Podium received
- `DECLINED` - Bank declined
- `CANCELLED` - Client opted out

## 4. Short Codes (Consultant Use)
| Code | Action |
|------|--------|
| `D1` | Decline + tier-2 offer |
| `D2` | Decline + no options |
| `I1` | Incomplete + checklist |
| `P1` | Pending + submit to bank |
| `A1` | Approved + notify parties |

## 5. 48-Hour Follow-Up (8am SA)
- Targets: INCOMPLETE, PENDING
- Opt-out: Reply "STOP" or "CANCEL" → mark CANCELLED → notify VeriServ

## 6. Channel Routing
- Response channel = Original input channel (WhatsApp→WhatsApp, Email→Email)
- Podium: Internal to dealer only, client gets generic "Approved" msg

## 7. CRM Fields (Additional)
- `dealer_group` - Which dealer (from cell/email domain)
- `preferred_channel` - WhatsApp/Email
- `language` - Afrikaans/English
- `last_followup` - Timestamp
- `submission_date` - When submitted to bank

---

## Implementation Priority
1. WhatsApp webhook + basic CRM lookup
2. Language detection
3. POPIA verification flow
4. Status query automation
5. Follow-up cron (8am)
6. Short codes (Phase 2)
