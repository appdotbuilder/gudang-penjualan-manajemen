from sqlmodel import SQLModel, Field, Relationship, JSON, Column
from datetime import datetime, date
from typing import Optional, List, Dict, Any
from decimal import Decimal
from enum import Enum


# Enums for type safety
class PaymentMethod(str, Enum):
    CASH = "cash"
    TRANSFER = "transfer"
    CREDIT = "credit"


class PaymentStatus(str, Enum):
    PAID = "paid"
    UNPAID = "unpaid"
    PARTIAL = "partial"


class StockMovementType(str, Enum):
    IN = "in"
    OUT = "out"


# Product/Item models
class Product(SQLModel, table=True):
    __tablename__ = "products"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(max_length=255)
    description: str = Field(default="", max_length=1000)
    sku: str = Field(unique=True, max_length=100)  # Stock Keeping Unit
    unit: str = Field(max_length=50)  # e.g., pcs, kg, liter
    cost_price: Decimal = Field(default=Decimal("0"), decimal_places=2)  # Harga modal
    selling_price: Decimal = Field(default=Decimal("0"), decimal_places=2)  # Harga jual default
    minimum_stock: int = Field(default=0)
    current_stock: int = Field(default=0)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    stock_movements: List["StockMovement"] = Relationship(back_populates="product")
    sale_items: List["SaleItem"] = Relationship(back_populates="product")


class StockMovement(SQLModel, table=True):
    __tablename__ = "stock_movements"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    product_id: int = Field(foreign_key="products.id")
    movement_type: StockMovementType
    quantity: int
    cost_price: Decimal = Field(decimal_places=2)  # Cost at time of movement
    reference_number: str = Field(default="", max_length=100)  # Invoice/PO number
    notes: str = Field(default="", max_length=500)
    movement_date: datetime = Field(default_factory=datetime.utcnow)
    created_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    product: Product = Relationship(back_populates="stock_movements")


# Customer models
class Customer(SQLModel, table=True):
    __tablename__ = "customers"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(max_length=255)
    email: str = Field(default="", max_length=255)
    phone: str = Field(default="", max_length=50)
    address: str = Field(default="", max_length=500)
    credit_limit: Decimal = Field(default=Decimal("0"), decimal_places=2)
    created_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    sales: List["Sale"] = Relationship(back_populates="customer")
    invoices: List["Invoice"] = Relationship(back_populates="customer")


# Sales models
class Sale(SQLModel, table=True):
    __tablename__ = "sales"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    sale_number: str = Field(unique=True, max_length=100)  # Auto-generated sale number
    customer_id: Optional[int] = Field(default=None, foreign_key="customers.id")
    payment_method: PaymentMethod
    payment_status: PaymentStatus = Field(default=PaymentStatus.UNPAID)
    total_amount: Decimal = Field(decimal_places=2)
    paid_amount: Decimal = Field(default=Decimal("0"), decimal_places=2)
    discount: Decimal = Field(default=Decimal("0"), decimal_places=2)
    tax: Decimal = Field(default=Decimal("0"), decimal_places=2)
    notes: str = Field(default="", max_length=500)
    sale_date: datetime = Field(default_factory=datetime.utcnow)
    due_date: Optional[datetime] = Field(default=None)  # For credit sales
    created_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    customer: Optional[Customer] = Relationship(back_populates="sales")
    sale_items: List["SaleItem"] = Relationship(back_populates="sale")
    invoice: Optional["Invoice"] = Relationship(back_populates="sale")


class SaleItem(SQLModel, table=True):
    __tablename__ = "sale_items"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    sale_id: int = Field(foreign_key="sales.id")
    product_id: int = Field(foreign_key="products.id")
    quantity: int
    unit_price: Decimal = Field(decimal_places=2)  # Selling price at time of sale
    unit_cost: Decimal = Field(decimal_places=2)  # Cost price at time of sale
    discount: Decimal = Field(default=Decimal("0"), decimal_places=2)
    total_price: Decimal = Field(decimal_places=2)  # (quantity * unit_price) - discount

    # Relationships
    sale: Sale = Relationship(back_populates="sale_items")
    product: Product = Relationship(back_populates="sale_items")


# Invoice models for credit sales
class Invoice(SQLModel, table=True):
    __tablename__ = "invoices"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    invoice_number: str = Field(unique=True, max_length=100)  # Auto-generated: customer_name_YYYYMMDD
    customer_id: int = Field(foreign_key="customers.id")
    sale_id: Optional[int] = Field(default=None, foreign_key="sales.id", unique=True)
    total_amount: Decimal = Field(decimal_places=2)
    paid_amount: Decimal = Field(default=Decimal("0"), decimal_places=2)
    payment_status: PaymentStatus = Field(default=PaymentStatus.UNPAID)
    issue_date: date = Field(default_factory=date.today)
    due_date: date
    payment_date: Optional[date] = Field(default=None)
    notes: str = Field(default="", max_length=500)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    customer: Customer = Relationship(back_populates="invoices")
    sale: Optional[Sale] = Relationship(back_populates="invoice")
    payments: List["Payment"] = Relationship(back_populates="invoice")
    combined_invoice_items: List["CombinedInvoiceItem"] = Relationship(back_populates="invoice")


# Payment tracking for invoices
class Payment(SQLModel, table=True):
    __tablename__ = "payments"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    invoice_id: int = Field(foreign_key="invoices.id")
    amount: Decimal = Field(decimal_places=2)
    payment_method: PaymentMethod
    payment_date: datetime = Field(default_factory=datetime.utcnow)
    reference_number: str = Field(default="", max_length=100)  # Bank reference, etc.
    notes: str = Field(default="", max_length=500)
    created_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    invoice: Invoice = Relationship(back_populates="payments")


