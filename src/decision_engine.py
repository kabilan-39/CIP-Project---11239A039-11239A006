"""
FDIS - Decision Engine
Rule-based intelligence that converts financial metrics into actionable decisions.
This is the core "AI advisor" layer of FDIS.
"""

from dataclasses import dataclass, field
from typing import List, Dict


@dataclass
class DebtPlan:
    strategy: str           # "Avalanche" | "Snowball"
    reason: str
    monthly_steps: List[Dict]


@dataclass
class DecisionReport:
    risk_label: str
    risk_index: int
    health_score: float
    stress_score: float
    warnings: List[str]
    expense_cuts: List[str]
    side_income_tips: List[str]
    budget_plan: Dict
    debt_strategy: DebtPlan
    habits_plan: List[str]
    recommendations: List[str]
    estimated_debt_free_months: int


# ─── Internal helpers ────────────────────────────────────────────────────────

def _detect_warnings(metrics: dict) -> List[str]:
    warnings = []
    if metrics["savings_rate"] < 10:
        warnings.append(f"⚠ Very low savings rate ({metrics['savings_rate']:.1f}%). Financial vulnerability is high.")
    elif metrics["savings_rate"] < 20:
        warnings.append(f"⚠ Savings rate below recommended 20% (currently {metrics['savings_rate']:.1f}%).")

    if metrics["debt_ratio"] > 40:
        warnings.append(f"🚨 Debt-to-income ratio is dangerously high ({metrics['debt_ratio']:.1f}%). Immediate action needed.")
    elif metrics["debt_ratio"] > 20:
        warnings.append(f"⚠ Debt ratio above comfortable range ({metrics['debt_ratio']:.1f}%).")

    if metrics["expense_ratio"] > 90:
        warnings.append(f"🚨 Expenses consume {metrics['expense_ratio']:.1f}% of income — almost nothing left to save.")
    elif metrics["expense_ratio"] > 75:
        warnings.append(f"⚠ Expense ratio is high ({metrics['expense_ratio']:.1f}%). Review discretionary spending.")

    if metrics["liquid_months"] < 1:
        warnings.append("🚨 Emergency fund covers less than 1 month. Build a buffer urgently.")
    elif metrics["liquid_months"] < 3:
        warnings.append(f"⚠ Emergency fund covers only {metrics['liquid_months']:.1f} months. Target: 3–6 months.")

    if not warnings:
        warnings.append("✅ No critical financial warnings. Keep up the good habits!")
    return warnings


def _expense_cut_suggestions(metrics: dict, spending_breakdown: dict) -> List[str]:
    """
    spending_breakdown keys: entertainment, food, transport, shopping, subscriptions, other
    All values are monthly amounts in ₹.
    """
    suggestions = []
    income = metrics["income"]

    if not spending_breakdown:
        if metrics["expense_ratio"] > 75:
            suggestions.append("📌 Try categorising your expenses to find the biggest drain.")
        return suggestions

    cats = {k: v for k, v in spending_breakdown.items() if v and v > 0}
    for cat, amt in cats.items():
        pct = (amt / income * 100) if income > 0 else 0
        label = cat.capitalize()
        if cat == "entertainment" and pct > 10:
            cut = amt * 0.30
            suggestions.append(f"🎬 {label} spending ({pct:.1f}% of income). Cut by 30% → save ₹{cut:,.0f}/month.")
        if cat == "food" and pct > 25:
            cut = amt * 0.20
            suggestions.append(f"🍽 {label} spending is high ({pct:.1f}%). Meal prep & cooking at home could save ₹{cut:,.0f}/month.")
        if cat == "shopping" and pct > 15:
            cut = amt * 0.40
            suggestions.append(f"🛍 {label} at {pct:.1f}% of income. Apply a 48-hour rule before purchases → save ₹{cut:,.0f}/month.")
        if cat == "subscriptions" and amt > 1000:
            suggestions.append(f"📱 Subscriptions cost ₹{amt:,.0f}/month. Audit and cancel unused ones.")
        if cat == "transport" and pct > 15:
            suggestions.append(f"🚗 Transport at {pct:.1f}% of income. Explore public transport or carpooling.")

    if not suggestions:
        suggestions.append("✅ Spending breakdown looks reasonable. Focus on growing income.")
    return suggestions


def _side_income_suggestions(skills: List[str]) -> List[str]:
    skill_map = {
        "coding":     "💻 Freelance development on Fiverr / Upwork / Toptal. ₹15,000–₹60,000/month potential.",
        "design":     "🎨 Graphic design / UI work on Fiverr or 99designs. Build a Behance portfolio.",
        "teaching":   "📚 Tutoring or online courses on Unacademy / Teachable. ₹500–₹2,000/hour.",
        "writing":    "✍ Content writing / copywriting for agencies or directly on Contra.",
        "speaking":   "🎤 Corporate training, workshops, or YouTube channel monetization.",
        "student":    "🎓 Internships, hackathon prizes, campus ambassador roles.",
        "marketing":  "📣 Social media management for small businesses. ₹10,000–₹30,000/month.",
        "data":       "📊 Data analysis / Excel projects on freelance platforms.",
    }
    tips = []
    for s in skills:
        if s.lower() in skill_map:
            tips.append(skill_map[s.lower()])
    if not tips:
        tips.append("💡 Consider reselling, dropshipping, or renting assets to generate passive income.")
    return tips


