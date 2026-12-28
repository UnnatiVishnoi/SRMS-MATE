/**
 * Preconfigured Axios instance for the SRMS-MATE API.
 *
 * Automatic behaviors:
 *  - Adds the `Authorization: Bearer <token>` header if a token is present in localStorage.
 *  - Redirects to `/login` and clears localStorage on a 401 response.
 *
 * Do not use this instance directly in components: use `useApi` instead.
 */
import axios from "axios";
import { API_BASE_URL } from "@/utils/constants";

const api = axios.create({
  baseURL: API_BASE_URL || "/api/",
});

// 🔐 Automatically attach the token
api.interceptors.request.use((config) => {
  const token = localStorage.getItem("token");

  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }

  return config;
});

// Global error handling
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem("token");
      localStorage.removeItem("user");
      localStorage.removeItem("authTimestamp");
      window.location.href = "/login";
    }
    return Promise.reject(error);
  }
);

export default api;