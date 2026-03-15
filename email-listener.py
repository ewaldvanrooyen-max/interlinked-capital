#!/usr/bin/env python3
"""MLC Email Listener - POPIA Step 2, Channel Routing"""

import imaplib
import email
import sqlite3
import re
from datetime import datetime
import time
import requests
import os
import json

DB_PATH = "/root/.openclaw/workspace/mlc-website/leads.db"
CHECK_INTERVAL = 60  # seconds
TELEGRAM_BOT_TOKEN = "8316240099:AAE_iMRC5FK0bqvp2OZaxEbvxYqmeRRNoac"

# Standard status enum
STATUS_ENUM = ['NEW', 'INCOMPLETE', 'PENDING', 'APPROVED', 'DECLINED', 'CANCELLED']

CREDENTIALS = {
    "imap_server": "mail.interlinkedcapital.co.za",
    "port": 993,
    "username": "apps@interlinkedcapital.co.za",
    "password": "Apps123"
}

# Dealer group detection
DOMAIN_DEALERS = {
    'interlinkedcapital.co.za': 'IC Direct',
    'mlcfinance.co.za': 'MLC',
    'podium.co.za': 'Podium',
    'wesbank.co.za': 'WesBank',
    'standardbank.co.za': 'Standard Bank',
    'fnb.co.za': 'FNB',
    'nedbank.co.za': 'Nedbank',
}

def detect_language(text):
    afrikaans = ['isie', 'graag', 'asseblief', 'dankie', 'aansoek', 'môre', 'vandag']
    text_lower = text.lower()
    return "Afrikaans" if any(kw in text_lower for kw in afrikaans) else "English"

def normalize_email(email_addr):
    """Normalize email address"""
    return email_addr.lower().strip()

def detect_dealer_group(email):
    """Detect dealer group from email domain"""
    domain = email.lower().split('@')[-1] if '@' in email else email.lower()
    for pattern, dealer in DOMAIN_DEALERS.items():
        if pattern in domain:
            return dealer
    return 'Direct'

def lookup_lead_by_email(email_addr):
    """Look up lead by email"""
    normalized = normalize_email(email_addr)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.execute(
        "SELECT * FROM leads WHERE LOWER(email) = ?",
        (normalized,)
    )
    lead = cur.fetchone()
    conn.close()
    return dict(lead) if lead else None

def update_lead_field(lead_id, field, value):
    """Update a specific field"""
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        f"UPDATE leads SET {field} = ?, updated_at = ? WHERE id = ?",
        (value, datetime.now().isoformat(), lead_id)
    )
    conn.commit()
    conn.close()

def get_lead_state(email):
    """Get lead state for POPIA flow"""
    state_file = f"/tmp/lead_state_email_{email.replace('@', '_at_').replace('.', '_')}.json"
    try:
        if os.path.exists(state_file):
            with open(state_file, 'r') as f:
                return json.load(f), state_file
    except:
        pass
    return {'step': 0, 'lead_id': None}, state_file

def save_lead_state(state, state_file):
    """Save lead state"""
    with open(state_file, 'w') as f:
        json.dump(state, f)

def clear_lead_state(state_file):
    """Clear lead state"""
    if os.path.exists(state_file):
        os.remove(state_file)

def send_telegram(chat_id, message):
    """Send Telegram message"""
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    requests.post(url, data={"chat_id": chat_id, "text": message})

def send_response_email(to_email, subject, body):
    """Send response via email - notify via Telegram for now"""
    # In production, implement SMTP sending
    msg = f"📧 Would email to {to_email}\nSubject: {subject}\n\n{body}"
    send_telegram(1553130956, msg)

def handle_popia_email(lead, language):
    """Handle POPIA flow for email"""
    company_partial = (lead.get('company') or 'Unknown')[:3] + '***'
    
    if language == "Afrikaans":
        subject = "Bevestig asseblief u identiteit - MLC Finance"
        body = f"""Hallo {lead['name']},

Ons het hierdie e-pos gekoppel aan *{company_partial}*.

Vir privaatheidsbeskerming, bevestig asseblief die volledige maatskappynaam.
    """
    else:
        subject = "Please confirm your identity - MLC Finance"
        body = f"""Hello {lead['name']},

We have this email connected to *{company_partial}*.

For privacy protection, please confirm the full company name.
    """
    
    return subject, body

def handle_status_email(lead, language):
    """Handle status inquiry after POPIA confirmation"""
    status = lead.get('status', 'NEW')
    dealer_group = lead.get('dealer_group', 'Unknown')
    submission_date = lead.get('submission_date', 'Not submitted')
    
    if language == "Afrikaans":
        subject = f"U Aansoek Status: {status} - MLC Finance"
        body = f"""Baie dankie! U identiteit is bevestig.

📋 Aansoek Status: *{status}*
🏢 Dealer Groep: {dealer_group}
📅 Datum: {submission_date}

Vir dokumente of navrae, stuur 'n e-pos."""
    else:
        subject = f"Your Application Status: {status} - MLC Finance"
        body = f"""Thank you! Your identity has been confirmed.

📋 Application Status: *{status}*
🏢 Dealer Group: {dealer_group}
📅 Submitted: {submission_date}

For documents or queries, send an email."""
    
    return subject, body

