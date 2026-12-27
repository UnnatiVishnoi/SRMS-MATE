# Smart Hospital Management System

A comprehensive web-based **Hospital Equipment & Maintenance Management System** designed to streamline technical maintenance operations, equipment monitoring, work orders, inventory management, and maintenance workflows within healthcare organizations.

The platform centralizes the complete maintenance lifecycle — from reporting equipment failures to assigning technicians, tracking repairs, managing spare parts, and monitoring maintenance activities.

## Key Highlights

- **Maintenance Requests:** Report equipment failures and submit maintenance requests with optional photos.
- **Work Order Management:** Review requests, generate work orders, and assign technicians.
- **Equipment Management:** Maintain equipment records, locations, operational statuses, and maintenance histories.
- **Inventory Management:** Track consumables, stock movements, purchases, and minimum-stock alerts.
- **Role-Based Access Control:** Manage permissions for operators, technicians, storekeepers, and maintenance managers.
- **Maintenance Scheduling:** Visualize planned interventions through a calendar and timeline.
- **Reports & Analytics:** Export equipment, maintenance, and inventory data to Excel.
- **Automated Tasks:** Run scheduled maintenance updates and token cleanup.

---

## Table of Contents

- [Features](#features)
- [Technology Stack](#technology-stack)
- [System Architecture](#system-architecture)
- [Installation](#installation)
- [Development Setup](#development-setup)
- [Production Deployment](#production-deployment)
- [Environment Variables](#environment-variables)
- [Project Structure](#project-structure)
- [API Documentation](#api-documentation)
- [Testing](#testing)
- [Management Commands](#management-commands)
- [Contributing](#contributing)
- [License](#license)

---

## Features

### 1. Maintenance Request & Work Order Management

- Create maintenance requests with descriptions and optional images.
- Review, approve, or reject submitted requests.
- Generate work orders from approved requests.
- Assign one or multiple technicians to work orders.
- Track intervention statuses:
  - Assigned
  - In Progress
  - Completed
  - Closed
- Schedule and visualize maintenance interventions through a calendar timeline.

### 2. Equipment Management

- Maintain a centralized equipment catalogue.
- Store equipment models, manufacturers, and locations.
- Track equipment status:
  - Operational
  - Out of Order
  - Under Maintenance
  - Decommissioned
- Monitor maintenance counters, including hours, kilometres, and cycles.
- Configure maintenance thresholds and alerts.
- Access equipment failure and maintenance history.

### 3. Inventory & Stock Management

- Manage consumables across multiple stores.
- Record purchases and distribute supplies between stores.
- Track stock movements associated with work orders.
- Monitor stock entries and withdrawals.
- Generate alerts when inventory reaches minimum thresholds.

### 4. User & Permission Management

The application supports the following roles:

| Role | Responsibility |
|---|---|
| Production Operator | Submit maintenance requests |
| Production Technician | Handle assigned production-related interventions |
| Maintenance Technician | Perform maintenance interventions |
| Storekeeper | Manage consumables and inventory |
| Maintenance Manager | Manage requests, work orders, users, and operations |

Additional capabilities:

- Module-level and action-level permissions.
- Read, write, and delete access controls.
- Activity logging with user, operation type, modified fields, and timestamps.

### 5. Reports & Data Export

- Export equipment records to Excel.
- Export maintenance and intervention data.
- Export inventory information.
- Explore API endpoints through interactive Swagger documentation.

### 6. Automated Maintenance Tasks

Scheduled background tasks include:

| Task | Purpose |
|---|---|
| `update_bt_status` | Automatically update work order statuses |
| `update_counter` | Update equipment maintenance counters |
| `update_calendar_counters` | Refresh upcoming maintenance dates |
| `delete_useless_tokens` | Clean up expired authentication tokens |

---

## Technology Stack

| Layer | Technology |
|---|---|
| Backend | Python, Django, Django REST Framework |
| Frontend | Vue.js 3, Vuetify 3 |
| Database | MariaDB 10.6 |
| Web Server | Nginx |
| Containerization | Docker, Docker Compose |
| Authentication | Custom Token Authentication |
| API Documentation | Swagger UI, ReDoc |
| Backend Testing | Pytest |
| Frontend Testing | Vitest |
| State Management | Vuex |
| Routing | Vue Router |
| Charts | Vue3 ApexCharts |
| Calendar | Vue Cal |

### Architecture

The application follows a frontend-backend architecture:

- **Frontend:** Vue.js single-page application.
- **Backend:** Django REST Framework providing REST APIs and business logic.
- **Database:** MariaDB for persistent application data.
- **Nginx:** Reverse proxy and web server.
- **Docker:** Containerized application services.

---

## Installation

### Prerequisites

- [Docker Desktop](https://www.docker.com/products/docker-desktop/)
- Docker Compose
- Git

### Quick Installation (Windows)

An automated installation script is provided in the project root.

1. Clone or download the repository.
2. Open the project directory.
3. Make sure Docker Desktop is running.
4. Double-click `install.bat`.
5. Wait for the installation to finish.

The application should open automatically in your browser at:

`http://localhost`

A default maintenance manager account is created:

| Field | Value |
|---|---|
| Username | `responsable` |
| Password | Set during first login |

No demonstration data is preloaded. A demonstration dataset can optionally be loaded through the application by an authorized maintenance manager.

### Updating the Application

To update an existing installation, run:

`update.bat`

Existing application data is preserved by the update process as documented by the project.

---

## Development Setup

### Prerequisites

- Python 3.9+
- Node.js 18+
- Docker and Docker Compose
- MySQL/MariaDB development libraries for `mysqlclient` where required

### 1. Clone the Repository

```bash
git clone https://github.com/UnnatiVishnoi/SRMS-MATE.git
cd SRMS-MATE
```

### 2. Start the Development Environment

```bash
docker compose -f docker-compose.dev.yml up -d
```

### 3. Access the Services

| Service | URL |
|---|---|
| Frontend | http://localhost:8081 |
| Backend API | http://localhost:8000 |
| phpMyAdmin | http://localhost:8080 |
| Locust | http://localhost:8089 |

### 4. Run Without Docker

**Backend**

```bash
cp .env.example .env   # puis renseigner GEMINI_API_KEY pour l'Assistant IA
cd backend

pip install -r requirements.txt
python manage.py migrate
python manage.py init_data
python manage.py runserver
```

`backend/gimao/settings.py` charge automatiquement `.env` via `python-dotenv`. Pour le développement avec Docker Compose, définissez `GEMINI_API_KEY` dans `.env` à la racine du projet : `docker-compose.dev.yml` la transmet au conteneur backend.

**Frontend**

```bash
cd frontend

npm install
npm run serve
```

The frontend development configuration proxies `/api` requests to the Django backend at `http://localhost:8000`.

---

## Production Deployment

### 1. Configure Environment Variables

Create the production environment file using the provided example:

```bash
cp .env.prod.example .env.prod
```

Update the values according to your environment.

For Windows PowerShell, create the Compose substitution file if required:

```powershell
Copy-Item .env.prod .env
```

### 2. Build and Start the Application

```bash
docker compose -f docker-compose.prod.yml up -d --build
```

The application should be available at:

- Application: `http://localhost`
- phpMyAdmin: `http://localhost:8080`

### 3. Initialize the Database

Migrations and initial data setup are configured to run automatically during backend startup.

If manual initialization is required, use:

```bash
docker exec -it gimao-prod-backend-1 python manage.py migrate tasks --fake
docker exec -it gimao-prod-backend-1 python manage.py migrate
docker exec -it gimao-prod-backend-1 python manage.py init_data
```

### 4. Load Demonstration Data (Optional)

```bash
docker exec -it gimao-prod-backend-1 python manage.py seed_tp_data
```

**Warning:** This command purges existing user data before loading the demonstration dataset. Do not run it on a production database containing data you need to preserve.

### Data Persistence

Application database data is stored in the Docker volume `db_data`.

To stop the containers without deleting persistent data:

```bash
docker compose -f docker-compose.prod.yml down
```

To remove containers and persistent volumes:

```bash
docker compose -f docker-compose.prod.yml down -v
```

**Warning:** Removing volumes permanently deletes the database data stored in them.

---

## Environment Variables

Create `.env.prod` in the project root.

Never commit real environment files, passwords, or secret keys to Git.

| Variable | Description |
|---|---|
| `SECRET_KEY` | Django secret key |
| `MYSQL_DATABASE` | Database name |
| `MYSQL_USER` | MariaDB username |
| `MYSQL_PASSWORD` | MariaDB user password |
| `MYSQL_ROOT_PASSWORD` | MariaDB root password |
| `DJANGO_SUPERUSER_USERNAME` | Initial administrator username |
| `DJANGO_SUPERUSER_PASSWORD` | Initial administrator password |
| `DJANGO_SUPERUSER_EMAIL` | Initial administrator email |
| `GEMINI_API_KEY` | Google Gemini API key for the AI Assistant (required; otherwise `/api/chatbot/` returns HTTP 503) |
| `GEMINI_MODEL` | Gemini model name (optional, defaults to `gemini-3.5-flash-lite`) |

Where to set `GEMINI_API_KEY`:

- **Local development (without Docker):** copy `.env.example` to `.env` in the project root and set `GEMINI_API_KEY=<your-key>`.
- **Local development (Docker Compose dev):** set `GEMINI_API_KEY=<your-key>` in `.env` in the project root (used by Docker Compose variable interpolation).
- **Docker Compose production:** set `GEMINI_API_KEY=<your-key>` in `.env.prod` in the project root (passed to the backend via `env_file`).
- **Render deployment:** in the Render Dashboard, open the backend Web Service → **Environment** → add `GEMINI_API_KEY` (and optionally `GEMINI_MODEL`), then redeploy. No `.env` file is needed on Render; environment variables are injected into the container and read via `os.getenv`.

Never commit `.env`, `.env.prod`, or any real API key. Both are ignored by `.gitignore`.

Generate a Django secret key using:

```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

The database host and port are configured through `docker-compose.prod.yml`:

- `DB_HOST`: `db`
- `DB_PORT`: `3306`

---

## Project Structure

```text
SRMS-MATE/
│
├── backend/
│   ├── donnees/              # Reference data
│   ├── equipement/           # Equipment management
│   ├── exportData/           # Excel exports
│   ├── gimao/                # Django configuration
│   ├── maintenance/          # Maintenance requests and work orders
│   ├── security/             # Authentication and activity logs
│   ├── stock/                # Inventory management
│   ├── tasks/                # Scheduled background tasks
│   ├── tests/                # Backend tests
│   ├── utilisateur/          # Users, roles, permissions
│   ├── Dockerfile.dev
│   ├── Dockerfile.prod
│   └── requirements.txt
│
├── frontend/
│   └── src/
│       ├── assets/
│       ├── components/
│       ├── composables/
│       ├── store/
│       ├── router/
│       ├── utils/
│       └── views/
│
├── nginx/
│   └── nginx.conf
│
├── docker-compose.dev.yml
├── docker-compose.prod.yml
├── .env.prod.example
└── README.md
```

---

## API Documentation

The REST API is documented using `drf-yasg`.

When the application is running, the following endpoints are available:

| Documentation | Endpoint |
|---|---|
| Swagger UI | `/api/swagger/` |
| ReDoc | `/api/redoc/` |
| JSON Schema | `/api/swagger.json` |

### Authentication

API requests, except login, require an authentication token.

Include the token in the HTTP request header:

```http
Authorization: Token <your-token>
```

Obtain a token using:

```http
POST /api/auth/login/
```

### Main API Resources

| Resource | Endpoint |
|---|---|
| Authentication | `/api/auth/` |
| Users | `/api/utilisateurs/` |
| Equipment | `/api/equipements/` |
| Maintenance Requests | `/api/demandes/` |
| Work Orders | `/api/bons-de-travail/` |
| Consumables | `/api/consommables/` |
| Manufacturers | `/api/fabricants/` |
| Suppliers | `/api/fournisseurs/` |
| Inventory | `/api/fournitures/` |
| Exports | `/api/export/` |

---

## Management Commands

### Initialize Application Data

```bash
python manage.py init_data
```

This command creates the initial roles, modules, and associated permissions.

It is designed to be idempotent and can be executed multiple times.

### Load Demonstration Dataset

```bash
python manage.py seed_tp_data
```

This command loads the demonstration dataset. Review its data-purging behavior before executing it.

---

## Testing

### Backend Tests

```bash
cd backend
pytest
```

The backend tests use an in-memory SQLite database configured in `gimao/settings_test.py`.

Generate an HTML coverage report:

```bash
pytest --cov=. --cov-report=html
```

### Frontend Tests

```bash
cd frontend
npm run test
```

---

## Contributing

Contributions, bug reports, and feature suggestions are welcome.

### Contribution Guidelines

1. Fork the repository.
2. Create a feature branch:

```bash
git checkout -b feature/your-feature-name
```

3. Follow the existing naming conventions.
4. Add or update relevant tests.
5. Verify that the tests pass.
6. Submit a pull request describing your changes.

### Code Conventions

- Python: Follow PEP 8 and existing Django conventions.
- Vue.js: Follow the established component and naming patterns.
- Keep business logic out of Vue views; use composables where appropriate.
- Route API calls through the existing `useApi` composable.

---

## License

This project is distributed under the **GNU Affero General Public License v3.0 (AGPL-3.0)**.

Any modifications or use of the software as an online service are subject to the applicable terms of this license.

See the [`LICENSE`](LICENSE) file for the complete license text.
