from datetime import date
from math import ceil

from fastapi import HTTPException, status
from sqlalchemy import Integer, case, cast, extract, func, select
from sqlalchemy.orm import Session

from app.models import Customer, Order, OrderDetail, Product
from app.schemas import (
    PaginationMeta,
    PieRevenueItem,
    PivotDataResponse,
    RevenueByTimeItem,
    SearchOrderItem,
    SearchOrdersResponse,
    TopCustomerItem,
)


ALLOWED_TIME_GROUPS = {"day", "month", "year"}
ALLOWED_ROW_DIMENSIONS = {
    "customerName": Customer.customerName,
    "productLine": Product.productLine,
    "productName": Product.productName,
}


def _contains_insensitive(column, value: str):
    normalized = value.strip().lower()
    return func.lower(column).like(f"%{normalized}%")


def _base_sales_query():
    line_total = (OrderDetail.quantityOrdered * OrderDetail.priceEach).label("lineTotal")
    return (
        select(
            Order.orderNumber,
            Order.orderDate,
            Order.status,
            Customer.customerNumber,
            Customer.customerName,
            Product.productCode,
            Product.productName,
            Product.productLine,
            OrderDetail.quantityOrdered,
            OrderDetail.priceEach,
            line_total,
        )
        .join(Customer, Customer.customerNumber == Order.customerNumber)
        .join(OrderDetail, OrderDetail.orderNumber == Order.orderNumber)
        .join(Product, Product.productCode == OrderDetail.productCode)
    )


def search_orders(
    db: Session,
    page: int,
    limit: int,
    start_date: date | None = None,
    end_date: date | None = None,
    customer_name: str | None = None,
    product_code: str | None = None,
    product_name: str | None = None,
) -> SearchOrdersResponse:
    query = _base_sales_query()

    if start_date:
        query = query.where(Order.orderDate >= start_date)
    if end_date:
        query = query.where(Order.orderDate <= end_date)
    if customer_name:
        query = query.where(_contains_insensitive(Customer.customerName, customer_name))
    if product_code:
        query = query.where(_contains_insensitive(Product.productCode, product_code))
    if product_name:
        query = query.where(_contains_insensitive(Product.productName, product_name))

    count_stmt = select(func.count()).select_from(query.subquery())
    total = db.scalar(count_stmt) or 0

    rows = db.execute(
        query.order_by(Order.orderDate.desc(), Order.orderNumber.desc())
        .offset((page - 1) * limit)
        .limit(limit)
    ).all()

    return SearchOrdersResponse(
        data=[SearchOrderItem.model_validate(row._mapping) for row in rows],
        meta=PaginationMeta(
            page=page,
            limit=limit,
            total=total,
            total_pages=ceil(total / limit) if total else 0,
        ),
    )


def revenue_by_time(
    db: Session,
    group_by: str,
    start_date: date | None = None,
    end_date: date | None = None,
) -> list[RevenueByTimeItem]:
    if group_by not in ALLOWED_TIME_GROUPS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="groupBy must be one of day, month, year",
        )

    if group_by == "day":
        time_expr = func.date_format(Order.orderDate, "%Y-%m-%d")
    elif group_by == "month":
        time_expr = func.date_format(Order.orderDate, "%Y-%m")
    else:
        time_expr = cast(extract("year", Order.orderDate), Integer)

    time_label = time_expr.label("timePeriod")
    total_revenue = func.sum(OrderDetail.quantityOrdered * OrderDetail.priceEach).label("totalRevenue")
    total_orders = func.count(func.distinct(Order.orderNumber)).label("totalOrders")

    query = (
        select(time_label, total_revenue, total_orders)
        .select_from(Order)
        .join(OrderDetail, OrderDetail.orderNumber == Order.orderNumber)
    )

    if start_date:
        query = query.where(Order.orderDate >= start_date)
    if end_date:
        query = query.where(Order.orderDate <= end_date)

    query = query.group_by(time_label).order_by(time_label)

    rows = db.execute(query).all()
    return [RevenueByTimeItem.model_validate(row._mapping) for row in rows]


def top_customers(db: Session, limit: int) -> list[TopCustomerItem]:
    total_revenue = func.sum(OrderDetail.quantityOrdered * OrderDetail.priceEach).label("totalRevenue")
    total_orders = func.count(func.distinct(Order.orderNumber)).label("totalOrders")

    stmt = (
        select(
            Customer.customerNumber,
            Customer.customerName,
            total_revenue,
            total_orders,
        )
        .join(Order, Order.customerNumber == Customer.customerNumber)
        .join(OrderDetail, OrderDetail.orderNumber == Order.orderNumber)
        .group_by(Customer.customerNumber, Customer.customerName)
        .order_by(total_revenue.desc())
        .limit(limit)
    )

    rows = db.execute(stmt).all()
    return [TopCustomerItem.model_validate(row._mapping) for row in rows]


def revenue_by_product_line(db: Session) -> list[PieRevenueItem]:
    total_revenue = func.sum(OrderDetail.quantityOrdered * OrderDetail.priceEach).label("totalRevenue")
    stmt = (
        select(Product.productLine, total_revenue)
        .join(OrderDetail, OrderDetail.productCode == Product.productCode)
        .group_by(Product.productLine)
        .order_by(total_revenue.desc())
    )
    rows = db.execute(stmt).all()
    return [PieRevenueItem.model_validate(row._mapping) for row in rows]


def pivot_data(
    db: Session,
    row_dimension: str,
    col_dimension: str,
    start_date: date | None = None,
    end_date: date | None = None,
) -> PivotDataResponse:
    row_column = ALLOWED_ROW_DIMENSIONS.get(row_dimension)
    if row_column is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported rowDimension",
        )
    if col_dimension != "month":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only month is supported for colDimension",
        )

    month_expr = func.date_format(Order.orderDate, "%Y-%m")

    month_stmt = select(func.distinct(month_expr).label("monthKey")).select_from(Order)
    if start_date:
        month_stmt = month_stmt.where(Order.orderDate >= start_date)
    if end_date:
        month_stmt = month_stmt.where(Order.orderDate <= end_date)

    months = [row.monthKey for row in db.execute(month_stmt.order_by("monthKey")).all()]

    if not months:
        return PivotDataResponse(
            rowDimension=row_dimension,
            colDimension=col_dimension,
            columns=[],
            rows=[],
        )

    metric = OrderDetail.quantityOrdered * OrderDetail.priceEach
    dynamic_columns = []
    for month in months:
        dynamic_columns.append(
            func.sum(case((month_expr == month, metric), else_=0)).label(month)
        )

    stmt = (
        select(row_column.label("rowKey"), *dynamic_columns)
        .select_from(Order)
        .join(OrderDetail, OrderDetail.orderNumber == Order.orderNumber)
        .join(Product, Product.productCode == OrderDetail.productCode)
        .join(Customer, Customer.customerNumber == Order.customerNumber)
    )
    if start_date:
        stmt = stmt.where(Order.orderDate >= start_date)
    if end_date:
        stmt = stmt.where(Order.orderDate <= end_date)

    stmt = stmt.group_by(row_column).order_by(row_column)

    rows = db.execute(stmt).all()
    pivot_rows = []
    for row in rows:
        payload = {"rowKey": row.rowKey}
        for month in months:
            payload[month] = getattr(row, month)
        pivot_rows.append(payload)

    return PivotDataResponse(
        rowDimension=row_dimension,
        colDimension=col_dimension,
        columns=months,
        rows=pivot_rows,
    )