def _budget_plan(income: float) -> Dict:
    return {
        "Needs (50%)":   round(income * 0.50, 2),
        "Wants (30%)":   round(income * 0.30, 2),
        "Savings (20%)": round(income * 0.20, 2),
    }


def _debt_strategy(debt: float, income: float, monthly_savings: float,
                   loans: List[Dict] = None) -> DebtPlan:
    """
    loans: list of {"name": str, "amount": float, "interest": float}
    Strategy: Avalanche if high-interest loans exist, else Snowball.
    """
    if debt <= 0:
        return DebtPlan(
            strategy="No Debt 🎉",
            reason="You have no outstanding debt. Focus on growing investments.",
            monthly_steps=[],
        )

    has_high_interest = any((l.get("interest", 0) > 18) for l in (loans or []))
    strategy = "Avalanche" if has_high_interest else "Snowball"
    reason = (
        "You have high-interest debt (>18%). Avalanche method saves most on interest."
        if strategy == "Avalanche"
        else "Snowball method: clear smallest debt first for psychological wins and momentum."
    )

    # Generate a simple month-by-month plan
    available = max(monthly_savings * 0.5, 1000)   # allocate 50% of savings to debt
    remaining_debt = debt
    steps = []
    for month in range(1, 25):
        if remaining_debt <= 0:
            break
        payment = min(available, remaining_debt)
        remaining_debt -= payment
        steps.append({
            "month": month,
            "payment": round(payment, 2),
            "remaining": round(max(remaining_debt, 0), 2),
        })
        if remaining_debt <= 0:
            break

    return DebtPlan(strategy=strategy, reason=reason, monthly_steps=steps)


def _habits_90_days() -> List[str]:
    return [
        "📅 Days 1–7: Track every expense in a notebook or app (e.g., Walnut, ET Money).",
        "📅 Days 8–14: Set up a zero-based monthly budget before Month 2.",
        "📅 Days 15–21: Automate savings transfer on salary day — pay yourself first.",
        "📅 Days 22–30: Cancel at least one recurring expense you don't actively use.",
        "📅 Days 31–45: Review debt balances; make one extra payment this month.",
        "📅 Days 46–60: Research one side income stream and take the first action.",
        "📅 Days 61–75: Build or top-up emergency fund to at least 1 month of expenses.",
        "📅 Days 76–90: Review progress, celebrate wins, set goals for the next quarter.",
    ]


def _core_recommendations(metrics: dict, risk_index: int) -> List[str]:
    recs = []
    if metrics["savings_rate"] < 20:
        target = round(metrics["income"] * 0.20, 0)
        current = metrics["monthly_savings"]
        gap = target - current
        recs.append(f"💰 Increase monthly savings by ₹{gap:,.0f} to reach the 20% target (₹{target:,.0f}/month).")
    if metrics["debt_ratio"] > 30:
        recs.append("🏦 Prioritise debt repayment — high debt ratio is eroding your financial freedom.")
    if metrics["liquid_months"] < 3:
        target_fund = metrics["expenses"] * 3
        recs.append(f"🛡 Build an emergency fund of ₹{target_fund:,.0f} (3 months of expenses).")
    if risk_index == 2:
        recs.append("🆘 Seek a financial counsellor or use a government credit-counselling service.")
    if metrics["expense_ratio"] > 80:
        recs.append("✂ Audit ALL subscriptions and non-essential recurring charges this week.")
    if not recs:
        recs.append("🚀 Finances are healthy. Consider investing surplus in index funds or SIPs.")
    return recs


def _estimated_debt_free(debt: float, monthly_savings: float) -> int:
    if debt <= 0 or monthly_savings <= 0:
        return 0
    available = monthly_savings * 0.5
    if available <= 0:
        return 999
    return int(np.ceil(debt / available))


# ─── Public API ──────────────────────────────────────────────────────────────

import math

def generate_decision_report(
    metrics: dict,
    risk_result: dict,
    spending_breakdown: dict = None,
    skills: List[str] = None,
    loans: List[Dict] = None,
) -> DecisionReport:
    """
    Master function: combine all decision-engine components into one report.
    """
    income   = metrics["income"]
    debt     = metrics["debt"]
    m_savings = metrics["monthly_savings"]

    warnings     = _detect_warnings(metrics)
    expense_cuts = _expense_cut_suggestions(metrics, spending_breakdown or {})
    side_income  = _side_income_suggestions(skills or ["student"])
    budget       = _budget_plan(income)
    debt_plan    = _debt_strategy(debt, income, m_savings, loans or [])
    habits       = _habits_90_days()
    recs         = _core_recommendations(metrics, risk_result["risk_index"])
    debt_free    = math.ceil(debt / max(m_savings * 0.5, 1)) if debt > 0 else 0

    return DecisionReport(
        risk_label=risk_result["risk_label"],
        risk_index=risk_result["risk_index"],
        health_score=metrics["financial_health_score"],
        stress_score=metrics["financial_stress_score"],
        warnings=warnings,
        expense_cuts=expense_cuts,
        side_income_tips=side_income,
        budget_plan=budget,
        debt_strategy=debt_plan,
        habits_plan=habits,
        recommendations=recs,
        estimated_debt_free_months=debt_free,
    )
