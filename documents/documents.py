#!/usr/bin/env python3
"""
MLC Document Management System
Tracks client documentation for credit assessments at Metal Link Capital.
"""

import sqlite3
import os
import sys
from datetime import datetime
from typing import Optional

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'documents.db')

# Document types
DOCUMENT_TYPES = [
    'ID',
    'Proof of Address',
    'Bank Statement',
    'Business Registration',
    'Tax Doc',
    'Credit Assessment',
    'Contract'
]

# Document statuses
DOCUMENT_STATUSES = ['pending', 'received', 'verified']


def init_db():
    """Initialize the database with schema."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            type TEXT NOT NULL,
            client_id TEXT NOT NULL,
            file_path TEXT,
            status TEXT DEFAULT 'pending',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            verified_at TEXT,
            notes TEXT
        )
    ''')
    
    conn.commit()
    conn.close()
    print(f"Database initialized at {DB_PATH}")


def add_document(name: str, doc_type: str, client_id: str, file_path: str = None) -> int:
    """Add a new document to the system."""
    if doc_type not in DOCUMENT_TYPES:
        print(f"Error: Invalid document type. Valid types: {', '.join(DOCUMENT_TYPES)}")
        sys.exit(1)
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('''
        INSERT INTO documents (name, type, client_id, file_path, status)
        VALUES (?, ?, ?, ?, 'pending')
    ''', (name, doc_type, client_id, file_path))
    
    doc_id = cursor.lastrowid
    conn.commit()
    conn.close()
    
    print(f"Document added successfully with ID: {doc_id}")
    return doc_id


def list_documents(client_id: str = None, status: str = None):
    """List documents, optionally filtered by client_id and/or status."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    query = "SELECT * FROM documents WHERE 1=1"
    params = []
    
    if client_id:
        query += " AND client_id = ?"
        params.append(client_id)
    
    if status:
        if status not in DOCUMENT_STATUSES:
            print(f"Error: Invalid status. Valid statuses: {', '.join(DOCUMENT_STATUSES)}")
            sys.exit(1)
        query += " AND status = ?"
        params.append(status)
    
    query += " ORDER BY created_at DESC"
    
    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()
    
    if not rows:
        print("No documents found.")
        return
    
    print(f"\n{'ID':<4} {'Name':<30} {'Type':<20} {'Client':<10} {'Status':<10} {'Created':<20}")
    print("-" * 100)
    
    for row in rows:
        print(f"{row['id']:<4} {row['name']:<30} {row['type']:<20} {row['client_id']:<10} {row['status']:<10} {row['created_at']:<20}")


def check_status(document_id: int):
    """Check the status of a specific document."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM documents WHERE id = ?", (document_id,))
    doc = cursor.fetchone()
    conn.close()
    
    if not doc:
        print(f"Error: Document with ID {document_id} not found.")
        sys.exit(1)
    
    print(f"\nDocument Details:")
    print(f"  ID:           {doc['id']}")
    print(f"  Name:         {doc['name']}")
    print(f"  Type:         {doc['type']}")
    print(f"  Client ID:    {doc['client_id']}")
    print(f"  File Path:    {doc['file_path'] or 'N/A'}")
    print(f"  Status:       {doc['status']}")
    print(f"  Created:      {doc['created_at']}")
    print(f"  Verified:     {doc['verified_at'] or 'Not verified'}")
    print(f"  Notes:        {doc['notes'] or 'N/A'}")


def update_status(document_id: int, new_status: str, notes: str = None):
    """Update document status (verification workflow)."""
    if new_status not in DOCUMENT_STATUSES:
        print(f"Error: Invalid status. Valid statuses: {', '.join(DOCUMENT_STATUSES)}")
        sys.exit(1)
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Check if document exists
    cursor.execute("SELECT id FROM documents WHERE id = ?", (document_id,))
    if not cursor.fetchone():
        print(f"Error: Document with ID {document_id} not found.")
        conn.close()
        sys.exit(1)
    
    verified_at = datetime.now().isoformat() if new_status == 'verified' else None
    
    cursor.execute('''
        UPDATE documents 
        SET status = ?, verified_at = ?, notes = ?
        WHERE id = ?
    ''', (new_status, verified_at, notes, document_id))
    
    conn.commit()
    conn.close()
    
    print(f"Document {document_id} status updated to: {new_status}")


def show_types():
    """Show all valid document types."""
    print("\nValid Document Types:")
    for dt in DOCUMENT_TYPES:
        print(f"  - {dt}")


def main():
    """CLI entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(description='MLC Document Management System')
    subparsers = parser.add_subparsers(dest='command', help='Available commands')
    
    # Init command
    subparsers.add_parser('init', help='Initialize the database')
    
    # Add command
    add_parser = subparsers.add_parser('add', help='Add a new document')
    add_parser.add_argument('--name', required=True, help='Document name')
    add_parser.add_argument('--type', required=True, help='Document type')
    add_parser.add_argument('--client', required=True, help='Client ID')
    add_parser.add_argument('--file', help='File path')
    
    # List command
    list_parser = subparsers.add_parser('list', help='List documents')
    list_parser.add_argument('--client', help='Filter by client ID')
    list_parser.add_argument('--status', help='Filter by status')
    
    # Status command
    status_parser = subparsers.add_parser('status', help='Check document status')
    status_parser.add_argument('id', type=int, help='Document ID')
    
    # Verify command
    verify_parser = subparsers.add_parser('verify', help='Update document status')
    verify_parser.add_argument('id', type=int, help='Document ID')
    verify_parser.add_argument('--status', required=True, choices=DOCUMENT_STATUSES, help='New status')
    verify_parser.add_argument('--notes', help='Optional notes')
    
    # Types command
    subparsers.add_parser('types', help='Show valid document types')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    if args.command == 'init':
        init_db()
    elif args.command == 'add':
        add_document(args.name, args.type, args.client, args.file)
    elif args.command == 'list':
        list_documents(args.client, args.status)
    elif args.command == 'status':
        check_status(args.id)
    elif args.command == 'verify':
        update_status(args.id, args.status, args.notes)
    elif args.command == 'types':
        show_types()


if __name__ == '__main__':
    main()
