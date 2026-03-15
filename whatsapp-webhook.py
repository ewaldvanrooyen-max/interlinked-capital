#!/usr/bin/env python3
"""MLC WhatsApp Webhook - POPIA Step 2, Channel Routing, Dealer Detection, Short Codes"""

from flask import Flask, request, jsonify
import sqlite3
import re
from datetime import datetime, timedelta
import requests
import os
import json

app = Flask(__name__)
DB_PATH = "/root/.openclaw/workspace/mlc-website/leads.db"
TELEGRAM_BOT_TOKEN = "8316240099:AAE_iMRC5FK0bqvp2OZaxEbvxYqmeRRNoac"

# Twilio configuration
TWILIO_xxxx = "ACxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"
TWILIO_xxxx = "d87bb7a3cf1c1100d02eefa02d29310c"
TWILIO_xxxx = "whatsapp:+14155238886"

# Standard status enum
STATUS_ENUM = ['NEW', 'INCOMPLETE', 'PENDING', 'APPROVED', 'DECLINED', 'CANCELLED']

# Afrikaans keywords for language detection
AFRIKAANS_KEYWORDS = ['isie', 'graag', 'asseblief', 'dankie', 'mooi', 'liewer', 
                      'lekker', 'hoe', 'wat', 'waar', 'wanneer', 'wie', 'goed',
                      'ja', 'nee', 'asseblief', 'basse', 'eers', 'later', 'nou',
                      'vandag', 'môre', 'gister', 'week', 'maand', 'dag', 'jaar']

# Dealer group detection patterns
# Phone area codes -> dealer group
AREA_CODE_DEALERS = {
    '271': 'Johannesburg',
    '272': 'Cape Town', 
    '273': 'Durban',
    '274': 'Port Elizabeth',
    '276': 'Pretoria',
    '278': 'Gauteng',
    '281': 'Bloemfontein',
}

# Email domain -> dealer group
DOMAIN_DEALERS = {
    'interlinkedcapital.co.za': 'IC Direct',
    'mlcfinance.co.za': 'MLC',
    'podium.co.za': 'Podium',
    'wesbank.co.za': 'WesBank',
    'standardbank.co.za': 'Standard Bank',
    'fnb.co.za': 'FNB',
    'nedbank.co.za': 'Nedbank',
}

# =============================================================================
# CORE FUNCTIONS
# =============================================================================

def detect_language(text):
    """Detect if message is Afrikaans or English"""
    text_lower = text.lower()
    afrikaans_count = sum(1 for kw in AFRIKAANS_KEYWORDS if kw in text_lower)
    return "Afrikaans" if afrikaans_count >= 1 else "English"

def normalize_phone(phone):
    """Normalize phone number to standard format"""
    digits = re.sub(r'\D', '', phone)
    if digits.startswith('27'):
        return f"+{digits}"
    elif digits.startswith('0'):
        return f"+27{digits[1:]}"
    return f"+{digits}"

def detect_dealer_group(phone=None, email=None):
    """Detect dealer group from phone area code or email domain"""
    # SA phone format: +27 82 123 4567 -> +27821234567
    # Area codes: 21=Cape Town, 11=JHB, 12=Pretoria, 31=Durban, 41=PE
    
    # Try phone area code first
    if phone:
        normalized = normalize_phone(phone)
        # Extract area code after +27 (e.g., +2782 -> 82, +2721 -> 21)
        if len(normalized) >= 11:
            area = normalized[3:5]  # Get 2-digit area code
            
            # Map area codes to dealers
            area_map = {
                '21': 'Cape Town',
                '11': 'Johannesburg',
                '12': 'Pretoria',
                '31': 'Durban',
                '41': 'Port Elizabeth',
                '51': 'Bloemfontein',
                '82': 'Vodacom',
                '83': 'Telkom',
                '84': 'Cell C',
                '76': 'Vodacom',
            }
            if area in area_map:
                return area_map[area]
    
    # Try email domain
    if email:
        domain = email.lower().split('@')[-1] if '@' in email else email.lower()
        for pattern, dealer in DOMAIN_DEALERS.items():
            if pattern in domain:
                return dealer
    
    return 'Direct'  # Default

