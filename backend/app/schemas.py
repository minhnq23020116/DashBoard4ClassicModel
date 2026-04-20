from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field


class PaginationMeta(BaseModel):
    page: int
    limit: int
    total: int
    total_pages: int


class SearchOrderItem(BaseModel):
    orderNumber: int
    orderDate: date
    status: str
    customerNumber: int
    customerName: str
    productCode: str
    productName: str
    productLine: str
    quantityOrdered: int
    priceEach: Decimal
    lineTotal: Decimal


class SearchOrdersResponse(BaseModel):
    data: list[SearchOrderItem]
    meta: PaginationMeta


class RevenueByTimeItem(BaseModel):
    timePeriod: str
    totalRevenue: Decimal
    totalOrders: int


class TopCustomerItem(BaseModel):
    customerNumber: int
    customerName: str
    totalRevenue: Decimal
    totalOrders: int


class PieRevenueItem(BaseModel):
    productLine: str
    totalRevenue: Decimal


class PivotDataResponse(BaseModel):
    rowDimension: str
    colDimension: str
    columns: list[str]
    rows: list[dict[str, Decimal | str]] = Field(default_factory=list)


class ErrorResponse(BaseModel):
    detail: str

