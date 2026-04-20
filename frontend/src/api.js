const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1";

async function request(path, params = {}) {
  const url = new URL(`${API_BASE_URL}${path}`);
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== "") {
      url.searchParams.set(key, value);
    }
  });

  const response = await fetch(url);
  if (!response.ok) {
    const payload = await response.json().catch(() => ({ detail: "Unexpected error" }));
    throw new Error(payload.detail || "Request failed");
  }
  return response.json();
}

export const api = {
  searchOrders(params) {
    return request("/search/orders", params);
  },
  revenueByTime(params) {
    return request("/analytics/revenue-by-time", params);
  },
  topCustomers(params) {
    return request("/analytics/top-customers", params);
  },
  pivotData(params) {
    return request("/analytics/pivot-data", params);
  },
  revenueByProductLine() {
    return request("/analytics/revenue-by-product-line");
  }
};

