// API клиент для фронтенда Component Hunter.

const API_BASE = "/api";

class ApiClient {
  constructor() {
    this.maxRetries = 3;
    this.timeoutMs = 10000;
  }

  async request(endpoint, options = {}) {
    const url = `${API_BASE}${endpoint}`;
    const config = {
      headers: { "Content-Type": "application/json" },
      ...options,
    };
    if (options.body && typeof options.body === "object") {
      config.body = JSON.stringify(options.body);
    }

    let lastError;
    for (let attempt = 0; attempt < this.maxRetries; attempt++) {
      const controller = new AbortController();
      const timeoutId = setTimeout(() => controller.abort(), this.timeoutMs);
      config.signal = controller.signal;

      try {
        const response = await fetch(url, config);
        clearTimeout(timeoutId);
        if (!response.ok) {
          const error = await response.json().catch(() => ({ detail: response.statusText }));
          throw new Error(error.detail || `HTTP ${response.status}`);
        }
        return response.json();
      } catch (e) {
        clearTimeout(timeoutId);
        lastError = e;
        if (e.name === "AbortError") {
          throw new Error(`Request timeout after ${this.timeoutMs}ms`, { cause: e });
        }
        // Не повторяем запросы при клиентских ошибках (4xx)
        if (e.message && e.message.startsWith("HTTP 4")) {
          throw e;
        }
        if (attempt < this.maxRetries - 1) {
          await new Promise((r) => setTimeout(r, 500 * (attempt + 1)));
        }
      }
    }
    throw lastError;
  }

  // Компоненты
  async getComponentTypes() {
    return this.request("/components/");
  }
  async getComponents(type) {
    return this.request(`/components/${type}`);
  }
  async getComponent(type, id) {
    return this.request(`/components/${type}/${id}`);
  }

  // Сборки
  async getBuilds() {
    return this.request("/builds/");
  }
  async getBuild(id) {
    return this.request(`/builds/${id}`);
  }
  async createBuild(data) {
    return this.request("/builds/", { method: "POST", body: data });
  }
  async deleteBuild(id) {
    return this.request(`/builds/${id}`, { method: "DELETE" });
  }
  async exportBuild(id) {
    return this.request(`/builds/${id}/export`);
  }

  // Ассистент
  async startBuild(sessionId, firstType) {
    return this.request("/assistant/start", {
      method: "POST",
      body: { session_id: sessionId, first_component_type: firstType },
    });
  }
  async getAssistantState(sessionId) {
    return this.request(`/assistant/state/${sessionId}`);
  }
  async selectComponent(sessionId, componentType, productId) {
    return this.request(`/assistant/select/${sessionId}`, {
      method: "POST",
      body: { component_type: componentType, product_id: productId },
    });
  }
  async deselectComponent(sessionId, componentType) {
    return this.request(`/assistant/deselect/${sessionId}`, {
      method: "POST",
      body: { component_type: componentType },
    });
  }
  async resetBuild(sessionId) {
    return this.request(`/assistant/reset/${sessionId}`, { method: "POST" });
  }
  async getOptions(sessionId, componentType) {
    return this.request(`/assistant/options/${sessionId}/${componentType}`);
  }
  async getBuildSummary(sessionId) {
    return this.request(`/assistant/summary/${sessionId}`);
  }
  async getSteps() {
    return this.request("/assistant/steps");
  }

  // Парсинг
  async startDnsParsing(categories) {
    return this.request("/parsing/dns", { method: "POST", body: { categories } });
  }
  async startPassmark(updateCpu = true, updateGpu = true) {
    return this.request("/parsing/passmark", {
      method: "POST",
      body: { update_cpu: updateCpu, update_gpu: updateGpu },
    });
  }
  async startRecalc() {
    return this.request("/parsing/recalc", { method: "POST" });
  }
  async getParsingStatus(taskId) {
    return this.request(`/parsing/status/${taskId}`);
  }
  async startFullCycle(categories) {
    return this.request("/parsing/full-cycle", { method: "POST", body: { categories } });
  }

  // Таблицы
  async getTables() {
    return this.request("/tables/");
  }
  async getTableData(tableName, limit, offset) {
    const params = new URLSearchParams();
    if (limit) {
      params.append("limit", limit);
    }
    if (offset) {
      params.append("offset", offset);
    }
    return this.request(`/tables/${tableName}?${params}`);
  }
  async getTableCount(tableName) {
    return this.request(`/tables/${tableName}/count`);
  }
  async deleteTableRows(tableName, ids) {
    return this.request(`/tables/${tableName}`, { method: "DELETE", body: { ids } });
  }

  // Аудит-лог
  async getChangeLog(tableName, action, limit) {
    const params = new URLSearchParams();
    if (tableName) {
      params.append("table_name", tableName);
    }
    if (action) {
      params.append("action", action);
    }
    if (limit) {
      params.append("limit", limit);
    }
    return this.request(`/change-log/?${params}`);
  }
  async getChangeLogDetail(id) {
    return this.request(`/change-log/${id}`);
  }
  async getLogTables() {
    return this.request("/change-log/tables");
  }
  async getLogActions() {
    return this.request("/change-log/actions");
  }

  // Настройки
  async getSettings() {
    return this.request("/settings/");
  }
  async getSetting(key) {
    return this.request(`/settings/${key}`);
  }
  async setSetting(key, value) {
    return this.request(`/settings/${key}`, { method: "PUT", body: { value } });
  }
  async getDnsCategories() {
    return this.request("/settings/dns/categories");
  }
  async getPassmarkCategories() {
    return this.request("/settings/passmark/categories");
  }

  // Запросы к данным
  async getQueryTypes() {
    return this.request("/queries/");
  }
  async getQueryData(type) {
    return this.request(`/queries/${type}`);
  }

  // Диагностика
  async getSystemDiagnostics() {
    return this.request("/diagnostics/");
  }

  // Формы
  async getForms() {
    return this.request("/forms/");
  }
  async createFormData(formId, data) {
    return this.request("/forms/", { method: "POST", body: { form_id: formId, data } });
  }

  // Графики
  async getChartData(chartType) {
    return this.request(`/graphs/${chartType}`);
  }

  // Аналитика
  async getAnalytics() {
    return this.request("/analytics/");
  }

  // Подбор компонентов
  async getSelectionOptions(type) {
    return this.request(`/selection/${type}`);
  }

  // Тепловые карты
  async getHeatmap(type) {
    return this.request(`/heatmaps/${type}`);
  }

  // Статус товаров
  async getProductStatuses() {
    return this.request("/product-status/");
  }
  async updateProductStatus(id, isActive) {
    return this.request(`/product-status/${id}/status`, {
      method: "POST",
      body: { is_active: isActive },
    });
  }
}

const api = new ApiClient();
export default api;
