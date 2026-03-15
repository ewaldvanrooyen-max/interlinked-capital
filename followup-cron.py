#!/usr/bin/env python3
"""MLC 48-Hour Follow-Up Cron
Runs at 8am SA to check leads that need follow-up
"""

import sqlite3
import requests
from datetime import datetime, timedelta, timezone
import sys

DB_PATH = "/root/.openclaw/workspace/mlc-website/leads.db"
TELEGRAM_BOT_TOKEN = "8316240099:AAE_iMRC5FK0bqvp2OZaxEbvxYqmeRRNoac"

# Twilio config
TWILIO_xxxx = "ACxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
TWILIO_xxxx = "d87bb7a3cf1c1100d02eefa02d29310c"
TWILIO_xxxx = "whatsapp:+14155238886"

# SA Timezone (UTC+2)
SA_TZ_OFFSET = 2

def get_sa_time():
    """Get current time in SA (UTC+2)"""
    return datetime.now(timezone.utc).astimezone(
        timezone(timedelta(hours=SA_TZ_OFFSET))
    )

def normalize_phone(phone):
    """Normalize phone number"""
    import re
    digits = re.sub(r'\D', '', phone)
    if digits.startswith('27'):
        return f"+{digits}"
    elif digits.startswith('0'):
        return f"+27{digits[1:]}"
    return f"+{digits}"

def send_whatsapp(to, message):
    """Send WhatsApp via Twilio"""
    try:
        phone = normalize_phone(to)
        url = f"https://api.twilio.com/2010-04-01/Accounts/{TWILIO_xxxx}/Messages.json"
        data = {
            "From": TWILIO_xxxx,
            "To": f"whatsapp:{phone}",
            "Body": message
        }
        auth = (TWILIO_xxxx, TWILIO_xxxx)
        response = requests.post(url, data=data, auth=auth)
        
        if response.status_code == 201:
            print(f"✓ WhatsApp sent to {phone}")
            return True
        else:
            print(f"✗ Twilio error: {response.status_code}")
            return False
    except Exception as e:
        print(f"✗ Failed: {e}")
        return False

def send_telegram(chat_id, message):
    """Send Telegram message"""
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    requests.post(url, data={"chat_id": chat_id, "text": message})

def get_leads_needing_followup():
    """Get leads with INCOMPLETE or PENDING status needing 48hr follow-up"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    
    # Get all INCOMPLETE or PENDING leads
    leads = conn.execute('''
        SELECT * FROM leads 
        WHERE status IN ('INCOMPLETE', 'PENDING')
    ''').fetchall()
    
    conn.close()
    
    now = datetime.now()
    results = []
    
    for lead in leads:
        lead = dict(lead)
        
        # Check last_followup timestamp
        last_followup = lead.get('last_followup')
        if not last_followup:
            # Never followed up - add to queue
            results.append(lead)
            continue
        
        # Parse last_followup
        try:
            last_dt = datetime.fromisoformat(last_followup)
            hours_since = (now - last_dt).total_seconds() / 3600
            if hours_since >= 48:
                results.append(lead)
        except:
            results.append(lead)
    
    return results

def send_followup_message(lead):
    """Send follow-up message to lead"""
    language = lead.get('language', 'English')
    status = lead.get('status', 'NEW')
    name = lead.get('name', 'there')
    
    if language == "Afrikaans":
        if status == "INCOMPLETE":
            msg = f"""Hallo {name}!

Ons het gemerk dat u aansoek nog nie voltooi is nie.

Benodig dokumente:
• ID Kopie
• Bewys van inkomste  
• Bankstaat (3 maande)

Stuur asseblief die dokumente om voort te gaan."""
        else:  # PENDING
            msg = f"""Hallo {name}!

Ons wil graag weet hoe u aansoek vorder.

As u enige vrae het, stuur 'n boodskap."""
    else:
        if status == "INCOMPLETE":
            msg = f"""Hi {name}!

We noticed your application is still incomplete.

Required documents:
• ID Copy
• Proof of Income
• Bank Statement (3 months)

Please send documents to proceed."""
        else:  # PENDING
            msg = f"""Hi {name}!

Just checking in on your application status ({status}).

If you have any questions, send us a message.

Reply STOP to opt out."""
    
    success = send_whatsapp(lead['phone'], msg)
    
    # Update last_followup timestamp
    if success:
        conn = sqlite3.connect(DB_PATH)
        conn.execute(
            "UPDATE leads SET last_followup = ? WHERE id = ?",
            (datetime.now().isoformat(), lead['id'])
        )
        conn.commit()
        conn.close()
    
    return success

def handle_opt_out(lead):
    """Handle opt-out - mark cancelled and notify"""
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "UPDATE leads SET status = 'CANCELLED', notes = 'Opted out via 48hr follow-up', updated_at = ? WHERE id = ?",
        (datetime.now().isoformat(), lead['id'])
    )
    conn.commit()
    conn.close()
    
    # Notify VeriServ
    send_telegram(1553130956, f"⚠️ OPT-OUT from 48hr cron: {lead['name']} ({lead['phone']}) - marked CANCELLED")
    print(f"✓ Marked {lead['id']} as CANCELLED")

def run_followup():
    """Run the 48-hour follow-up check"""
    sa_time = get_sa_time()
    print(f"\n{'='*50}")
    print(f"📅 Running 48-Hour Follow-Up: {sa_time.strftime('%Y-%m-%d %H:%M SA')}")
    print(f"{'='*50}\n")
    
    leads = get_leads_needing_followup()
    
    if not leads:
        print("✓ No leads need follow-up")
        send_telegram(1553130956, "✅ 48hr Follow-up: No leads need follow-up")
        return
    
    print(f"Found {len(leads)} leads needing follow-up\n")
    
    success_count = 0
    fail_count = 0
    
    for lead in leads:
        print(f"Processing: {lead['name']} ({lead['status']}) - {lead.get('phone', 'no phone')}")
        
        if not lead.get('phone'):
            print(f"  ⚠ No phone - skipping")
            fail_count += 1
            continue
        
        try:
            success = send_followup_message(lead)
            if success:
                success_count += 1
            else:
                fail_count += 1
        except Exception as e:
            print(f"  ✗ Error: {e}")
            fail_count += 1
    
    # Summary
    summary = f"📊 48-Hour Follow-Up Complete:\n• Sent: {success_count}\n• Failed: {fail_count}\n• Total: {len(leads)}"
    print(f"\n{summary}")
    send_telegram(1553130956, summary)

if __name__ == '__main__':
    run_followup()
