# NormaSQL Analyzer

NormaSQL Analyzer is a full-stack Oracle schema inspection tool for reviewing table metadata, primary and unique keys, foreign keys, sample rows, normal-form results, and generated Oracle DDL.

The application has a React/Vite frontend and a FastAPI backend that uses Python's `oracledb` driver. It uses read-only metadata queries and does not automatically execute generated DDL.

## Features

- Connect to an Oracle database by username, password, host, port, and service name.
- List tables in the connected user's schema.
- Inspect columns, nullability, keys, foreign keys, and up to five sample rows.
- Enter functional dependencies to assess 1NF, 2NF, 3NF, and BCNF.
- Generate a dependency-preserving 3NF decomposition and Oracle DDL suggestions.
- Copy or download generated SQL.
- Filter the table list and switch between schema tables.

## Project Structure

```text
.
|-- src/                 # Vite entry point and global styles
|-- frontend/src/        # React application components and API client
|-- backend/app/         # FastAPI application
|   |-- controllers/     # HTTP routes
|   |-- models/          # Pydantic request and response models
|   `-- services/        # Oracle access and normalization logic
|-- backend/tests/       # Backend unit tests
|-- package.json         # Frontend dependencies and build scripts
`-- backend/requirements.txt
```

## Prerequisites

- Node.js 20 or newer
- npm or pnpm
- Python 3.10 or newer
- Network access to an Oracle database
- Oracle database privileges sufficient to read user table metadata

## Installation

### 1. Install frontend dependencies

From the project root:

```powershell
npm install
```

### 2. Create and activate a Python virtual environment

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

If PowerShell blocks activation, allow it for the current user:

```powershell
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
```

A prebuilt environment named `RDNORMVENV` may exist in this workspace. It is ignored by Git and should not be committed.

## Running the Application

Open two terminals.

### Start the backend

From `backend/`:

```powershell
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

API health endpoint:

```text
http://127.0.0.1:8000/health
```

Interactive API documentation:

```text
http://127.0.0.1:8000/docs
```

### Start the frontend

From the project root:

```powershell
npm run dev
```

The default Vite URL is:

```text
http://localhost:8443
```

The frontend API base URL is `VITE_API_URL` when set, and otherwise defaults to `http://localhost:8000`.

Example:

```powershell
$env:VITE_API_URL="http://127.0.0.1:8000"
npm run dev
```

## Production Build

Build the frontend:

```powershell
npm run build
```

Preview the production build:

```powershell
npm run preview
```

Run the backend in an environment with a production ASGI server:

```powershell
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

## Backend Tests

From `backend/`:

```powershell
python -m unittest discover -s tests -v
```

## API Overview

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/health` | Report API availability |
| `POST` | `/connect` | Validate Oracle credentials and list user tables |
| `POST` | `/analyze/{table}` | Return table metadata and normalization analysis |

## Environment Configuration

### Backend

`CORS_ORIGINS` is an optional comma-separated list of frontend origins.

```powershell
$env:CORS_ORIGINS="http://localhost:8443,http://127.0.0.1:8443"
```

Default origins include:

- `http://localhost:5173`
- `http://127.0.0.1:5173`
- `http://localhost:8443`

### Frontend

Set `VITE_API_URL` to the FastAPI server URL.

```powershell
$env:VITE_API_URL="http://127.0.0.1:8000"
```

## Functional Dependencies

Enter one dependency per line using this format:

```text
STUDENT_ID -> STUDENT_NAME
COURSE_ID -> COURSE_TITLE
```

Multiple determinant or dependent columns can be comma-separated:

```text
STUDENT_ID, COURSE_ID -> GRADE
```

Column names are matched case-insensitively and must exist in the selected table.

## Security Notes

- Database credentials are used for the connection and kept only in the browser session; the frontend does not persist them in local storage.
- Access is intended for authorized database users.
- Generated DDL is a suggestion. Review it before applying it to Oracle.
- Deploy the frontend and backend over HTTPS when exposed beyond a trusted local network.
- Do not commit `.env` files, database credentials, virtual environments, or build artifacts.

## Troubleshooting

### Backend cannot connect to Oracle

- Confirm the host, port, and service name.
- Confirm Oracle is reachable from the machine running FastAPI.
- Verify that username and password are valid.
- Check that the Oracle listener and database service are running.

### Frontend cannot reach the backend

- Confirm FastAPI is running on port `8000`.
- Confirm `VITE_API_URL` points to the backend.
- Confirm the frontend origin is included in `CORS_ORIGINS`.
- Check the browser developer console and backend logs.

### Tables are missing

The backend uses `USER_TABLES`, so it lists tables owned by the connected Oracle user. The account must have access to `USER_TABLES`, table metadata, and sample-row queries.
