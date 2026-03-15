#!/usr/bin/env python3
"""MLC Lead Tracker CLI"""

import sqlite3
import argparse
from datetime import datetime

DB_PATH = "/root/.openclaw/workspace/mlc-website/leads.db"

# Standard status enum
STATUS_ENUM = ['NEW', 'INCOMPLETE', 'PENDING', 'APPROVED', 'DECLINED', 'CANCELLED']

def init_db():
    """Initialize database"""
    conn = sqlite3.connect(DB_PATH)
    conn.execute('''
        CREATE TABLE IF NOT EXISTS leads (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            company TEXT,
            email TEXT,
            phone TEXT,
            status TEXT DEFAULT 'NEW',
            source TEXT,
            notes TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()

def add_lead(name, company, email, phone, source, notes):
    conn = sqlite3.connect(DB_PATH)
    conn.execute('''
        INSERT INTO leads (name, company, email, phone, source, notes)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (name, company, email, phone, source, notes))
    conn.commit()
    conn.close()
    print(f"✓ Added lead: {name}")

def list_leads(status=None):
    conn = sqlite3.connect(DB_PATH)
    if status:
        cursor = conn.execute('SELECT * FROM leads WHERE status = ? ORDER BY created_at DESC', (status,))
    else:
        cursor = conn.execute('SELECT * FROM leads ORDER BY created_at DESC')
    
    rows = cursor.fetchall()
    conn.close()
    
    if not rows:
        print("No leads found")
        return
    
    print(f"\n{'ID':<4} {'Name':<20} {'Company':<20} {'Status':<12} {'Source':<10}")
    print("-" * 70)
    for row in rows:
        print(f"{row[0]:<4} {row[1]:<20} {row[2] or '':<20} {row[6]:<12} {row[5] or '':<10}")

def update_status(lead_id, status):
    conn = sqlite3.connect(DB_PATH)
    conn.execute('UPDATE leads SET status = ?, updated_at = ? WHERE id = ?', 
                 (status, datetime.now().isoformat(), lead_id))
    conn.commit()
    conn.close()
    print(f"✓ Updated lead {lead_id} to {status}")

if __name__ == "__main__":
    init_db()
    
    parser = argparse.ArgumentParser(description="MLC Lead Tracker")
    sub = parser.add_subparsers(dest="cmd")
    
    add_p = sub.add_parser("add", help="Add a lead")
    add_p.add_argument("name")
    add_p.add_argument("--company")
    add_p.add_argument("--email")
    add_p.add_argument("--phone")
    add_p.add_argument("--source")
    add_p.add_argument("--notes")
    
    list_p = sub.add_parser("ls", help="List leads")
    list_p.add_argument("--status", help="Filter by status")
    
    up_p = sub.add_parser("update", help="Update lead status")
    up_p.add_argument("id", type=int)
    up_p.add_argument("status")
    
    args = parser.parse_args()
    
    if args.cmd == "add":
        add_lead(args.name, args.company, args.email, args.phone, args.source, args.notes)
    elif args.cmd == "ls":
        list_leads(args.status)
    elif args.cmd == "update":
        update_status(args.id, args.status)
    else:
        parser.print_help()
