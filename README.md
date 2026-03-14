# Social Service Data System

Shanghai social service network point query system. Provides location lookup, nearest-point search, and driving route navigation for residence permit and social insurance card service offices across all 16 districts of Shanghai.

## Features

- **Service Point Browser** - Browse all residence permit / social insurance card offices with map visualization
- **Keyword Search** - Search offices by address, district, or branch name
- **Nearest Office Finder** - Find the closest office to any given address (Haversine distance)
- **Route Navigation** - Get driving directions between an origin and the nearest office via Amap API
- **Developer Tools** - Admin panel with login, registration, and full CRUD operations on the data

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python / Flask |
| Database | MySQL (via PyMySQL) |
| Map Visualization | Folium (interactive) + Amap Static Map API |
| Geocoding & Routing | Amap Web Service API |
| Frontend | Bootstrap 5, jQuery |

## Project Structure

```
.
├── app.py              # Flask routes and business logic
├── config.py           # Configuration (reads from .env)
├── database.py         # MySQL query helpers
├── location.py         # Amap geocoding / routing API wrappers
├── map.py              # Folium map generation
├── requirements.txt    # Python dependencies
├── .env.example        # Environment variable template
├── data/               # CSV data files
├── static/             # CSS, JS, images, vendor libs
└── templates/          # Jinja2 HTML templates
```

## Getting Started

### Prerequisites

- Python 3.9+
- MySQL 5.7+
- An [Amap Web Service API key](https://lbs.amap.com/)

### Installation

```bash
# Clone the repository
git clone https://github.com/<your-username>/social_service_data_system.git
cd social_service_data_system

# Create and activate a virtual environment
python -m venv venv
source venv/bin/activate  # Linux / macOS
# venv\Scripts\activate   # Windows

# Install dependencies
pip install -r requirements.txt

# Configure environment variables
cp .env.example .env
# Edit .env with your database credentials and Amap API key
```

### Database Setup

Import the CSV data files under `data/` into your MySQL database `bigdata`. The application expects the following tables:

| Table | Description |
|-------|------------|
| `居住证网点地址信息` | Residence permit offices (district, address, coordinates, branch name, phone) |
| `社保卡网点地址信息` | Social insurance card offices (same schema) |
| `开发者信息` | Developer accounts (username, password) |

### Run

```bash
python app.py
```

The application will be available at `http://localhost:5000`.

## Configuration

All sensitive values are loaded from environment variables. See `.env.example` for the full list:

| Variable | Description |
|----------|------------|
| `SECRET_KEY` | Flask secret key |
| `DB_HOST` | MySQL host |
| `DB_PORT` | MySQL port |
| `DB_USER` | MySQL username |
| `DB_PASSWORD` | MySQL password |
| `DB_NAME` | MySQL database name |
| `AMAP_KEY` | Amap Web Service API key |

## License

MIT