# Combined invoice for multiple credit sales from same customer
class CombinedInvoice(SQLModel, table=True):
    __tablename__ = "combined_invoices"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    combined_invoice_number: str = Field(unique=True, max_length=100)
    customer_id: int = Field(foreign_key="customers.id")
    total_amount: Decimal = Field(decimal_places=2)
    paid_amount: Decimal = Field(default=Decimal("0"), decimal_places=2)
    payment_status: PaymentStatus = Field(default=PaymentStatus.UNPAID)
    issue_date: date = Field(default_factory=date.today)
    due_date: date
    notes: str = Field(default="", max_length=500)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    customer: Customer = Relationship()
    combined_invoice_items: List["CombinedInvoiceItem"] = Relationship(back_populates="combined_invoice")


class CombinedInvoiceItem(SQLModel, table=True):
    __tablename__ = "combined_invoice_items"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    combined_invoice_id: int = Field(foreign_key="combined_invoices.id")
    invoice_id: int = Field(foreign_key="invoices.id")

    # Relationships
    combined_invoice: CombinedInvoice = Relationship(back_populates="combined_invoice_items")
    invoice: Invoice = Relationship(back_populates="combined_invoice_items")


# Reporting models for 15-day recapitulation
class SalesReport(SQLModel, table=True):
    __tablename__ = "sales_reports"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    report_number: str = Field(unique=True, max_length=100)
    period_start: date
    period_end: date
    total_sales: Decimal = Field(decimal_places=2)
    total_cost: Decimal = Field(decimal_places=2)
    gross_profit: Decimal = Field(decimal_places=2)  # total_sales - total_cost
    total_expenses: Decimal = Field(default=Decimal("0"), decimal_places=2)
    net_profit: Decimal = Field(decimal_places=2)  # gross_profit - total_expenses
    total_cash_sales: Decimal = Field(decimal_places=2)
    total_transfer_sales: Decimal = Field(decimal_places=2)
    total_credit_sales: Decimal = Field(decimal_places=2)
    outstanding_receivables: Decimal = Field(decimal_places=2)
    report_data: Dict[str, Any] = Field(default={}, sa_column=Column(JSON))  # Detailed breakdown
    created_at: datetime = Field(default_factory=datetime.utcnow)


# Non-persistent schemas for validation and forms


class ProductCreate(SQLModel, table=False):
    name: str = Field(max_length=255)
    description: str = Field(default="", max_length=1000)
    sku: str = Field(max_length=100)
    unit: str = Field(max_length=50)
    cost_price: Decimal = Field(decimal_places=2)
    selling_price: Decimal = Field(decimal_places=2)
    minimum_stock: int = Field(default=0)
    current_stock: int = Field(default=0)


class ProductUpdate(SQLModel, table=False):
    name: Optional[str] = Field(default=None, max_length=255)
    description: Optional[str] = Field(default=None, max_length=1000)
    sku: Optional[str] = Field(default=None, max_length=100)
    unit: Optional[str] = Field(default=None, max_length=50)
    cost_price: Optional[Decimal] = Field(default=None, decimal_places=2)
    selling_price: Optional[Decimal] = Field(default=None, decimal_places=2)
    minimum_stock: Optional[int] = Field(default=None)


class StockMovementCreate(SQLModel, table=False):
    product_id: int
    movement_type: StockMovementType
    quantity: int
    cost_price: Decimal = Field(decimal_places=2)
    reference_number: str = Field(default="", max_length=100)
    notes: str = Field(default="", max_length=500)
    movement_date: Optional[datetime] = Field(default=None)


class CustomerCreate(SQLModel, table=False):
    name: str = Field(max_length=255)
    email: str = Field(default="", max_length=255)
    phone: str = Field(default="", max_length=50)
    address: str = Field(default="", max_length=500)
    credit_limit: Decimal = Field(default=Decimal("0"), decimal_places=2)


class CustomerUpdate(SQLModel, table=False):
    name: Optional[str] = Field(default=None, max_length=255)
    email: Optional[str] = Field(default=None, max_length=255)
    phone: Optional[str] = Field(default=None, max_length=50)
    address: Optional[str] = Field(default=None, max_length=500)
    credit_limit: Optional[Decimal] = Field(default=None, decimal_places=2)


class SaleItemCreate(SQLModel, table=False):
    product_id: int
    quantity: int
    unit_price: Decimal = Field(decimal_places=2)
    discount: Decimal = Field(default=Decimal("0"), decimal_places=2)


class SaleCreate(SQLModel, table=False):
    customer_id: Optional[int] = Field(default=None)
    payment_method: PaymentMethod
    discount: Decimal = Field(default=Decimal("0"), decimal_places=2)
    tax: Decimal = Field(default=Decimal("0"), decimal_places=2)
    notes: str = Field(default="", max_length=500)
    due_date: Optional[datetime] = Field(default=None)
    sale_items: List[SaleItemCreate]


class PaymentCreate(SQLModel, table=False):
    invoice_id: int
    amount: Decimal = Field(decimal_places=2)
    payment_method: PaymentMethod
    payment_date: Optional[datetime] = Field(default=None)
    reference_number: str = Field(default="", max_length=100)
    notes: str = Field(default="", max_length=500)


class SalesReportCreate(SQLModel, table=False):
    period_start: date
    period_end: date
    total_expenses: Decimal = Field(default=Decimal("0"), decimal_places=2)
    report_data: Dict[str, Any] = Field(default={})
