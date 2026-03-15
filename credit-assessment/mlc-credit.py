#!/usr/bin/env python3
"""
MLC Credit Assessment CLI
Metal Link Capital - Credit Assessment Tool
"""

import sqlite3
import os
from datetime import datetime
from typing import Optional

DB_PATH = os.path.join(os.path.dirname(__file__), "mlc/credit-assessments.db")


def init_db():
    """Initialize SQLite database with assessments table."""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS assessments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            business_name TEXT NOT NULL,
            registration_number TEXT NOT NULL,
            contact_person TEXT NOT NULL,
            email TEXT NOT NULL,
            phone TEXT NOT NULL,
            annual_revenue REAL NOT NULL,
            existing_debt REAL NOT NULL,
            credit_score_range TEXT NOT NULL,
            loan_purpose TEXT NOT NULL,
            assessment_date TEXT NOT NULL,
            score INTEGER NOT NULL,
            risk_category TEXT NOT NULL,
            recommendation TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()


def calculate_debt_to_income(revenue: float, debt: float) -> float:
    """Calculate debt-to-income ratio."""
    if revenue <= 0:
        return 0
    return (debt / revenue) * 100


def calculate_score(revenue: float, debt: float, credit_score: str) -> int:
    """
    Calculate credit assessment score.
    Score ranges from 0-100.
    """
    score = 0
    
    # Revenue scoring (0-35 points)
    if revenue >= 5_000_000:
        score += 35
    elif revenue >= 2_000_000:
        score += 28
    elif revenue >= 1_000_000:
        score += 21
    elif revenue >= 500_000:
        score += 14
    elif revenue >= 200_000:
        score += 7
    else:
        score += 2
    
    # Debt-to-income scoring (0-35 points)
    dti = calculate_debt_to_income(revenue, debt)
    if dti <= 10:
        score += 35
    elif dti <= 20:
        score += 28
    elif dti <= 30:
        score += 21
    elif dti <= 40:
        score += 14
    elif dti <= 50:
        score += 7
    else:
        score += 0
    
    # Credit score range scoring (0-30 points)
    credit_scores = {
        "Excellent (750-850)": 30,
        "Good (700-749)": 24,
        "Fair (650-699)": 18,
        "Poor (600-649)": 12,
        "Very Poor (<600)": 6
    }
    score += credit_scores.get(credit_score, 0)
    
    return min(score, 100)


def get_risk_category(score: int) -> str:
    """Determine risk category based on score."""
    if score >= 70:
        return "Low"
    elif score >= 45:
        return "Medium"
    else:
        return "High"


def get_recommendation(score: int, risk: str) -> str:
    """Generate recommendation based on score and risk."""
    if score >= 70 and risk == "Low":
        return "Approve"
    elif score >= 45 and risk == "Medium":
        return "Review"
    else:
        return "Decline"


def capture_assessment() -> dict:
    """Interactive CLI to capture credit assessment data."""
    print("\n" + "="*50)
    print("MLC CREDIT ASSESSMENT FORM")
    print("Metal Link Capital")
    print("="*50 + "\n")
    
    # Business Information
    print("--- Business Information ---")
    business_name = input("Business Name: ").strip()
    registration_number = input("Registration Number: ").strip()
    
    # Contact Information
    print("\n--- Contact Information ---")
    contact_person = input("Contact Person: ").strip()
    email = input("Email: ").strip()
    phone = input("Phone: ").strip()
    
    # Financial Information
    print("\n--- Financial Information ---")
    while True:
        try:
            revenue = float(input("Annual Revenue (R): ").replace(",", ""))
            if revenue >= 0:
                break
            print("Please enter a valid positive amount.")
        except ValueError:
            print("Invalid input. Please enter a number.")
    
    while True:
        try:
            debt = float(input("Existing Debt (R): ").replace(",", ""))
            if debt >= 0:
                break
            print("Please enter a valid positive amount.")
        except ValueError:
            print("Invalid input. Please enter a number.")
    
    print("\nCredit Score Range:")
    print("  1. Excellent (750-850)")
    print("  2. Good (700-749)")
    print("  3. Fair (650-699)")
    print("  4. Poor (600-649)")
    print("  5. Very Poor (<600)")
    
    credit_options = {
        "1": "Excellent (750-850)",
        "2": "Good (700-749)",
        "3": "Fair (650-699)",
        "4": "Poor (600-649)",
        "5": "Very Poor (<600)"
    }
    
    while True:
        credit_choice = input("Select (1-5): ").strip()
        if credit_choice in credit_options:
            credit_score_range = credit_options[credit_choice]
            break
        print("Invalid selection. Please choose 1-5.")
    
    # Loan Purpose
    print("\n--- Loan Purpose ---")
    loan_purpose = input("Purpose of Loan/Credit: ").strip()
    
    # Date
    assessment_date = datetime.now().strftime("%Y-%m-%d")
    
    return {
        "business_name": business_name,
        "registration_number": registration_number,
        "contact_person": contact_person,
        "email": email,
        "phone": phone,
        "annual_revenue": revenue,
        "existing_debt": debt,
        "credit_score_range": credit_score_range,
        "loan_purpose": loan_purpose,
        "assessment_date": assessment_date
    }


