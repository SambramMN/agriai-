"""
AgriAI — Fertilizer Intelligence Engine
Rule-based fertilizer recommendation with detailed cards.
Covers primary (Urea, DAP, MOP), complex (19:19:19, etc.), and organic fertilizers.
"""

# ═══════════════════════════════════════════
# FERTILIZER DATABASE
# ═══════════════════════════════════════════

FERTILIZER_DB = {
    # Primary Fertilizers
    'Urea': {
        'name': 'Urea',
        'nutrient_type': 'Nitrogen (N)',
        'composition': '46% N',
        'price': '₹280/50kg',
        'price_value': 280,
        'usage': 'Apply 2-3 splits: basal dose at sowing, top dressing at 30 and 60 days. Mix with soil, do not leave on surface.',
        'type': 'Chemical',
        'category': 'Primary',
        'icon': '🧪',
    },
    'DAP': {
        'name': 'DAP (Di-Ammonium Phosphate)',
        'nutrient_type': 'Nitrogen (N) + Phosphorus (P)',
        'composition': '18% N, 46% P₂O₅',
        'price': '₹1,350/50kg',
        'price_value': 1350,
        'usage': 'Apply as basal dose at the time of sowing. Place near the root zone for best absorption.',
        'type': 'Chemical',
        'category': 'Primary',
        'icon': '🧪',
    },
    'MOP': {
        'name': 'MOP (Muriate of Potash)',
        'nutrient_type': 'Potassium (K)',
        'composition': '60% K₂O',
        'price': '₹870/50kg',
        'price_value': 870,
        'usage': 'Apply as basal dose. For sandy soils, split into 2 applications. Avoid contact with seeds.',
        'type': 'Chemical',
        'category': 'Primary',
        'icon': '🧪',
    },

    # Complex Fertilizers
    '19:19:19': {
        'name': 'NPK 19:19:19',
        'nutrient_type': 'Balanced NPK',
        'composition': '19% N, 19% P₂O₅, 19% K₂O',
        'price': '₹1,200/50kg',
        'price_value': 1200,
        'usage': 'Ideal for balanced nutrition. Apply through drip fertigation or foliar spray. Suitable for all growth stages.',
        'type': 'Chemical',
        'category': 'Complex',
        'icon': '⚗️',
    },
    '20:20:0': {
        'name': 'NPK 20:20:0',
        'nutrient_type': 'Nitrogen + Phosphorus',
        'composition': '20% N, 20% P₂O₅',
        'price': '₹1,100/50kg',
        'price_value': 1100,
        'usage': 'Good for nitrogen and phosphorus deficiency. Apply as basal dose or early top dressing.',
        'type': 'Chemical',
        'category': 'Complex',
        'icon': '⚗️',
    },
    '17:17:17': {
        'name': 'NPK 17:17:17',
        'nutrient_type': 'Balanced NPK',
        'composition': '17% N, 17% P₂O₅, 17% K₂O',
        'price': '₹1,050/50kg',
        'price_value': 1050,
        'usage': 'Versatile balanced fertilizer. Use as basal dose for most crops. Cost-effective option.',
        'type': 'Chemical',
        'category': 'Complex',
        'icon': '⚗️',
    },
    '10:26:26': {
        'name': 'NPK 10:26:26',
        'nutrient_type': 'High P + K',
        'composition': '10% N, 26% P₂O₅, 26% K₂O',
        'price': '₹1,250/50kg',
        'price_value': 1250,
        'usage': 'Best for fruiting and flowering stages. Apply during reproductive growth phase for better yields.',
        'type': 'Chemical',
        'category': 'Complex',
        'icon': '⚗️',
    },
    '12:32:16': {
        'name': 'NPK 12:32:16',
        'nutrient_type': 'High Phosphorus',
        'composition': '12% N, 32% P₂O₅, 16% K₂O',
        'price': '₹1,300/50kg',
        'price_value': 1300,
        'usage': 'Ideal for root development and phosphorus-deficient soils. Apply as basal fertilizer.',
        'type': 'Chemical',
        'category': 'Complex',
        'icon': '⚗️',
    },

    # Organic Fertilizers
    'Vermicompost': {
        'name': 'Vermicompost',
        'nutrient_type': 'Organic NPK + Micronutrients',
        'composition': '1.5% N, 1% P, 1% K + humic acids',
        'price': '₹8-12/kg',
        'price_value': 10,
        'usage': 'Apply 2-5 tonnes/acre as basal dose. Mix with topsoil. Improves soil structure and microbial activity.',
        'type': 'Organic',
        'category': 'Organic',
        'icon': '🌿',
    },
    'Neem Cake': {
        'name': 'Neem Cake',
        'nutrient_type': 'Organic N + Pest Repellent',
        'composition': '5% N, 1% P, 1.5% K + azadirachtin',
        'price': '₹15-25/kg',
        'price_value': 20,
        'usage': 'Apply 200-400 kg/acre. Acts as both fertilizer and natural pesticide. Mix into soil before sowing.',
        'type': 'Organic',
        'category': 'Organic',
        'icon': '🌿',
    },
    'Compost': {
        'name': 'Farm Yard Compost (FYM)',
        'nutrient_type': 'Organic NPK + Micronutrients',
        'composition': '0.5% N, 0.2% P, 0.5% K',
        'price': '₹2-5/kg',
        'price_value': 3,
        'usage': 'Apply 5-10 tonnes/acre. Improves soil water retention, aeration, and microbial activity. Use as base fertilizer.',
        'type': 'Organic',
        'category': 'Organic',
        'icon': '🌿',
    },
}


