"""Farm profit calculation (plain arithmetic - not machine learning)."""


def calculate(d):
    total = sum(d[k] for k in ("seed", "fertilizer", "pesticide", "labour", "irrigation", "transport"))
    production = d["production_kg"]
    if production <= 0:
        raise ValueError("production must be > 0")
    revenue = production * d["selling_price"]
    net = revenue - total
    cost_per_kg = total / production
    return {
        "total_investment": round(total, 2),
        "revenue": round(revenue, 2),
        "net_profit": round(net, 2),
        "profit_pct": round(net / total * 100, 2) if total > 0 else 0.0,
        "cost_per_kg": round(cost_per_kg, 2),
        "breakeven_price": round(cost_per_kg, 2),  # price/kg at which revenue == investment
    }