def assess(data: dict) -> dict:
    """Perform credit assessment and return results."""
    score = calculate_score(
        data["annual_revenue"],
        data["existing_debt"],
        data["credit_score_range"]
    )
    risk_category = get_risk_category(score)
    recommendation = get_recommendation(score, risk_category)
    
    return {
        "score": score,
        "risk_category": risk_category,
        "recommendation": recommendation
    }


def save_assessment(data: dict, result: dict) -> int:
    """Save assessment to database and return ID."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute("""
        INSERT INTO assessments (
            business_name, registration_number, contact_person, email, phone,
            annual_revenue, existing_debt, credit_score_range, loan_purpose,
            assessment_date, score, risk_category, recommendation
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        data["business_name"],
        data["registration_number"],
        data["contact_person"],
        data["email"],
        data["phone"],
        data["annual_revenue"],
        data["existing_debt"],
        data["credit_score_range"],
        data["loan_purpose"],
        data["assessment_date"],
        result["score"],
        result["risk_category"],
        result["recommendation"]
    ))
    
    assessment_id = cursor.lastrowid
    conn.commit()
    conn.close()
    
    return assessment_id


def display_results(data: dict, result: dict):
    """Display assessment results."""
    print("\n" + "="*50)
    print("ASSESSMENT RESULTS")
    print("="*50)
    
    print(f"\nBusiness: {data['business_name']}")
    print(f"Reg Number: {data['registration_number']}")
    print(f"Contact: {data['contact_person']} ({data['email']})")
    
    dti = calculate_debt_to_income(data["annual_revenue"], data["existing_debt"])
    
    print(f"\n--- Financial Summary ---")
    print(f"Annual Revenue: R{data['annual_revenue']:,.2f}")
    print(f"Existing Debt: R{data['existing_debt']:,.2f}")
    print(f"Debt-to-Income: {dti:.1f}%")
    print(f"Credit Score: {data['credit_score_range']}")
    
    print(f"\n--- Assessment ---")
    print(f"Score: {result['score']}/100")
    print(f"Risk Category: {result['risk_category']}")
    print(f"Recommendation: {result['recommendation']}")
    print("="*50 + "\n")


def list_assessments(limit: int = 10):
    """List recent assessments from database."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT id, business_name, assessment_date, score, risk_category, recommendation
        FROM assessments
        ORDER BY created_at DESC
        LIMIT ?
    """, (limit,))
    
    rows = cursor.fetchall()
    conn.close()
    
    if not rows:
        print("No assessments found.")
        return
    
    print("\n--- Recent Assessments ---")
    print(f"{'ID':<4} {'Business':<25} {'Date':<12} {'Score':<6} {'Risk':<8} {'Rec':<8}")
    print("-" * 70)
    for row in rows:
        print(f"{row['id']:<4} {row['business_name'][:24]:<25} {row['assessment_date']:<12} "
              f"{row['score']:<6} {row['risk_category']:<8} {row['recommendation']:<8}")
    print()


