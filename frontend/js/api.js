"""API клиент для фронтенда Component Hunter."""

const API_BASE = "/api";

class ApiClient {
  async request(endpoint, options = {}) {
    const url = `${API_BASE}${endpoint}`;
    const config = {
      headers: { "Content-Type": "application/json" },
      ...options,
    };
    if (options.body && typeof options.body === "object") {
      config.body = JSON.stringify(options.body);
    }
    const response = await fetch(url, config);
    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: response.statusText }));
      throw new Error(error.detail || `HTTP ${response.status}`);
    }
    return response.json();
  }

  // Компоненты
  async getComponentTypes() {
    return this.request("/api/components/");
  }
  async getComponents(type) {
    return this.request(`/api/components/${type}`);
  }
  async getComponent(type, id) {
    return this.request(`/api/components/${type}/${id}`);
  }

  // Сборки
  async getBuilds() {
    return this.request("/api/builds/");
  }
  async getBuild(id) {
    return this.request(`/api/builds/${id}`);
  }
  async createBuild(data) {
    return this.request("/api/builds/", { method: "POST", body: data });
  }
  async deleteBuild(id) {
    return this.request(`/api/builds/${id}`, { method: "DELETE" });
  }
  async exportBuild(id) {
    return this.request(`/api/builds/${id}/export`);
  }

  // Ассистент
  async startBuild(sessionId, firstType) {
    return this.request("/api/assistant/start", {
      method: "POST",
      body: { session_id: sessionId, first_component_type: firstType },
    });
  }
  async getAssistantState(sessionId) {
    return this.request(`/api/assistant/state/${sessionId}`);
  }
  async selectComponent(sessionId, componentType, productId) {
    return this.request(`/api/assistant/select/${sessionId}`, {
      method: "POST",
      body: { component_type: componentType, product_id: productId },
    });
  }
  async deselectComponent(sessionId, componentType) {
    return this.request(`/api/assistant/deselect/${sessionId}`, {
      method: "POST",
      body: { component_type: componentType },
    });
  }
  async resetBuild(sessionId) {
    return this.request(`/api/assistant/reset/${sessionId}`, { method: "POST" });
  }
  async getOptions(sessionId, componentType) {
    return this.request(`/api/assistant/options/${sessionId}/${componentType}`);
  }
  async getBuildSummary(sessionId) {
    return this.request(`/api/assistant/summary/${sessionId}`);
  }
  async getSteps() {
    return this.request("/api/assistant/steps");
  }

  // Парсинг
  async startDnsParsing(categories) {
    return this.request("/api/parsing/dns", { method: "POST", body: { categories } });
  }
  async startPassmark(updateCpu = true, updateGpu = true) {
    return this.request("/api/parsing/passmark", {
      method: "POST",
      body: { update_cpu: updateCpu, update_gpu: updateGpu },
    });
  }
  async startRecalc() {
    return this.request("/api/parsing/recalc", { method: "POST" });
  }
  async getParsingStatus(taskId) {
    return this.request(`/api/parsing/status/${taskId}`);
  }
  async startFullCycle(categories) {
    return this.request("/api/parsing/full-cycle", { method: "POST", body: { categories } });
  }

  // Таблицы
  async getTables() {
    return this.request("/api/tables/");
  }
  async getTableData(tableName, limit, offset) {
    const params = new URLSearchParams();
    if (limit) params.append("limit", limit);
    if (offset) params.append("offset", offset);
    return this.request(`/api/tables/${tableName}?${params}`);
  }
  async getTableCount(tableName) {
    return this.request(`/api/tables/${tableName}/count`);
  }
  async deleteTableRows(tableName, ids) {
    return this.request(`/api/tables/${tableName}`, { method: "DELETE", body: { ids } });
  }

  // Аудит-лог
  async getChangeLog(tableName, action, limit) {
    const params = new URLSearchParams();
    if (tableName) params.append("table_name", tableName);
    if (action) params.append("action", action);
    if (limit) params.append("limit", limit);
    return this.request(`/api/change-log/?${params}`);
  }
  async getChangeLogDetail(id) {
    return this.request(`/api/change-log/${id}`);
  }
  async getLogTables() {
    return this.request("/api/change-log/tables");
  }
  async getLogActions() {
    return this.request("/api/change-log/actions");
  }

  // Настройки
  async getSettings() {
    return this.request("/api/settings/");
  }
  async getSetting(key) {
    return this.request(`/api/settings/${key}`);
  }
  async setSetting(key, value) {
    return this.request(`/api/settings/${key}`, { method: "PUT", body: { value } });
  }
  async getDnsCategories() {
    return this.request("/api/settings/dns/categories");
  }
  async getPassmarkCategories() {
    return this.request("/api/settings/passmark/categories");
  }

  // Запросы к данным
  async getQueryTypes() {
    return this.request("/api/queries/");
  }
  async getQueryData(type) {
    return this.request(`/api/queries/${type}`);
  }
}

const api = new ApiClient();
export default api;