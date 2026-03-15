#!/usr/bin/env python3
"""MLC WhatsApp Webhook - Vercel API Route"""

import os
import json
import sqlite3
import re
from urllib.parse import parse_qs

# Database path
DB_PATH = "/root/.openclaw/workspace/mlc-website/leads.db"

# Twilio config (from environment or hardcoded)
TWILIO_xxxx = os.environ.get("TWILIO_xxxx", "ACxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx")
TWILIO_xxxx = os.environ.get("TWILIO_xxxx", "d87bb7a3cf1c1100d02eefa02d29310c")
TWILIO_xxxx = "whatsapp:+14155238886"
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "8316240099:AAE_iMRC5FK0bqvp2OZaxEbvxYqmeRRNoac")

STATUS_ENUM = ['NEW', 'INCOMPLETE', 'PENDING', 'APPROVED', 'DECLINED', 'CANCELLED']

AFRIKAANS_KEYWORDS = ['isie', 'graag', 'asseblief', 'dankie', 'mooi', 'liewer', 
                      'lekker', 'hoe', 'wat', 'waar', 'wanneer', 'wie', 'goed',
                      'ja', 'nee', 'asseblief', 'basse', 'eers', 'later', 'nou',
                      'vandag', 'môre', 'gister', 'week', 'maand', 'dag', 'jaar']

def detect_language(text):
    text_lower = text.lower()
    afrikaans_count = sum(1 for kw in AFRIKAANS_KEYWORDS if kw in text_lower)
    return "Afrikaans" if afrikaans_count >= 1 else "English"

def normalize_phone(phone):
    digits = re.sub(r'\D', '', phone)
    if digits.startswith('27'):
        return f"+{digits}"
    elif digits.startswith('0'):
        return f"+27{digits[1:]}"
    return f"+{digits}"

def detect_dealer_group(phone=None, email=None):
    if phone:
        normalized = normalize_phone(phone)
        if len(normalized) >= 11:
            area = normalized[3:5]
            area_map = {
                '21': 'Cape Town', '11': 'Johannesburg', '12': 'Pretoria',
                '31': 'Durban', '41': 'Port Elizabeth', '51': 'Bloemfontein',
                '82': 'Vodacom', '83': 'Telkom', '84': 'Cell C', '76': 'Vodacom',
            }
            if area in area_map:
                return area_map[area]
    if email:
        domain = email.lower().split('@')[-1] if '@' in email else email.lower()
        domain_dealers = {
            'interlinkedcapital.co.za': 'IC Direct', 'mlcfinance.co.za': 'MLC',
            'podium.co.za': 'Podium', 'wesbank.co.za': 'WesBank',
        }
        for pattern, dealer in domain_dealers.items():
            if pattern in domain:
                return dealer
    return 'Unknown'

def get_lead_by_phone(phone):
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        normalized = normalize_phone(phone)
        cursor.execute("SELECT * FROM leads WHERE phone LIKE ? OR phone LIKE ?", 
                       (f"%{normalized[-10:]}", f"+27{normalized[-10:]}"))
        result = cursor.fetchone()
        conn.close()
        return dict(result) if result else None
    except:
        return None

def create_lead(name, company, phone, email, source):
    try:
        dealer_group = detect_dealer_group(phone, email)
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO leads (name, company, email, phone, source, dealer_group, status, preferred_channel, language)
            VALUES (?, ?, ?, ?, ?, ?, 'NEW', 'WhatsApp', ?)
        """, (name, company, email, phone, source, dealer_group, detect_language(f"{name} {company}")))
        conn.commit()
        lead_id = cursor.lastrowid
        conn.close()
        return lead_id
    except Exception as e:
        print(f"Error creating lead: {e}")
        return None

def send_whatsapp(to, message):
    import requests
    try:
        phone = normalize_phone(to)
        url = f"https://api.twilio.com/2010-04-01/Accounts/{TWILIO_xxxx}/Messages.json"
        data = {"From": TWILIO_xxxx, "To": f"whatsapp:{phone}", "Body": message}
        response = requests.post(url, data=data, auth=(TWILIO_xxxx, TWILIO_xxxx), timeout=10)
        return response.status_code == 201
    except Exception as e:
        print(f"Error sending WhatsApp: {e}")
        return False

def send_telegram(chat_id, message):
    import requests
    try:
        url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
        requests.post(url, data={"chat_id": chat_id, "text": message}, timeout=10)
    except:
        pass

def handle_message(phone, message, from_number):
    """Main message handler"""
    language = detect_language(message)
    lead = get_lead_by_phone(phone)
    
    if lead:
        status = lead.get('status', 'NEW')
        company = lead.get('company', 'your business')
        
        if language == "Afrikaans":
            response = f"""Goeie dag! 

U aansoek status is: *{status}*

Vir enige navrae, kontak asseblief ons kantoor.
"""
        else:
            response = f"""Good day!

Your application status is: *{status}*

For any queries, please contact our office.
"""
    else:
        # New lead
        lead_id = create_lead("New Lead", "Unknown", phone, "", "WhatsApp")
        
        if language == "Afrikaans":
            response = """Goeie dag! Dankie vir u navraag.

Vir privaatheidsbeskerming, bevestig asseblief die volledige maatskappynaam."""
        else:
            response = """Good day! Thank you for your inquiry.

For privacy protection, please confirm your full company name."""
    
    send_whatsapp(from_number, response)
    return {"success": True}

def handler(event, context):
    """Vercel Python handler"""
    
    # Handle CORS
    if event.get('httpMethod') == 'OPTIONS':
        return {
            'statusCode': 200,
            'headers': {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Methods': 'POST'},
            'body': ''
        }
    
    if event.get('httpMethod') != 'POST':
        return {'statusCode': 405, 'body': 'Method not allowed'}
    
    try:
        # Parse Twilio form data
        body = event.get('body', '')
        if isinstance(body, str):
            params = {k: v[0] for k, v in parse_qs(body).items()}
        else:
            params = body
        
        from_number = params.get('From', '')
        message = params.get('Body', '')
        
        # Extract phone from WhatsApp address
        phone = from_number.replace('whatsapp:', '').replace('+', '') if from_number else ''
        
        if message and phone:
            result = handle_message(phone, message, from_number)
            # Return TwiML response
            twiml = '<?xml version="1.0" encoding="UTF-8"?><Response></Response>'
            return {
                'statusCode': 200,
                'headers': {'Content-Type': 'application/xml'},
                'body': twiml
            }
        
        return {'statusCode': 200, 'body': 'OK'}
        
    except Exception as e:
        print(f"Error: {e}")
        return {'statusCode': 500, 'body': str(e)}

if __name__ == "__main__":
    # Local test
    test_phone = "+27721234567"
    result = handle_message(test_phone, "Hi I need financing", f"whatsapp:{test_phone}")
    print(f"Test result: {result}")
