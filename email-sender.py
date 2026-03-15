#!/usr/bin/env python3
"""MLC Email Sender - Send emails from apps@interlinkedcapital.co.za"""

import smtplib
import os
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

# Email config
SMTP_SERVER = "mail.interlinkedcapital.co.za"
SMTP_PORT = 587
SENDER_EMAIL = "apps@interlinkedcapital.co.za"
SENDER_PASSWORD = "Apps123"

def send_email(to_email, subject, body, html=False):
    """Send email via SMTP"""
    try:
        msg = MIMEMultipart('alternative')
        msg['From'] = SENDER_EMAIL
        msg['To'] = to_email
        msg['Subject'] = subject
        
        if html:
            part = MIMEText(body, 'html')
        else:
            part = MIMEText(body, 'plain')
        
        msg.attach(part)
        
        server = smtplib.SMTP(SMTP_SERVER, SMTP_PORT)
        server.starttls()
        server.login(SENDER_EMAIL, SENDER_PASSWORD)
        server.sendmail(SENDER_EMAIL, to_email, msg.as_string())
        server.quit()
        
        return True, "Email sent successfully"
    except Exception as e:
        return False, str(e)

if __name__ == "__main__":
    import sys
    if len(sys.argv) < 4:
        print("Usage: python email-sender.py <to_email> <subject> <body>")
        sys.exit(1)
    
    to_email = sys.argv[1]
    subject = sys.argv[2]
    body = sys.argv[3]
    
    success, message = send_email(to_email, subject, body)
    print(message)
