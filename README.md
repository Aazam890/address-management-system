# Address Management System

An **Address Book API** built with FastAPI, SQLAlchemy (async), and SQLite.

## Quick Start (Local)

### 1. Clone and enter the directory

```bash
git clone <your-repo-url>
cd address-management-system
```

### 2. Create and activate a virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment

```bash
touch .env
# Add required .env configuration
```

### 5. Run the server

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

The API is now available at **http://localhost:8000**  
Interactive docs: **http://localhost:8000/docs**

---

## Running Tests

```bash
pytest -v
```