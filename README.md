# Team Task Board API

A real-time Kanban task management platform built with FastAPI, SQLModel, and WebSockets. This project implements a Trello-style task management system with real-time updates, role-based access control, and background task processing.

## 🚀 Features

- **Real-time Collaboration**: WebSocket connections for instant updates across all team members
- **Role-Based Access Control**: Owner, Admin, Member, and Viewer roles with distinct permissions
- **Kanban Boards**: Projects with columns and cards, drag-and-drop support
- **Task Management**: Cards with labels, priorities, due dates, and checklists
- **Team Management**: Organization creation, member invitations, and role management
- **Real-time Notifications**: In-app notifications and email alerts for assignments and mentions
- **Activity Tracking**: Full audit log of all actions on boards
- **Caching**: Redis-based caching with intelligent invalidation
- **Background Tasks**: Celery for async email sending and notifications
- **Async Database**: AsyncPG for high-performance async database operations

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     Presentation Layer                      │
│              (FastAPI Routers + WebSocket)                 │
├─────────────────────────────────────────────────────────────┤
│                      Service Layer                          │
│              (Business Logic & Orchestration)              │
├─────────────────────────────────────────────────────────────┤
│                     Repository Layer                        │
│                    (Data Access Layer)                     │
├─────────────────────────────────────────────────────────────┤
│                      Data Layer                             │
│         (PostgreSQL + Redis + Celery)                      │
└─────────────────────────────────────────────────────────────┘
```

## 🛠️ Technology Stack

- **Framework**: FastAPI
- **ORM**: SQLModel
- **Database**: PostgreSQL (with AsyncPG)
- **Cache/Message Broker**: Redis
- **Task Queue**: Celery
- **WebSockets**: FastAPI native WebSocket support
- **Authentication**: JWT with HTTP Bearer
- **Database Migrations**: Alembic
- **Testing**: Pytest with async support
- **Containerization**: Docker & Docker Compose
- **Python Version**: 3.12+

## 📦 Project Structure

```
team-task-board-backend/
├── app/
│   ├── core/              # Core configuration (settings, database, security)
│   ├── models/            # SQLModel database models
│   ├── schemas/           # Pydantic schemas for request/response
│   ├── repositories/      # Data access layer
│   ├── services/          # Business logic layer
│   ├── routers/           # API endpoints
│   ├── websockets/        # WebSocket handlers
│   ├── tasks/             # Celery background tasks
│   └── utils/             # Utility functions
├── alembic/               # Database migrations
├── docker/                # Dockerfiles
├── tests/                 # Test suite
├── scripts/               # Helper scripts
├── docker-compose.yml
├── pyproject.toml
└── README.md
```

## 🚦 Getting Started

### Prerequisites

- Python 3.12+
- Docker & Docker Compose
- UV (Python package manager)

### Installation

1. **Clone the repository**

```bash
git clone https://github.com/yourusername/team-task-board-backend.git
cd team-task-board-backend
```

2. **Create environment file**

```bash
cp .env.example .env
# Edit .env with your configuration
```

3. **Start with Docker**

```bash
docker-compose up -d
```

This will start:
- PostgreSQL on port 5432
- Redis on port 6379
- FastAPI app on port 8000
- Celery worker
- Celery beat scheduler

4. **Run database migrations**

```bash
docker-compose exec api uv run alembic upgrade head
```

5. **Access the API**

- API Documentation: http://localhost:8000/docs
- Health Check: http://localhost:8000/health

### Local Development

1. **Install dependencies**

```bash
uv sync
```

2. **Run the application**

```bash
uv run uvicorn app.main:app --reload
```

3. **Run tests**

```bash
pytest
```

## 🔐 Authentication

The API uses JWT (JSON Web Tokens) with HTTP Bearer authentication.

1. Register a user: `POST /api/v1/auth/register`
2. Login: `POST /api/v1/auth/login` → Get `access_token` and `refresh_token`
3. Include token in requests: `Authorization: Bearer <access_token>`
4. Refresh token when expired: `POST /api/v1/auth/refresh`

### Token Expiry

- Access Token: 15 minutes
- Refresh Token: 7 days

## 🧪 Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app tests/

# Run specific test file
pytest tests/test_auth.py
```

## 🐳 Docker Commands

```bash
# Build and start all services
docker-compose up -d

# Stop all services
docker-compose down

# View logs
docker-compose logs -f api

# Run migrations
docker-compose exec api uv run alembic upgrade head

# Scale celery workers
docker-compose up -d --scale celery_worker=3

# Rebuild specific service
docker-compose build api
```

## 📊 Database Migrations

```bash
# Create a new migration
docker-compose exec api uv run alembic revision --autogenerate -m "description"

# Apply migrations
docker-compose exec api uv run alembic upgrade head

# Rollback one migration
docker-compose exec api uv run alembic downgrade -1
```

## 🔍 Monitoring & Debugging

- **API Docs**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **Health Check**: http://localhost:8000/health
- **Adminer**: http://localhost:8080


## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Commit your changes
4. Push to the branch
5. Open a Pull Request

### Development Guidelines

- Follow PEP 8 style guide
- Write tests for new features
- Update documentation
- Use type hints
- Add docstrings for public methods

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙏 Acknowledgments

- FastAPI for the excellent framework
- SQLModel for the ORM
- Celery for task queue
- All contributors and open source libraries used in this project