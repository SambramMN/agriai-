"""
AgriAI — Seed Data Script
Populates market_data table and creates default admin user.
"""
from werkzeug.security import generate_password_hash
from modules.db_manager import get_db, init_db, create_user, get_user_by_username


def seed_market_data():
    """Insert market data for all 22 crops."""
    conn = get_db()

    # Clear existing
    conn.execute('DELETE FROM market_data')

    market_data = [
        ('rice', 2200, 'High', 'Kharif'),
        ('maize', 1850, 'High', 'Kharif/Rabi'),
        ('chickpea', 5100, 'High', 'Rabi'),
        ('kidneybeans', 8500, 'Medium', 'Kharif'),
        ('pigeonpeas', 6300, 'High', 'Kharif'),
        ('mothbeans', 7275, 'Low', 'Kharif'),
        ('mungbean', 7275, 'High', 'Kharif/Summer'),
        ('blackgram', 6300, 'High', 'Kharif'),
        ('lentil', 5500, 'High', 'Rabi'),
        ('pomegranate', 12000, 'High', 'Year-round'),
        ('banana', 3500, 'Very High', 'Year-round'),
        ('mango', 8000, 'Very High', 'Summer'),
        ('grapes', 15000, 'High', 'Winter/Spring'),
        ('watermelon', 2500, 'High', 'Summer'),
        ('muskmelon', 3000, 'Medium', 'Summer'),
        ('apple', 18000, 'Very High', 'Autumn'),
        ('orange', 5000, 'High', 'Winter'),
        ('papaya', 4000, 'Medium', 'Year-round'),
        ('coconut', 2500, 'High', 'Year-round'),
        ('cotton', 6500, 'High', 'Kharif'),
        ('jute', 4750, 'Medium', 'Kharif'),
        ('coffee', 25000, 'Very High', 'Year-round'),
    ]

    for crop, price, demand, season in market_data:
        conn.execute(
            'INSERT INTO market_data (crop, market_price, demand_level, season) VALUES (?, ?, ?, ?)',
            (crop, price, demand, season)
        )

    conn.commit()
    conn.close()
    print(f"[SEED] Inserted {len(market_data)} market data records.")


def seed_admin_user():
    """Create default admin user."""
    if not get_user_by_username('admin'):
        password_hash = generate_password_hash('admin123')
        create_user('admin', 'admin@agriai.com', password_hash, role='admin', city='Bangalore')
        print("[SEED] Created admin user (admin / admin123)")
    else:
        print("[SEED] Admin user already exists.")


def seed_demo_user():
    """Create a demo user."""
    if not get_user_by_username('demo'):
        password_hash = generate_password_hash('demo123')
        create_user('demo', 'demo@agriai.com', password_hash, role='user', city='Mumbai')
        print("[SEED] Created demo user (demo / demo123)")
    else:
        print("[SEED] Demo user already exists.")


def seed_farmer_user():
    """Create default farmer user."""
    if not get_user_by_username('farmer1'):
        password_hash = generate_password_hash('farmer123')
        create_user('farmer1', 'farmer1@agriai.com', password_hash, role='user', city='Punjab')
        print("[SEED] Created farmer1 user (farmer1 / farmer123)")
    else:
        print("[SEED] Farmer1 user already exists.")


def run_seed():
    """Run all seed operations."""
    print("=" * 50)
    print("[SEED] AgriAI -- Seeding Database")
    print("=" * 50)
    init_db()
    seed_market_data()
    seed_admin_user()
    seed_demo_user()
    seed_farmer_user()
    print("=" * 50)
    print("[SEED] Seed complete!")
    print("=" * 50)


# Alias for backward compatibility (wsgi.py and api/index.py call seed())
seed = run_seed


if __name__ == '__main__':
    run_seed()