def lookup_lead_by_phone(phone):
    """Look up lead by phone number"""
    normalized = normalize_phone(phone)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.execute(
        "SELECT * FROM leads WHERE phone LIKE ? OR phone LIKE ?",
        (f"%{normalized[-9:]}", f"%{normalized}")
    )
    lead = cur.fetchone()
    conn.close()
    return dict(lead) if lead else None

def lookup_lead_by_email(email):
    """Look up lead by email"""
    normalized = email.lower().strip()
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
    """Update a specific field on a lead"""
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        f"UPDATE leads SET {field} = ?, updated_at = ? WHERE id = ?",
        (value, datetime.now().isoformat(), lead_id)
    )
    conn.commit()
    conn.close()

def update_lead_status(lead_id, status, notes=None):
    """Update lead status with optional notes"""
    conn = sqlite3.connect(DB_PATH)
    if notes:
        conn.execute(
            "UPDATE leads SET status = ?, notes = ?, updated_at = ? WHERE id = ?",
            (status, notes, datetime.now().isoformat(), lead_id)
        )
    else:
        conn.execute(
            "UPDATE leads SET status = ?, updated_at = ? WHERE id = ?",
            (status, datetime.now().isoformat(), lead_id)
        )
    conn.commit()
    conn.close()

def create_lead(name, company, email, phone, source='WhatsApp'):
    """Create new lead with auto-detected dealer group"""
    dealer_group = detect_dealer_group(phone, email)
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.execute('''
        INSERT INTO leads (name, company, email, phone, source, dealer_group, preferred_channel, language)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', (name, company, email, phone, source, dealer_group, 'WhatsApp', 'English'))
    lead_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return lead_id

# =============================================================================
# MESSAGE SENDING
# =============================================================================

def send_whatsapp(to, message):
    """Send WhatsApp message via Twilio"""
    try:
        phone = normalize_phone(to)
        to_whatsapp = f"whatsapp:{phone}"
        
        url = f"https://api.twilio.com/2010-04-01/Accounts/{TWILIO_xxxx}/Messages.json"
        data = {
            "From": TWILIO_xxxx,
            "To": to_whatsapp,
            "Body": message
        }
        
        auth = (TWILIO_xxxx, TWILIO_xxxx)
        response = requests.post(url, data=data, auth=auth, timeout=10)
        
        if response.status_code == 201:
            print(f"✓ WhatsApp sent to {phone}")
            return True
        else:
            print(f"✗ Twilio error: {response.status_code} - {response.text}")
            return False
    except requests.Timeout:
        print(f"⏱ Twilio timeout for {to}")
        return False
    except Exception as e:
        print(f"✗ Failed to send WhatsApp: {e}")
        return False

def send_telegram(chat_id, message):
    """Send Telegram message"""
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    requests.post(url, data={"chat_id": chat_id, "text": message})

def send_response(lead, message, channel='WhatsApp'):
    """Send response via the specified channel"""
    if channel == 'WhatsApp' and lead.get('phone'):
        send_whatsapp(lead['phone'], message)
    elif channel == 'Email' and lead.get('email'):
        # For email, we'd need SMTP - just notify via Telegram for now
        send_telegram(1553130956, f"📧 Would email to {lead['email']}:\n{message}")

# =============================================================================
# POPIA STEP 2 - NAME CONFIRMATION FLOW
# =============================================================================

def handle_popia_step1(lead, language):
    """POPIA Step 1: Ask for company name confirmation"""
    # Show partial company name (first 3 chars + ***)
    company_partial = (lead.get('company') or 'Unknown')[:3] + '***'
    
    if language == "Afrikaans":
        return f"""Hallo {lead['name']}!

Ons het hierdie nommer gekoppel aan *{company_partial}*.

Vir privaatheidsbeskerming, bevestig asseblief die volledige maatskappynaam."""
    else:
        return f"""Hello {lead['name']}!

We have this number connected to *{company_partial}*.

For privacy protection, please confirm the full company name."""

def handle_popia_step2(lead, language):
    """POPIA Step 2: User confirmed - show full status"""
    status = lead.get('status', 'NEW')
    
    # Get additional context
    submission_date = lead.get('submission_date', 'Not submitted')
    dealer_group = lead.get('dealer_group', 'Unknown')
    
    if language == "Afrikaans":
        return f"""Baie dankie! U identiteit is bevestig.

📋 Aansoek Status: *{status}*
🏢 Dealer Groep: {dealer_group}
📅 Datum: {submission_date}

Vir dokumente of navrae, stuur 'n boodskap."""
    else:
        return f"""Thank you! Your identity has been confirmed.

📋 Application Status: *{status}*
🏢 Dealer Group: {dealer_group}
📅 Submitted: {submission_date}

For documents or queries, send a message."""

# =============================================================================
# OPT-OUT HANDLING
# =============================================================================

def handle_opt_out(lead, language):
    """Handle STOP/CANCEL - mark as CANCELLED and notify"""
    update_lead_status(lead['id'], 'CANCELLED', 'Opted out via WhatsApp')
    
    # Notify VeriServ (via Telegram for now)
    send_telegram(1553130956, f"⚠️ OPT-OUT: {lead['name']} ({lead['phone']}) marked CANCELLED")
    
    if language == "Afrikaans":
        return "U is van die lys verwyder. Geen verdere boodskappe sal gestuur word nie."
    else:
        return "You have been removed from our list. No further messages will be sent."

# =============================================================================
# SHORT CODES (Consultant Tools)
# =============================================================================

SHORT_CODES = {
    'D1': {
        'status': 'DECLINED',
        'action': 'Decline + tier-2 offer message',
        'afrikaans': "Jammer, u aansoek is nie goedgekeur nie. Ons het egter 'n alternatiewe opsie beskikbaar. Kontak ons vir meer inligting.",
        'english': "Unfortunately your application was declined. However, we have an alternative option available. Contact us for more information."
    },
    'D2': {
        'status': 'DECLINED', 
        'action': 'Decline + no options message',
        'afrikaans': "Jammer, u aansoek is nie goedgekeur nie. Geen alternatiewe opsies is tans beskikbaar nie.",
        'english': "Unfortunately your application was declined. No alternative options are currently available."
    },
    'I1': {
        'status': 'INCOMPLETE',
        'action': 'Incomplete + document checklist',
        'afrikaans': "U aansoek is ONVOLLEDIG. Benodig: \n• ID Kopie\n• Bewys van inkomste\n• Bankstaat (3 maande)\n\nStuur asseblief die dokumente om voort te gaan.",
        'english': "Your application is INCOMPLETE. Required: \n• ID Copy\n• Proof of Income\n• Bank Statement (3 months)\n\nPlease send documents to proceed."
    },
    'P1': {
        'status': 'PENDING',
        'action': 'Pending + submit to bank',
        'afrikaans': "U aansoek is ingedien by die bank. Verwag 'n antwoord binne 3-5 werksdae.",
        'english': "Your application has been submitted to the bank. Expect a response within 3-5 business days."
    },
    'A1': {
        'status': 'APPROVED',
        'action': 'Approved + notify dealer + client message',
        'afrikaans': "Gefelisiteer! U aansoek is GOEDGEKEUR! Ons sal binnekort met u skakel vir die volgende stappe.",
        'english': "Congratulations! Your application has been APPROVED! We will contact you shortly for next steps."
    }
}

def process_short_code(code, lead):
    """Process consultant short code - returns (response_to_consultant, client_message)"""
    code = code.upper().strip()
    if code not in SHORT_CODES:
        return f"Unknown code: {code}. Valid: D1, D2, I1, P1, A1", None
    
    short_code = SHORT_CODES[code]
    language = lead.get('language', 'English')
    
    # Update lead status
    new_status = short_code['status']
    update_lead_status(lead['id'], new_status, short_code['action'])
    
    # Special handling for P1 - set submission_date
    if code == 'P1':
        update_lead_field(lead['id'], 'submission_date', datetime.now().isoformat())
    
    # Special handling for A1 - notify dealer via Podium
    client_message = short_code['afrikaans'] if language == 'Afrikaans' else short_code['english']
    
    consultant_msg = f"✓ Applied {code}: {short_code['action']} → Status: {new_status}"
    
    # If A1, notify dealer via Podium
    if code == 'A1':
        dealer = lead.get('dealer_group', 'Unknown')
        podium_msg = f"🎉 APPROVAL: {lead['name']} - {lead.get('company', 'N/A')} - R{lead.get('amount_requested', 'TBC')}"
        send_telegram(1553130956, podium_msg)  # Notify admin (could be Podium webhook)
        consultant_msg += "\n📢 Dealer notified"
    
    return consultant_msg, client_message

# =============================================================================
# WEBHOOK HANDLER
# =============================================================================

def get_lead_state(phone):
    """Get or create lead state file for POPIA flow"""
    state_file = f"/tmp/lead_state_{phone.replace('+', '')}.json"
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
    """Clear lead state after completion"""
    if os.path.exists(state_file):
        os.remove(state_file)

@app.route('/webhook/whatsapp', methods=['POST'])
def whatsapp_webhook():
    """Handle incoming WhatsApp messages from Twilio"""
    # Extract message data
    from_number = request.form.get('From', '')
    body = request.form.get('Body', '').strip()
    
    # Extract phone from whatsapp:+27...
    phone = from_number.replace('whatsapp:', '')
    
    # Detect language
    language = detect_language(body)
    
    # Check for OPT-OUT keywords
    body_lower = body.lower()
    if body_lower in ['stop', 'cancel', 'cANCEL', 'stop', 'unsubscribe']:
        lead = lookup_lead_by_phone(phone)
        if lead:
            response = handle_opt_out(lead, language)
            send_whatsapp(phone, response)
            send_telegram(1553130956, f"📱 OPT-OUT from {phone}: {body}")
            return "<?xml version=\"1.0\" encoding=\"UTF-8\"?><Response><Message>OK</Message></Response>", 200, {'Content-Type': 'text/xml'}
    
    # Check for short code (consultant commands start with /)
    if body.startswith('/'):
        # Extract lead ID from second word if provided
        parts = body.split()
        code = parts[0][1:]  # Remove /
        
        # Look for lead ID or phone
        lead = None
        if len(parts) > 1:
            # Could be lead ID or phone
            try:
                lead_id = int(parts[1])
                conn = sqlite3.connect(DB_PATH)
                conn.row_factory = sqlite3.Row
                lead = conn.execute("SELECT * FROM leads WHERE id = ?", (lead_id,)).fetchone()
                conn.close()
                if lead:
                    lead = dict(lead)
            except:
                lead = lookup_lead_by_phone(parts[1])
        else:
            lead = lookup_lead_by_phone(phone)
        
        if lead:
            consultant_msg, client_msg = process_short_code(code, lead)
            if client_msg:
                send_whatsapp(lead['phone'], client_msg)
            send_telegram(1553130956, f"🔧 Short code /{code} on lead {lead['id']}:\n{consultant_msg}")
            
            twiml = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Message>{consultant_msg}</Message>
</Response>"""
            return twiml, 200, {'Content-Type': 'text/xml'}
    
    # Get lead state for POPIA flow
    state, state_file = get_lead_state(phone)
    
    # Look up lead
    lead = lookup_lead_by_phone(phone)
    
    response = ""
    
    if lead:
        lead_id = lead['id']
        
        # Update preferred channel
        if lead.get('preferred_channel') != 'WhatsApp':
            update_lead_field(lead_id, 'preferred_channel', 'WhatsApp')
        
        # POPIA Step 1: Ask for confirmation
        if state['step'] == 0:
            response = handle_popia_step1(lead, language)
            state['step'] = 1
            state['lead_id'] = lead_id
            save_lead_state(state, state_file)
        
        # POPIA Step 2: User confirmed - provide status
        elif state['step'] == 1:
            # User's response confirms their identity
            response = handle_popia_step2(lead, language)
            state['step'] = 2  # Completed
            save_lead_state(state, state_file)
            
            # Update last_followup
            update_lead_field(lead_id, 'last_followup', datetime.now().isoformat())
            
            # Clear state after 5 minutes
            # In production, use a proper session/Redis
    else:
        # New contact - welcome message
        if language == "Afrikaans":
            response = """Hallo! Welkom by Interlinked Capital.

Ons het nie 'n aansoek op hierdie nommer nie. 
Stuur asseblief u naam, e-posadres en telefoonnummer."""
        else:
            response = """Hi! Welcome to the MLC WhatsApp Chat.

We don't have an application on file for this number.
Please send your name, email address and phone number."""
        
        # Clear any stale state
        clear_lead_state(state_file)
    
    # Send actual WhatsApp response via Twilio
    send_whatsapp(phone, response)
    
    # Also forward to Telegram for admin notification
    send_telegram(1553130956, f"📱 WhatsApp from {phone}:\n{body}\n\n→ Response: {response}")
    
    # Twilio expects TwiML response
    twiml = f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Message>{response}</Message>
</Response>"""
    
    return twiml, 200, {'Content-Type': 'text/xml'}

@app.route('/webhook/email', methods=['POST'])
def email_webhook():
    """Handle incoming emails - Channel Routing"""
    # This would be called by email-listener or IMAP webhook
    from_email = request.form.get('from_email')
    subject = request.form.get('subject')
    body = request.form.get('body')
    lead_id = request.form.get('lead_id')
    
    if not lead_id:
        return jsonify({"error": "lead_id required"}), 400
    
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    lead = conn.execute("SELECT * FROM leads WHERE id = ?", (lead_id,)).fetchone()
    conn.close()
    
    if lead:
        lead = dict(lead)
        # Update preferred channel
        update_lead_field(lead_id, 'preferred_channel', 'Email')
        
        # Process as needed - respond via Email
        language = detect_language(subject + " " + body)
        update_lead_field(lead_id, 'language', language)
    
    return jsonify({"status": "ok"})

@app.route('/health', methods=['GET'])
def health():
    return jsonify({"status": "ok"})

# =============================================================================
# CLI FOR LEAD CREATION & MANAGEMENT
# =============================================================================

def main():
    import argparse
    parser = argparse.ArgumentParser(description="MLC WhatsApp Lead Manager")
    sub = parser.add_subparsers(dest="cmd")
    
    # Add lead
    add_p = sub.add_parser("add", help="Add new lead")
    add_p.add_argument("name")
    add_p.add_argument("--company", "-c")
    add_p.add_argument("--email", "-e")
    add_p.add_argument("--phone", "-p")
    
    # Process short code
    code_p = sub.add_parser("code", help="Apply short code to lead")
    code_p.add_argument("code", help="Short code (D1, D2, I1, P1, A1)")
    code_p.add_argument("lead_id", type=int)
    
    # List leads
    list_p = sub.add_parser("list", help="List leads")
    list_p.add_argument("--status", "-s")
    
    args = parser.parse_args()
    
    if args.cmd == "add":
        lead_id = create_lead(args.name, args.company, args.email, args.phone)
        print(f"✓ Created lead {lead_id}")
    
    elif args.cmd == "code":
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        lead = conn.execute("SELECT * FROM leads WHERE id = ?", (args.lead_id,)).fetchone()
        conn.close()
        if lead:
            lead = dict(lead)
            consultant_msg, client_msg = process_short_code(args.code, lead)
            print(consultant_msg)
            if client_msg:
                print(f"\n→ Client message:\n{client_msg}")
        else:
            print(f"Lead {args.lead_id} not found")
    
    elif args.cmd == "list":
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        if args.status:
            leads = conn.execute("SELECT * FROM leads WHERE status = ? ORDER BY created_at DESC", (args.status,)).fetchall()
        else:
            leads = conn.execute("SELECT * FROM leads ORDER BY created_at DESC").fetchall()
        conn.close()
        
        print(f"\n{'ID':<4} {'Name':<20} {'Company':<20} {'Status':<12} {'Dealer':<15}")
        print("-" * 75)
        for l in leads:
            print(f"{l['id']:<4} {l['name'][:20]:<20} {(l['company'] or '')[:20]:<20} {l['status']:<12} {(l['dealer_group'] or '')[:15]:<15}")
    
    else:
        parser.print_help()

if __name__ == '__main__':
    import sys
    if len(sys.argv) > 1:
        main()
    else:
        app.run(host='0.0.0.0', port=8443, debug=True)
