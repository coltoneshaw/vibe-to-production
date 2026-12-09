"""Run database migrations once, before the web server starts."""
from app import migrate

if __name__ == "__main__":
    migrate()
