# CafeCounter

CafeCounter is a small cafe billing and loyalty-points project built with Python, PostgreSQL, and FastAPI.

## Setup

1. Install Python and PostgreSQL.
2. Create the PostgreSQL database named `record`.
3. Copy `.env.example` to `.env`, then set your local admin and PostgreSQL passwords in `.env`.
4. Install dependencies:

   ```powershell
   pip install -r requirements.txt
   ```

## Run the command-line app

```powershell
python main.py
```

Choose `customer` or `admin`. The admin role requires the password from `.env` and initializes the tables.

## Run the web app

```powershell
python webapp.py
```

Open `http://127.0.0.1:8000`. FastAPI's interactive API documentation is at `http://127.0.0.1:8000/docs`.

Keep `.env` private. It is excluded by `.gitignore`; commit `.env.example` instead.
