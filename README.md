# ClassicModels Analytics Dashboard

Web dashboard for searching orders and visualizing revenue analytics from the MySQL `classicmodels` sample database.

## Stack

- Backend: FastAPI + SQLAlchemy
- Frontend: React + Vite + Recharts
- Database: MySQL

## Structure

- `backend/`: REST API and analytics logic
- `frontend/`: Dashboard UI

## Backend setup

1. Create a virtual environment.
2. Install dependencies:

```bash
pip install -r backend/requirements.txt
```

3. Copy env file and set your MySQL connection:

```bash
cp backend/.env.example backend/.env
```

4. Run API:

```bash
uvicorn app.main:app --reload --app-dir backend
```

## Frontend setup

1. Install dependencies:

```bash
npm install --prefix frontend
```

2. Start dev server:

```bash
npm run dev --prefix frontend
```

3. Default frontend expects API at `http://localhost:8000`.

## API endpoints

- `GET /api/v1/search/orders`
- `GET /api/v1/analytics/revenue-by-time`
- `GET /api/v1/analytics/top-customers`
- `GET /api/v1/analytics/pivot-data`
- `GET /api/v1/analytics/revenue-by-product-line`

## Notes

- Queries are optimized around `orders.orderDate`, `orders.customerNumber`, `orderdetails.productCode`, and `products.productLine`.
- Response validation and HTTP error handling are included at the API layer.

