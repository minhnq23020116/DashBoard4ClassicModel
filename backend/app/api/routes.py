from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import validate_date_range
from app.schemas import (
    ErrorResponse,
    PieRevenueItem,
    PivotDataResponse,
    RevenueByTimeItem,
    SearchOrdersResponse,
    TopCustomerItem,
)
from app.services import pivot_data, revenue_by_product_line, revenue_by_time, search_orders, top_customers


router = APIRouter()


@router.get(
    "/search/orders",
    response_model=SearchOrdersResponse,
    responses={400: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
)
def get_search_orders(
    date_range: tuple[date | None, date | None] = Depends(validate_date_range),
    customer_name: str | None = Query(default=None, alias="customerName"),
    product_code: str | None = Query(default=None, alias="productCode"),
    product_name: str | None = Query(default=None, alias="productName"),
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    start_date, end_date = date_range
    return search_orders(
        db=db,
        page=page,
        limit=limit,
        start_date=start_date,
        end_date=end_date,
        customer_name=customer_name,
        product_code=product_code,
        product_name=product_name,
    )


@router.get(
    "/analytics/revenue-by-time",
    response_model=list[RevenueByTimeItem],
    responses={400: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
)
def get_revenue_by_time(
    group_by: str = Query(default="month", alias="groupBy"),
    date_range: tuple[date | None, date | None] = Depends(validate_date_range),
    db: Session = Depends(get_db),
):
    start_date, end_date = date_range
    return revenue_by_time(db=db, group_by=group_by, start_date=start_date, end_date=end_date)


@router.get(
    "/analytics/top-customers",
    response_model=list[TopCustomerItem],
    responses={400: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
)
def get_top_customers(
    limit: int = Query(default=10, ge=1, le=50),
    db: Session = Depends(get_db),
):
    return top_customers(db=db, limit=limit)


@router.get(
    "/analytics/pivot-data",
    response_model=PivotDataResponse,
    responses={400: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
)
def get_pivot_data(
    row_dimension: str = Query(alias="rowDimension"),
    col_dimension: str = Query(default="month", alias="colDimension"),
    date_range: tuple[date | None, date | None] = Depends(validate_date_range),
    db: Session = Depends(get_db),
):
    start_date, end_date = date_range
    return pivot_data(
        db=db,
        row_dimension=row_dimension,
        col_dimension=col_dimension,
        start_date=start_date,
        end_date=end_date,
    )


@router.get(
    "/analytics/revenue-by-product-line",
    response_model=list[PieRevenueItem],
    responses={500: {"model": ErrorResponse}},
)
def get_revenue_by_product_line(db: Session = Depends(get_db)):
    return revenue_by_product_line(db=db)