def handle_opt_out(lead, language):
    """Handle opt-out"""
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "UPDATE leads SET status = 'CANCELLED', notes = 'Opted out via Email', updated_at = ? WHERE id = ?",
        (datetime.now().isoformat(), lead['id'])
    )
    conn.commit()
    conn.close()
    
    send_telegram(1553130956, f"⚠️ OPT-OUT from email: {lead['name']} ({lead['email']}) - marked CANCELLED")
    
    return "unsubscribe", "You have been removed from our list."

def process_email(msg):
    """Process incoming email"""
    from_addr = msg['From']
    subject = msg['Subject'] or ""
    
    # Extract email from "Name <email@domain>"
    email_match = re.search(r'<(.+?)>', from_addr)
    if email_match:
        from_email = email_match.group(1)
    else:
        from_email = from_addr
    
    from_email = normalize_email(from_email)
    
    # Get body
    body = ""
    if msg.is_multipart():
        for part in msg.walk():
            if part.get_content_type() == "text/plain":
                body = part.get_payload(decode=True).decode()
                break
    else:
        body = msg.get_payload(decode=True).decode()
    
    # Detect language
    language = detect_language(subject + " " + body)
    
    # Check for OPT-OUT
    body_lower = body.lower()
    if any(word in body_lower for word in ['stop', 'cancel', 'unsubscribe', 'remove']):
        lead = lookup_lead_by_email(from_email)
        if lead:
            subject, response_body = handle_opt_out(lead, language)
            send_telegram(1553130956, f"📧 OPT-OUT from {from_email}")
            return
    
    # Look up lead
    lead = lookup_lead_by_email(from_email)
    
    if lead:
        # Update preferred channel
        if lead.get('preferred_channel') != 'Email':
            update_lead_field(lead['id'], 'preferred_channel', 'Email')
        
        # Update language if different
        if lead.get('language') != language:
            update_lead_field(lead['id'], 'language', language)
        
        # Get POPIA state
        state, state_file = get_lead_state(from_email)
        
        # POPIA Step 1: Ask for confirmation
        if state['step'] == 0:
            email_subject, email_body = handle_popia_email(lead, language)
            send_response_email(from_email, email_subject, email_body)
            
            state['step'] = 1
            state['lead_id'] = lead['id']
            save_lead_state(state, state_file)
            
            send_telegram(1553130956, f"📧 POPIA Step 1 → {from_email}: Requested confirmation")
        
        # POPIA Step 2: Provide status
        elif state['step'] == 1:
            email_subject, email_body = handle_status_email(lead, language)
            send_response_email(from_email, email_subject, email_body)
            
            state['step'] = 2
            save_lead_state(state, state_file)
            
            # Update last_followup
            update_lead_field(lead['id'], 'last_followup', datetime.now().isoformat())
            
            send_telegram(1553130956, f"📧 POPIA Step 2 → {from_email}: Status {lead['status']}")
        
        # Already confirmed - just provide status
        else:
            email_subject, email_body = handle_status_email(lead, language)
            send_response_email(from_email, email_subject, email_body)
            
            # Update last_followup
            update_lead_field(lead['id'], 'last_followup', datetime.now().isoformat())
            
            send_telegram(1553130956, f"📧 Status query → {from_email}: {lead['status']}")
    else:
        # New lead - flag for manual review
        send_telegram(1553130956, f"📧 NEW LEAD:\n{from_addr}\n{subject}\n{body[:200]}")

def check_emails():
    """Check for new emails"""
    try:
        mail = imaplib.IMAP4_SSL(CREDENTIALS['imap_server'], CREDENTIALS['port'])
        mail.login(CREDENTIALS['username'], CREDENTIALS['password'])
        mail.select('INBOX')
        
        # Search for unseen emails
        typ, msgs = mail.search(None, 'UNSEEN')
        email_ids = msgs[0].split()
        
        for eid in email_ids:
            typ, msg_data = mail.fetch(eid, '(RFC822)')
            msg = email.message_from_bytes(msg_data[0][1])
            process_email(msg)
            # Mark as seen
            mail.store(eid, '+FLAGS', '\\Seen')
        
        mail.logout()
        return len(email_ids)
    except Exception as e:
        print(f"Error: {e}")
        return 0

if __name__ == '__main__':
    print("📧 Email listener started...")
    while True:
        count = check_emails()
        if count > 0:
            print(f"Processed {count} emails")
        time.sleep(CHECK_INTERVAL)