def view_assessment(assessment_id: int):
    """View a specific assessment by ID."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM assessments WHERE id = ?", (assessment_id,))
    row = cursor.fetchone()
    conn.close()
    
    if not row:
        print(f"Assessment #{assessment_id} not found.")
        return
    
    print(f"\n--- Assessment #{row['id']} ---")
    print(f"Business: {row['business_name']}")
    print(f"Registration: {row['registration_number']}")
    print(f"Contact: {row['contact_person']}")
    print(f"Email: {row['email']}")
    print(f"Phone: {row['phone']}")
    print(f"Revenue: R{row['annual_revenue']:,.2f}")
    print(f"Debt: R{row['existing_debt']:,.2f}")
    print(f"Credit Score: {row['credit_score_range']}")
    print(f"Loan Purpose: {row['loan_purpose']}")
    print(f"Date: {row['assessment_date']}")
    print(f"\nScore: {row['score']}/100")
    print(f"Risk: {row['risk_category']}")
    print(f"Recommendation: {row['recommendation']}")
    print()


def main():
    """Main CLI entry point."""
    import sys
    
    init_db()
    
    if len(sys.argv) > 1:
        command = sys.argv[1].lower()
        
        if command == "list":
            limit = int(sys.argv[2]) if len(sys.argv) > 2 else 10
            list_assessments(limit)
        elif command == "view":
            if len(sys.argv) > 2:
                view_assessment(int(sys.argv[2]))
            else:
                print("Usage: mlc-credit view <id>")
        elif command in ("help", "--help", "-h"):
            print("""
MLC Credit Assessment CLI
Usage:
  mlc-credit              Run new assessment
  mlc-credit list [n]    List recent assessments (default: 10)
  mlc-credit view <id>   View assessment details
  mlc-credit help        Show this help
            """)
        else:
            print(f"Unknown command: {command}")
            print("Run 'mlc-credit help' for usage.")
    else:
        # Run new assessment
        data = capture_assessment()
        result = assess(data)
        assessment_id = save_assessment(data, result)
        result["id"] = assessment_id
        display_results(data, result)
        print(f"Assessment saved with ID: {assessment_id}")


if __name__ == "__main__":
    main()


def calculate_ebitda(revenue: float, operating_expenses: float, depreciation: float = 0, amortization: float = 0) -> dict:
    """
    Calculate EBITDA (Earnings Before Interest, Taxes, Depreciation, and Amortization)
    This is what South African banks use to calculate affordability.
    
    Simplified calculation for SMEs:
    EBITDA = Revenue - Operating Expenses (excluding interest, tax)
    """
    ebitda = revenue - operating_expenses
    
    # Calculate EBITDA margin
    ebitda_margin = (ebitda / revenue * 100) if revenue > 0 else 0
    
    # Affordability assessment (banks typically want 1.5-2x coverage)
    debt_service = 0  # Would be calculated from loan amount
    affordability = "Good" if ebitda_margin >= 20 else "Fair" if ebitda_margin >= 10 else "Poor"
    
    return {
        "ebitda": ebitda,
        "ebitda_margin": ebitda_margin,
        "affordability": affordability
    }


def generate_motivation(business_name: str, data: dict, result: dict, ebitda: dict) -> str:
    """
    Generate a credit motivation letter (good or bad).
    This is sent to the bank/decision maker.
    """
    score = result["score"]
    risk = result["risk_category"]
    recommendation = result["recommendation"]
    
    if recommendation == "Approve":
        tone = "POSITIVE"
    elif recommendation == "Review":
        tone = "CONDITIONAL"
    else:
        tone = "DECLINE"
    
    motivation = f"""
CREDIT ASSESSMENT MOTIVATION
============================
Business: {business_name}
Date: {data.get('assessment_date', 'N/A')}
Assessment ID: {result.get('id', 'N/A')}

EXECUTIVE SUMMARY
-----------------
After a comprehensive credit assessment, we {recommendation} this application for financing.

