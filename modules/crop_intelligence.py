"""
AgriAI — Crop Intelligence Knowledge Base
Contains ideal growing conditions, market data, and insights for all 22 crops.
"""

CROP_DB = {
    'rice': {
        'ideal_ph': [5.0, 7.0],
        'ideal_temp': [20, 28],
        'ideal_rainfall': [180, 260],
        'growth_duration': '120-150 days',
        'market_demand': 'High',
        'profit_potential': 'Medium',
        'water_requirement': 'Very High',
        'season': 'Kharif',
        'description': 'Staple cereal crop grown in flooded paddies. Requires warm climate and abundant water.'
    },
    'maize': {
        'ideal_ph': [5.5, 7.5],
        'ideal_temp': [18, 28],
        'ideal_rainfall': [60, 110],
        'growth_duration': '90-120 days',
        'market_demand': 'High',
        'profit_potential': 'Medium',
        'water_requirement': 'Medium',
        'season': 'Kharif/Rabi',
        'description': 'Versatile cereal used for food, feed, and biofuel. Grows in diverse climates.'
    },
    'chickpea': {
        'ideal_ph': [6.0, 8.0],
        'ideal_temp': [17, 22],
        'ideal_rainfall': [60, 90],
        'growth_duration': '90-120 days',
        'market_demand': 'High',
        'profit_potential': 'High',
        'water_requirement': 'Low',
        'season': 'Rabi',
        'description': 'Protein-rich pulse crop. Drought-tolerant and enriches soil nitrogen.'
    },
    'kidneybeans': {
        'ideal_ph': [5.5, 7.5],
        'ideal_temp': [15, 22],
        'ideal_rainfall': [60, 110],
        'growth_duration': '90-120 days',
        'market_demand': 'Medium',
        'profit_potential': 'High',
        'water_requirement': 'Medium',
        'season': 'Kharif',
        'description': 'High-protein legume with good market value. Prefers cool temperatures.'
    },
    'pigeonpeas': {
        'ideal_ph': [4.5, 7.5],
        'ideal_temp': [18, 36],
        'ideal_rainfall': [120, 160],
        'growth_duration': '120-270 days',
        'market_demand': 'High',
        'profit_potential': 'Medium',
        'water_requirement': 'Low',
        'season': 'Kharif',
        'description': 'Drought-resistant pulse. Important source of protein in Indian diet.'
    },
    'mothbeans': {
        'ideal_ph': [3.5, 9.0],
        'ideal_temp': [24, 32],
        'ideal_rainfall': [30, 60],
        'growth_duration': '60-90 days',
        'market_demand': 'Low',
        'profit_potential': 'Low',
        'water_requirement': 'Very Low',
        'season': 'Kharif',
        'description': 'Hardy desert legume. Extremely drought-tolerant, grows in arid conditions.'
    },
    'mungbean': {
        'ideal_ph': [6.0, 7.5],
        'ideal_temp': [27, 32],
        'ideal_rainfall': [30, 55],
        'growth_duration': '60-90 days',
        'market_demand': 'High',
        'profit_potential': 'Medium',
        'water_requirement': 'Low',
        'season': 'Kharif/Summer',
        'description': 'Quick-growing pulse with high nutritional value. Good for intercropping.'
    },
    'blackgram': {
        'ideal_ph': [6.0, 8.0],
        'ideal_temp': [25, 35],
        'ideal_rainfall': [60, 80],
        'growth_duration': '80-120 days',
        'market_demand': 'High',
        'profit_potential': 'Medium',
        'water_requirement': 'Low',
        'season': 'Kharif',
        'description': 'Important pulse crop for Indian cuisine. Rich in protein and minerals.'
    },
    'lentil': {
        'ideal_ph': [6.0, 9.0],
        'ideal_temp': [18, 28],
        'ideal_rainfall': [35, 50],
        'growth_duration': '100-120 days',
        'market_demand': 'High',
        'profit_potential': 'High',
        'water_requirement': 'Low',
        'season': 'Rabi',
        'description': 'Major pulse crop with steadily growing demand. Enriches soil fertility.'
    },
    'pomegranate': {
        'ideal_ph': [5.5, 7.5],
        'ideal_temp': [18, 25],
        'ideal_rainfall': [100, 120],
        'growth_duration': '5-7 months (fruiting)',
        'market_demand': 'High',
        'profit_potential': 'Very High',
        'water_requirement': 'Medium',
        'season': 'Year-round',
        'description': 'High-value fruit with excellent export potential. Health-food market demand growing.'
    },
    'banana': {
        'ideal_ph': [5.5, 7.0],
        'ideal_temp': [25, 32],
        'ideal_rainfall': [90, 120],
        'growth_duration': '10-15 months',
        'market_demand': 'Very High',
        'profit_potential': 'High',
        'water_requirement': 'High',
        'season': 'Year-round',
        'description': 'Most consumed fruit globally. Year-round production with steady demand.'
    },
    'mango': {
        'ideal_ph': [5.5, 7.5],
        'ideal_temp': [27, 36],
        'ideal_rainfall': [90, 110],
        'growth_duration': '4-5 months (fruiting)',
        'market_demand': 'Very High',
        'profit_potential': 'Very High',
        'water_requirement': 'Medium',
        'season': 'Summer',
        'description': 'King of fruits with premium export market. High profit during season.'
    },
    'grapes': {
        'ideal_ph': [5.5, 7.0],
        'ideal_temp': [8, 15],
        'ideal_rainfall': [60, 75],
        'growth_duration': '150-180 days',
        'market_demand': 'High',
        'profit_potential': 'Very High',
        'water_requirement': 'Medium',
        'season': 'Winter/Spring',
        'description': 'Premium fruit with wine/raisin processing. High investment, high returns.'
    },
    'watermelon': {
        'ideal_ph': [6.0, 7.0],
        'ideal_temp': [24, 28],
        'ideal_rainfall': [40, 55],
        'growth_duration': '80-110 days',
        'market_demand': 'High',
        'profit_potential': 'Medium',
        'water_requirement': 'High',
        'season': 'Summer',
        'description': 'Popular summer fruit with quick returns. Market peaks in hot months.'
    },
    'muskmelon': {
        'ideal_ph': [6.0, 7.5],
        'ideal_temp': [27, 31],
        'ideal_rainfall': [20, 30],
        'growth_duration': '80-100 days',
        'market_demand': 'Medium',
        'profit_potential': 'Medium',
        'water_requirement': 'Medium',
        'season': 'Summer',
        'description': 'Sweet melon variety with niche market. Best in hot, dry conditions.'
    },
    'apple': {
        'ideal_ph': [5.5, 6.5],
        'ideal_temp': [21, 25],
        'ideal_rainfall': [100, 125],
        'growth_duration': '150-180 days',
        'market_demand': 'Very High',
        'profit_potential': 'Very High',
        'water_requirement': 'Medium',
        'season': 'Autumn',
        'description': 'Premium temperate fruit. Very high demand, excellent profit margins.'
    },
    'orange': {
        'ideal_ph': [6.5, 8.0],
        'ideal_temp': [10, 35],
        'ideal_rainfall': [100, 115],
        'growth_duration': '10-14 months',
        'market_demand': 'High',
        'profit_potential': 'High',
        'water_requirement': 'Medium',
        'season': 'Winter',
        'description': 'Major citrus fruit with processing and fresh markets. Year-round demand.'
    },
    'papaya': {
        'ideal_ph': [6.0, 7.0],
        'ideal_temp': [22, 37],
        'ideal_rainfall': [130, 160],
        'growth_duration': '8-12 months',
        'market_demand': 'Medium',
        'profit_potential': 'High',
        'water_requirement': 'High',
        'season': 'Year-round',
        'description': 'Fast-growing tropical fruit. Continuous production once established.'
    },
    'coconut': {
        'ideal_ph': [5.5, 6.5],
        'ideal_temp': [25, 30],
        'ideal_rainfall': [140, 175],
        'growth_duration': '3-5 years (first harvest)',
        'market_demand': 'High',
        'profit_potential': 'High',
        'water_requirement': 'High',
        'season': 'Year-round',
        'description': 'Multi-purpose palm with growing health-food demand. Long-term investment.'
    },
    'cotton': {
        'ideal_ph': [6.0, 8.0],
        'ideal_temp': [23, 28],
        'ideal_rainfall': [60, 100],
        'growth_duration': '150-180 days',
        'market_demand': 'High',
        'profit_potential': 'Medium',
        'water_requirement': 'Medium',
        'season': 'Kharif',
        'description': 'Major cash crop for textile industry. Price fluctuates with global markets.'
    },
    'jute': {
        'ideal_ph': [6.0, 7.5],
        'ideal_temp': [23, 28],
        'ideal_rainfall': [150, 180],
        'growth_duration': '120-150 days',
        'market_demand': 'Medium',
        'profit_potential': 'Low',
        'water_requirement': 'High',
        'season': 'Kharif',
        'description': 'Natural fiber crop with eco-friendly packaging demand growing.'
    },
    'coffee': {
        'ideal_ph': [6.0, 7.0],
        'ideal_temp': [23, 28],
        'ideal_rainfall': [140, 175],
        'growth_duration': '3-4 years (first harvest)',
        'market_demand': 'Very High',
        'profit_potential': 'Very High',
        'water_requirement': 'High',
        'season': 'Year-round',
        'description': 'Premium beverage crop with strong global demand. Specialty coffee market booming.'
    },
}


def get_crop_insights(crop_name):
    """Get detailed insights for a predicted crop."""
    crop = crop_name.lower()
    info = CROP_DB.get(crop, None)
    if not info:
        return {
            'crop': crop_name,
            'ideal_ph': '6.0 - 7.5',
            'ideal_temp': '20 - 30°C',
            'ideal_rainfall': '80 - 150 mm',
            'growth_duration': '90 - 120 days',
            'market_demand': 'Medium',
            'profit_potential': 'Medium',
            'water_requirement': 'Medium',
            'season': 'Varies',
            'description': f'Crop data for {crop_name}.'
        }

    return {
        'crop': crop_name.title(),
        'ideal_ph': f"{info['ideal_ph'][0]} - {info['ideal_ph'][1]}",
        'ideal_temp': f"{info['ideal_temp'][0]} - {info['ideal_temp'][1]}°C",
        'ideal_rainfall': f"{info['ideal_rainfall'][0]} - {info['ideal_rainfall'][1]} mm",
        'growth_duration': info['growth_duration'],
        'market_demand': info['market_demand'],
        'profit_potential': info['profit_potential'],
        'water_requirement': info['water_requirement'],
        'season': info['season'],
        'description': info['description']
    }