# ═══════════════════════════════════════════
# THRESHOLDS
# ═══════════════════════════════════════════

N_LOW = 40
N_HIGH = 80
P_LOW = 40
P_HIGH = 80
K_LOW = 30
K_HIGH = 60


def get_recommendation(inputs, organic_mode=False):
    """
    Generate fertilizer recommendations based on NPK values.
    
    inputs: dict with keys N, P, K (and optionally ph, moisture)
    organic_mode: if True, prefer organic fertilizers
    
    Returns: list of fertilizer card dicts
    """
    n = inputs.get('N', 50)
    p = inputs.get('P', 50)
    k = inputs.get('K', 30)

    n_low = n < N_LOW
    p_low = p < P_LOW
    k_low = k < K_LOW

    recommendations = []

    if organic_mode:
        recommendations.append(_make_card('Vermicompost', 'Primary organic nutrition source for balanced soil health.', 'High'))
        recommendations.append(_make_card('Neem Cake', 'Natural nitrogen source with pest-repelling properties.', 'High'))
        recommendations.append(_make_card('Compost', 'Improves overall soil structure, water retention, and microbial diversity.', 'Medium'))
        return recommendations

    # ── Rule Engine ──
    all_low = n_low and p_low and k_low
    n_p_low = n_low and p_low and not k_low
    p_k_low = p_low and k_low and not n_low
    n_k_low = n_low and k_low and not p_low

    if all_low:
        recommendations.append(_make_card('10:26:26', 'All major nutrients (N, P, K) are deficient. Complex fertilizer provides balanced boost.', 'Critical'))
        recommendations.append(_make_card('12:32:16', 'Alternative complex fertilizer for severe nutrient deficiency.', 'High'))
        recommendations.append(_make_card('Urea', 'Additional nitrogen boost needed for severely depleted soils.', 'High'))
    elif n_p_low:
        recommendations.append(_make_card('Urea', 'Nitrogen level is low — Urea provides rapid N supplementation.', 'High'))
        recommendations.append(_make_card('DAP', 'Phosphorus level is low — DAP provides concentrated P₂O₅.', 'High'))
        recommendations.append(_make_card('20:20:0', 'Combined N+P solution for dual deficiency.', 'Medium'))
    elif p_k_low:
        recommendations.append(_make_card('DAP', 'Phosphorus deficiency detected — DAP provides high P₂O₅.', 'High'))
        recommendations.append(_make_card('MOP', 'Potassium deficiency detected — MOP provides concentrated K₂O.', 'High'))
        recommendations.append(_make_card('10:26:26', 'Combined P+K solution with some nitrogen.', 'Medium'))
    elif n_k_low:
        recommendations.append(_make_card('Urea', 'Nitrogen level is low — immediate Urea application recommended.', 'High'))
        recommendations.append(_make_card('MOP', 'Potassium deficiency — MOP supplementation needed.', 'High'))
    elif n_low:
        recommendations.append(_make_card('Urea', 'Nitrogen level is below optimal — Urea is the most cost-effective N source.', 'High'))
        recommendations.append(_make_card('Neem Cake', 'Organic nitrogen supplement with pest control benefits.', 'Low'))
    elif p_low:
        recommendations.append(_make_card('DAP', 'Phosphorus level is deficient — DAP provides concentrated P₂O₅ for root development.', 'High'))
        recommendations.append(_make_card('12:32:16', 'High-phosphorus complex fertilizer for severe P deficiency.', 'Medium'))
    elif k_low:
        recommendations.append(_make_card('MOP', 'Potassium level is below optimal — MOP strengthens disease resistance and fruit quality.', 'High'))
    else:
        # All nutrients are adequate
        recommendations.append(_make_card('19:19:19', 'Nutrient levels are balanced — maintenance dose of balanced NPK recommended.', 'Medium'))
        recommendations.append(_make_card('17:17:17', 'Cost-effective balanced fertilizer for maintenance.', 'Low'))

    # Always suggest an organic option
    if not any(r['type'] == 'Organic' for r in recommendations):
        recommendations.append(_make_card('Vermicompost', 'Organic supplement to improve long-term soil health and microbial activity.', 'Low'))

    return recommendations


def _make_card(fertilizer_key, reason, priority):
    """Create a fertilizer recommendation card."""
    fert = FERTILIZER_DB.get(fertilizer_key, {})
    if not fert:
        return {
            'fertilizer_name': fertilizer_key,
            'name': fertilizer_key,
            'reason': reason,
            'price': 'N/A',
            'usage': 'Consult local agronomist.',
            'nutrient_type': 'Unknown',
            'priority': priority,
            'type': 'Unknown',
            'category': 'Unknown',
            'icon': '📦',
            'composition': 'N/A',
        }

    return {
        'fertilizer_name': fertilizer_key,
        'name': fert['name'],
        'reason': reason,
        'price': fert['price'],
        'usage': fert['usage'],
        'nutrient_type': fert['nutrient_type'],
        'priority': priority,
        'type': fert['type'],
        'category': fert['category'],
        'icon': fert['icon'],
        'composition': fert['composition'],
    }


def get_all_fertilizers():
    """Return complete fertilizer database."""
    return FERTILIZER_DB
