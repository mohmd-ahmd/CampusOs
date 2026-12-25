from decimal import Decimal

from .models import (
    EmployeePerformance,
    EmployeePerformanceScore,
)


def calculate_annual_performance(employee, academic_year):

    join_month = employee.date_joined.replace(day=1)

    scores = EmployeePerformanceScore.objects.filter(
        evaluation__employee=employee,
        evaluation__status=EmployeePerformance.Status.APPROVED,
        evaluation__issue__scheme__academic_year=academic_year,
        evaluation__issue__month__gte=join_month,
        obtained_marks__isnull=False,
    ).select_related(
        "issued_parameter",
        "evaluation__issue",
    )

    total_obtained = Decimal("0.00")
    total_maximum = Decimal("0.00")

    monthly_breakdown = {}

    for score in scores:

        month = score.evaluation.issue.month

        if month not in monthly_breakdown:
            monthly_breakdown[month] = {
                "obtained": Decimal("0.00"),
                "maximum": Decimal("0.00"),
            }

        monthly_breakdown[month]["obtained"] += score.obtained_marks
        monthly_breakdown[month]["maximum"] += score.issued_parameter.max_marks

        total_obtained += score.obtained_marks
        total_maximum += score.issued_parameter.max_marks

    monthly_results = []

    for month, data in sorted(monthly_breakdown.items()):

        percentage = Decimal("0.00")

        if data["maximum"] > 0:
            percentage = (
                data["obtained"] / data["maximum"]
            ) * 100

        monthly_results.append({
            "month": month,
            "obtained": data["obtained"],
            "maximum": data["maximum"],
            "percentage": round(percentage, 2),
        })

    annual_percentage = Decimal("0.00")

    if total_maximum > 0:
        annual_percentage = (
            total_obtained / total_maximum
        ) * 100

    return {
        "academic_year": academic_year,
        "total_obtained": total_obtained,
        "total_maximum": total_maximum,
        "percentage": round(annual_percentage, 2),
        "monthly_breakdown": monthly_results,
    }