FINANCIAL ANALYSIS
------------------
- Annual Revenue: R{data.get('annual_revenue', 0):,.2f}
- Existing Debt: R{data.get('existing_debt', 0):,.2f}
- Debt-to-Income Ratio: {(data.get('existing_debt', 0) / data.get('annual_revenue', 1) * 100):.1f}%

EBITDA ANALYSIS (SA Banking Standard)
-------------------------------------
- EBITDA: R{ebitda['ebitda']:,.2f}
- EBITDA Margin: {ebitda['ebitda_margin']:.1f}%
- Affordability Assessment: {ebitda['affordability']}

CREDIT SCORE
------------
- Score: {score}/100
- Risk Category: {risk}
- Credit Rating: {data.get('credit_score_range', 'N/A')}

LOAN PURPOSE
------------
{data.get('loan_purpose', 'Not specified')}

RECOMMENDATION
--------------
{recommendation}

MOTIVATION
----------
"""
    
    if tone == "POSITIVE":
        motivation += f"""This application demonstrates strong creditworthiness:
- Revenue of R{data.get('annual_revenue', 0):,.2f} shows established business operations
- Debt-to-income ratio is manageable at {(data.get('existing_debt', 0) / data.get('annual_revenue', 1) * 100):.1f}%
- EBITDA margin of {ebitda['ebitda_margin']:.1f}% indicates healthy operating cash flows
- Credit score falls within {data.get('credit_score_range', 'N/A')} range

We recommend approval of this financing request.
"""
    elif tone == "CONDITIONAL":
        motivation += f"""This application requires additional review:
- Revenue of R{data.get('annual_revenue', 0):,.2f} shows some operations but may need expansion
- Debt-to-income ratio at {(data.get('existing_debt', 0) / data.get('annual_revenue', 1) * 100):.1f}% requires monitoring
- EBITDA margin of {ebitda['ebitda_margin']:.1f}% is acceptable but could improve
- Additional documentation or collateral may be required

We recommend conditional approval pending additional verification.
"""
    else:
        motivation += f"""This application does not meet our credit criteria:
- Revenue of R{data.get('annual_revenue', 0):,.2f} is below recommended thresholds
- Debt-to-income ratio at {(data.get('existing_debt', 0) / data.get('annual_revenue', 1) * 100):.1f}% is too high
- EBITDA margin of {ebitda['ebitda_margin']:.1f}% indicates potential cash flow issues
- Credit score in {data.get('credit_score_range', 'N/A')} range poses elevated risk

We recommend decline at this time. Alternative financing options may be explored.
"""
    
    motivation += f"""
ASSESSED BY: Metal Link Capital Credit Department
METHODOLOGY: SA Banking Standard EBITDA Analysis
"""
    
    return motivation


def run_full_assessment_with_motivation():
    """Run complete assessment including EBITDA and motivation"""
    data = capture_assessment()
    result = assess(data)
    assessment_id = save_assessment(data, result)
    result["id"] = assessment_id
    
    # Calculate EBITDA (simplified - using 30% operating expenses as estimate)
    operating_expenses = data['annual_revenue'] * 0.70
    ebitda = calculate_ebitda(data['annual_revenue'], operating_expenses)
    
    # Generate motivation
    motivation = generate_motivation(data['business_name'], data, result, ebitda)
    
    print("\n" + "="*60)
    print("CREDIT ASSESSMENT RESULTS")
    print("="*60)
    display_results(data, result)
    
    print("\n" + "="*60)
    print("EBITDA ANALYSIS")
    print("="*60)
    print(f"EBITDA: R{ebitda['ebitda']:,.2f}")
    print(f"EBITDA Margin: {ebitda['ebitda_margin']:.1f}%")
    print(f"Affordability: {ebitda['affordability']}")
    
    print("\n" + "="*60)
    print("MOTIVATION LETTER")
    print("="*60)
    print(motivation)
    
    return assessment_id, motivation


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "full":
        run_full_assessment_with_motivation()
    else:
        main()
