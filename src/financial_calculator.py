"""
FDIS - Financial Calculation Engine
Computes all core financial metrics from user inputs.
"""

def calculate_metrics(income, expenses, debt, savings_balance, months_to_payoff_target=12):
    """
    Calculate key financial ratios and metrics.

    Returns a dict of all computed financial metrics.
    """
    savings = income - expenses
    savings_rate = (savings / income * 100) if income > 0 else 0
    expense_ratio = (expenses / income * 100) if income > 0 else 0
    debt_ratio = (debt / income * 100) if income > 0 else 0
    monthly_balance = savings
    liquid_months = (savings_balance / expenses) if expenses > 0 else 0

    # Financial Stress Score (0 = no stress, 100 = severe stress)
    stress_score = 0
    if savings_rate < 10:
        stress_score += 30
    elif savings_rate < 20:
        stress_score += 15

    if debt_ratio > 40:
        stress_score += 35
    elif debt_ratio > 20:
        stress_score += 20

    if expense_ratio > 90:
        stress_score += 25
    elif expense_ratio > 75:
        stress_score += 10

    if liquid_months < 1:
        stress_score += 10
    elif liquid_months < 3:
        stress_score += 5

    stress_score = min(stress_score, 100)

    # Overall Financial Health Score (100 = perfect)
    health_score = 100 - stress_score

    return {
        "income": income,
        "expenses": expenses,
        "debt": debt,
        "savings_balance": savings_balance,
        "monthly_savings": savings,
        "savings_rate": round(savings_rate, 2),
        "expense_ratio": round(expense_ratio, 2),
        "debt_ratio": round(debt_ratio, 2),
        "monthly_balance": round(monthly_balance, 2),
        "liquid_months": round(liquid_months, 2),
        "financial_stress_score": round(stress_score, 2),
        "financial_health_score": round(health_score, 2),
    }
