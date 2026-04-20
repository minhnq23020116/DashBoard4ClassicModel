import { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis
} from "recharts";
import { api } from "./api";

const PIE_COLORS = ["#0f766e", "#f97316", "#2563eb", "#a16207", "#dc2626", "#4f46e5"];

const initialFilters = {
  customerName: "",
  productCode: "",
  productName: "",
  startDate: "",
  endDate: ""
};

function formatCurrency(value) {
  return new Intl.NumberFormat("vi-VN", {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: 0
  }).format(Number(value || 0));
}

function App() {
  const [filters, setFilters] = useState(initialFilters);
  const [appliedFilters, setAppliedFilters] = useState(initialFilters);
  const [searchResult, setSearchResult] = useState({ data: [], meta: { page: 1, total_pages: 0 } });
  const [charts, setCharts] = useState({ revenueByTime: [], topCustomers: [], productLines: [], pivot: null });
  const [groupBy, setGroupBy] = useState("month");
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    loadDashboard(appliedFilters, page);
  }, [appliedFilters, page, groupBy]);

  async function loadDashboard(nextFilters = appliedFilters, nextPage = page) {
    setLoading(true);
    setError("");
    try {
      const params = { ...nextFilters, page: nextPage, limit: 10 };
      const [searchOrders, revenueByTime, topCustomers, pivot, productLines] = await Promise.all([
        api.searchOrders(params),
        api.revenueByTime({
          groupBy,
          startDate: nextFilters.startDate,
          endDate: nextFilters.endDate
        }),
        api.topCustomers({ limit: 10 }),
        api.pivotData({
          rowDimension: "productLine",
          colDimension: "month",
          startDate: nextFilters.startDate,
          endDate: nextFilters.endDate
        }),
        api.revenueByProductLine()
      ]);

      setSearchResult(searchOrders);
      setCharts({ revenueByTime, topCustomers, pivot, productLines });
    } catch (nextError) {
      setError(nextError.message);
    } finally {
      setLoading(false);
    }
  }

  function handleFilterChange(event) {
    const { name, value } = event.target;
    setFilters((current) => ({ ...current, [name]: value }));
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setPage(1);
    setAppliedFilters({ ...filters });
  }

  function nextPage(direction) {
    setPage((current) => Math.max(1, current + direction));
  }

  return (
    <div className="app-shell">
      <header className="hero">
        <div>
          <p className="eyebrow">ClassicModels</p>
          <h1>Business Analytics Dashboard</h1>
          <p className="hero-copy">
            Tìm kiếm đơn hàng, theo dõi doanh thu theo thời gian và xem phân bố doanh thu theo khách hàng, dòng sản phẩm.
          </p>
        </div>
        <div className="hero-card">
          <span>API</span>
          <strong>/api/v1</strong>
          <p>Search + analytics theo đúng đặc tả RESTful.</p>
        </div>
      </header>

      <section className="panel">
        <div className="panel-head">
          <h2>Tìm kiếm dữ liệu</h2>
          <button
            className="ghost-button"
            type="button"
            onClick={() => {
              setFilters(initialFilters);
              setAppliedFilters(initialFilters);
              setPage(1);
            }}
          >
            Reset
          </button>
        </div>
        <form className="filters" onSubmit={handleSubmit}>
          <input name="customerName" value={filters.customerName} onChange={handleFilterChange} placeholder="Tên khách hàng" />
          <input name="productCode" value={filters.productCode} onChange={handleFilterChange} placeholder="Mã sản phẩm" />
          <input name="productName" value={filters.productName} onChange={handleFilterChange} placeholder="Tên sản phẩm" />
          <input name="startDate" value={filters.startDate} onChange={handleFilterChange} type="date" />
          <input name="endDate" value={filters.endDate} onChange={handleFilterChange} type="date" />
          <button className="primary-button" type="submit">Tra cứu</button>
        </form>
      </section>

      <section className="panel">
        <div className="panel-head">
          <h2>Kết quả đơn hàng</h2>
          <span className="tag">
            Trang {searchResult.meta.page} / {Math.max(searchResult.meta.total_pages, 1)}
          </span>
        </div>
        {error ? <div className="error-banner">{error}</div> : null}
        {loading ? <div className="loading">Đang tải dữ liệu...</div> : null}
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Order</th>
                <th>Ngày</th>
                <th>Khách hàng</th>
                <th>Sản phẩm</th>
                <th>Line</th>
                <th>SL</th>
                <th>Giá</th>
                <th>Doanh thu</th>
              </tr>
            </thead>
            <tbody>
              {searchResult.data.map((item) => (
                <tr key={`${item.orderNumber}-${item.productCode}`}>
                  <td>{item.orderNumber}</td>
                  <td>{item.orderDate}</td>
                  <td>{item.customerName}</td>
                  <td>
                    <strong>{item.productCode}</strong>
                    <div>{item.productName}</div>
                  </td>
                  <td>{item.productLine}</td>
                  <td>{item.quantityOrdered}</td>
                  <td>{formatCurrency(item.priceEach)}</td>
                  <td>{formatCurrency(item.lineTotal)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="pagination">
          <button className="ghost-button" type="button" onClick={() => nextPage(-1)} disabled={page <= 1}>
            Trước
          </button>
          <button
            className="ghost-button"
            type="button"
            onClick={() => nextPage(1)}
            disabled={page >= (searchResult.meta.total_pages || 1)}
          >
            Sau
          </button>
        </div>
      </section>

      <section className="grid two-up">
        <article className="panel">
          <div className="panel-head">
            <h2>Doanh thu theo thời gian</h2>
            <select value={groupBy} onChange={(event) => setGroupBy(event.target.value)}>
              <option value="day">Ngày</option>
              <option value="month">Tháng</option>
              <option value="year">Năm</option>
            </select>
          </div>
          <div className="chart-area">
            <ResponsiveContainer width="100%" height={320}>
              <LineChart data={charts.revenueByTime}>
                <CartesianGrid strokeDasharray="4 4" stroke="#d6d3d1" />
                <XAxis dataKey="timePeriod" />
                <YAxis />
                <Tooltip formatter={(value) => formatCurrency(value)} />
                <Legend />
                <Line type="monotone" dataKey="totalRevenue" name="Doanh thu" stroke="#0f766e" strokeWidth={3} dot={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </article>

        <article className="panel">
          <div className="panel-head">
            <h2>Top khách hàng</h2>
          </div>
          <div className="chart-area">
            <ResponsiveContainer width="100%" height={320}>
              <BarChart data={charts.topCustomers}>
                <CartesianGrid strokeDasharray="4 4" stroke="#d6d3d1" />
                <XAxis dataKey="customerName" hide />
                <YAxis />
                <Tooltip formatter={(value) => formatCurrency(value)} />
                <Bar dataKey="totalRevenue" name="Doanh thu" fill="#f97316" radius={[8, 8, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
          <div className="compact-list">
            {charts.topCustomers.map((item) => (
              <div key={item.customerNumber} className="compact-item">
                <span>{item.customerName}</span>
                <strong>{formatCurrency(item.totalRevenue)}</strong>
              </div>
            ))}
          </div>
        </article>
      </section>

      <section className="grid two-up">
        <article className="panel">
          <div className="panel-head">
            <h2>Tỷ trọng doanh thu theo dòng sản phẩm</h2>
          </div>
          <div className="chart-area">
            <ResponsiveContainer width="100%" height={320}>
              <PieChart>
                <Pie data={charts.productLines} dataKey="totalRevenue" nameKey="productLine" outerRadius={110} innerRadius={60}>
                  {charts.productLines.map((item, index) => (
                    <Cell key={item.productLine} fill={PIE_COLORS[index % PIE_COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip formatter={(value) => formatCurrency(value)} />
              </PieChart>
            </ResponsiveContainer>
          </div>
          <div className="compact-list">
            {charts.productLines.map((item) => (
              <div key={item.productLine} className="compact-item">
                <span>{item.productLine}</span>
                <strong>{formatCurrency(item.totalRevenue)}</strong>
              </div>
            ))}
          </div>
        </article>

        <article className="panel">
          <div className="panel-head">
            <h2>Pivot doanh thu</h2>
            <span className="tag">Row: ProductLine / Col: Month</span>
          </div>
          <div className="pivot-wrap">
            <table className="pivot-table">
              <thead>
                <tr>
                  <th>Chiều dữ liệu</th>
                  {charts.pivot?.columns?.map((column) => (
                    <th key={column}>{column}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {charts.pivot?.rows?.map((row) => (
                  <tr key={row.rowKey}>
                    <td>{row.rowKey}</td>
                    {charts.pivot.columns.map((column) => (
                      <td key={`${row.rowKey}-${column}`}>{formatCurrency(row[column])}</td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </article>
      </section>

    </div>
  );
}

export default App;
