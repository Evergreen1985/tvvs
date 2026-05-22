"""
Run at container startup to seed data if tables are empty.
Called by: python -m app.seed_runner
"""
import sys
from app.database import SessionLocal, init_db
from app.models.db_models import ValidationCase, TrafficStudy

def main():
    init_db()
    db = SessionLocal()
    try:
        if db.query(ValidationCase).count() == 0:
            print("[seed] Seeding core data...")
            from app.seed import seed_all
            seed_all(db)
            print("[seed] Core data seeded.")

        if db.query(TrafficStudy).count() == 0:
            print("[seed] Seeding traffic studies...")
            from app.seed_studies import seed_traffic_studies
            seed_traffic_studies(db)
            print("[seed] Traffic studies seeded.")
    except Exception as e:
        print(f"[seed] Warning: {e}", file=sys.stderr)
    finally:
        db.close()

if __name__ == "__main__":
    main()
